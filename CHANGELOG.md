# Changelog

## 1.4.0

Two glowing styles.

- New style: `verdant`, with glowing green type, deep green footage and pale explainer scenes
- New style: `ember`, with amber for the problem and green for the answer
- New full-screen scene, `stage`, with animated pictures: clock, calendar, crowd, chart, staircase, maze, door, sunrise, icon tiles, sliders, buttons and more
- New transitions: `bloom`, `sweep`, `ignite`, `ghost` and `dive`
- `--style auto` can now pick either style from the footage and topic
- Objects and pictures are no longer added to a sentence that says something does not happen
- Speaker cut-outs on graphic scenes always reach the edges of the frame

## 1.3.0

A modern sound library.

- 61 new sound effects: whooshes, swishes, risers, pops, clicks, booms, bass drops, chimes, typing, camera, cash register, glass, paper and more. All are original and free to use in commercial videos
- The editor picks the best sound for each moment by name, measured timing and loudness, and the style of the reel
- Emphasised words such as money, photo, comment and wrong can get a sound that shows them, in English and Bangla
- `sounds.py add FOLDER` makes the editor use your own sound pack first
- Sounds that would crowd each other are left out
- New `sounds` setting in the plan. Use `"classic"` for the effects from earlier versions

## 1.2.0

A sixth style.

- New style: `aqua`, with a cool teal room, bold white captions that rise in softly, and airy white scenes
- New full-screen scenes: `clean` (label, big line, counting number or picture card) and `scenic` (garden and window sets)
- New graphics: camera brackets, words on the wall behind the speaker, line graph and map cards, small picture cards, flying papers and a hand cursor
- New transitions: `over`, `dots`, `mosaic` and `shrink`
- `present.py` puts a finished reel inside a presentation frame with its own moving timeline
- `--style auto` can choose `aqua` for courses, schools and services
- When the browser keeps failing to capture a frame, the render reopens it and carries on instead of stopping
- Render workers are now counted by the memory Windows lets programs reserve, and a part that fails is made again on its own

## 1.1.1

Windows support and steadier rendering.

- Works on Windows without WSL, including folders with names in Bangla and other scripts
- Works with FFmpeg 8, which used to stop at the final sound mix with a `JSONDecodeError`
- Tries again when the browser fails to capture a frame, instead of stopping the render
- Cuts the speaker out of two scenes at a time on computers with enough cores and memory
- Starts fewer render workers when memory is low

## 1.1.0

Four new styles.

- New styles: `neon`, `glow`, `canvas` and `studio`, next to the original `kinetic`
- `--style auto` picks one from the footage and topic
- New graphics: glass panels, list bars, sound waves, orbiting lights, travelling worlds and numbered studio scenes
- 9 more 3D props (38 in total), 18 more sound effects (32 in total) and a two-part music bed for each new style
- 7 more bundled font families
- Speech recognition gets a second check for missed words at the end of English videos

## 1.0.0

First public release.

- One command from a talking video to a planned, reviewed and rendered reel
- Nine scene types, six transitions, 29 recolourable 3D props, 14 sound effects and two music beds
- Accent colour chosen from the footage, topic or logo
- Bangla and English fonts bundled, other scripts downloaded when needed
