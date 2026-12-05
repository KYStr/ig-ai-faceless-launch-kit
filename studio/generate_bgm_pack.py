#!/usr/bin/env python3
"""
AgentKystr Studio — Zero-GPU Programmatic BGM Generator (Pure Python + FFmpeg Mastering)
Generates 3 distinct, loopable, 100% copyright-free dark-tech / lo-fi / minimal-electro
background music tracks into `assets/bgm/`.

Tracks:
  01_silicon_pulse.mp3   (116 BPM) — Dark tech pulse + muted synth arp + soft kick/hat (AI News Dispatch)
  02_midnight_focus.mp3  ( 92 BPM) — Warm lo-fi minor-9th electric piano pads + gentle groove (Field Notes / Guides)
  03_cyber_minimal.mp3   (122 BPM) — Sleek minimal electro bassline + crisp percussion (Tool Demos / GlossQuote)
"""

import array
import math
import random
import subprocess
import tempfile
import wave
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BGM_DIR = BASE_DIR / "assets" / "bgm"
SR = 44100


def midi_to_hz(note: float) -> float:
    return 440.0 * (2.0 ** ((note - 69.0) / 12.0))


def write_and_master(samples_l: list[float], samples_r: list[float], out_mp3: Path, eq_filter: str) -> None:
    peak = max(max(abs(x) for x in samples_l), max(abs(x) for x in samples_r), 1e-6)
    scale = 0.88 / peak
    pcm = array.array("h")
    for l, r in zip(samples_l, samples_r):
        pcm.append(max(-32767, min(32767, int(l * scale * 32767))))
        pcm.append(max(-32767, min(32767, int(r * scale * 32767))))

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = Path(tf.name)
    try:
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())

        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(wav_path),
            "-af", f"{eq_filter},loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(out_mp3),
        ], check=True)
    finally:
        wav_path.unlink(missing_ok=True)
    print(f"Generated {out_mp3.name} ({out_mp3.stat().st_size // 1024} KB)")


