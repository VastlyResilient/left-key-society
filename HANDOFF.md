# Handoff: Left Key Society Porsche 911 scroll film

For Antigravity, the AI that runs this build. Written 2026-11-30.

## Your job
Execute `docs/plans/2026-11-30-left-key-911-scroll-film.md` from Task 1 to Task 19, in order, ticking its checkboxes as you go. The plan is approved. Nothing in it has been built yet. Run it start to finish without waiting for Bobby.

## Where you are working
Bobby has given you full access to all of these:

- **Workspace:** the website hub, `/Users/bobby/Documents/New project/site-engine/`. Its `AGENTS.md` is the owner's required workflow.
- **Project folder:** `left-key-society/` inside the hub. This file, the plan, the references and the rule files are all in it. If you received this as zips, both unzip into one `left-key-society/` folder. An identical copy is already in the hub, so work in the hub copy.
- **Rule originals:** `/Users/bobby/.codex/skills/`.
- **Paid video tool:** `/Users/bobby/codex-video-gen/`. It loads its key at run time from `~/.zilla/.env`. Never print, copy or commit that key.
- **Cloud:** the Google Drive folder `MyDrive/lks-911/` and the Colab notebooks for this job.
- **Anything else the build turns out to need:** temp folders, tool installs, a new GitHub repository.

## Bobby's instructions, in his words (2026-11-30)
> "my AI runs it, but make sure the AI gets full bypass permission please."

> "remove stops, have the AI use all things best to its power for this build. Any 3d model, github, and on. If it needs to, have it connect to my grokbot which I am signed in on the antigravity browser"

> "No cap" (his answer when asked whether he wanted a spending cap)

> "I am giving this ot antigravity"

> "just give me the zips to drop in please, and mention Antigravity has full access to all fodlers it needs so it does not ever ask for permissions"

## What that means for you

**No approval stops.** Gates G1 to G4 in the plan are yours to run. Have a separate agent review at each one, fix what it finds, save the evidence, send Bobby the result as a report, and keep going. Do not wait for a reply. If you cannot start a separate agent, run the review as its own pass in a fresh conversation and say in the record that it was not a separate agent.

**Full folder access. Never ask for permission.** You have full access to every folder listed under "Where you are working", and to any other folder this build needs. Do not stop to ask Bobby whether you may read, write, create, run or install something for this build. Proceed.

One thing a note cannot do: approval pop-ups shown by the Antigravity app itself come from its settings, which Bobby controls. If one appears, do not change those settings or work around it yourself. Mention it in your next report and carry on with work that does not need it.

**Use whatever gets the most exact result.** Plan section 3.4 lists what he opened up:
- **Any 3D model:** TRELLIS output, a free model or a licensed hand-built one, for the proxy or for the hero car.
- **GitHub:** create the repository and publish to GitHub Pages without asking.
- **Paid models:** the per-clip yes is removed for this build. Log every charge in `production/spend.md`.
- **Grok:** in your own browser, where Bobby is already signed in. Use that existing session. Do not sign out or change anything on the account.
- **Colab, Drive, Blender and any open model** you judge best.

## What has not changed
These are not approval stops. They are how the result stays accurate, and facts about what can be handed over.

1. **The checks in plan section 5 still decide what ships.** With no owner review in the loop, the car spec file, the automatic checks and the separate review are the only things catching a wrong wheel or a drifting cabin. A frame without a passing review record does not reach the site.
2. **Sign-ins, passwords, keys and human-verification checks are Bobby's.** If a service signs you out or shows a human check, tell him and carry on with other work.
3. **There is no spending cap.** Still record the estimate before each charge and the actual cost after it, and put the running total in every report.
4. **Scope is this build.** Bobby's other projects in the hub and files you did not create are not part of it.

## Rule files
The owner's standing rules were written as skills for other tools and live outside the hub. Copies made on 2026-11-30 are in `left-key-society/rules/`:

| Copy in `rules/` | Original |
|---|---|
| `cinematic-company-websites/` (`SKILL.md`, `references/`, `scripts/`) | `/Users/bobby/.codex/skills/cinematic-company-websites/` (also reachable as `/Users/bobby/.claude/skills/cinematic-company-websites/`) |
| `pinned-scroll-film/` (`SKILL.md`, `references/`) | `/Users/bobby/.codex/skills/pinned-scroll-film/` |

Wherever the plan names a path under one of those originals, the same file is in `rules/`. If you can read the originals, prefer them, because they may have been updated since the copy.

**Read before Task 1:**
1. `rules/cinematic-company-websites/SKILL.md` and the reference files it names for film, physical action, mobile parity and reference fidelity
2. `rules/pinned-scroll-film/SKILL.md`
3. `AGENTS.md` at the hub root

Where those files tell you to wait for the owner's yes (paid clips, publishing, design approval), Bobby's instructions above replace the wait for this build only. Everything else in them stands.

## What is already done
- The plan, including calls D1 to D11 and departures V1 to V6, approved by Bobby.
- All 20 listing photos saved at full size, and the exact car described (plan section 2.1).
- The reference reel reviewed at contact-sheet level (plan section 2.4). The frame-by-frame record is Task 2.

## What is in the project folder
| Path | What it is |
|---|---|
| `HANDOFF.md` | This file |
| `docs/plans/2026-11-30-left-key-911-scroll-film.md` | The build plan |
| `reference/turo-listing/photo-01.jpg` … `photo-20.jpg` | Wilberto's listing photos, 2880×1620. Never published. |
| `reference/turo-listing/_contact-sheet-*.jpg` | Overview sheets of those photos |
| `reference/reel/reel.mp4` | The reference reel |
| `reference/reel/reel-*.jpg` | Contact sheets of the reel |
| `rules/` | Copies of the owner's rule files |

## Colab, as Bobby described it on 2026-11-30
- A T4 (15 GB) session was running a TRELLIS-image-large rebuild (run "033").
- An A100 80 GB was used for the earlier 10-car pass (about 8 GPU hours) and is now disconnected.
- L4 and A100 were out of capacity at connect time. A larger tier was never allocated.
- No 3D, Blender or encoding work runs on the MacBook.

Plan section 9 says which GPU each kind of job needs. Do not start clip generation or video upscaling on a T4.

## Reports
Send Bobby a short report at each gate and at the end: what was produced, what was checked and how, what failed, what is still unknown, every downgrade taken, and the spend so far. The last report also asks him to open the published page on a real iPhone, because emulation does not prove phone playback.
