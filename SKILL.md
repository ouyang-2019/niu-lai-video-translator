---
name: niu-lai-video-translator
description: Convert a 2–3 minute source video into temporally stable, intentionally crude primitive low-poly CGI while preserving shot timing, action, camera, subject count, and licensed audio. Use when the user wants video-to-video style translation rather than image conversion. Supports production generative V2V planning, a deterministic procedural preview, and plan-only workflows.
---

# Niu Lai Video Translator

Translate a complete video, not isolated frames. Preserve the source edit and motion while rebuilding the image as deliberately awkward early 3D: sparse geometry, broken proportions, stiff rigs, repeated textures, blunt lighting, and a few safe mesh intersections.

## Choose a mode

- **production-v2v**: Build a shot-aware segment plan for a real generative V2V backend. Use this for the final creative conversion.
- **procedural-preview**: Render an immediate deterministic 2.5D triangular reconstruction with stable topology. Use it to validate duration, audio, cuts, and the broad visual direction.
- **plan-only**: Produce the evidence, style contract, backend choice, and V2V segment manifest without rendering.

Do not describe the procedural preview as a full generative reconstruction. It does not rebuild anatomy, rigs, or object-aware 3D meshes.

## Workflow

1. Confirm the user owns the video or has permission to transform it. Record source title, license, and attribution when applicable.
2. Probe the input with ffprobe. Preserve duration, aspect ratio, frame rate intent, and audio unless the user asks otherwise.
3. Analyze real shot boundaries. Prefer the installed video-remake-analyzer:

       python "<video-remake-analyzer-root>/scripts/prepare_video.py" "<input-video>" --output "<run-dir>/evidence"

   If it is unavailable, use an FFmpeg scene-change pass and review the timestamps:

       ffmpeg -hide_banner -i "<input-video>" -filter:v "select='gt(scene,0.30)',showinfo" -f null NUL

4. Read references/style-and-temporal-contract.md and create one stable style bible for the whole film.
5. Select the backend with references/backend-routing.md. Do not download models or checkpoints without the user's authorization.
6. Run a hard-shot pilot before the full film. Include at least one face or articulated subject, one camera move, and one difficult overlap.
7. Segment only inside real shots. Keep production segments at five seconds or shorter and overlap adjacent parts of the same shot by roughly 0.5 seconds.
8. Lock identity, palette, topology intent, texture atlas, light direction, screen direction, and prop state across every segment.
9. Render, stitch, restore authorized audio, and validate the completed MP4.
10. Inspect the final cut using references/qc-and-recovery.md. Repair the smallest failing segment rather than rerunning the whole film.

## Procedural preview

Use the bundled renderer for an immediate long-form proof:

    python scripts/niu_lai_preview.py "<input-video>" --output "<output-video>" --metadata "<preview-metadata.json>"

Useful controls:

- --width 480 --fps 12 for a fast 2–3 minute preview.
- --start 39.5 --duration 3 for a short regression sample.
- --geometry-hold 2 for more rigid, cheaper-looking motion.
- --cell-size 18 for the default large triangular planes.
- --no-audio only when audio must be omitted.

Validate it:

    python scripts/validate_video.py "<output-video>" --source "<input-video>" --report "<qc-report.json>"

The preview must remain decodable, keep the source duration within tolerance, retain licensed audio, avoid black frames, and contain temporal change.

## Production V2V plan

Create a shot-aware plan from analyzer evidence:

    python scripts/make_v2v_plan.py "<input-video>" --output "<v2v-plan.json>" --backend auto --segment-seconds 5 --overlap-seconds 0.5 --scenes-json "<run-dir>/evidence/scenes.json>"

If --scenes-json is omitted, the script emits fixed time windows. Treat that plan as provisional because windows may cross edits.

Each production segment must include:

- source start, middle, and end anchors;
- source shot identifier and part number;
- subject count, position, scale, gaze, silhouette, and prop locks;
- palette, light, texture-atlas, and background locks;
- a positive prompt describing the primitive folk-CGI reconstruction;
- a negative prompt rejecting flicker, identity swaps, merged subjects, extra limbs, melting anatomy, texture crawl, palette drift, exposure pumping, camera drift, background mutation, invented text, and unrelated animals or horns.

## Quality gates

Before delivery, verify:

- no segment crosses a real shot boundary;
- every segment is five seconds or shorter unless the backend explicitly supports longer stable windows;
- shot order, timing, action, camera, and subject count match the source;
- joins do not visibly pulse, jump, duplicate, or dissolve identities;
- intended crude geometry reads as art direction rather than codec damage;
- audio is present only when licensed and remains synchronized;
- the final MP4 passes validate_video.py;
- limitations of the chosen mode are stated plainly.

## Output contract

Return:

- the final MP4 or the production plan;
- a QC JSON report;
- a metadata or provenance file;
- source attribution and license notes;
- the mode and backend used;
- any unresolved temporal or rights limitations.

Do not claim a plan-only result is a rendered video. Do not claim procedural preview output is object-aware generative V2V.
