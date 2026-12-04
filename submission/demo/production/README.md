# Three-minute submission film

Published at https://youtu.be/u4Z0p24rUGY. The local render is `../coding-task-factory-demo-3min.mp4`
(not committed: 111 MB, over GitHub's file limit).
It supersedes the older 4:32 silent terminal video as the current demo.

The film is 180 seconds, 1920×1080, 30 fps, H.264 with AAC stereo audio. Captions
are burned in and supplied separately as SRT. The soundtrack
uses the generic `en-US-AndrewNeural` voice with pitch-preserving pacing and
two-pass loudness normalization targeting -16 LUFS and -1.5 dBTP. No music or
third-party stock footage is used.

`narration.json` defines the eight chapters and exact spoken text. `edit.json`
maps real browser captures and clearly editorial graphics to the final timeline.
The browser was recorded with the Playwright CLI at 30 fps: a 1920×900 viewport
allows the final video to keep the complete app between a 90-pixel title rail
and a 90-pixel caption rail. The opening cinema capture is cropped vertically
from 1080 pixels. Evidence pages use 135% presentation zoom for readability.
Short fades separate cuts. Original capture files remain in
`output/playwright/demo-3min/`, outside the submission directory.

Capture sources:

- Public live app: https://factory-gate-592877787845.asia-southeast1.run.app/
- Public evidence: https://mk-tdev.github.io/coding-task-factory/docs/dashboard.html
- Public hub: https://mk-tdev.github.io/coding-task-factory/
- Local release: `submission/release/evidence/summary.json` and the published task packages.
- Partial credit: `submission/release/evidence/agent-study/codex-initial/study.json`.
- Clarified help-table instruction: `submission/release/evidence/agent-study/codex-followup/study.md`.

The live app was visited normally; the recording did not start a new model
campaign or stop the VM. Campaign order, calls and decisions come from the app's
recorded campaign log. Replay timing is compressed. The six-task release and
18/18 study are distinct from the earlier rejected proposals. Same-family agent
results establish solvability; independent difficulty is not claimed.

Rebuild on macOS with ffmpeg, ffprobe, Pillow and the standard Avenir Next/Arial
fonts installed. Run from the repository root after restoring the original
captures named in `edit.json`:

```sh
uv run --no-project --with edge-tts python submission/demo/production/generate_narration.py
uv run --no-project --with pillow python submission/demo/production/build_video.py
```

Narration generation uses a network voice service. Editing and rendering are
local. Existing narration files and normalized cuts are cached. If changing a
narration chapter, remove its MP3 and `.words.json` before generating it again;
if changing a picture cut, remove the corresponding `cut-NN.mp4` before rebuilding.
The final sources JSON records capture hashes, evidence hash, source commit,
chapter timings, voice pacing and the final video checksum. Runtime quality
checks are saved beside the finished MP4 in `.quality.json`.
