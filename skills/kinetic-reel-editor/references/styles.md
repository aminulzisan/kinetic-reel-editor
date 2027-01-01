# Style packs

Eight looks share one engine. Set `"style"` at the top of the plan. Everything in `plan-format.md` still works in every style; this file covers what the seven newer packs add.

| style | look | fonts | best for |
|---|---|---|---|
| `kinetic` | big gradient words, 3D props, maps, glow transitions | Anek | offers, education, ads, any language |
| `neon` | dark violet room, cyan-blue lit type, glass, orbiting lights | Montserrat | creators, AI, tech, business hooks |
| `glow` | natural footage, lit yellow words in swinging boxes, whip cuts | Barlow Condensed, Inter Italic, Allura | places, food, events, vlogs, products |
| `canvas` | flat red or white world the camera travels through, purple list bars | Anybody, Inter, Jost | tips, tools, features, step lists |
| `studio` | orange-red italic type on dim footage, white studio wall with big numbers | Arimo Italic, Pinyon Script | advice, lessons, numbered points |
| `aqua` | cool teal room, bold white captions, airy white scenes, a sunlit garden and window | Montserrat, Jost | courses, schools, services, professional advice |
| `verdant` | glowing green type, deep green footage, pale explainer scenes, light sweeps | Montserrat | homes, health, nature, wellness, finance |
| `ember` | amber type on dark footage for the problem, green scenes for the answer | Montserrat | motivation, business, coaching, problem and fix |

Contents: Choosing · Plan basics · Captions per style · Graphics on footage · Full-screen scenes · Transitions · Sound · Recipes · The frame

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
- `neon`, `canvas`, `studio`, `aqua`, `verdant` and `ember` relight the room behind the speaker. `"grade": false` on a scene switches that off. `zoom: [from, to]`: alternate wide (1-1.1) and tight (1.18-1.3) between neighbouring shots; that is what makes a single take feel like several cameras.

## Captions per style
- **neon**: lead letters drop in one by one, hero letters light up left to right.
- **glow**: `"frame"`: `box` (swinging lit box), `rules` (lines grow from the word), `corners`, or none. `hero.font`: `tall`, `bold`, `sans`. `lead.font: "script"` with `"inline": true` gives *And* **Robotics** on one line. `tone: "accent"` makes a lead or tail yellow. Rotate the frames; never the same one three times.
- **canvas**: short captions run on one line with the hero in colour. `"inline": false` stacks them with the wide font.
- **studio**: wipes in left to right, then a glint runs through the hero.
- **aqua**: every letter rises softly into place and is the right letter from its first frame. A thin `lead` sits above a big bold `hero`. Extras on a caption: `"wipe": true` (the hero is uncovered left to right), `"sparkle": true`, `"icon": "prop:clock"` beside the lead, `"dots": true` (small lights around the hero), `"tail": {"words": [...], "font": "light"}`. Use one extra on about every third caption.
- **verdant, ember**: a small `lead`, a big glowing `hero`, a small `tail`, resting on the chest. `"box": true` puts the hero on a lit label, `"panel": true` puts the whole caption on a dark glass card, `"tone": "solve"` turns it green and `"tone": "alert"` red. `"y": "head"` with `"depth": true` tucks the hero behind the head. Use a box on about one caption in four.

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

