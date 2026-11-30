"""Rebuild the cinematic skill's compact source index from existing evidence.

This indexes *where* a claim can be checked. It does not promote a screenshot,
recording, or public DOM sample into exact Framer editor settings.
"""
from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path

ROOT = Path(os.environ.get("SITE_ENGINE", "/Users/bobby/Documents/New project/site-engine"))
OUT = Path.home() / ".codex/skills/cinematic-company-websites/references/motion-reference-index.json"


def read(path: str):
    return json.loads((ROOT / path).read_text())


def source_link(paths: list[str]) -> str | None:
    for location in paths:
        file = ROOT / "research" / location
        if not file.exists():
            continue
        match = re.search(r"https://motionsites\.ai/\?prompt=[\w-]+", file.read_text()[:2500])
        if match:
            return match.group(0)
    return None


def section(path: Path, name: str) -> str | None:
    if not path.exists():
        return None
    match = re.search(r"^## " + re.escape(name) + r"\s*\n(.*?)(?=^## |\Z)",
                      path.read_text(), re.M | re.S)
    return " ".join(match.group(1).strip().split()) if match else None


motion_rules = {}
for batch in ["batch-02", "batch-03", "batch-04", "batch-05", "batch-06"]:
    path = ROOT / "research/curated" / batch / "patterns.json"
    if not path.exists():
        continue
    for pattern in json.loads(path.read_text()).get("patterns", []):
        motion_rules.setdefault(pattern.get("source_id"), []).append(pattern)


gallery_urls = {row["id"]: row.get("detailUrl")
                for row in read("research/motionsites/gallery-index.json")["items"]}
entries = []
for row in read("research/curated/batch-06/coverage.json")["entries"]:
    locations = ["research/" + value for value in row["study_locations"]]
    source_dir = ROOT / "research/motionsites" / row["id"]
    for asset in ("source-prompt.txt", "detail.png", "original.html", "runnable-source.html"):
        if (source_dir / asset).exists():
            locations.append("research/motionsites/" + row["id"] + "/" + asset)
    patterns = motion_rules.get(row["id"], [])
    entries.append({
        "id": row["id"], "family": "motionsites", "title": row["title"],
        # The gallery's id-to-detail mapping is authoritative. Study prose can
        # mention a *different* MotionSites example first, so extracting its
        # first URL mislabeled hundreds of otherwise correctly indexed rows.
        "url": gallery_urls.get(row["id"]) or source_link(row["study_locations"]),
        "evidence": locations,
        "scope": "individual study; inspect its stated visual/interaction limits",
        "selectionHints": [p.get("rule") for p in patterns if p.get("rule")][:2],
        "industryHints": list(dict.fromkeys(i for p in patterns for i in p.get("industries", [])))[:8],
        "editorSettings": "not applicable; not a Framer editor audit",
        "reauditedInLastBatch": not row["prior_evidence_not_reaudited"],
    })

for row in read("research/curated/x-completion/analysis.json"):
    paths = [row["source_post"]]
    if row.get("prior_report"):
        paths.append(row["prior_report"])
    entries.append({
        "id": row["id"], "family": "x", "title": row["title"],
        "url": row["source_url"], "evidence": paths,
        "scope": row.get("evidence_level") or row.get("study_status"),
        "selectionHints": [row["rule"]] if row.get("rule") else [],
        "companyApplication": row.get("company_application"),
        "liveProductFlowAudited": row.get("live_product_flow_audited", False),
        "editorSettings": "not verified",
    })

for row in read("research/framer-33-2026-10-02/coverage.json")["templates"]:
    study = ROOT / "research/framer-33-2026-10-02" / row["evidence"]
    entries.append({
        "id": "framer33-" + row["id"], "family": "framer33", "title": row["name"],
        "url": row["previewUrl"], "marketplace": row["marketplaceUrl"],
        "evidence": ["research/framer-33-2026-10-02/" + row["evidence"],
                     "research/framer-33-2026-10-02/" + row["id"] + "/blueprint.json"],
        "scope": f"{row['routesCaptured']} captured routes; {row['rootDesktopPositions']} desktop and {row['rootPhonePositions']} phone root checkpoints; consult deferred/incomplete inventory",
        "observedMove": section(study, "The move"),
        "companyFit": section(study, "Company fit"),
        "editorSettings": "not verified; public preview values only",
    })

