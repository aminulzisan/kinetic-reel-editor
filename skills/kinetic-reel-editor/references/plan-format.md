# Plan format

Covers the shared plan and the `kinetic` scenes. For `"style": "neon" | "glow" | "canvas" | "studio" | "aqua" | "verdant" | "ember"` read `styles.md` as well.

All times are seconds on the finished timeline. If you use `clips`, that means the re-timed words from `tighten.py`. File paths are relative to the plan.

## Contents
Top level · Common scene fields · Captions · Elements · Scenes: talk, photo, plain, grid, props, map, phone, blueprint, cta

## Top level
```json
{
 "source": "input.mp4",
 "clips": [[0.2, 6.1], [7.0, 15.4]],
 "crop": {"cx": 0.5, "cy": 0.42, "zoom": 1},
 "size": [1080, 1920], "fps": 30,
 "theme": {"accent": "auto"},
 "music": {"file": "auto", "switchAt": 18.9, "gain": 1},
 "levels": {"voice": 1, "sfx": 0.46, "music": 0.13},
 "scenes": []
}
```
Only `scenes` is required (plus `source` for `talk`). Optional extras:
- A clip can be `{"in": 7, "out": 15.4, "cx": 0.4, "zoom": 1.15}` to reframe just that part. Split `clips` at camera cuts and give each its own `cx`; for a speaker who looks sideways, leave space on the side they face.
- `"fit": 0.82, "headTop": 0.05` on a clip shows more of the frame and grows the background above the head, for shots with no headroom. Needs landscape footage. Use it only on shots with a headline at the top, whose dark gradient covers the grown area. `headTop` comes from the analysis.
- `grade`: `"auto"`, `"none"` or an ffmpeg filter string. `denoise`: true or false.
- `theme.accent`: `auto`, a colour name or a hex value. `theme.mode`: `light` or `dark`. `theme.topic` and `theme.logo` guide `auto`. Exact overrides: `hi`, `lo` (text gradient on graphics), `fhi`, `flo` (on footage), `band`, `bg1`, `bg2`, `bg3`, `pill`, `alertPill`. `recolorProps: false` keeps props green.
- `music`: `"none"`, or `{"file": "song.mp3", "from": 12}`.
- `voiceover`: an audio file when there is no source video. `font`: a .ttf path or `{"hero": "x.ttf", "heroWeight": 800}`.
- `sfx`: extra cues `[{"t": 4.2, "name": "impact", "gain": 0.8}]`. Names: tap tap_soft tick glint whoosh air riser reject accept scan dust impact bubble drop, or the name of any file in `assets/sounds` ("Glass Shatter").
- `sounds`: how effects are chosen. Leave it out for the best automatic match. `"classic"`: only the original generated effects. `"library"`: ignore the user's own pack. `"path/to/folder"`: use that pack in this plan. For more control: `{"pack": "folder", "use": {"impact": "Deep Sub Boom", "whoosh": ["Silk Swish", "Soft Air Whoosh"], "tap": "classic"}, "avoid": ["Quick Cork Pop"], "meaning": false, "typing": false, "busy": true}`. `use` fixes the sound of a cue (a list takes turns), `meaning: false` stops sounds chosen from spoken words, `typing: false` keeps single key presses, `busy: true` keeps cues that would be dropped for being too close together.
- `open`: `"none"` removes the opening flash. `watermark`: `{"text": "@name"}`. `uiLabels`: `["Like","Comment","Share"]` translated.

## Common scene fields
`type`, `start`, `end` (each scene starts exactly where the last one ended), `transition` out of this scene (`orb` default, `leak`, `slide`, `zoom`, `flash`, `cut`), `tint: "alt"` for a violet leak, `captions: []`, `elements: []`.

