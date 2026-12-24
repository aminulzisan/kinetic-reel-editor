# For any AI agent

This folder is a complete video editing skill. Read `SKILL.md` now and follow it: it is written for any agent that can run shell commands and look at images. `SKILL` in that file means this folder.

You need: Python 3.9+, ffmpeg, about 1 GB free, and internet access to PyPI and GitHub for the first run. If you cannot run code, say so plainly. Do not pretend to have edited a video.

Quick start: `bash scripts/setup.sh`, then `python3 scripts/reel.py VIDEO --lang CODE --style auto --out job`, improve `job/plan.json`, then `python3 scripts/render.py job/plan.json job/final.mp4`.
