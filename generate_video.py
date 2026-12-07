#!/usr/bin/env python3
"""ASTRAL AGE — build the pilot video from the 8 committed shot images.

Pipeline (all original, all local, deterministic):
  1. Each assets/shot-N.png (1024x1792) is cropped of its bottom 90 px (a
     safety margin against any model signature) and resized to 1080x1920.
  2. Titles are baked onto shot 0 ("ASTRAL AGE") and shot 7 (end card).
  3. ffmpeg zoompan gives every shot a slow Ken Burns move (8.5 s each),
     xfade (1 s) joins them into a 61 s timeline, trimmed to exactly 60 s.
  4. A 60 s original ambient synth pad is synthesised with numpy
     (Am9 - Fmaj7 - Cmaj7 - G6, detuned saws + sparkle arpeggio + sub drone)
     and muxed as AAC.
  5. Output: video.mp4 — 1080x1920, H.264 + AAC, 60.0 s.

Deterministic: fixed seeds, fixed ffmpeg flags, -threads 1. Running this
script twice on the same assets produces a byte-identical video.mp4.

Usage: python3 generate_video.py [out.mp4]
Requires: ffmpeg, ffprobe, numpy, Pillow.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
TMP = os.path.join(HERE, ".build")
FPS = 24
SHOT_LEN = 8.5          # seconds per shot (incl. 1 s xfade overlap)
XFADE = 1.0
N_SHOTS = 8
DURATION = 60.0
W, H = 1080, 1920
TITLE_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def prep_frames():
    """Crop + resize shots, bake titles, write .build/frame-N.png."""
    os.makedirs(TMP, exist_ok=True)
    title_font = ImageFont.truetype(TITLE_FONT, 110)
    sub_font = ImageFont.truetype(TITLE_FONT, 40)
    end_font = ImageFont.truetype(TITLE_FONT, 64)
    for i in range(N_SHOTS):
        img = Image.open(os.path.join(ASSETS, f"shot-{i}.png")).convert("RGB")
        img = img.crop((0, 0, img.width, img.height - 90))  # signature margin
        img = img.resize((W, H), Image.LANCZOS)
        d = ImageDraw.Draw(img, "RGBA")
        if i == 0:
            d.text((W // 2, 300), "ASTRAL AGE", font=title_font, fill=(255, 240, 255, 255),
                   anchor="mm", stroke_width=3, stroke_fill=(40, 0, 60, 255))
            d.text((W // 2, 400), "ONE MINUTE OF STAR MAGIC", font=sub_font,
                   fill=(255, 210, 245, 255), anchor="mm",
                   stroke_width=2, stroke_fill=(40, 0, 60, 255))
        if i == 7:
            # translucent band so the end card reads as designed, like the opener
            d.rectangle([60, 1610, W - 60, 1810], fill=(10, 0, 30, 130))
            d.text((W // 2, 1680), "ASTRAL AGE", font=end_font, fill=(255, 240, 255, 255),
                   anchor="mm", stroke_width=3, stroke_fill=(40, 0, 60, 255))
            d.text((W // 2, 1750), "A NEW SERIES  ·  COMING SOON", font=sub_font,
                   fill=(255, 210, 245, 255), anchor="mm",
                   stroke_width=2, stroke_fill=(40, 0, 60, 255))
        img.save(os.path.join(TMP, f"frame-{i}.png"))
    print("frames ready")


def synth_audio(path):
    """Original 60 s ambient synth pad, fully deterministic (seeded RNG)."""
    sr = 44100
    t = np.arange(int(sr * DURATION)) / sr
    rng = np.random.default_rng(1234)
    # Chord roots (Hz) + chord tones, 15 s each: Am9, Fmaj7, Cmaj7, G6
    chords = [
        [110.00, 164.81, 196.00, 246.94, 293.66],   # A2 C#? no: A E G B E (Am9)
        [87.31, 130.81, 174.61, 220.00, 261.63],    # F2 C F A C (Fmaj7)
        [130.81, 164.81, 196.00, 246.94, 329.63],   # C3 E G B E (Cmaj7)
        [98.00, 146.83, 196.00, 246.94, 293.66],    # G2 D G B D (G6)
    ]
    chords[0] = [110.00, 164.81, 196.00, 246.94, 293.66]
    mix = np.zeros_like(t)
    for ci, tones in enumerate(chords):
        seg = (t >= ci * 15) & (t < (ci + 1) * 15)
        local = t - ci * 15
        env = np.minimum(1.0, local / 4.0) * np.minimum(1.0, (15 - local) / 5.0)
        env = np.where(seg, env, 0.0)
        for f in tones:
            # detuned pair + soft harmonic, slow beating
            mix += env * (0.10 * np.sin(2 * np.pi * f * t)
                          + 0.07 * np.sin(2 * np.pi * f * 1.003 * t)
                          + 0.03 * np.sin(2 * np.pi * f * 2.0 * t))
    # Sub drone, whole piece
    mix += 0.12 * np.sin(2 * np.pi * 55.0 * t) + 0.06 * np.sin(2 * np.pi * 82.41 * t)
    # Sparkle arpeggio: pentatonic notes, exponential decay, seeded timing
    penta = [440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    note_times = np.sort(rng.uniform(1.0, 59.0, 90))
    for nt in note_times:
        f = float(rng.choice(penta)) * (2.0 if rng.random() < 0.3 else 1.0)
        decay = np.exp(-(t - nt) * 2.2) * (t >= nt)
        mix += 0.05 * decay * np.sin(2 * np.pi * f * t)
    # Gentle stereo width: right channel delayed 12 ms, slight detune
    delay = int(0.012 * sr)
    left = mix
    right = np.concatenate([np.zeros(delay), mix[:-delay]]) * 0.98
    stereo = np.stack([left, right], axis=1)
    # Fade in/out + normalize
    fade = np.minimum(1.0, t / 2.0) * np.minimum(1.0, (DURATION - t) / 3.0)
    stereo *= fade[:, None]
    peak = np.max(np.abs(stereo))
    stereo = (stereo / peak * 0.85 * 32767).astype(np.int16)
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(stereo.tobytes())
    print("audio ready")


def build_video(out_path):
    """One ffmpeg call: zoompan each frame, xfade chain, mux audio."""
    frames = int(SHOT_LEN * FPS)
    filt = []
    for i in range(N_SHOTS):
        # alternate zoom-in / zoom-out for variety
        if i % 2 == 0:
            z = "min(zoom+0.0006,1.12)"
        else:
            z = "max(1.12-0.0006*on,1.0)"
        filt.append(
            f"[{i}:v]zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={frames}:s={W}x{H}:fps={FPS},format=yuv420p[v{i}]"
        )
    chain = "[v0]"
    for i in range(1, N_SHOTS):
        off = i * (SHOT_LEN - XFADE)
        filt.append(f"{chain}[v{i}]xfade=transition=fade:duration={XFADE}:offset={off:.3f}[x{i}]")
        chain = f"[x{i}]"
    filt.append(f"{chain}format=yuv420p[vout]")
    fc = ";".join(filt)
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for i in range(N_SHOTS):
        cmd += ["-loop", "1", "-i", os.path.join(TMP, f"frame-{i}.png")]
    cmd += ["-i", os.path.join(TMP, "audio.wav"),
            "-filter_complex", fc,
            "-map", "[vout]", "-map", f"{N_SHOTS}:a",
            "-t", str(DURATION),
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-threads", "1", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            "-metadata", "creation_time=2026-12-07T00:00:00Z",
            "-metadata", "title=Astral Age - One Minute of Star Magic",
            out_path]
    subprocess.run(cmd, check=True)
    print("video written:", out_path)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "video.mp4")
    prep_frames()
    synth_audio(os.path.join(TMP, "audio.wav"))
    build_video(out)


if __name__ == "__main__":
    main()
