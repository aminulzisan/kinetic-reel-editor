---
name: kinetic-reel-editor
description: Turns any talking video into a finished kinetic-typography reel, making every creative choice itself - accent colours picked from the footage, topic or logo, the words worth showing, a scene, prop, animation and transition for each phrase, matched sound effects and music. Big gradient captions land on the voice, headlines tuck behind the speaker, objects pop in and turn to dust, maps fly, glow and light-leak transitions. Use it whenever a user gives a video and wants it edited, captioned, made viral, or turned into a reel, Short, TikTok or ad, or says "edit this", "same style", "eta edit kore dao" - in Bangla, English, Hindi or any language, even if they give no instructions at all.
---

# Kinetic Reel Editor

Give it a talking video and it returns a finished vertical reel. The look (type, motion, sound) is fixed and measured; the choices (colour, words, scenes, animations) are made fresh for each video. Scripts produce a strong first cut. You are the editor who makes it great.

`SKILL` below is this folder. Work in your own directory and never write inside `SKILL`.

## Workflow

**1. Setup**, once per machine: `bash SKILL/scripts/setup.sh`

**2. First cut**
```
python3 SKILL/scripts/reel.py video.mp4 --lang bn --out job
```
This transcribes, studies the footage, picks the colour, directs the edit, reviews it and makes a contact sheet. Pass whatever the user gave you: `--logo logo.png` (brand colour wins over everything), `--photos folder`, `--topic "..."`, `--script script.txt` (exact words), `--srt captions.srt` (skips speech recognition), `--tighten` (cuts dead air), `--size 1920x1080`, `--home Bangladesh` (where map routes start).

`--lang` is the language actually spoken. Bangla full of English words is still `bn`. `auto` guesses, and mixed speech can fool it, so if the transcript reads like nonsense, run again with the right code.

**3. Fix the words first.** Read `job/words.txt` against the meaning. Recognition always gets some wrong, and a misspelled headline is the worst mistake a reel can have. Put corrections in `job/fix.txt`, one `wrong=right` per line, then
```
python3 SKILL/scripts/direct.py job/analysis.json --out job/plan.json --fix job/fix.txt
```
Ask the user only when a name, price or number is truly unclear.

**4. Direct.** Look at `job/sheet.jpg`, read the scene list, then edit `job/plan.json`. This is where the quality comes from. For each scene ask: is this the word they must remember? Does the picture mean the same thing as the sentence? Is there a better idea? Read `references/director.md` before your first edit and `references/plan-format.md` for every option.

**5. Review** until there are no FIX lines and the score is 90 or more:
```
python3 SKILL/scripts/review.py job/plan.json --analysis job/analysis.json
python3 SKILL/scripts/render.py job/plan.json job/sheet.jpg --stills 0.8,2.6,5.1
```
The score measures pace and timing, not taste. Look at the stills yourself, and clear every `WARNING` from the renderer: they catch covered faces, hidden words and text off the frame.

**6. Render**, then check a few frames of the finished file and that it has sound:
```
python3 SKILL/scripts/render.py job/plan.json job/final.mp4
```
About 4 minutes per minute of video on two cores. If commands time out, run it in the background, or render `--range 0-15`, `15-30` and so on.

Tell the user the colour you chose and why, what you corrected, and anything you had to guess.

## Rules that make it look right

1. **The voice drives everything.** Hero words appear when they are spoken, up to 0.1 s early, never late.
2. **1-3 big words per caption**: the ones to remember. Little words go small in `lead` and `tail`. Never caption everything.
3. **New picture every 1.5-4 seconds**, about half speaker, half graphics. Leave one or two shots without text.
4. **Pictures match meaning**, and negatives look negative: red, dust, slam.
5. **Special animations stay special.** `rise` is the default; use `letters`, `slam`, `wipe` or `count` on about one headline in three.
6. **Sound is automatic.** Every word, object and transition already has its effect.

## Colour

`reel.py` separates the speaker from the background, reads the hues in both, and scores ten accents on contrast with the shot, distance from the speaker's clothes, and fit with the topic. The full theme is built from the winner, including props, maps and transitions. The choice and reasons are printed and saved in the plan.

To judge by eye: `python3 SKILL/scripts/palette.py video.mp4 --analysis job/analysis.json --preview colours.jpg` shows the top three on real frames. Change `theme.accent` to any name (red orange gold lime green teal cyan blue violet magenta pink) or a hex value. `"mode": "dark"` gives dark graphic scenes; it is chosen automatically for very dark footage.

If the user asks for the original look, use `"accent": "green"`.

## Pictures

Works with none. Ask for photos only when the video is about something specific the user must supply. 29 recolourable 3D props are bundled (`prop:name`): bell books briefcase bulb calendar calendar2026 calendar2027 cash chart chartdown chat clock coins globe gradcap headset hourglass house laptop lock magnifier mic passport plane rocket shield shop target trophy.

`python3 SKILL/scripts/cutout.py photo.jpg item.png` turns a product photo into a prop. If an image generation tool is connected, use it for realistic b-roll. Never present an invented picture as the user's real product, customer or place.

## If something fails

- *Could not download*: the machine blocks GitHub. Without the speech model, use `--srt` or word times from the user. Without the cut-out model the edit still works, with headlines in front of the speaker.
- *No room above the head*: give that clip `"fit": 0.82` and `"headTop"` from the analysis (landscape footage), or put the caption at `"y": 0.75`.
- *Source damage* (fades, flicker) is listed in `analysis.json` under `damage`; the director already hides it.
- *No speech at all*: write the plan by hand, timed to the action in the footage.
