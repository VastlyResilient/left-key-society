# Gate G2 — Independent Model Selection & S2 Bake-Off Review (2026-11-30)

- **Reviewer:** Independent read-only review agent (`eeafc36f-c068-4e1b-b049-7d2c7d3d3978`)
- **Final Verdict:** **GATE G2 PASS**
- **Winning Production Stack:**
  - **Stills & Panorama Tiles:** Direct `openai:gpt-image-2` (`2048×1152` L / `1152×2048` P / `2048×2048` pano, `~67–95 s`, `\$0.17/image`, authentic ARRI-Alexa night hangar + wet airfield concrete, exact 991.1 details).
  - **Video Clips & Spin Segments:** Direct `xai:grok-imagine-video-1.5` (`first_frame + last_frame`, `720p`, `53.6 s`, `\$0.20/clip`, tripod outside-door `SSIM=0.9178`, `mean_ΔE=2.638`, raw endpoint SSIM `0.9059 / 0.8876`, `flicker=0.0052`, 4K fidelity lock `0.9949`). Fallback #2: `google/veo-3.1-fast`.
- **Mandatory Task 9 / Task 11 Guards Enforced Immediately:**
  1. Single wide brushed-steel oval exhaust tip per side (strictly reject twin/quad exhaust tips spotted on stand-in `K1_L_gpt54`!).
  2. Door-mounted white wing mirror bolted squarely onto forward upper skin of open door in `K2_L`/`K2_P` (zero mirror left behind on A-pillar/fender!).
  3. Preserve flush white exterior door handle on open door + subtle warm courtesy spill onto wet concrete beneath open sill + true Yachting Blue leather & satin-silver 3-spoke wheel cues.
- **Bookkeeping Synced:** Tuned thresholds written into `production/car-bible.yaml`; running total updated in `production/spend.md` (`\$2.93` through `K0_L` seeds).
