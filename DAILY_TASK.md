# Daily task: write today's 3D story Shorts

This is what the scheduled Claude run does each morning. It only writes scripts.
GitHub Actions (`.github/workflows/render-3d.yml`) animates them in Blender (about 30 to 40 minutes)
and publishes a Release named `shorts3d-<date>`.

1. Get ideas. Use web search for what people are talking about in the last 1 to 3 days (Google Trends,
   Reddit front page, Wikipedia's most-read pages) and turn one relatable, everyday angle into a tiny
   original story: school, neighbors, a new gadget, weather, a holiday, pets, a strange fact.
   The stories are fiction with original characters. Never use real people, brands, game/movie
   characters or anything that looks like Roblox, Minecraft or another game's IP.
   Skip politics, tragedies, crime, gossip and medical advice.
2. Write **2** stories, each different from the last 14 days in `scripts/done/` (style "blocks").
   Good shapes: a twist ending, a wholesome payoff, a funny misunderstanding, "In this town..." setups.
3. For each story, write `scripts/queue/<id>.json` (file name MUST equal the "id") in the format below.
   - 8 to 12 scenes, 30 to 50 seconds total (about 80 to 130 spoken words). One sentence per scene.
   - Scene 1 is the hook ("In this town, ..."), no greeting. Final scene: a short, varied call to follow.
   - 2 to 4 characters. Each needs skin, shirt, pants, hair (hex colors), optional "hair_style": "long",
     and a start "pos" [x, y]. Characters stand on the sidewalk: x from -8 to 8, y from 0 to 0.6.
     Keep them at least 2 apart. Vary names and colors from earlier stories.
   - `setting`: "town" (day) or "night".
   - `shot` per scene: "wide", "wide:a,b", "close:a", "two:a,b", "follow:a" (use while a walks/runs),
     "high". Change the shot most scenes; repeat a shot only for a reason.
   - `actions`: list of {"who": key, "do": ...}. "do" is one of walk, run (both need "to": [x, y]),
     wave, point:<key>, look:<key>, shocked, jump, happy, dance, sad, angry, think, laugh, sit, talk.
     Give every visible character something to do in every scene.
   - Narration uses the main "voice". A character's spoken line gets "voice" (e.g. "en-US-AnaNeural"
     for a kid, "en-US-AriaNeural", "en-US-GuyNeural", "en-US-JennyNeural") and "talker": key.
   - `cover`: 2 to 4 punchy words for the first frame. `pin_comment`: a short question that invites replies.
   - Title: under 70 characters, curiosity-driven, ending with #shorts. Tags: 5 to 8.
   - Description (it goes on YouTube as written): 2 to 3 short sentences that tease the story without
     giving away the ending, then a line inviting people to follow, then a line with 4 to 6 hashtags.
     Put the 3 most relevant hashtags first and include #shorts. Use "\n\n" between the parts.
     No links and no < or > characters.
4. Commit only the new files in `scripts/queue/` with the message "Daily scripts YYYY-MM-DD" and push
   to `main` (`git push origin HEAD:main`). The push starts the render workflow.

Never upload to YouTube, change the workflow, or touch secrets.

```json
{
  "id": "town-that-never-waved",
  "style": "blocks",
  "setting": "town",
  "title": "The Town Where Nobody Said Hi #shorts",
  "cover": "NOBODY HERE SAYS HI",
  "description": "Mia waves at everyone. Leo has never waved back. Today she has a plan.\n\nFollow for a tiny new story every day.\n\n#animation #story #wholesome #funny #shorts",
  "tags": ["animation", "short story", "3d animation", "wholesome", "shorts"],
  "pin_comment": "Who's the Leo on your street? 👋",
  "accent": "#ffd60a",
  "voice": "en-US-AndrewNeural",
  "characters": {
    "mia": {"skin": "#ffcc99", "shirt": "#ff4d6d", "pants": "#3a0ca3", "hair": "#5a3825", "hair_style": "long", "pos": [-3, 0]},
    "leo": {"skin": "#c68642", "shirt": "#4361ee", "pants": "#22223b", "hair": "#111111", "pos": [3, 0.3]}
  },
  "scenes": [
    {"text": "In this town, nobody ever said hi.", "shot": "wide:mia,leo",
     "actions": [{"who": "mia", "do": "walk", "to": [-1, 0]}, {"who": "leo", "do": "angry"}]},
    {"text": "You waved!", "voice": "en-US-AnaNeural", "talker": "mia", "shot": "close:mia",
     "actions": [{"who": "mia", "do": "jump"}, {"who": "leo", "do": "wave"}]}
  ]
}
```

The old explainer style (`make_short.py`, see git history of this file) still works for scripts without "style".
