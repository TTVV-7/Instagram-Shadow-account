# World Drive Reels

Footage from World Drive (TTVV-7/Neptune-digital-twin), recorded in a cloud container.

1. In the Neptune repo: `npm ci`, then `npx vite --config vite.drive.config.js --port 5179 --host 127.0.0.1`.
   Needs the `?film=1` flag in `src/drive-app/finds.js` (hides discovery beacons). Not in the game yet.
2. `W=720 H=1280 [RELEASE=<frame>] node record.cjs <outdir> "<query>" <frames> ArrowUp`
   The query is a spot (`moon-apollo-11`) or `at=lat,lon&world=moon&heading=0&film=1`.
   Steps the game 1/30 s per frame through a patched rAF/performance.now, so it's smooth however slow the
   software GPU is (about 4.5 s/frame at 720x1280 with two running at once). Needs `ids.txt` (the find ids)
   next to it, so every site counts as found.
   RELEASE lets go of the keys at that frame, so the car coasts to a stop.
3. Voiceover: ElevenLabs "Liam" (TX3LPaxmHKxFdv7VOQHJ), about 400 credits per 25 s.
4. `python3 make_captions.py caps.ass` (edit the segments to match the voiceover's pauses), then
   `assemble.sh <workdir> <out.mp4>`: shotA + shotB, captions, music at 0.16 under the voice, -14 LUFS.

## Scripted shots (v2: Lunar Rover, cinematic cameras)

`record-shots.cjs` records one shot from a shot file. A shot sets where the rover starts (metres east/north
of the site's lander), which keys are held on each frame (ArrowUp, B = rocket boost, Space = jump/drift),
and an optional camera function that runs in the page each frame and overrides the game's chase camera.
It uses `?pro=1` (local dev server only) to unlock the Lunar Rover.

    # preview (small, every 6th frame), then full res
    EVERY=6 node record-shots.cjs shots/apollo11.cjs:s1 out/p_s1
    W=720 H=1280 node record-shots.cjs shots/apollo11.cjs:s1 out/F_s1
    ./assemble-shots.sh out <audio dir> captions.ass reel.mp4   # joins F_s1..F_s8
