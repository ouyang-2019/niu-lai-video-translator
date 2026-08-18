# Style and temporal contract

## Visual thesis

The target is intentionally awkward early 3D, not polished contemporary low-poly art.

Use too few polygons, visibly wrong proportions, limited joint axes, naive gaze, repeated textures, obvious asset reuse, sparse environments, and a blunt overhead-front light. Allow only a few safe, non-injury mesh intersections. The result should read as a deliberate reconstruction, not a damaged codec.

## Preserve across the whole video

- shot order, duration, and edit rhythm;
- primary action and camera movement;
- subject count, layout, scale, and screen direction;
- identity anchors, wardrobe, props, and prop state;
- location palette, texture atlas, light direction, and background landmarks;
- licensed audio timing.

## Intentionally degrade

- anatomical accuracy and ideal proportions;
- natural articulation and secondary motion;
- clean collision handling;
- unique high-resolution textures;
- physically based materials;
- detailed backgrounds and cinematic lighting.

## Temporal rules

- Keep one asset bible for the complete film.
- Anchor every generated window with source start, middle, and end frames.
- Keep topology intent, texture atlas, materials, and light stable inside a shot.
- Ask for one main action and one camera behavior per segment.
- Sudden changes usually indicate a bad cut boundary, weak control, or an identity lock failure.
- Prefer structural controls over increasingly long prose prompts.
- Pilot the hardest shot before rendering the whole timeline.

## Default contract

    polygon_budget: extremely_low
    identity_lock: high
    anchor_lock: strict
    pose_quality: stiff_failed_rig
    collision_quality: visible_local_clipping
    texture_repetition: obvious
    asset_reuse: heavy
    lighting: naive_single_light
    temporal_consistency: strict

## Safety boundaries

Keep clipping abstract and non-injury. Reject missing limbs, exposed anatomy, merged subjects, identity substitution, invented text or logos, and unrelated new animals or horns. For real people, do not invent sensitive attributes or imply real events that did not occur.

