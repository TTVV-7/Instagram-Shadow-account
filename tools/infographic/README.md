# Infographic-style Reels (first sample: Dec 28 walls Reel)
Game footage with drawn-on graphics: labels that follow the ride, map flights between places, live numbers and charts.
Everything is code, so it costs no generation credits.

1. Record takes without captions: `tools/capture_city_shots.js` (its track.json now holds `me`, the ride's place on screen).
   Start `npx vite --config vite.drive.config.js --port 5199` in the game repo, without the Google key.
2. In a work folder holding `f/<plan>/<shot>/`, `tools/endcard/logo.png`, `scene.html` and `render.js`:
   `mkdir render && cd render && npm i world-atlas topojson-client @fontsource/space-grotesk`
3. `node render.js` (frames in `out/`), then
   `ffmpeg -framerate 30 -i out/%05d.jpg -i <audio> -map 0:v -map 1:a -c:v libx264 -crf 20 -pix_fmt yuv420p reel.mp4`

Scene times, words, labels and places are written in scene.html: change them for each Reel. The GUARD RAILS pin is placed by hand.

Caption rule (Tom, Dec 28): list every change made in the period the Reel covers, even if it is long (keep under Instagram's 2200 characters).
