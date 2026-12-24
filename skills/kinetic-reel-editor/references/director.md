# Director's guide

Measured frame by frame from the reference edit. The engine already does the motion; this explains when to use what.

## Contents
1. Turning speech into scenes  2. Captions  3. Which scene for which idea  4. Transitions  5. Sound  6. Measured values

## 1. Turning speech into scenes

Read the whole transcript and mark the hook, the points and the call to action. Then walk through it phrase by phrase:

- One spoken phrase (1.5-4 s) = one scene. Cut where the speaker breathes or the idea changes, 0.05-0.15 s before the next phrase starts.
- Open on the speaker with the single strongest number or word at `size: "xl"` with `depth: true`, on screen before 0.5 s.
- First graphic scene by about 2 s.
- Leave one or two short shots of the speaker with no text. The rest makes the next headline hit harder.
- End on the speaker with one closing word, or on `cta`.

Worked example, a 38 s education ad:

| Spoken idea | Scene | On screen |
|---|---|---|
| most students choose wrong (hook) | talk | **90%** behind the head, counting up |
| four options, one bad | grid, reject | **university**, red X |
| do you know? | talk | "do you" **know?** |
| many go abroad | map | route flies, country lights up |
| and regret it | photo, rain | "they chose" **wrong** |
| time, money, future lost | props | three objects, each to dust |
| main reason: low fees | talk + tag | swinging price tag |
| friends and social media | phone | feed scrolls, likes float |
| a good choice builds a future | blueprint | drawing becomes real |
| comment or message | cta | post card, then slanted panel |
| thank you | talk | one closing word |

`examples/annotated-plan.json` shows the format.

## Improving the first cut

The automatic director matches keywords. You understand meaning, so look for:

- **A sharper headline.** It picks strong words; you know which one is the point. "We tripled sales in 90 days" is **3x sales**, not **90 days**.
- **Metaphor.** "Your phone is stealing your day" could be a clock turning to dust. Change the prop, or build the scene from two.
- **Lists.** Three examples in a row belong in one `props` scene, one object each.
- **Contrast.** Problem half: `alert`, dust, `reject`. Solution half: `accept`, `rise`, `rocket`. Set `music.switchAt` to the turn.
- **Repeats.** If a phrase returns three times, treat it three different ways.
- **The ending.** Strongest word last, held for half a second. If the user has an offer, end on it.
- **Phrases cut in the wrong place.** If the small text runs into the next sentence, trim it.

## 2. Captions

A caption is up to three lines stacked tight, touching each other: small `lead`, big gradient `hero`, small `tail` offset to the right. Read together they form the phrase.

- **Hero**: 1-3 words, the noun or number that carries meaning. Two words get two times, so each lands on its own hit.
- **Lead / tail**: the little connecting words (they, many, if your / they chose, to study).
- `anim: "rise"` (default) for most heroes. `anim: "letters"` for one headline in three or four: names, places, long nouns. Several in a row looks like a template.
- `anim: "slam"`: hits from large with a camera shake. For shock, warnings, a verdict. `"count"`: numbers run up to their value. `"wipe"`: revealed left to right, for calm statements and offers.
- **Position on the speaker**: `y: "head"` with `depth: true` when there is space above the head. Otherwise `y: 0.74`, over the chest. Never across the face.
- **Position on graphic scenes**: headline at `y` 0.15-0.21, object in the middle, label under it.
- Keep y between 0.08 and 0.84. Apps cover the bottom with their own buttons.
- **Pill** badges hold one or two words. `red` for negative (wrong, ignored, never), `lime` for neutral or positive. At most one per scene.
- Leave a finished caption up for at least 0.5 s.

## 3. Which scene for which idea

| The speaker is saying | Use |
|---|---|
| A statistic, a claim, the hook | `talk`, hero `xl`, depth |
| Choosing, comparing, wrong or right option | `grid` with `reject` or `accept` |
| A country, travel, shipping, "from X to Y" | `map` |
| A list of things lost, gained or included | `props`, one item per word |
| One abstract idea (goal, growth, security) | `props` with one item, `enter: "slide"`, `band: false` |
| A feeling, a story, a consequence | `photo` with `fx: "rain"` (sad) or `"dust"` (hopeful) |
| Social media, reviews, "everyone says" | `phone` |
| Building, planning, dream becomes real | `blueprint` |
| Price, offer, discount, fee | `talk` + `tag` |
| Comment, message, order, follow | `cta` |
| Punchline with nothing to show | `plain` |

## 4. Transitions

Set on the outgoing scene. `orb`: a white glow blooms from the centre; use between speaker and graphics. `leak`: a neon sweep in the theme colour, or `tint: "alt"` for violet; use into photos and back to the speaker. `slide`: the next scene pushes up from below; use into `cta` or a screen. `zoom`: pushes through into the next picture, good between two graphics or two speaker shots. `cut`: hard cut, for jump cuts on the speaker. Don't use the same one more than three times in a row.

## 5. Sound

Automatic. Each cue below is a role, and `scripts/sounds.py` picks the recording that fits it and the style, takes turns between similar ones, and drops cues that would crowd each other. Hero word = tap (two words, double tap); prop = glint; pill, scroll and press = tick; grid = rising tone then reject or accept; orb and slide = low whoosh; leak = air whoosh; tag = drop; dust = grain; blueprint = scan; opening = impact. Two beds at 112 BPM: `soft` (keys only) for the problem, `drive` (adds drums) for the solution. Set `music.switchAt` to the moment the message turns, where the first real reason or solution starts.

## 6. Measured values (for anyone extending the engine)

- 1080 px wide frame. Hero 152 px growing to 200 px for short words, weight 720; lead and tail 85 px, weight 430; `xl` 430 px. Font: Anek Bangla.
- Hero gradient #8BEA2F to #3CBA12 in the original green (other accents are generated to match its contrast), bright centre and soft shadow on footage. Mint background #E0FCD6 to white, band #BDFB5E, red #C4092E.
- Rise: up from 110-150 px, 0.42 s with slight overshoot, blur 16 px gone in 0.2 s. Letters: 0.095 s apart, 0.34 s each, from 12 % size. Lead: slides in 125 px from the right, 0.62 s. Exit: 0.24 s blur and drop.
- Pill: a dot stretches open in 0.30 s, words rise inside 0.16 s later. Prop pop: 1.12 overshoot, 0.97 dip, settled at 0.8 s. Dust: 0.85 s, left to right.
- Orb: 0.30 s in, 0.30 s out. Leak: 0.14 s in, 0.24 s out. Slide: 0.75 s. Speaker zoom 1.00 to about 1.12 per shot.
- Tap: 1000 Hz to 52 Hz in 45 ms. Glint: 10, 8 and 6.2 kHz, then 850 and 335 Hz. Voice about -18 dB, tap peak 5 dB above it, music 18-20 dB below. Master -14 LUFS.
