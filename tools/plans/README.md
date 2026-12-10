# Cinematic Reel plans

One plan per World Drive Reel category; the daily task rotates through them.
Each place opens on a drone orbit (no car), then a crane down onto the ride, then a smooth chase.

- landmarks.json: Golden Gate, Sydney Opera House, Arc de Triomphe
- cities.json: Manhattan, Shibuya, Las Vegas
- scenic-roads.json: Sea-to-Sky, Furka Pass, Grand Canyon (flight)
- space.json: Moon (no Maps key needed)
- "you pick": build a one-place plan from a comment.

Record: `GPU=1 node tools/capture_cinematic.js <outDir> tools/plans/<category>.json`
Cut:    `python3 tools/cinematic_edit.py <fonts> <outDir> <edit-spec.json> <out.mp4>` (see earth-sample-edit.json)
Pick one place per Reel (10–15 s) unless the Reel is a "tour".
