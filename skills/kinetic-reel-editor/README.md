# Kinetic Reel Editor

Turns a talking video into a finished reel: big captions on the voice, text behind the speaker, 3D objects, maps, glow transitions, sound effects and music. The AI picks the style, colours, words, scenes and animations for each video.

Eight styles: **kinetic** (gradient words, 3D props), **neon** (dark, glowing blue, glass), **glow** (lit yellow vlog), **canvas** (flat motion-graphics world), **studio** (orange italics, white studio), **aqua** (cool teal, bold white captions, airy white scenes), **verdant** (glowing green, pale explainer scenes), **ember** (amber for the problem, green for the answer). Say "edit this in the neon style", or let it choose.

## Use it with Claude
Add the `.skill` file to your skills, then send a video and say "edit this". Claude needs code execution with network access turned on.

## Use it with another agent (Codex, Gemini CLI, Cursor and similar)
Unzip it into your project and say: "Read AGENTS.md in the kinetic-reel-editor folder and edit my video.mp4". The agent must be able to run commands on a computer with internet access. A chat that cannot run code, or whose sandbox has no internet, cannot use it.

## Use it without any AI
```
bash scripts/setup.sh
python3 scripts/reel.py video.mp4 --lang en --style auto --render --out job
```
You get an automatic cut in `job/final.mp4`. It is good; an AI or a person improving the plan makes it better, mostly by fixing misheard words.

## Sound effects
61 modern sounds are included, and the editor picks the best one for each moment. To use your own sound pack as well, run this once:
```
python3 scripts/sounds.py add path/to/folder
```
Your sounds are used first. Name the files after what they are, such as `Soft Air Whoosh.mp3`. Check that the pack's licence allows your use, and don't share its files.

Works on Linux, macOS and Windows. On Windows, run the commands in Git Bash, and type `python` if `python3` is not found. See `assets/LICENSES.md` for licences. You are responsible for having the rights to the videos, photos and music you put in.
