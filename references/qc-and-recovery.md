# QC and recovery

## Inspection order

1. Decode, duration, dimensions, frame rate, and audio presence.
2. Shot order, edit timing, action, camera, and subject count.
3. Identity, silhouette, gaze, wardrobe, props, and prop state.
4. Palette, exposure, light direction, texture atlas, and background continuity.
5. Joins, occlusions, fast motion, faces, hands, and difficult overlaps.
6. Audio synchronization and attribution metadata.

## Production acceptance

- no generation segment crosses a real shot boundary;
- no segment exceeds the tested stable duration of the backend;
- no black frames, duplicate subjects, identity swaps, or melted anatomy;
- overlap joins do not pulse, jump, or dissolve;
- intended rough geometry reads as art direction;
- authorized audio remains synchronized;
- provenance includes source rights, backend, model version, seed, and settings.

## Repair ladder

1. Regenerate only the smallest failing segment.
2. Move the segment boundary to a safer moment inside the shot.
3. Add or improve start, middle, and end anchors.
4. Add depth, pose, flow, or object masks.
5. Reduce segment duration.
6. Lower transformation strength while preserving the style bible.
7. Switch backend if the current one cannot maintain topology or identity.

Do not rerender the entire film for a local failure unless the style bible itself changed.

## Procedural preview acceptance

The bundled validator checks that the output:

- is decodable and non-empty;
- has fewer than ten percent black sampled frames;
- contains measurable temporal change;
- matches source duration within 0.25 seconds or 0.5 percent;
- preserves audio when the source has audio, unless explicitly waived.

