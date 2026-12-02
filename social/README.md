# Social kit

Turns a month's guide into ready-to-post social media:

- `reel_YYYY-MM.mp4`: a vertical 1080×1920 Reel with an original holiday jingle (`music.py`, synthesized from scratch, so it's free to use). Each event pops in on a sound and each slide change gets a whoosh. Leveled to -14 LUFS.
- `facebook/NN.png`: a 1080×1350 carousel for Facebook or Instagram.

## Monthly steps
1. Write `content/YYYY-MM.json` with the month's picks from `../issues/YYYY-MM.json`. Copy last month's file and swap in the new picks: a cover, 4–5 themed lists of 4 events each, a "Worth reading" slide, and the closing Dot2Note Etsy promo slide (copy it unchanged). Write each line in your own words, and only include dates and times you've confirmed.
2. Run `python3 build.py content/YYYY-MM.json out/YYYY-MM`.

Requirements: Python with Playwright, NumPy, SciPy, Google Chrome, ffmpeg, and the Anton and DM Sans fonts.