def synth_silicon_pulse(duration: float = 33.10) -> tuple[list[float], list[float]]:
    """116 BPM dark tech pulse (A minor: Am9 -> Fmaj7 -> Dm9 -> Em7)."""
    n = int(SR * duration)
    L = [0.0] * n
    R = [0.0] * n
    bpm = 116.0
    beat = 60.0 / bpm
    step = beat / 4.0  # 16th note
    rng = random.Random(42)

    chords = [
        [45, 52, 55, 59, 64],  # Am9
        [41, 48, 52, 57, 60],  # Fmaj7
        [38, 45, 50, 53, 60],  # Dm9
        [40, 47, 50, 55, 59],  # Em7
    ]
    arp_pattern = [0, 2, 3, 4, 2, 3, 1, 4]
    total_steps = int(duration / step)

    for s_idx in range(total_steps):
        t0 = s_idx * step
        start = int(t0 * SR)
        bar = (s_idx // 16) % len(chords)
        chord = chords[bar]

        # 1. Warm sub-bass pulse on steps 0, 6, 10, 14
        if s_idx % 16 in (0, 6, 10, 14):
            hz = midi_to_hz(chord[0] - 12)
            dur = int(step * 3.5 * SR)
            for i in range(min(dur, n - start)):
                ti = i / SR
                env = min(1.0, ti / 0.012) * math.exp(-ti * 4.2)
                val = (0.7 * math.sin(2 * math.pi * hz * ti) + 0.25 * math.sin(4 * math.pi * hz * ti)) * env * 0.42
                L[start + i] += val
                R[start + i] += val

        # 2. Plucky dark tech synth arpeggio on every 8th note
        if s_idx % 2 == 0:
            note = chord[arp_pattern[(s_idx // 2) % len(arp_pattern)]] + 12
            hz = midi_to_hz(note)
            dur = int(step * 2.4 * SR)
            pan = 0.5 + 0.28 * math.sin(s_idx * 0.7)
            for i in range(min(dur, n - start)):
                ti = i / SR
                env = min(1.0, ti / 0.008) * math.exp(-ti * 7.5)
                # Soft filtered saw-like additive harmonics
                sig = (
                    math.sin(2 * math.pi * hz * ti)
                    + 0.35 * math.sin(4 * math.pi * hz * ti) * math.exp(-ti * 8)
                    + 0.15 * math.sin(6 * math.pi * hz * ti) * math.exp(-ti * 12)
                ) * env * 0.16
                L[start + i] += sig * (1.0 - pan * 0.4)
                R[start + i] += sig * (0.6 + pan * 0.4)

        # 3. Soft deep kick on 0, 4, 8, 12
        if s_idx % 4 == 0:
            dur = int(0.18 * SR)
            for i in range(min(dur, n - start)):
                ti = i / SR
                f_inst = 46.0 + 95.0 * math.exp(-ti * 32.0)
                env = math.exp(-ti * 16.0)
                val = math.sin(2 * math.pi * f_inst * ti) * env * 0.48
                L[start + i] += val
                R[start + i] += val

        # 4. Crisp minimal hi-hat on off-beats
        if s_idx % 2 == 1:
            dur = int(0.045 * SR)
            accent = 0.11 if s_idx % 4 == 3 else 0.06
            for i in range(min(dur, n - start)):
                ti = i / SR
                env = math.exp(-ti * 65.0)
                val = (rng.uniform(-1, 1) - rng.uniform(-1, 1)) * env * accent
                L[start + i] += val * 0.85
                R[start + i] += val * 1.15

    return L, R


def synth_midnight_focus(duration: float = 31.30) -> tuple[list[float], list[float]]:
    """92 BPM warm lo-fi Rhodes pad + mellow beat (C minor / Eb major)."""
    n = int(SR * duration)
    L = [0.0] * n
    R = [0.0] * n
    bpm = 92.0
    beat = 60.0 / bpm
    bar_sec = beat * 4.0
    rng = random.Random(108)

    chords = [
        [48, 55, 58, 62, 63],  # Cm9
        [44, 51, 55, 58, 60],  # Abmaj9
        [41, 48, 51, 55, 58],  # Fm9
        [43, 50, 53, 55, 58],  # Gm7
    ]
    num_bars = int(duration / bar_sec)

    for b_idx in range(num_bars):
        t0 = b_idx * bar_sec
        start = int(t0 * SR)
        chord = chords[b_idx % len(chords)]
        dur = int(bar_sec * SR)

        # Warm stereo Rhodes chord pad
        for ni, note in enumerate(chord):
            hz_l = midi_to_hz(note)
            hz_r = midi_to_hz(note + 0.04)  # gentle stereo chorus detune
            amp = 0.12 if ni == 0 else 0.085
            for i in range(min(dur, n - start)):
                ti = i / SR
                attack = min(1.0, ti / 0.18)
                release = min(1.0, max(0.0, (bar_sec - ti) / 0.25))
                trem = 0.88 + 0.12 * math.sin(2 * math.pi * 3.1 * ti)
                env = attack * release * trem * amp
                L[start + i] += (math.sin(2 * math.pi * hz_l * ti) + 0.18 * math.sin(4 * math.pi * hz_l * ti)) * env
                R[start + i] += (math.sin(2 * math.pi * hz_r * ti) + 0.18 * math.sin(4 * math.pi * hz_r * ti)) * env

        # Soft lo-fi kick on beat 1 & 2.5, soft rim/snare on beat 2 & 4
        for off_b, kind in [(0.0, "k"), (1.0, "s"), (2.5, "k"), (3.0, "s")]:
            st = int((t0 + off_b * beat) * SR)
            if kind == "k":
                for i in range(min(int(0.2 * SR), n - st)):
                    ti = i / SR
                    val = math.sin(2 * math.pi * (42 + 65 * math.exp(-ti * 26)) * ti) * math.exp(-ti * 14) * 0.36
                    L[st + i] += val
                    R[st + i] += val
            else:
                for i in range(min(int(0.09 * SR), n - st)):
                    ti = i / SR
                    val = (rng.uniform(-1, 1) * 0.12 + math.sin(2 * math.pi * 195 * ti) * 0.08) * math.exp(-ti * 32)
                    L[st + i] += val
                    R[st + i] += val

    return L, R


def synth_cyber_minimal(duration: float = 31.48) -> tuple[list[float], list[float]]:
    """122 BPM crisp minimal electro groove (F# minor — great for tool speedruns & GlossQuote)."""
    n = int(SR * duration)
    L = [0.0] * n
    R = [0.0] * n
    bpm = 122.0
    beat = 60.0 / bpm
    step = beat / 4.0
    rng = random.Random(77)

    bass_seq = [42, 42, 45, 42, 49, 47, 45, 42, 38, 38, 42, 38, 40, 40, 44, 47]
    total_steps = int(duration / step)

    for s_idx in range(total_steps):
        t0 = s_idx * step
        start = int(t0 * SR)
        m = s_idx % 16

        # Rolling minimal electro bass on alternating 16ths
        if m in (0, 2, 3, 6, 8, 10, 12, 14):
            hz = midi_to_hz(bass_seq[m] - 12)
            dur = int(step * 1.9 * SR)
            for i in range(min(dur, n - start)):
                ti = i / SR
                env = min(1.0, ti / 0.006) * math.exp(-ti * 9.5)
                sig = (0.75 * math.sin(2 * math.pi * hz * ti) + 0.3 * math.sin(6 * math.pi * hz * ti) * math.exp(-ti * 14)) * env * 0.36
                L[start + i] += sig
                R[start + i] += sig

        # Tight four-on-the-floor kick
        if m % 4 == 0:
            for i in range(min(int(0.15 * SR), n - start)):
                ti = i / SR
                val = math.sin(2 * math.pi * (48 + 110 * math.exp(-ti * 38)) * ti) * math.exp(-ti * 19) * 0.45
                L[start + i] += val
                R[start + i] += val

        # Crisp off-beat open/closed hat + soft clap on 4 & 12
        if m % 4 == 2:
            for i in range(min(int(0.06 * SR), n - start)):
                ti = i / SR
                val = rng.uniform(-1, 1) * math.exp(-ti * 42) * 0.12
                L[start + i] += val * 1.1
                R[start + i] += val * 0.9
        if m in (4, 12):
            for i in range(min(int(0.08 * SR), n - start)):
                ti = i / SR
                val = rng.uniform(-1, 1) * math.exp(-ti * 36) * 0.14
                L[start + i] += val
                R[start + i] += val

    return L, R


def main() -> None:
    BGM_DIR.mkdir(parents=True, exist_ok=True)
    L1, R1 = synth_silicon_pulse()
    write_and_master(L1, R1, BGM_DIR / "01_silicon_pulse.mp3", "highpass=f=35,lowpass=f=8500,aecho=0.8:0.7:45:0.18")

    L2, R2 = synth_midnight_focus()
    write_and_master(L2, R2, BGM_DIR / "02_midnight_focus.mp3", "highpass=f=40,lowpass=f=6800,aecho=0.8:0.75:60:0.22")

    L3, R3 = synth_cyber_minimal()
    write_and_master(L3, R3, BGM_DIR / "03_cyber_minimal.mp3", "highpass=f=35,lowpass=f=9500,aecho=0.8:0.65:35:0.14")
    print("All 3 copyright-free BGM tracks ready in assets/bgm/")


if __name__ == "__main__":
    main()