## Captions
```json
{"at": 8.05, "out": 10.0, "y": 0.165, "x": "center", "size": "l", "depth": false,
 "lead": "They",
 "hero": {"words": [["wrong", 8.15], ["university", 8.32]], "anim": "rise"},
 "tail": {"text": "chose", "at": 8.9, "align": "right"}}
```
- Each part is plain text, `{"text", "at"}`, or `{"words": [[word, time], ...]}`. Give hero words their own times whenever there are two or more.
- `y`: centre of the block, 0 top to 1 bottom, or `"head"` to sit above the speaker automatically. `x`: `left`, `center`, `right` or 0-1.
- `size`: `xl` (numbers and very short words), `l`, `m`, `s`.
- `depth: true`: behind the speaker (`talk` only).
- `out`: when it leaves; default is the end of the scene. Always set it when a second caption uses the same spot.
- `anim` for hero: `rise`, `letters`, `slam`, `count` (any number, in any script), `wipe`, `slide`, `none`. For lead and tail: `drift`, `rise`.
- `gap: 40` adds space between lead and hero, for tall marks at sizes over 200.
- `tone: "alert"` makes the hero red. `sfx: "none"` mutes its tap.
- `moveTo: {"at": 34.95, "y": 0.42, "dropLead": true}` glides the caption to a new height.

## Elements (any scene)
```json
{"type": "pill", "at": 2.0, "text": "wrong", "tone": "red", "x": 0.22, "y": 0.112}
{"type": "tag", "at": 15.5, "lines": [["low", 15.6], ["tuition fee", 15.9]], "x": 0.5}
{"type": "image", "at": 3.0, "src": "logo.png", "x": 0.5, "y": 0.5, "w": 0.35}
```
Pill tones: `red`, `lime`, `ink2` (black). A tag shrinks to fit above the head; set `scale` or `depth: true` to override. All take `out`.

## Scenes

**talk** - the speaker, in sync. `zoom: [1, 1.12]`, `focus: [x, y]` (zoom centre), `punch: [t, ...]` (snap zooms on key words), `sourceAt` (use footage from another time), `scrim: false`, `matte: false`, `freezeAt: t` (hold that frame to the end of the scene while the sound continues; good for landing the last word).

**photo** - full-screen b-roll. `src` (image or video), `fx: "rain" | "dust"`, `zoom: [1.12, 1.02]`, `grade: false` for no darkening, `from` (start second of a clip).

**plain** - mint background for text only. Add `"band": {}` for the stripe, but keep text off the stripe: they share a hue.

**grid** - exactly four options and a verdict.
```json
{"type": "grid", "start": 1.75, "end": 3.6, "images": ["a.jpg","b.jpg","c.jpg","d.jpg"], "pick": 3, "verdict": "reject", "verdictAt": 3.0, "labels": ["A","B","C","D"]}
```
`pick` counts from 0. `verdict`: `reject` (red X) or `accept` (check). Leave 0.5 s after `verdictAt`.

**props** - objects pop in, get named, turn to dust.
```json
{"type": "props", "start": 10.1, "end": 14.4, "items": [
  {"src": "prop:hourglass", "at": 11.0, "label": "time"},
  {"src": "cash.png", "at": 12.0, "label": {"text": "money", "at": 12.05}},
  {"src": "prop:gradcap", "at": 12.8, "label": "future", "out": 14.1, "exit": "dust"}]}
```
Each item goes when the next arrives. `enter`: `pop`, `slide`, `rise`, `drop`, `spin`. `exit`: `dust`, `fly`, `zoom` or `none`. `size` (share of width, 0.62), `y` (0.5), `labelY`, `band: false`.

**map** - routes from one country to another. `from`, `to` (English names; `to` can be a list), `fly` (seconds), `y` (where the destination settles, 0.34), `routes` (7). Put the caption at y 0.72.

**phone** - scrolling social feed with reactions. `posts: [{"name", "image", "avatar", "time"}]`: 2-4 posts, stops on the last. `app` (header text), `reactAt`, `likeAt`, `reactions: false`.

**blueprint** - a line drawing sweeps in, then a scan makes it real. `src` (transparent cut-out or `prop:`), `drawAt`, `scanAt`, `y` (0.6), `size`. Optional `person: {"src", "at", "h", "x", "bottom"}` pops up in front.

**cta** - a post card, then a second option on a slanted panel.
```json
{"type": "cta", "start": 33.2, "end": 36.8, "post": {"name": "Your Page", "image": "a.jpg"}, "press": "comment", "pressAt": 33.9, "splitAt": 34.95, "icon": "whatsapp.png",
 "captions": [
  {"at": 33.5, "y": 0.715, "lead": "then", "hero": "comment", "moveTo": {"at": 34.95, "y": 0.42, "dropLead": true}},
  {"at": 35.1, "y": 0.79, "lead": "or", "hero": "message", "tail": "our inbox"}]}
```
Leave out `splitAt` for a single action. Without `icon` a neutral chat bubble is drawn.
