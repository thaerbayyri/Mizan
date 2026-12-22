# Backup Video Recording Checklist (`scripts/record_demo.md`)

- **Recommended software:** OBS Studio or built-in Windows screen recorder (`Win + G`).
- **Resolution:** `1280 × 720` (well-suited for hackathon projectors).
- **Format:** `MP4 (H.264)` · **Duration:** `≤ 3 minutes`.
- **Output location:** `docs/demo.mp4` (do not commit large binaries directly to Git — use Git LFS or an external link).

## Screen Layout

- **Left (65%):** Browser open at `http://localhost:8501` at full height (Flow Guard monitoring dashboard tabs).
- **Right (35%):** Terminal running `python scripts/demo.py`.

## Steps Before Recording

1. Verify all containers are `healthy`: `docker compose --profile attack ps`.
2. Turn off notifications and close unnecessary windows.
3. Add short captions for each step from [`docs/DEMO.md`](../docs/DEMO.md):
   - Step 1: Monitoring dashboard and normal state
   - Step 2: Attack without guard (`Legacy`)
   - Step 3: Attack stopped with guard (`Guarded` — `50/50 BLOCK` in `0.234s`)
   - Step 4: Audit log verification and results
4. Review the exported video and confirm audio, text, and charts are legible at `1280×720`.
