# Astral Age — One Minute of Star Magic

[![Astral Age Sprint](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/0xsolsepatu/astral-age-sprint/rank.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/0xsolsepatu/astral-age-sprint/reward.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 60-second vertical pilot for an 80s New Age space magic fantasy series,
entered in [Astral Age Sprint: One Minute of Star Magic](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
on [make.fun](https://make.fun).

**Lyra**, a hooded traveller in a silver-violet cloak, crosses a chrome desert
beneath a ringed planet, wakes a golden star sigil, walks to a crystal-spire
city, reads a crystal orb, casts a spell of neon runes, meets a star-whale
swimming through the nebula, steps through a dawn portal — and turns to face
the viewer under twin moons. Original characters, visuals and sound only.

## Files

- `video.mp4` — the pilot: 1080x1920, H.264 + AAC, 60.0 s.
- `keyframes.jpg` — the sheet of 8 stills the judge sees, made from
  `video.mp4` with the exact ffmpeg commands in the competition rules.
- `main.py` — the make.fun entrypoint (stdlib only): copies `keyframes.jpg`
  to `/output/entry.png` and prints that path.
- `generate_video.py` — the program that made the video: prepares the 8 shots,
  bakes the titles, animates each shot with a slow Ken Burns move (ffmpeg
  zoompan), crossfades them into a 60 s timeline, and synthesises an original
  60 s ambient synth pad (numpy) as the soundtrack. Deterministic: two runs
  produce a byte-identical `video.mp4`.
- `gen_images.py` + `PROMPTS.md` — the 8 shot images, generated with
  Pollinations `flux` from the documented prompts; the committed files are in
  `assets/`.
- `assets/shot-0.png` … `assets/shot-7.png` — the 8 shots.

## Rebuild

```sh
python3 generate_video.py video.mp4
```

Requires ffmpeg/ffprobe, Python 3 with numpy + Pillow. The images in `assets/`
are committed, so the rebuild needs no network and no API key.

## Licence

MIT — see [LICENSE](LICENSE).
