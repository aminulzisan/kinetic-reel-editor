# Style packs

Five looks share one engine. Set `"style"` at the top of the plan. Everything in `plan-format.md` still works in every style; this file covers what the four newer packs add.

| style | look | fonts | best for |
|---|---|---|---|
| `kinetic` | big gradient words, 3D props, maps, glow transitions | Anek | offers, education, ads, any language |
| `neon` | dark violet room, cyan-blue lit type, glass, orbiting lights | Montserrat | creators, AI, tech, business hooks |
| `glow` | natural footage, lit yellow words in swinging boxes, whip cuts | Barlow Condensed, Inter Italic, Allura | places, food, events, vlogs, products |
| `canvas` | flat red or white world the camera travels through, purple list bars | Anybody, Inter, Jost | tips, tools, features, step lists |
| `studio` | orange-red italic type on dim footage, white studio wall with big numbers | Arimo Italic, Pinyon Script | advice, lessons, numbered points |

Contents: Choosing · Plan basics · Captions per style · Graphics on footage · Full-screen scenes · Transitions · Sound · Recipes

## Choosing
The user's words win ("the yellow one", "like the dark neon edit", or a reference video you can look at). If they give no hint, run with `--style auto`: it reads brightness, colour and topic, prints its reasons, and you may overrule it. Stay in one style for the whole video. Mixing looks like a mistake.

Colour: each pack has a signature hue. `"theme": {"accent": "teal"}`, a hex value or `"auto"` turns the entire pack to that hue, props and glow included. Keep the signature unless there is a brand colour or the hue disappears into the footage. Exact overrides: `"theme": {"style": {"world": "#1d5f4a", "c1": "#ffd400"}}`. Keys: c0 light, c1 main, c2 deep, c3 darkest, tint and deep (room colour), world, w1, w2 (wave clip), p1, p2 (popup tile), boxFill, cards[], layers[].

## Plan basics
```json
{"source": "in.mp4", "style": "neon", "music": {"file": "auto", "switchAt": 13}, "scenes": [
  {"type": "talk", "start": 0, "end": 2.7, "zoom": [1, 1.08], "focus": [0.5, 0.36],
   "captions": [{"at": 0.2, "lead": {"words": [["one", 0.2], ["of", 0.35]]}, "hero": {"words": [["these", 0.5], ["three", 0.8]]}}],
   "elements": []}]}
```
- These styles show nearly every spoken word: `lead` is the run-up, `hero` the one to three words that matter, `tail` the rest. Give each word its spoken time. Split long sentences into two captions with `out` on the first.
- **Leave `y` out on speaker shots.** Captions, glass, bars and popups then sit just below the chin, found from the footage. `"y": "head"` with `"depth": true` tucks text behind the head.
- `neon`, `canvas` and `studio` relight the room behind the speaker. `"grade": false` on a scene switches that off. `zoom: [from, to]`: alternate wide (1-1.1) and tight (1.18-1.3) between neighbouring shots; that is what makes a single take feel like several cameras.

## Captions per style
- **neon**: lead letters drop in one by one, hero letters light up left to right.
- **glow**: `"frame"`: `box` (swinging lit box), `rules` (lines grow from the word), `corners`, or none. `hero.font`: `tall`, `bold`, `sans`. `lead.font: "script"` with `"inline": true` gives *And* **Robotics** on one line. `tone: "accent"` makes a lead or tail yellow. Rotate the frames; never the same one three times.
- **canvas**: short captions run on one line with the hero in colour. `"inline": false` stacks them with the wide font.
- **studio**: wipes in left to right, then a glint runs through the hero.

## Graphics on footage (`elements`, all take `at` and `out`)
```json
{"type": "glassbar", "at": 7.4, "words": [["To", 7.5], ["create", 7.7]]}
{"type": "glassbox", "at": 17.2, "words": [["then", 17.3], ["you're", 17.5]]}
{"type": "scatter", "items": [["so if you", 11.2], ["don't", 11.6], {"text": "vault", "at": 12.3, "size": 104}]}
{"type": "giant", "at": 5.0, "text": "31", "depth": true}
{"type": "giant", "at": 5.0, "items": [["1", 5.0], ["2", 5.2], ["3", 5.4]], "depth": true}
{"type": "cards", "at": 0.1, "out": 1.6, "items": [{"src": "poster.jpg"}, {"src": "prop:ice", "text": "Ice", "color": "#c41f2c"}]}
{"type": "lit", "at": 1.8, "text": "nothing"}
{"type": "arcs", "at": 6.3, "text": "01"}
{"type": "marker", "at": 11.0, "x": 0.4, "y": 0.2, "w": 0.45, "h": 0.09}
{"type": "bars", "at": 0.1, "items": [["Shortcut keys", 0.2], ["Sound design", 0.6]], "active": 1, "activeAt": 3.2}
{"type": "popup", "at": 1.4, "src": "face.jpg", "w": 0.44, "bare": false, "depth": false}
```
- `glassbar` holds up to about 30 characters, `glassbox` a whole sentence. Both type in time with the voice.
- `marker` circles something real in the shot (`"shape": "circle"` too). Take the position from a still.
- `bars`: `numbers: false` drops "1.", `unfold: "each"` opens each bar when spoken. `active` keeps one sharp and blurs the others, for returning to a list.
- `popup`: `bare: true` shows a cut-out without the tile. With `depth: true` and `y` about 0.15 it hangs behind the head.