for row in read("klcc/art-direction/references/pool-screening.json")["rows"]:
    entries.append({
        "id": "framer21-" + row["slug"], "family": "framer21", "title": row["slug"],
        "url": row["preview"], "marketplace": row["marketplace"],
        "evidence": ["klcc/art-direction/references/pool-screening.json",
                     "klcc/art-direction/references/" + row["slug"] + "-screening-sheet.jpg"],
        "scope": "desktop/phone screening and up to two linked inner routes; inspect route and interaction gaps",
        "signatureMotionEvidence": row.get("signatureMotionEvidence"),
        "fit": row.get("fit"),
        "useFor": row.get("useFor"),
        "editorSettings": "not verified in screening",
    })

awwwards = [
    ("colonia-zacamil", "Colonia Zacamil", "https://coloniazacamil.com/"),
    ("cominvi", "CoMinVi", "https://www.cominvi.com.mx/"),
    ("jesper-landberg", "Jesper Landberg", "https://jesperlandberg.com/"),
    ("butter", "Butter", "https://www.butter.video/"),
    ("realevate", "Realevate", "https://realevate.agency/"),
]
for slug, title, url in awwwards:
    entries.append({
        "id": "awwwards-" + slug, "family": "awwwards", "title": title,
        "url": url,
        "evidence": ["~/.codex/skills/cinematic-company-websites/references/awwwards-five-site-study-2026-10-01.md"],
        "scope": "focused live desktop study; mobile and every interaction not certified",
        "editorSettings": "not applicable/unknown",
    })

entries.append({
    "id": "framer-brightedge-deep", "family": "framer-deep", "title": "Brightedge",
    "url": "https://brightedge.framer.website/",
    "evidence": ["klcc/art-direction/references/brightedge-deep-2026-10-08/experience.md",
                 "klcc/art-direction/references/brightedge-deep-2026-10-08/route-census.json"],
    "scope": "14 public routes × desktop/tablet/phone; selected editor layer settings verified; interaction gaps documented",
    "editorSettings": "partial exact values for Home Approach section only; see experience.md",
})

entries.append({
    "id": "framer-windsor-deep", "family": "framer-deep", "title": "Windsor",
    "url": "https://windsor.framer.website/",
    "marketplace": "https://www.framer.com/marketplace/templates/windsor/",
    "evidence": ["research/windsor-2026-10-05/experience.md",
                 "research/windsor-2026-10-05/coverage.json",
                 "research/windsor-2026-10-05/editor-heading-effect.jpg",
                 "research/windsor-2026-10-05/editor-word-enter.jpg",
                 "research/windsor-2026-10-05/editor-spring.jpg"],
    "scope": "15 public routes, 109 desktop captures and selected reverse/mobile checks; selected Home hero text layer inspected in editor",
    "editorSettings": "partial exact values for inspected Home hero word effect only; see screenshots",
})

entries.append({
    "id": "owner-absolute-transportation", "family": "owner-benchmark",
    "title": "Absolute Transportation redesign",
    "url": "https://absolute-transportation-redesign.replit.app/",
    "evidence": ["~/.codex/skills/cinematic-company-websites/references/whole-page-showpiece.md"],
    "scope": "owner-provided whole-page visual-composition benchmark; not a nine-field animation audit",
    "editorSettings": "not verified; not a Framer editor source",
})

family_counts = {family: sum(row["family"] == family for row in entries)
                 for family in sorted({row["family"] for row in entries})}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({
    "generated": str(date.today()),
    "purpose": "Retrieval and evidence limits, not a certificate of exhaustive motion or exact editor settings.",
    "familyCounts": family_counts,
    "entries": entries,
}, ensure_ascii=False, indent=2) + "\n")
print(OUT, len(entries), family_counts)
