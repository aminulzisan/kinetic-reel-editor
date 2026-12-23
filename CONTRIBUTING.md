# Contributing

Bug reports, fixes, new props and new visual styles are welcome.

1. Fork the repo and make a branch.
2. The skill lives in `skills/kinetic-reel-editor/`. Its look is in `engine/`, its decisions are in `scripts/direct.py` and `scripts/palette.py`.
3. Check your change without a video:
   ```bash
   cd skills/kinetic-reel-editor
   bash scripts/setup.sh
   python3 scripts/render.py examples/style-test.json test.jpg --sheet 12
   ```
4. Open a pull request with a before and after frame if the look changes.

Only add fonts, sounds, images and videos you have the right to share, and list them in `THIRD_PARTY_NOTICES.md`. Contributions are accepted under the [MIT License](LICENSE).
