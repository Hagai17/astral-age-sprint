# Astral Age Sprint — One Minute of Star Magic

[![make.fun bounty](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/Hagai17/astral-age-sprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/Hagai17/astral-age-sprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 40-second vertical pilot for an original 80s New Age space-magic fantasy
series. A hooded traveller with a crystal staff and a magenta scarf opens
before a glowing sigil portal, then journeys past a chrome pyramid on a
synthwave grid, sails a river of stars, stands on floating crystal islands
under a ringed moon, casts a great spell circle, crosses a bridge of light,
rides a cosmic whale of stars, and returns at nebula sunrise as the title
comes back: **ASTRAL AGE — the journey begins**.

Everything is original and procedural: every visual is drawn in code
(airbrushed nebula gradients, sigils, chrome geometry, crystals, the
traveller silhouette) and the synth pad + bell arpeggio soundtrack is
synthesised in code. No borrowed art, music, logos or characters.

## Files

- `video.mp4` — the video (720×1280, 40 s, H.264 + AAC).
- `keyframes.jpg` — the 8-still sheet made from `video.mp4` with the
  competition's exact ffmpeg commands.
- `make_video.py` — the program that made the video (PIL + numpy + ffmpeg).
- `main.py` — copies `keyframes.jpg` to `$MAKEFUN_OUTPUT_DIR/entry.png`
  (default `/output`) and prints the path.

## Rebuild

```sh
python3 make_video.py   # needs Pillow, numpy and ffmpeg; fixed seed
```

Then regenerate `keyframes.jpg` from `video.mp4` with the ffmpeg tile
commands in the competition rules.
