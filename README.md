# Niu Lai Video Translator

An open-source Codex Skill for **video-to-video** translation into intentionally crude primitive low-poly CGI.

It is designed for 2–3 minute videos and treats temporal consistency as the primary constraint: preserve the edit, timing, motion, camera, subject count, and authorized audio while changing the visual construction.

## What it does

The Skill provides three honest operating modes:

- **Production V2V planning** — builds a shot-aware, overlapping segment manifest for VACE, DiffSynth, Video-As-Prompt, Seedance, or another video-to-video backend.
- **Procedural preview** — renders a deterministic 2.5D triangular MP4 locally, useful for validating the whole duration, cuts, audio, and broad art direction.
- **Plan only** — emits a production plan and quality contract without rendering.

The procedural renderer is intentionally labeled as a preview. It does not claim to reconstruct object-aware 3D anatomy or rigs.

## Style target

- extremely sparse large-plane geometry;
- readably broken proportions and stiff single-axis motion;
- a few safe local mesh intersections;
- tiny repeated diffuse textures and obvious asset reuse;
- sparse backgrounds, one blunt light, hard cheap shadows;
- no fashionable polished low-poly look;
- no reliance on VHS noise or compression artifacts to fake the style.

## Requirements

- Python 3.10+
- FFmpeg and ffprobe on PATH
- packages in requirements.txt

Install the Python dependencies:

    python -m pip install -r requirements.txt

## Install as a Codex Skill

Copy this repository into a Codex skills directory:

    git clone https://github.com/ouyang-2019/niu-lai-video-translator.git

Then place or link it under your user skills root, for example:

    C:\Users\<you>\.codex\skills\niu-lai-video-translator

Restart or refresh Codex so the Skill catalog is reloaded.

## Quick start

Create a short local preview:

    python scripts/niu_lai_preview.py input.mp4 --output preview.mp4 --metadata preview.json

Validate the render:

    python scripts/validate_video.py preview.mp4 --source input.mp4 --report qc.json

Build a production plan using real shot evidence:

    python scripts/make_v2v_plan.py input.mp4 --output v2v-plan.json --scenes-json evidence/scenes.json

The expected scenes JSON schema is compatible with video-remake-analyzer and contains a scenes array with shot_id, start, end, frames, frame_times, and optional sample_frames fields.

## Recommended production flow

1. Analyze cuts and key frames.
2. Create one style bible for the entire film.
3. Run the hardest-shot pilot.
4. Split long shots into windows of at most five seconds, with overlaps only inside the same shot.
5. Generate with structural controls such as start/middle/end frames, depth, pose, flow, and masks.
6. Stitch at real cuts or overlap regions, remux authorized audio, and run QC.

See references/backend-routing.md and references/qc-and-recovery.md for details.

## What is not included

- no third-party model weights or checkpoints;
- no copyrighted source films or sample video binaries;
- no paid API credentials;
- no promise that a procedural preview equals a generative V2V result.

## Rights and safety

Only transform footage you own or are licensed to adapt. Keep attribution and license evidence with each production. Audio rights can differ from picture rights.

Do not use this workflow to misrepresent a real person, remove safety-critical context, or create deceptive evidence.

## License

Code and documentation in this repository are released under the MIT License. Third-party models, source footage, and generated assets retain their own licenses.

