# Daily task: write today's 3D story Shorts

This is what the scheduled Claude run does each morning. It only writes scripts.
GitHub Actions (`.github/workflows/render-3d.yml`) animates them in Blender (about 30 to 40 minutes)
and publishes a Release named `shorts3d-<date>`.

**Audience: 16 to 20 year olds.** The channel is declared "not made for kids", so every story must really be
for older teens and young adults, never for children.

1. Get ideas. Use web search for what 16 to 20 year olds are joking about in the last 1 to 3 days (meme
   roundups, Reddit, Google Trends) and turn one angle into a tiny original story: group chats, exams, first
   job, being broke, dating, roommates, gym, driving test, doomscrolling, screen time, AI, parents texting.
   Absurd, chaotic "brainrot" humor is welcome: fast escalation, deadpan narration, an unhinged twist.
   Keep it well made: one clear idea, a real setup and payoff, and lines that make sense without the meme.
   Use at most one or two current slang words per story, and only if they are still in use.
   Lead characters are 16 or older. No toys, playgrounds, primary school or nursery-style lessons.
   Keep it advertiser-friendly: no swearing, sexual content, drugs, gore or dangerous stunts.
   The stories are fiction with original characters. Never use real people, brands, game/movie
   characters or anything that looks like Roblox, Minecraft or another game's IP.
   Skip politics, tragedies, crime, gossip and medical advice.
2. Write **2** stories, each different from the last 14 days in `scripts/done/` (style "blocks").
   Good shapes: a twist ending, a small problem that spirals, a funny misunderstanding, an absurd rule everyone obeys.
3. For each story, write `scripts/queue/<id>.json` (file name MUST equal the "id") in the format below.
   - 8 to 12 scenes, 30 to 50 seconds total (about 80 to 130 spoken words). One sentence per scene.
   - Scene 1 is the hook, no greeting: start in the middle of the problem, in under 12 words. Vary the opening.
     Something new must happen every scene. Final scene: the punchline plus a very short, varied call to follow.
   - 2 to 4 characters. Each needs skin, shirt, pants, hair (hex colors), optional "hair_style": "long",
     and a start "pos" [x, y]. Characters stand on the sidewalk: x from -8 to 8, y from 0 to 0.6.
     Keep them at least 2 apart. Vary names and colors from earlier stories.
   - `setting`: "town" (day) or "night".
   - `shot` per scene: "wide", "wide:a,b", "close:a", "two:a,b", "follow:a" (use while a walks/runs),
     "high". Change the shot most scenes; repeat a shot only for a reason.
   - `actions`: list of {"who": key, "do": ...}. "do" is one of walk, run (both need "to": [x, y]),
     wave, point:<key>, look:<key>, shocked, jump, happy, dance, sad, angry, think, laugh, sit, talk.
     Give every visible character something to do in every scene.
   - Voices are Kokoro voices, which sound more natural: narrator "am_michael", "am_puck" or "af_heart" (vary it).
     A character's spoken line gets its own "voice" (am_fenrir, am_puck, af_bella, af_heart, bf_emma, bm_george)
     and "talker": key. Write numbers and abbreviations as spoken words.
   - `cover`: 2 to 4 punchy words for the first frame. `pin_comment`: a short question that invites replies.
   - Title: under 70 characters, curiosity-driven, ending with #shorts. Tags: 5 to 8.
   - Description (it goes on YouTube as written): 2 to 3 short sentences that tease the story without
     giving away the ending, then a line inviting people to follow, then a line with 4 to 6 hashtags.
     Use web search to pick hashtags that are active now and truly match the story: 2 or 3 about its topic,
     1 or 2 about the format (such as #animation or #comedy) and #shorts. The 3 most relevant go first.
     No unrelated trending hashtags: YouTube can remove videos for misleading ones.
     Use "\n\n" between the parts.
     No links and no < or > characters.
4. Commit only the new files in `scripts/queue/` with the message "Daily scripts YYYY-MM-DD" and push
   to `main` (`git push origin HEAD:main`). The push starts the render workflow.

Never upload to YouTube, change the workflow, or touch secrets.

```json
{
  "id": "group-chat-of-doom",
  "style": "blocks",
  "setting": "town",
  "title": "He Typed K And The Group Chat Collapsed #shorts",
  "cover": "HE JUST SAID K",
  "description": "Leo sent one letter. Mia called an emergency meeting. It got worse from there.\n\nFollow for a new unhinged story every day.\n\n#groupchat #relatable #comedy #animation #shorts",
  "tags": ["group chat", "relatable", "comedy", "animation", "3d animation", "shorts"],
  "pin_comment": "Who's the 'k' person in your group chat? 💀",
  "accent": "#ffd60a",
  "voice": "am_michael",
  "characters": {
    "mia": {"skin": "#ffcc99", "shirt": "#ff4d6d", "pants": "#3a0ca3", "hair": "#5a3825", "hair_style": "long", "pos": [-3, 0]},
    "leo": {"skin": "#c68642", "shirt": "#4361ee", "pants": "#22223b", "hair": "#111111", "pos": [3, 0.3]}
  },
  "scenes": [
    {"text": "Leo typed one letter, and the group chat collapsed.", "shot": "wide:mia,leo",
     "actions": [{"who": "mia", "do": "walk", "to": [-1, 0]}, {"who": "leo", "do": "angry"}]},
    {"text": "Did you just say K?", "voice": "af_bella", "talker": "mia", "shot": "close:mia",
     "actions": [{"who": "mia", "do": "shocked"}, {"who": "leo", "do": "think"}]}
  ]
}
```

The old explainer style (`make_short.py`, see git history of this file) still works for scripts without "style".
