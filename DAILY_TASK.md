# Daily task: write today's Shorts scripts

This is what the scheduled Claude run does each morning. It only writes scripts.
GitHub Actions (`.github/workflows/render.yml`) renders them and publishes a Release.

1. Find what's trending today. Use web search for fresh science, space, nature, tech,
   history and "weird but true" stories from the last 1 to 3 days (Google Trends, Daily Galaxy,
   ScienceDaily, Live Science, Space.com and Wikipedia's most-read pages).
   Skip politics, tragedies, crime, celebrity gossip, medical advice and anything you can't verify.
2. Pick **4** topics (3 to 5 is fine), each different from the last 14 days in `scripts/done/`.
   Mix formats: a single amazing fact story, and listicles like "5 types of X in under a minute"
   (the channel's reference style).
3. For each topic, write `scripts/queue/<kebab-id>.json` in the format below.
   - 6 to 9 scenes, 35 to 55 seconds total (about 110 to 150 spoken words).
   - Scene 1 is the hook: one surprising sentence, no greeting.
   - Use plain, punchy spoken English with short sentences. Only state facts you checked in a
     source, and put those source URLs in `sources`.
   - `stat` is 1 to 3 words or a number shown on screen. Leave it out when nothing fits.
   - `media_query` is 2 to 4 concrete visual words that are likely to exist on Wikimedia Commons
     or NASA (for example "Saturn Cassini", "octopus underwater", "Roman mosaic").
     Don't use brand names or people's names.
   - Final scene: a short call to follow, varied each time.
   - `cover`: 2 to 4 punchy words shown huge on the first frame (the feed cover), e.g. "IT'S STILL GROWING".
   - `pin_comment`: one word or emoji question that invites replies, e.g. "Scary? 😳" or "Would you go?".
   - Title: under 70 characters, curiosity-driven, ending with #shorts. Description: 1 to 2 sentences
     plus 3 to 5 hashtags. Tags: 5 to 8.
4. Commit only the new files in `scripts/queue/` with the message "Daily scripts YYYY-MM-DD" and push
   to `main`. The push starts the render workflow.

Never upload to YouTube, change the workflow, or touch secrets.

```json
{
  "id": "batagaika-crater",
  "title": "Siberia's 'Gateway to Hell' Is Still Growing #shorts",
  "banner": "Gateway to Hell",
  "cover": "IT'S STILL GROWING",
  "pin_comment": "Would you go in? 😳",
  "description": "One or two sentences. #science #facts #shorts",
  "tags": ["batagaika crater", "siberia", "permafrost", "science facts", "shorts"],
  "voice": "en-US-AndrewNeural",
  "accent": "#ff6b35",
  "scenes": [
    {"text": "There's a hole in Siberia that locals call the Gateway to Hell.", "stat": "SIBERIA", "media_query": "Batagaika crater"}
  ],
  "sources": ["https://..."]
}
```
