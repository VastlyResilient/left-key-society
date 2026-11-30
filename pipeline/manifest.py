"""
Resumable job ledger (`MyDrive/lks-911/manifest.json`) for Colab sessions (Task 5).
Statuses: pending | running | generated | qa_fail | accepted.
"""
import hashlib
import json
import os
import tempfile
import time


VALID_STATUSES = {"pending", "running", "generated", "qa_fail", "accepted"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class Manifest:
    def __init__(self, path, stale_seconds=3600.0):
        self.path = os.path.abspath(path)
        self.stale_seconds = float(stale_seconds)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        if not os.path.exists(self.path):
            self._save({"version": 1, "jobs": {}})

    def _load(self):
        with open(self.path, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def _save(self, data):
        d = os.path.dirname(self.path)
        fd, tmp = tempfile.mkstemp(prefix=".manifest_", suffix=".tmp", dir=d)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, sort_keys=True)
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def _pid_alive(self, pid):
        if pid is None:
            return False
        try:
            os.kill(int(pid), 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        except Exception:
            return False

    def add(self, job_id, kind, orientation, inputs=None):
        data = self._load()
        existing = data["jobs"].get(job_id)
        if existing and existing.get("status") == "accepted":
            return existing
        now = time.time()
        rec = {
            "job_id": job_id,
            "kind": kind,
            "orientation": orientation,
            "inputs": inputs or {},
            "status": "pending",
            "attempts": existing.get("attempts", 0) if existing else 0,
            "created_at": existing.get("created_at", now) if existing else now,
            "updated_at": now,
            "claimed_at": None,
            "worker_pid": None,
            "output_path": None,
            "sha256": None,
            "reason": None,
        }
        data["jobs"][job_id] = rec
        self._save(data)
        return rec

    def get(self, job_id):
        return self._load()["jobs"].get(job_id)

    def claim(self, job_id, worker_pid=None):
        data = self._load()
        rec = data["jobs"].get(job_id)
        if rec is None:
            raise KeyError(f"Unknown job_id: {job_id}")
        if rec["status"] == "accepted":
            raise RuntimeError(f"Cannot claim accepted job: {job_id}")
        now = time.time()
        rec["status"] = "running"
        rec["claimed_at"] = now
        rec["updated_at"] = now
        rec["worker_pid"] = os.getpid() if worker_pid is None else worker_pid
        rec["attempts"] = int(rec.get("attempts", 0)) + 1
        self._save(data)
        return rec

    def complete(self, job_id, path, expected_sha256, accepted=False):
        if not os.path.exists(path):
            raise FileNotFoundError(f"Output file missing: {path}")
        actual = sha256_file(path)
        if actual.lower() != str(expected_sha256).lower():
            raise ValueError(
                f"SHA-256 mismatch for {job_id} ({path}): expected {expected_sha256}, got {actual}"
            )
        data = self._load()
        rec = data["jobs"].get(job_id)
        if rec is None:
            raise KeyError(f"Unknown job_id: {job_id}")
        rec["status"] = "accepted" if accepted else "generated"
        rec["output_path"] = os.path.abspath(path)
        rec["sha256"] = actual
        rec["updated_at"] = time.time()
        rec["reason"] = None
        self._save(data)
        return rec

    def accept(self, job_id):
        data = self._load()
        rec = data["jobs"].get(job_id)
        if rec is None:
            raise KeyError(f"Unknown job_id: {job_id}")
        if not rec.get("output_path") or not rec.get("sha256"):
            raise ValueError(f"Job {job_id} cannot be accepted without verified output_path and sha256")
        rec["status"] = "accepted"
        rec["updated_at"] = time.time()
        self._save(data)
        return rec

    def fail(self, job_id, reason):
        data = self._load()
        rec = data["jobs"].get(job_id)
        if rec is None:
            raise KeyError(f"Unknown job_id: {job_id}")
        rec["status"] = "qa_fail"
        rec["reason"] = str(reason)
        rec["updated_at"] = time.time()
        self._save(data)
        return rec

    def next_pending(self, kind=None):
        data = self._load()
        now = time.time()
        dirty = False
        for job_id, rec in sorted(data["jobs"].items()):
            if kind is not None and rec.get("kind") != kind:
                continue
            status = rec.get("status")
            if status == "accepted":
                continue
            if status == "running":
                claimed_at = float(rec.get("claimed_at") or 0.0)
                age = now - claimed_at
                pid_alive = self._pid_alive(rec.get("worker_pid"))
                if age > self.stale_seconds or not pid_alive:
                    rec["status"] = "pending"
                    rec["reason"] = "reclaimed_stale_running_job"
                    rec["updated_at"] = now
                    dirty = True
                else:
                    continue
            if rec.get("status") == "pending":
                if dirty:
                    self._save(data)
                return rec
        if dirty:
            self._save(data)
        return None
