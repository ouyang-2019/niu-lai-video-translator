# Backend routing

Choose the smallest backend that can honestly satisfy the requested result.

| Need | Route | Notes |
| --- | --- | --- |
| Immediate 2–3 minute proof | Bundled procedural preview | Deterministic, local, and fast; not object-aware generative V2V |
| Structural generative restyling | VACE or DiffSynth-Studio | Use source video plus spatial and temporal controls |
| Motion and camera semantics | Video-As-Prompt style workflow | Transfer motion while locking appearance separately |
| Long-range consistency research | CoDeF, TokenFlow, FateZero, or Rerender-A-Video concepts | Review code and model licenses before use |
| Node-based integration | ComfyUI video workflows | Useful when an existing production graph is already available |
| Commercial hosted generation | Seedance or another licensed V2V API | Confirm cost, privacy, retention, and terms before upload |

## Selection principles

- Do not download checkpoints or spend API credits silently.
- Confirm whether the backend accepts true video input rather than only image-to-video.
- Confirm maximum duration, resolution, frame rate, control types, and commercial terms.
- Test the hardest shot first.
- Keep every generation window inside one real shot.
- Use start/middle/end anchors, depth, pose, flow, and masks when supported.
- Record model name, version, seed, settings, and license in output metadata.

## Reference projects

- VACE: https://github.com/ali-vilab/VACE
- DiffSynth-Studio: https://github.com/modelscope/DiffSynth-Studio
- CoDeF: https://github.com/qiuyu96/CoDeF
- TokenFlow: https://github.com/omerbt/TokenFlow
- FateZero: https://github.com/ChenyangQiQi/FateZero
- Rerender-A-Video: https://github.com/williamyang1991/Rerender_A_Video
- AnimeGANv3: https://github.com/TachibanaYoshino/AnimeGANv3
- ComfyUI-AnimateDiff-Evolved: https://github.com/Kosinkadink/ComfyUI-AnimateDiff-Evolved

Repository and model licenses may differ. Some research implementations or weights restrict commercial use. Verify current upstream terms before integrating them.

