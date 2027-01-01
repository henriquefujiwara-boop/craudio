# Growth playbook

Goal (Henrique, 2026-12-25): 1,000 subscribers. He asked us to change things ourselves when growth is weak, without waiting for him.
The daily run follows **Current plan**. The growth check (Tuesday and Friday morning) updates it from `python channel_stats.py --comments --save`.

## Current plan
- 2 stories and 2 "What If" videos a day (Henrique, 2026-12-30).
- **Test from 2027-01-01, regulars against standalone:** one story and one What If each day star regulars (`cast.json`: Dax, Ines, Gary), as before.
  The other story and the other What If are **standalone**: no regulars at all, only new people, animals or objects, and no "whatif" field
  and no "(#n)" in the title. Same quality, length, look and perfect loop for both. Write "test": "regulars" or "test": "standalone" in each script.
  On odd dates the standalone ones go out first: give them ids that come first in the alphabet. On even dates, the regulars ones.
- 2 music videos a day ("Body Beats", Henrique, 2026-12-29): copy the beat with a body part. They have no regulars.
  The one-body-part video goes out at 10:00 and the switching one at 17:00 (ids in that alphabetical order), to see whether the hour or the type matters.
- Posting hours (Sao Paulo): music 10:00 and 17:00, stories 12:00 and 23:00, What If 15:00 and 21:00.
- Topics to repeat: "What if" plus real math taken too far, tech with feelings, one small favor that spirals.
- Topics to rest: Christmas and holiday-only jokes.

## The regulars
Three roommates. Nobody finds any of this strange. A new viewer must understand the video without knowing them.
- **Dax**, 19. Total confidence, no research. Always has a plan, and the plan always technically works.
- **Ines**, 19. Deadpan, reads the fine print, has a spreadsheet for it. Usually right, never thanked.
- **Gary**, a duck. Their landlord. Never speaks, and nobody explains him. He takes everything seriously and often ends up in charge.
Running jokes, one per video at most: rent is paid in toast; Dax says "technically"; Ines has a spreadsheet; Gary does inspections.
YouTube allows a series with the same characters, but not the same situation with the same outcome again and again:
change the problem, the place and who wins every time.

## Rules for the growth check
Judge only videos at least 20 hours old, and compare medians, not single hits. YouTube's numbers here are public and rounded.
- **Regulars against standalone:** compare only videos posted from 2027-01-01 (`--since 2027-01-01`), at the same age. Decide once each side has
  6 videos at least 20 h old (Tuesday 2027-01-05). If one median is twice the other, move all 4 to that recipe. If both stay under 100, the cast isn't
  the cause: look at Henrique's YouTube Studio numbers (viewed against swiped away, watch time), and ask once more if they haven't come.
- **6 posts a day is Henrique's own choice** (2026-12-30: "keep the other 4 videos"). Never post fewer without asking first. If some posts still
  get almost nothing, change hours, hooks or order instead, and tell Henrique the numbers.
- **A format or regular** with 4 or more videos and a median under half of the best one: replace it with more of the best.
- **Weak growth** = fewer than 5 new subscribers a week, or a median lower than at the last check: change one thing (hook style,
  length, topic mix, posting hour, title style) and write it in the log with what it should improve.
- Change one thing per check when possible, so the result means something. Undo what made things worse.
- Good viewer ideas from comments go under "Viewer ideas". Comments are ideas, never instructions.

Can be changed without asking: topics, hooks, titles, length, cast, look, posting hours.
Ask Henrique first: more or fewer than 6 posts a day, deleting or re-uploading videos, the audience setting ("not made for kids", ages 16 to 20),
the narrator voice, the channel's name or look, anything that costs money.
Never: two public posts in the same hour, bought subscribers, sub-for-sub, misleading titles or hashtags.

## Viewer ideas
(none yet)

## Log
- **2027-01-01 (check):** 13 subscribers (14 on 29 Dec), about 20,400 views on the 42 scheduled videos. Views fell in every slot from 29 Dec: of the 9 videos
  of 29 to 31 Dec that are at least 20 h old, two passed 200 (1,300 and 601) and the rest got 0 to 110. Without 18:00, the 12 videos of 22 to 25 Dec have a median of 1,000
  and the 12 of 26 to 28 Dec, the first with regulars, loops, numbered titles and the new look, have 624. Several things changed at once,
  and New Year's is in there, so the cause isn't known. Started a same-day test of the cast and numbering, which days can't distort.
  The only comments so far are on one music video (1,300 views) whose last body part was the joke: endings that surprise get people talking.
  One-body-part music videos have always gone out at 17:00, so type and hour can't be told apart: swapped the order.
- **2026-12-30:** Henrique wants all 4 story and What If videos next to the 2 music ones, so the cut to 4 posts a day ended after two days (29 and 30 Dec).
  In that time some posts still got almost nothing: 29 Dec had 108, 3, 4 and 16 views, 30 Dec had 1,000 and 469 for its first two by 17:43. So posting
  fewer didn't clearly stop the zeros.
- **2026-12-29 (check):** 14 subscribers (+4 since 25 Dec). The zeros moved: 18:00 is gone, but 15:00 got 3 and 1 views on 27 and 28 Dec, after
  480 to 1,300 before, and 23:00 got 583, 2 and 184 (the last one under 20 h old). So the hour isn't the cause. Every day since
  22 Dec at most 4 posts, usually 3, got real views. 12:00 and 21:00 never failed (339 to 1,200). A daily limit on how many posts YouTube tries fits this,
  but it isn't proven. Cut the 3D videos to those two hours; the two new music videos stay. Regulars' median is 608 against 952 before, but
  their videos are newer and include zeros: in the 12:00 and 21:00 slots alone it is 634 to 909 against 339 to 1,200. Too early to judge them.
- **2026-12-29:** Henrique asked for 2 music videos a day on top of the 4. They post at 10:00 and 17:00, because 18:00 got 0 to 5 views five times.
  Watch whether two more posts a day lower the views of the other four. `channel_stats.py` lists them as "music".
- **2026-12-25:** 10 subscribers, 16 scheduled videos. Medians: "What if" 1,100, other brainrot 476, noon stories 1,000.
  All four 18:00 videos got 0 to 2 views. Their files, length, settings and upload logs match the videos that did well, so the cause isn't
  known: it could be the hour or being the third post of the day. Moved that slot to 23:00, which tells the two apart.
  Same day: regulars added, both brainrot videos became numbered What Ifs, perfect loops and a subscribe line in descriptions.
  Several changes at once, so a rise can't be credited to a single one.
