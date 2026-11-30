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
