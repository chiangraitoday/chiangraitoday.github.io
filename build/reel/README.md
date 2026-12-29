# The forecast reel

Made 28-29 Dec 2026. A short upright video of the site's own 24h forecast play, with sound.

- `reel.py` is the morning run. It is a **practice run**: on a day with a story it films the live page and sends the video only to the owner's private Telegram chat. It posts nothing. Each story day gives two reels, English (US AQI) and Thai (PM2.5, Thailand's colours), and each opens with a headline for its first two seconds and closes with a card giving the site's address, chiangraitoday.org (`HEAD` in the file; the words for the post are in `POST_WORDS`; all of it draft until the owner approves it). The story rules are at the top of the file; `python3 reel.py selftest` checks them and the wording.
- `reel.yml.txt` is the workflow that runs it at 06:40. Workflow files can only be changed on GitHub's website, so the working copy is `.github/workflows/reel.yml`, pasted there by hand. Keep the two the same.
- `data/reel_log.jsonl` gets one line a run, also on quiet days.
- `mix.py` builds the soundtrack from `kit/` by the rules in `recipe.json`: which sound plays under which weather and how loud. Change a rule there and every later reel follows.
- `kit/` holds the sounds as .ogg. Nothing is recorded or downloaded: every sound was generated from noise and tones (`make_kit.py`, `make_smoke.py`, `make_music.py`), so there is no licence to check. The owner approved these by ear. The files in `kit/` are the masters: running the make scripts again gives new sounds of the same kind (birds in other places), so do not run them over the kit unless a sound is to be remade. They write .wav; convert with `ffmpeg -i x.wav -c:a libvorbis -q:a 5 x.ogg`.
- The picture is not made here. The reel presses the page's 24h button and records what the page does, so the site and the reel cannot drift apart.

Going live (posting to the Facebook Page and Instagram) is not built. It needs the owner's yes after the practice weeks, approved wording in English and Thai, and a check that the Page's token may publish reels.
