# Daily task: write today's 2 story, 2 brainrot and 2 music Shorts

This is what the scheduled Claude run does each morning. It only writes scripts.
GitHub Actions (`.github/workflows/render-3d.yml`) animates them in Blender (about 60 to 90 minutes)
and publishes a Release named `shorts3d-<date>`.

**Audience: 16 to 20 year olds.** The channel is declared "not made for kids", so every story must really be
for older teens and young adults, never for children.

0. Read `growth/PLAYBOOK.md`: follow its **Current plan**, use **The regulars**, and pick from **Viewer ideas** first. Where it
   differs from this file on topics, cast or mix, the playbook wins.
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
2. Write **4** scripts, each different from the last 14 days in `scripts/done/` (style "blocks"):
   - **2 stories:** tiny relatable stories about people. Good shapes: a twist ending, a small problem that spirals,
     a funny misunderstanding, an absurd rule everyone obeys. No "series" field.
     While growth/PLAYBOOK.md runs its regulars-against-standalone test, only one of the two has regulars. In that one a regular leads. Write regulars as `"dax": {"regular": "dax", "pos": [-1.5, 0]}`: their look comes from `cast.json`, never
     redefine it. Voices: Dax am_puck, Ines af_bella; Gary never speaks. Other people are guests with their own look and voice.
     Scene 1 must work for someone who has never seen the channel: the problem first, no introductions.
   - **2 "What If" videos**, one with the regulars and a number, one standalone without "whatif" and "(#n)" (see the playbook's test).
     **Both** need `"series": "brainrot"`, or they don't get a posting hour. The numbered one also has `"whatif": <next number>`
     (`--check` tells you the next free number). Every title starts with "What If"; the numbered one ends with the number: "What If Sleep Debt Charged Interest? (#3) #shorts". A "WHAT IF #3" label and, on the
     punchline, "COMMENT YOUR WHAT IF" are added automatically to numbered ones, so no "tag" on the punchline scene. `pin_comment` and the description
     ask for a What If idea; never promise that every idea gets made. If an idea came from a comment, say "A viewer asked" in the
     description, without the person's name. They are pure absurd chaos, played completely straight. Good shapes:
     "What if..." taken far too seriously, a timeline that gets worse every scene, an object with a grudge, a stupid rule
     that ends civilisation. One clear idea, escalation in every scene, a new place or framing almost every scene, a
     punchline. Any number or fact must be right: work it out or look it up. Absurd idea plus real math works best.
     Use objects, animals, swarms, effects and the big texts below. Original ideas only: never copy another video or meme character.
   If `scripts/ready/` holds approved scripts, `git mv` them to `scripts/queue/` first and count them toward the day's videos of the same kind.
   Try to make the animation a little better every day: more happening in each shot, reactions in the background,
   camera moves that fit the joke, and shots or actions that were not used the day before.
3. For each video, write `scripts/queue/<id>.json` (file name MUST equal the "id") in the format below.
   - 8 to 12 scenes, 30 to 50 seconds total (about 80 to 130 spoken words). One sentence per scene.
   - Scene 1 is the hook, no greeting: start in the middle of the problem, in under 12 words. Vary the opening.
     Something new must happen every scene. The scene before the last is the punchline.
   - **Every video is a perfect loop.** The last scene is a short bridge (3 to 8 words, no . ! ? at the end) that starts a
     sentence, and scene 1 finishes it, so nobody notices where the video starts over. Write both together and read them
     aloud as one sentence: "And that is exactly how" -> "Leo typed one letter and the group chat collapsed." Scene 1 must also
     work alone as the hook. For a "What if" hook, bridge with something like "Which makes you wonder," -> "what if a duck doubled every minute?"
     Vary the bridge every video. No spoken "follow" or "subscribe": it would break the loop.
     The last scene automatically gets scene 1's place, cast, positions and shot, and glides into the first frame, so only
     give it "text" and calm "actions" for scene 1's cast (no walk, run, fly, drop, collapse, fx, sfx, tag, big, counter, shake).
     Scene 1 can't use "fx", "drop" or "pop". Both scenes are spoken by the narrator.
   - 2 to 4 people in a story (brainrot can have any cast). Each needs skin, shirt, pants, hair (hex colors), "hair_style": short, spiky, curly, long or ponytail,
     "outfit": hoodie, jacket (with "inner": shirt color), tee (with "stripe": color) or shirt, optional "headphones"/"backpack": color,
     and a start "pos" [x, y]. Characters stand on the sidewalk: x from -8 to 8, y from 0 to 0.6.
     Keep them at least 2 apart, and within about 5 of each other: the picture is narrow, so a spread-out cast looks tiny. Vary guests' names and colors from earlier stories, and keep guests clearly different from the regulars.
   - `setting`: the main place. `"set"` in a scene switches place for that scene. Places: town, night, city, room, bedroom,
     kitchen, classroom, desert, beach, space (everyone floats: use the float action), hell, stage.
   - `shot` per scene: "wide", "wide:a,b", "close:a", "two:a,b", "follow:a" (use while a walks/runs),
     "high", "low:a" (hero shot from the ground), "crash:a" (fast zoom onto the face, great for a shout), "orbit:a"
     (circles around), "pull:a" (starts close, then reveals the scene). Change the shot most scenes; repeat a shot only for a reason.
   - `actions`: list of {"who": key, "do": ...}. Several can be combined for one character. "do" is one of:
     walk, run, fly (these need "to": [x, y]), wave, point:<key>, look:<key>, shocked, jump, happy, dance, sad, angry, think,
     laugh, sit, talk, panic, flex, nod, shake, smug, collapse (falls over), pop (appears), drop (falls from the sky),
     grow:<times>, shrink:<times>, float, spin, tumble.
     Give every visible character something to do in every scene.
   - Voices are Kokoro voices, which sound more natural: the narrator is always "am_michael" (Henrique's pick).
     A character's spoken line gets its own "voice" (am_fenrir, am_puck, af_bella, af_heart, bf_emma, bm_george)
     and "talker": key. Write numbers and abbreviations as spoken words.
   - Extra cast: `{"kind": "duck", "size": 1.2, "pos": [0, 0], "color": "#hex"}` is an animal or object with a face, arms and
     legs that can do every action. Kinds: duck, chicken, cat, dog, bear, cow, frog, shark, toaster, fridge, phone, tv, toilet, burger, pizza, banana, car, rocket, ufo, earth, moon, sun, planet, trophy, money, ghost, alarm, brain, box, block, house. Add `"count": 2 to 80, "area": [width, depth]` for a swarm of them
     (actions: drop, jump, run with "to", float, spin, still). People also take "hat": "#hex" and "glasses": true.
     People look like chunky online-game avatars (`blocks/avatar.py`), all our own designs: never copy a real Roblox avatar, face, item or logo,
     and never write "Roblox" in a title, tag or description. Give every guest a different mix of hair, outfit and accessories.
   - Extra scene fields: `"cast": [keys]` (who is in this scene; everyone if left out: always set it when the cast is big),
     `"at": {key: [x, y]}` (new positions for this scene), `"fx"`: explosion, confetti, smoke or hearts (`"fx_at": [x, y, z]`),
     `"sfx"`: boom, pop, fart, ding, alarm or sad, `"shake": true`, `"hold": 0.5` (extra seconds),
     `"tag"`: "Minute 5" (small label), and `"big"`: "RICH" (1 to 3 words) or `"counter"`: {"from": 2, "to": 32, "suffix": " DUCKS"}.
     Put big things (size 3 or more) further back (y 3 to 6) and keep swarms from hiding the main character.
   - `cover`: 2 to 4 punchy words for the first frame. `pin_comment`: a short question that invites replies.
   - Title: under 70 characters, curiosity-driven, ending with #shorts. Tags: 5 to 8.
   - Description (it goes on YouTube as written): 2 to 3 short sentences that tease the story without
     giving away the ending, then a line that asks people to **subscribe** (always, worded differently each time), then a line with 4 to 6 hashtags.
     Use web search to pick hashtags that are active now and truly match the story: 2 or 3 about its topic,
     1 or 2 about the format (such as #animation or #comedy) and #shorts. The 3 most relevant go first.
     No unrelated trending hashtags: YouTube can remove videos for misleading ones.
     Use "\n\n" between the parts.
     No links and no < or > characters.
   - Check every script before pushing: `pip install numpy pillow`, then `python make_short_3d.py scripts/queue/X.json --check`.
     `scripts/ready/` or `scripts/done/duck-doubles-every-minute.json` is a full brainrot example (it is older than the loop rule, so its ending is out of date).
4. Write the day's **2 music videos** ("Body Beats") as described under **Music videos** below, and check them. Skip this step if
   `scripts/queue/` or `scripts/done/` already has two scripts with `"style": "music"` and today's `"date"`.
5. Commit only the scripts with the message "Daily scripts YYYY-MM-DD" and push
   to `main` (`git push origin HEAD:main`). The push starts the render workflow.

Never upload to YouTube, change the workflow, or touch secrets.

## Music videos

A pixel road rolls to a famous tune and the viewer copies every step with a body part. The engine picks the steps from the notes,
so they are always in sync, and it closes the loop by itself. You choose the tune, the beat, the places and the body parts:

```json
{
  "id": "full-body-mountain-king",
  "style": "music",
  "date": "2026-12-29",
  "song": "mountain-king",
  "beat": "phonk",
  "hook": "CAN YOU KEEP UP?",
  "zones": [
    {"world": "spooky", "part": "feet", "level": 1},
    {"world": "jungle", "part": "hands", "level": 2},
    {"world": "neon", "part": "butt", "level": 4}
  ],
  "title": "Feet, Hands, Eyes, Tongue... Then It Gets Weird 😭 #shorts",
  "description": "...", "tags": ["..."], "pin_comment": "..."
}
```

- One video of the day **switches body part** in every zone, from normal to silly. The other keeps **one body part** in all zones.
  Change the parts every day: feet, hands, eyes, tongue, butt, eyebrows, shoulders, knees, head.
- `zones`: 3 to 6, each with its own world: neon, candy, ice, space, reef, spooky, desert, jungle, lab, kitchen.
  `level` 1 to 4 is how many steps there are; start at 1 or 2 and go up.
- `song`: a name from `music/songs.json`, not used in the last 6 music videos (`--check` tells you). `beat`: chip, house, phonk, dnb or trap.
  Vary the pair, so a tune comes back with another beat. `date`: today (Sao Paulo).
- Optional: `bpm` (up to 15% away from the song's own), `seconds` (about 42), `name` (the big title, at most 14 letters),
  `colors` (two hex colors for left and right), `hook` (the first words on screen, under 18 letters).
- **Only public domain music.** A new tune may be added as `"song": {"title", "composer", "year", "bpm", "melody", "chords"}` in the same format as
  `music/songs.json`, if the composition was published by 1925 and you are sure of the notes. Never use a modern, film, game or pop
  melody, a recording, a sample, or a tune tied to a game (such as Korobeiniki). Never name an artist or a hit in the title or tags.
- The butt videos are silly cartoon boxer shorts. Keep titles and descriptions goofy, never sexual or about anyone's looks: no peach emoji.
- Titles, description (with **subscribe**), hashtags and `pin_comment` follow the rules above. Ask people to comment how many moves they got.
  Never write "made for kids" words such as kids, children, nursery or school.
- Check: `python make_short_music.py scripts/queue/X.json --check`. Look at it too:
  `python make_short_music.py scripts/queue/X.json --stills 1,12,30 --out /tmp/stills`.
- `.github/workflows/render-music.yml` renders them in a few minutes into a release named `shortsmusic-<date>`. They post at 10:00 and 17:00;
  the id that comes first in the alphabet goes out at 10:00 (the playbook says which one that is).

```json
{
  "id": "group-chat-of-doom",
  "style": "blocks",
  "setting": "town",
  "title": "He Typed K And The Group Chat Collapsed #shorts",
  "cover": "HE JUST SAID K",
  "description": "Leo sent one letter. Mia called an emergency meeting. It got worse from there.\n\nSubscribe for a new unhinged story every day.\n\n#groupchat #relatable #comedy #animation #shorts",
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
     "actions": [{"who": "mia", "do": "shocked"}, {"who": "leo", "do": "think"}]},
    {"text": "And that is exactly how", "actions": [{"who": "mia", "do": "sad"}, {"who": "leo", "do": "smug"}]}
  ]
}
```

The old explainer style (`make_short.py`, see git history of this file) still works for scripts without "style".
