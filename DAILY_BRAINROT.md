# Daily task: write today's 2 brainrot Shorts

The scheduled Claude run only writes scripts. GitHub Actions (`.github/workflows/render-2d.yml`) draws them as flat
2D cartoons, publishes a Release named `shorts2d-<date>`, and `upload-youtube.yml` puts them on YouTube.

**Audience: 16 to 20 year olds.** The channel is declared "not made for kids", so write for older teens and adults.

1. Use web search for what that age group is laughing about in the last 1 to 3 days, then invent **2** absurd ideas
   different from everything in `scripts/done2d/`. Good shapes: "What if..." taken far too seriously, a stupid rule that
   ends civilisation, an object with a personality and a grudge, a timeline that escalates every scene.
   Pure chaos is the point, but it still needs one clear idea, escalation in every scene and a punchline.
   Any number or fact must be right: work it out or look it up. An absurd idea with real math is the best kind.
   Original ideas and wording only: never copy another video. No real people, brands, or game, film or meme characters.
   No swearing, sexual content, drugs, gore, politics, tragedies, or stunts people could copy.
   If `scripts/ready2d/` holds approved scripts, `git mv` up to 2 of them into `scripts/queue2d/` and write only what is missing.
2. Write `scripts/queue2d/<id>.json` (file name equals "id"), 10 to 15 scenes, 25 to 45 seconds, about 75 to 115 words.
   - Scene 1 is the hook, under 12 words. One or two short sentences per scene. Deadpan narrator, unhinged events.
   - Change `bg` or the framing in every scene. Last scene: a punchline that also asks for the follow.
   - Write numbers as words in `text`; show them as digits with `counter`.
3. Check each script: `pip install "kokoro-onnx>=0.4" "skia-python>=138" numpy` (needs the libegl1 and libgl1 packages), then
   `python make_short_2d.py scripts/queue2d/X.json --check`. If the voices download works, also run it with
   `--still --out /tmp/x`, look at the pictures, and fix anything hidden, cut off or overlapping.
4. Commit only the scripts with the message "Daily brainrot YYYY-MM-DD" and push to `main`
   (`git push origin HEAD:main`).

Never upload to YouTube yourself, change the workflows or code, or touch secrets.

## Format

Top level: `id`, `title` (under 70 characters, ends with #shorts), `cover` (2 to 6 words shown on the first frame),
`description` (1 to 3 funny sentences, a follow line, then 4 to 6 hashtags, separated by "\n\n"; no links, no < or >;
look up hashtags that are active now and truly match, most relevant first, include #shorts), `tags` (5 to 8),
`pin_comment`, `voice` (narrator), `speed` (1.1 to 1.2), `scenes`.

Voices: am_puck, am_michael, am_fenrir, af_heart, af_bella, bf_emma, bm_george. Give characters a different voice from the narrator.

Scene: `text` (required), `bg`, `actors`, and optionally `voice`, `speed`, `hold` (extra seconds), `tag` (small label),
`big` (1 to 3 huge words) or `counter` ({"from", "to", "prefix", "suffix", "label"}), `camera`, `fx`, `sfx`, `sfx_at` (seconds).

Actor: `type`, `x` and `y` (percent of the screen, center of the prop), `size` (percent of the width: 60 = big, 25 = small),
and optionally `face`, `enter`, `loop`, `delay` (seconds), `to` ([x, y], moves there during the scene), `tilt`, `flip`, `color`,
`talk` (true: the mouth follows the voice). Keep `y` between 38 and 66: titles sit above, captions sit at 77.
person also takes `skin`, `hair`, `hair_style` (short, spiky, long, bun, cap, bald), `pose` (stand, up, shrug, run, cheer, point, phone, panic), `pants`.
crowd takes `count` (3 to 24), `pose` and `face`.

- type: person, crowd, earth, moon, planet, sun, ball, balloon, house, building, tree, cloud, puff, fireball, phone, toaster, car, cat, dog, bear, duck, chicken, pigeon, rocket, ufo, toilet, fridge, pizza, burger, money, trophy, skull, brain, banana, fish, shark, tv, robot, ghost, alarm, mountain, island, box, blob
- face: happy, smug, shocked, sad, angry, dead, blank, crying, crazy
- bg: sky, sunset, space, ocean, field, desert, hell, city, city_night, room, classroom, kitchen, bedroom, burst_yellow, burst_red, burst_blue, burst_purple
- enter: pop, drop, rise, left, right, none
- loop: bob, shake, spin, wobble, grow, shrink, bounce, float, none
- fx: explosion, shards, confetti, rain, smoke, flash, speed
- sfx: boom, pop, fart, ding, whoosh, alarm, sad, none
- camera: in, out, shake, still

Example (shortened):

```json
{
 "id": "duck-doubles-every-minute",
 "style": "flat",
 "title": "What If A Duck Doubled Every Minute? 🦆 #shorts",
 "cover": "1 duck. every minute. x2.",
 "description": "One duck becomes two. Two become four. By the one hour mark, humanity has a duck problem. The math is real, sadly.\n\nFollow for a new terrible idea every day.\n\n#whatif #duck #brainrot #animation #shorts",
 "tags": [
  "what if",
  "duck",
  "brainrot",
  "funny animation",
  "exponential growth",
  "cartoon",
  "shorts"
 ],
 "pin_comment": "Minute 33: are you fighting the ducks or joining them? 🦆",
 "voice": "am_puck",
 "speed": 1.14,
 "scenes": [
  {
   "text": "What if one duck doubled every single minute?",
   "bg": "field",
   "sfx": "pop",
   "actors": [
    {
     "type": "duck",
     "x": 50,
     "y": 52,
     "size": 62,
     "face": "blank",
     "loop": "bob"
    }
   ]
  },
  {
   "text": "Minute ten. Over a thousand. The kitchen is gone.",
   "bg": "kitchen",
   "tag": "Minute 10",
   "counter": {
    "from": 32,
    "to": 1024,
    "suffix": " ducks"
   },
   "sfx": "boom",
   "actors": [
    {
     "type": "fridge",
     "x": 50,
     "y": 46,
     "size": 46,
     "face": "crying",
     "loop": "shake"
    },
    {
     "type": "duck",
     "x": 14,
     "y": 66,
     "size": 27,
     "loop": "bounce",
     "enter": "drop",
     "delay": 0.1,
     "face": "blank"
    },
    {
     "type": "duck",
     "x": 36,
     "y": 70,
     "size": 27,
     "loop": "bounce",
     "enter": "drop",
     "delay": 0.25,
     "face": "smug"
    },
    {
     "type": "duck",
     "x": 64,
     "y": 70,
     "size": 27,
     "loop": "bounce",
     "enter": "drop",
     "delay": 0.15,
     "face": "blank"
    },
    {
     "type": "duck",
     "x": 86,
     "y": 66,
     "size": 27,
     "loop": "bounce",
     "enter": "drop",
     "delay": 0.3,
     "face": "crazy"
    },
    {
     "type": "duck",
     "x": 50,
     "y": 74,
     "size": 27,
     "loop": "bounce",
     "enter": "drop",
     "delay": 0.4,
     "face": "smug"
    }
   ]
  },
  {
   "text": "Bro, I just wanted a pet!",
   "voice": "am_michael",
   "bg": "bedroom",
   "camera": "shake",
   "actors": [
    {
     "type": "person",
     "x": 50,
     "y": 52,
     "size": 66,
     "face": "crying",
     "hair_style": "spiky",
     "pose": "panic",
     "talk": true,
     "color": "#ff8c42"
    }
   ]
  }
 ]
}
```
