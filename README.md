# Free daily YouTube Shorts

The whole pipeline is free and runs in the cloud, so your PC can stay off.

1. **Every morning:** a scheduled Claude task follows `DAILY_TASK.md`. It researches trending topics,
   writes 3 to 5 scripts into `scripts/queue/` and pushes them.
2. **The push starts** `.github/workflows/render.yml` on GitHub Actions, which:
   - finds copyright-safe footage with `fetch_media.py`: Wikimedia Commons videos and photos
     (public domain, CC0, CC BY and CC BY-SA, all credited), NASA videos (public domain) and
     Openverse photos (CC0 and public domain only);
   - renders each video with `make_short.py`: 1080x1920 in a white explainer layout, the
     Microsoft neural voice (edge-tts, with Piper as an offline fallback), word-synced captions
     and the original presenter "Pip";
   - publishes a **GitHub Release** with the .mp4 files and each video's title, description
     (including footage credits) and tags. Download them from the repo's Releases page.
   - moves the rendered scripts to `scripts/done/`.

No music is added by default. To add some, pass `--music` with a YouTube Audio Library track.

## YouTube uploads

`.github/workflows/upload-youtube.yml` runs `upload_youtube.py`, which uploads the day's 3D and music shorts with
YouTube's own free API. The two stories go public at 12:00 and 23:00 São Paulo time and the two
"brainrot" videos at 15:00 and 21:00, with each script's title, description and tags.
It needs three repo secrets (`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`), from a Google Cloud
"Personal mode" app created with the Google account that owns the channel, and a "yes" or "no" for
`MADE_FOR_KIDS` in the workflow file.
It runs by itself after each daily render.
To test one video, run the workflow by hand: it posts as unlisted unless you choose otherwise.

## Music videos ("Body Beats")

`make_short_music.py` makes play-along pixel videos: tiles come down a road in time with a song and the viewer copies
them with their feet, hands, eyes, tongue, butt cheeks and so on. The tunes in `music/songs.json` are public domain
compositions, `music/synth.py` plays them with sounds computed from scratch (no samples or recordings), and
`music/art.py` draws everything. `.github/workflows/render-music.yml` renders them into a `shortsmusic-<date>` release,
and the uploader posts them at 10:00 and 17:00.

## Run by hand (any machine with Python 3.10+ and ffmpeg)

```
pip install -r requirements.txt
python fetch_media.py scripts/queue/X.json
python make_short.py scripts/queue/X.json     # -> output/X.mp4 + output/X.json
python topics.py                              # optional: list today's trending candidates
```