## Full-screen scenes
```json
{"type": "orbit", "start": 9, "end": 11, "words": [["scene", 9.3]], "closeAt": 10.3, "src": "prop:cooler"}
{"type": "wall", "start": 13.6, "end": 16, "items": [{"src": "a.jpg", "at": 13.7}, {"src": "prop:globe", "text": "Travel"}]}
{"type": "panel", "start": 2.3, "end": 4.9, "title": "Brand", "src": "logo.png", "stats": [["31", "features"]], "lines": [["Free delivery", 3.1]], "buttons": ["Follow", "Message"], "tiles": [{"src": "a.jpg"}]}
{"type": "world", "start": 2.3, "end": 9.3, "bg": "white", "stops": [
   {"at": 2.8, "title": "Shortcuts", "src": "prop:keyboard"},
   {"at": 4.9, "lines": [["Faster", 4.9], ["Efficient", 5.8]], "cube": true},
   {"at": 7.4, "lines": [{"text": "no matter what software", "at": 7.5, "small": true}, ["You are using", 8.2]], "swap": ["a.png", "b.png"], "swapEnd": 9}]}
{"type": "wave", "start": 11, "end": 14.5, "words": [["Sound", 12.3], ["design", 12.6]], "text2": "Second line", "swapAt": 13.6}
{"type": "studio", "start": 3.5, "end": 8, "num": 1, "title": "Video editing", "sub": "is a game of", "items": [{"text": "", "at": 4.3}, {"text": "Music", "at": 4.9}]}
```
- `orbit`: lights circle a short line, then close into a disc behind it. A `"\n"` word breaks the line. With `src` the object lands on the disc.
- `panel`: facts about a brand or person, built row by row. Only use facts the user gave or said.
- `world`: 1-3 stops, at least 0.9 s each. The camera leaves about 0.4 s before a stop's `at`. `lines` after the first wait blurred until spoken. Omit `bg` for the style colour, or give `"white"` or a hex.
- `wave`: the real waveform of that moment, with the speaker's live picture riding on it.
- `studio`: `items` as bars (`text` may be empty) or as tiles when they have `src`; or one object with `src`, `srcY`, `w`. Also `lead`, `script` (handwritten line), `hot` (orange line), `corners` (blurred objects, `[["prop:camera","br"],["prop:rope","tl"]]`; use objects from the topic).

Pictures: `src` takes the user's images or a bundled `prop:`. Never redraw real app logos or show someone else's profile as the user's.

## Transitions
`dip` (neon default: blur through black), `whip` (glow: spinning blur), `flare` (over-exposed flash), `cut` (straight, good between tight and wide), `push` (canvas: the picture is pulled sideways), `defocus` (studio). The kinetic ones also work. In glow, change it on every cut.

## Sound
Every graphic brings its own sound and each style has its own two-part music bed. Extra cues for `"sfx": [{"t": 6.4, "name": "riseboom", "gain": 1}]`: type1-3 (keys), click, flick, blip, arp (three rising notes), bloop (box), zip, climb (five bubbles), ratchet (camera travel), swish, whip, flutter (shutter), clack (layer lands), bell (tile), scribble (marker), riseboom (chapter change). To use the user's own effect, put `sfx/<name>.wav` next to the plan.

## Recipes
**neon**: hook with `cards` or `lit` under the face, `scatter` for a confession, `panel` for who or what, `glassbar` for a promise, `orbit` for a short punch line, `giant` for a number, `wall` before the pay-off, `glassbox` for the question.
**glow**: first words behind the head, then `box`, `rules`, script line, `corners`. Real b-roll clips (`photo` scenes with a video `src`) between speaker shots lift this style more than anything else, so ask for them.
**canvas**: `bars` announces the list, one `world` per point, back to `bars` with `active`, `wave` once.
**studio**: speaker caption, speaker caption, `studio` with the point's number, back to the speaker. The numeral counts the points, or is the number being spoken.