**aqua only**
```json
{"type": "focus", "at": 0.4, "out": 2.2}
{"type": "behind", "at": 5.0, "words": [["Business", 5.0], ["strategy", 5.4]], "depth": true}
{"type": "ring", "at": 0.5}
{"type": "glowcard", "at": 7.0, "kind": "graph", "points": [[0, 0.1], [0.35, 0.3], [0.7, 0.55], [1, 0.9]], "labels": ["Start", "Finish"], "marks": [{"at": 7.6, "i": 2, "text": "Level 3", "gold": true}]}
{"type": "glowcard", "at": 7.0, "kind": "map", "from": [51.5, -0.1], "fromText": "UK", "marks": [{"at": 7.8, "ll": [3.1, 101.7], "text": "Malaysia"}]}
{"type": "minicards", "at": 9.0, "items": [{"src": "prop:books", "text": "Books", "at": 9.0}, {"src": "prop:laptop", "text": "Laptop", "at": 9.4}]}
{"type": "fly", "at": 2.7, "n": 2}
{"type": "hand", "path": [[1.0, 0.9, 0.9], [1.6, 0.5, 0.6, 1]]}
```
- `focus`: camera brackets lock on to the face. `behind`: big words on the wall, partly hidden by the hair. Keep them to 12 letters or so.
- `glowcard`: a lit card with a line graph or a map. `points` are `[x, y]` from 0 to 1 and a mark sits on point `i`. Only show levels and places the speaker says. `title` takes `[["Text", at]]`.
- `fly`: sheets of paper cross the picture. Keep them away from the moment a word appears. `hand`: a cursor that travels along `[time, x, y, click]`.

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
```json
{"type": "clean", "mode": "box", "start": 2.4, "end": 4.9, "lead": {"words": [["launching", 2.6], ["a", 2.9]]}, "box": {"words": [["serious", 3.1], ["business", 3.5]], "hold": true}, "tail": {"words": [["career", 4.0]]}, "obj": "prop:briefcase", "objAt": 3.6}
{"type": "clean", "mode": "big", "start": 7, "end": 9.4, "lead": {"words": [["over", 7.1]]}, "big": {"count": [0, 40], "at": 7.4, "dur": 0.7}, "sub": {"words": [["countries", 8.1]]}}
{"type": "clean", "mode": "card", "start": 12, "end": 14, "lead": {"words": [["the", 12.1]]}, "name": {"words": [["Diploma", 12.4]]}, "src": "prop:gradcap", "cardAt": 12.2}
{"type": "scenic", "view": "garden", "start": 20, "end": 22.4, "top": {"words": [["study", 20.2], ["from", 20.5]]}, "bottom": {"words": [["anywhere", 21.0]]}, "obj": "prop:laptop", "objAt": 20.3}
```
- `clean` (aqua): a white scene with drifting light. `box` puts the key words on a dark label, `"hold": true` shows a small waiting pill until they are spoken. `big` is one large line or a number that counts up. `card` shows a picture with a name under it. `corners` adds blurred objects: `[["prop:books", "tl", 1]]`.
- `scenic` (aqua): the line stands inside a room, `"view": "garden"` (grass and an arch) or `"window"` (morning light). Four to seven words, `top` and `bottom`. Twice per video at most.
- `orbit`: lights circle a short line, then close into a disc behind it. A `"\n"` word breaks the line. With `src` the object lands on the disc.
- `panel`: facts about a brand or person, built row by row. Only use facts the user gave or said.
- `world`: 1-3 stops, at least 0.9 s each. The camera leaves about 0.4 s before a stop's `at`. `lines` after the first wait blurred until spoken. Omit `bg` for the style colour, or give `"white"` or a hex.
- `wave`: the real waveform of that moment, with the speaker's live picture riding on it.
- `studio`: `items` as bars (`text` may be empty) or as tiles when they have `src`; or one object with `src`, `srcY`, `w`. Also `lead`, `script` (handwritten line), `hot` (orange line), `corners` (blurred objects, `[["prop:camera","br"],["prop:rope","tl"]]`; use objects from the topic).

**verdant and ember: the `stage` scene**
```json
{"type": "stage", "start": 2, "end": 4.6, "bg": "paper", "captions": [{"at": 2.4, "lead": {"words": [["be", 2.5]]}, "hero": {"words": [["five", 2.8], ["minutes", 3.1]]}, "y": 0.16}], "elements": [{"type": "dial", "at": 2.1, "time": "12:05", "turns": 1, "dur": 1.1, "y": 0.56}]}
{"type": "stage", "start": 8, "end": 10, "captions": [{"at": 8.3, "hero": {"words": [["change", 8.8]]}, "y": 0.15}], "elements": [{"type": "trend", "at": 8.5, "y": 0.56, "dur": 1.1}]}
{"type": "stage", "start": 14, "end": 16, "tone": "solve", "captions": [{"at": 14.2, "hero": {"words": [["flip", 14.4]]}, "y": 0.14}], "elements": [{"type": "pack", "src": "prop:bulb", "at": 14.2, "leaves": true, "y": 0.48}, {"type": "slider", "text": "Flip the switch", "at": 14.4, "slideAt": 15, "y": 0.85}]}
```
`bg` is `glow` (lit dark), `paper` (pale) or `dark`. `tone: "solve"` makes the scene green: in ember, save it for the answer. `speaker: {"mode": "cut"}` keeps the cut-out speaker in front, `"card"` puts them in a rounded window.

One main picture per stage. Each of these also works over the speaker on a `talk` scene:

