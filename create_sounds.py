import math
import os
import random
import struct
import wave

SAMPLE_RATE = 44100
OUT_DIR = os.path.join("assets", "duck_hunt", "sounds")
os.makedirs(OUT_DIR, exist_ok=True)


def save_wav(filename, samples):
    path = os.path.join(OUT_DIR, filename)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            clamped = max(-0.95, min(0.95, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def make_shot():
    """Tok patlamalı ve yankılı av tüfeği sesi."""
    dur = 0.40
    n = int(SAMPLE_RATE * dur)
    samples = []
    lp = 0.0
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        # Başlangıçta keskin, kuyrukta boğuklaşan gürültü filtresi
        alpha = max(0.06, 0.75 * math.exp(-t * 10.0))
        noise = random.uniform(-1.0, 1.0)
        lp += alpha * (noise - lp)
        noise_env = math.exp(-t * 9.5)

        # Bas darbe (150 Hz -> 38 Hz)
        freq = 38.0 + 112.0 * math.exp(-t * 28.0)
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        thump = math.sin(phase) * math.exp(-t * 16.0) * 0.75

        samples.append(lp * noise_env * 0.95 + thump)
    save_wav("shot.wav", samples)


def make_hit():
    """İsabet puan sesi (temiz çift nota)."""
    notes = [(880.0, 0.09), (1318.5, 0.18)]
    samples = []
    for freq, dur in notes:
        n = int(SAMPLE_RATE * dur)
        for i in range(n):
            t = i / SAMPLE_RATE
            env = min(1.0, t / 0.008) * math.exp(-t * 14.0)
            s = (math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(4 * math.pi * freq * t)) * env * 0.65
            samples.append(s)
    save_wav("hit.wav", samples)


def make_golden_hit():
    """Altın ördek (+250) parlak bonus sesi."""
    notes = [(1046.5, 0.08), (1318.5, 0.08), (1568.0, 0.09), (2093.0, 0.22)]
    samples = []
    for freq, dur in notes:
        n = int(SAMPLE_RATE * dur)
        for i in range(n):
            t = i / SAMPLE_RATE
            env = min(1.0, t / 0.006) * math.exp(-t * 11.0)
            s = (math.sin(2 * math.pi * freq * t) + 0.35 * math.sin(4 * math.pi * freq * t)) * env * 0.6
            samples.append(s)
    save_wav("golden_hit.wav", samples)


def make_quack():
    """Ördek çıkarken duyulan kısa vak sesi."""
    dur = 0.22
    n = int(SAMPLE_RATE * dur)
    samples = []
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 330.0 - 95.0 * (t / dur) + 18.0 * math.sin(2 * math.pi * 24 * t)
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        # Nazal tını için zengin harmonikler
        raw = (
            0.50 * math.sin(phase)
            + 0.35 * math.sin(2 * phase)
            + 0.25 * math.sin(3 * phase)
            + 0.15 * math.sin(4 * phase)
        )
        env = min(1.0, t / 0.015) * math.exp(-t * 11.0)
        samples.append(raw * env * 0.55)
    save_wav("quack.wav", samples)


def make_miss():
    """Iska anında yumuşak boğuk tık sesi."""
    dur = 0.15
    n = int(SAMPLE_RATE * dur)
    samples = []
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 160.0 - 70.0 * (t / dur)
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = math.exp(-t * 22.0)
        samples.append(math.sin(phase) * env * 0.45)
    save_wav("miss.wav", samples)


def make_escape():
    """Ördek yukarıdan kaçtığında uyarı sesi."""
    dur = 0.32
    n = int(SAMPLE_RATE * dur)
    samples = []
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 540.0 - 240.0 * (t / dur)
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = min(1.0, t / 0.01) * math.exp(-t * 6.5)
        samples.append(math.sin(phase) * env * 0.5)
    save_wav("escape.wav", samples)


def make_gameover():
    """Seans bitiminde sakin tamamlama melodisi."""
    notes = [(392.0, 0.16), (523.25, 0.16), (659.25, 0.35)]
    samples = []
    for freq, dur in notes:
        n = int(SAMPLE_RATE * dur)
        for i in range(n):
            t = i / SAMPLE_RATE
            env = min(1.0, t / 0.015) * math.exp(-t * 5.5)
            s = (math.sin(2 * math.pi * freq * t) + 0.2 * math.sin(2 * math.pi * freq * 2 * t)) * env * 0.55
            samples.append(s)
    save_wav("gameover.wav", samples)


if __name__ == "__main__":
    make_shot()
    make_hit()
    make_golden_hit()
    make_quack()
    make_miss()
    make_escape()
    make_gameover()
    print("7 ses efekti basariyla olusturuldu ->", OUT_DIR)