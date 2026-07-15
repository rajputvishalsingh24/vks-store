"""
generate_sounds.py
-------------------
Synthesizes two short celebration sound effects entirely offline using
numpy + the standard `wave` module (no internet / stock audio needed):

  1. happy_chime.wav  -> played on a single-product purchase (with balloons)
  2. cracker_burst.wav -> played on a bulk purchase (with on-screen crackers)

Run once (auto-invoked by app.py on first run if the files are missing).
"""

import os
import wave
import struct
import numpy as np

SOUND_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "sounds")
os.makedirs(SOUND_DIR, exist_ok=True)

RATE = 44100


def _write_wav(path, samples):
    samples = np.clip(samples, -1, 1)
    pcm = (samples * 32767).astype(np.int16)
    with wave.open(path, "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(pcm.tobytes())


def _tone(freq, duration, amp=0.5, fade=0.02):
    t = np.linspace(0, duration, int(RATE * duration), endpoint=False)
    wave_ = amp * np.sin(2 * np.pi * freq * t)
    fade_len = int(RATE * fade)
    if fade_len > 0 and fade_len * 2 < len(wave_):
        env = np.ones_like(wave_)
        env[:fade_len] = np.linspace(0, 1, fade_len)
        env[-fade_len:] = np.linspace(1, 0, fade_len)
        wave_ *= env
    return wave_


def make_happy_chime():
    # a cheerful ascending major arpeggio "ding-ding-ding-daa!"
    notes = [523.25, 659.25, 783.99, 1046.50]  # C5 E5 G5 C6
    durations = [0.14, 0.14, 0.14, 0.35]
    parts = []
    for f, d in zip(notes, durations):
        parts.append(_tone(f, d, amp=0.55))
        parts.append(np.zeros(int(RATE * 0.02)))
    audio = np.concatenate(parts)
    _write_wav(os.path.join(SOUND_DIR, "happy_chime.wav"), audio)


def make_cracker_burst():
    # layered firecracker "pops" (short noise bursts with sharp decay)
    # plus a couple of low booms, mimicking festive crackers/fireworks.
    rng = np.random.default_rng(7)
    total_dur = 1.6
    audio = np.zeros(int(RATE * total_dur))

    def add_pop(t_start, dur, amp, low=False):
        n = int(RATE * dur)
        idx0 = int(RATE * t_start)
        noise = rng.uniform(-1, 1, n)
        decay = np.exp(-np.linspace(0, 12 if not low else 6, n))
        seg = noise * decay * amp
        if low:
            # crude low-pass by averaging neighbors for a "boom" feel
            kernel = np.ones(25) / 25
            seg = np.convolve(seg, kernel, mode="same")
        end = min(idx0 + n, len(audio))
        audio[idx0:end] += seg[: end - idx0]

    pop_times = sorted(rng.uniform(0, 1.0, 9))
    for pt in pop_times:
        add_pop(pt, rng.uniform(0.05, 0.12), amp=rng.uniform(0.35, 0.7))
    add_pop(0.05, 0.5, amp=0.6, low=True)
    add_pop(0.75, 0.6, amp=0.55, low=True)

    _write_wav(os.path.join(SOUND_DIR, "cracker_burst.wav"), audio)


if __name__ == "__main__":
    make_happy_chime()
    make_cracker_burst()
    print("Generated happy_chime.wav and cracker_burst.wav")