| say | element |
|---|---|
| a time, a wait | `dial` (`time`, `turns`, `dur`), `pulse` (`time`) |
| a month, days passing | `month` (`fill`: how many days are marked, `mark`: `check`, `x` or `pill`) |
| a checklist, things done | `ticks` (`items`: ["Sleep", "Water"]) |
| most people, one in ten | `crowd` (`share` 0 to 1) |
| growth, loss | `trend` (`dir`: `up` or `down`) |
| first, second, third | `ladder` (`items`: two or three numbers or short words) |
| a number | `stat` (`count`: [from, to], `lead`, `tail`) |
| confusion, a way through | `maze` (`solved`) |
| a chance, a new start | `doorway` (`openAt`), `sunrise` |
| night, rest | `moonrise` |
| an object or product | `pack` (`src`, `name`, `sub`, `ring`, `leaves`) |
| several causes or features | `tiles` (`items`: [{"icon", "text", "at"}], `layout`: `grid`, `around`, `steps` or `row`) |
| call, book, tap | `callbar` (`text`, `icon`), `slider` (`text`, `slideAt`), `notice` (`text`, `small`, `tickAt`) |
| one small accent | `spark` (`icon`) |

Icons: wind gut flame balloon waves sick heart warn bolt check cross people user phone moon clock leaf drop star money chat shield book home cart truck camera play brain lock search chart globe bed gift pill idea grow. Show only numbers, times and claims the speaker says.

Pictures: `src` takes the user's images or a bundled `prop:`. Never redraw real app logos or show someone else's profile as the user's.

## Transitions
`dip` (neon default: blur through black), `whip` (glow: spinning blur), `flare` (over-exposed flash), `cut` (straight, good between tight and wide), `push` (canvas: the picture is pulled sideways), `defocus` (studio), `over` (aqua default: the next scene slides over), `dots`, `mosaic` and `shrink` (aqua), `bloom` (verdant default: the light swells), `sweep` (a bar of light crosses), `ignite` (ember default: burns through from the middle), `ghost` (soft double image), `dive` (the camera passes through an opening). The kinetic ones also work. In glow, change it on every cut.

## Sound
Every graphic brings its own sound and each style has its own two-part music bed. Extra cues for `"sfx": [{"t": 6.4, "name": "riseboom", "gain": 1}]`: type1-3 (keys), click, flick, blip, arp (three rising notes), bloop (box), zip, climb (five bubbles), ratchet (camera travel), swish, whip, flutter (shutter), clack (layer lands), bell (tile), scribble (marker), riseboom (chapter change). To replace one effect, put `sfx/<name>.wav` next to the plan. To use the user's whole sound pack, run `scripts/sounds.py add FOLDER`; files need descriptive names such as `Soft Air Whoosh.mp3`.

## Recipes
**neon**: hook with `cards` or `lit` under the face, `scatter` for a confession, `panel` for who or what, `glassbar` for a promise, `orbit` for a short punch line, `giant` for a number, `wall` before the pay-off, `glassbox` for the question.
**glow**: first words behind the head, then `box`, `rules`, script line, `corners`. Real b-roll clips (`photo` scenes with a video `src`) between speaker shots lift this style more than anything else, so ask for them.
**canvas**: `bars` announces the list, one `world` per point, back to `bars` with `active`, `wave` once.
**studio**: speaker caption, speaker caption, `studio` with the point's number, back to the speaker. The numeral counts the points, or is the number being spoken.
**aqua**: speaker with `focus`, `clean` box, speaker, `clean` big, then one `scenic` in the middle. A `glowcard` for a level, a result or a list of places, `behind` once or twice, and a `clean` line to close.
**verdant**: speaker with a glowing line, a `paper` stage for the first fact, real b-roll with one word each, a dark stage for the number, and a `callbar` or `slider` to close.
**ember**: dark footage and amber words while the problem is told, `crowd`, `maze` or a falling `trend` in the middle, then one `tone: "solve"` stage where the answer arrives.

## The frame
`python3 SKILL/scripts/present.py job/plan.json job/final.mp4 job/framed.mp4 --work DIR --handle name --line1 'Follow for more' --line2 "NEW EVERY WEEK"` puts any finished reel inside a presentation frame: the handle, the video in a rounded window, and its own editing timeline with a moving playhead. `DIR` is the `--work` folder the reel was rendered with. Use it only when the user asks for the framed version, with their real handle and text.
