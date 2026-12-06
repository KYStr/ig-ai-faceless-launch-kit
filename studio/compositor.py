#!/usr/bin/env python3
"""
AgentKystr Studio — 2-Layer Broadcast Compositor (Reels 9:16 & Long-Form 16:9)
- Bottom Track (Optional): Real-world MP4 clips (L1 Browser Recording / L2 Pexels B-Roll / L5 AI Video)
- Top Track: Deterministic L4 HTML Motion Graphics (`window.setTime(t)`), opaque or transparent overlay
- Audio Track: Fish Drama 3 Voiceover + rotating `assets/bgm/*.mp3` with FFmpeg `sidechaincompress` auto-ducking
"""

import argparse
import hashlib
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
BGM_DIR = BASE_DIR / "assets" / "bgm"


def pick_bgm_track(seed: str) -> Path | None:
    if not BGM_DIR.exists():
        return None
    tracks = sorted(BGM_DIR.glob("*.mp3"))
    if not tracks:
        return None
    idx = int(hashlib.sha256(seed.encode("utf-8")).hexdigest(), 16) % len(tracks)
    return tracks[idx]


def build_background_reel(clips: list[Path], out_mp4: Path, width: int, height: int, duration: float, fps: int) -> Path:
    """Concatenate and crop/scale L1/L2/L5 real-world MP4 clips into a clean dark-scrimmed bottom track."""
    if not clips:
        raise ValueError("No background video clips provided.")

    per_clip = duration / len(clips)
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    filters = []
    for i, clip in enumerate(clips):
        cmd += ["-stream_loop", "-1", "-t", f"{per_clip:.2f}", "-i", str(clip)]
        filters.append(
            f"[{i}:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},fps={fps},eq=brightness=-0.18:contrast=1.08,format=yuv420p[v{i}]"
        )
    concat_in = "".join(f"[v{i}]" for i in range(len(clips)))
    filters.append(f"{concat_in}concat=n={len(clips)}:v=1:a=0[vout]")

    cmd += [
        "-filter_complex", ";".join(filters),
        "-map", "[vout]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-an",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    return out_mp4


def synthesize_transition_sfx(out_wav: Path, duration: float, beat_times: list[float], sr: int = 44100) -> Path:
    """
    Pure-Python ($0, zero external assets) cinematic transition SFX track:
    Synthesizes subtle filtered air-whooshes + soft 68Hz sub-bass hits right at each visual beat cut.
    """
    import math
    import random
    import struct
    import wave

    n_samples = int(round(duration * sr))
    buf = [0.0] * n_samples
    rng = random.Random(42)

    for bt in beat_times:
        if bt < 0.05 or bt > duration - 0.15:
            continue
        # 0.22s air whoosh leading into the beat + 0.18s soft sub-bass pulse on the cut
        whoosh_len = int(0.24 * sr)
        start_idx = max(0, int((bt - 0.14) * sr))
        lp = 0.0
        for i in range(whoosh_len):
            idx = start_idx + i
            if idx >= n_samples:
                break
            u = i / whoosh_len
            env = math.sin(math.pi * u) ** 1.8
            # Simple 1-pole lowpass sweep on white noise for silky air whoosh
            alpha = 0.04 + 0.22 * (math.sin(math.pi * u) ** 1.4)
            lp = lp + alpha * (rng.uniform(-1.0, 1.0) - lp)
            buf[idx] += lp * env * 0.26

        hit_len = int(0.20 * sr)
        hit_start = int(bt * sr)
        for i in range(hit_len):
            idx = hit_start + i
            if idx >= n_samples:
                break
            t_local = i / sr
            u = i / hit_len
            freq = 92.0 - 34.0 * u
            env = math.exp(-t_local * 16.0)
            buf[idx] += math.sin(2.0 * math.pi * freq * t_local) * env * 0.30

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in buf:
            v = max(-0.95, min(0.95, s))
            frames += struct.pack("<h", int(v * 32767))
        wf.writeframes(frames)
    return out_wav


def render_composite_video(
    html_path: Path,
    out_mp4: Path,
    voiceover_mp3: Path | None,
    duration: float,
    fps: int = 24,
    width: int = 1080,
    height: int = 1920,
    bg_clips: list[Path] | None = None,
    bgm_mp3: Path | None = None,
    bgm_volume: float = 0.25,
    beat_times: list[float] | None = None,
) -> Path:
    """
    Renders final broadcast-quality MP4:
    - If `bg_clips` is provided: captures transparent PNG overlay from HTML (`omit_background=True`)
      and composites it cleanly over the real-world video track!
    - Otherwise: captures full-canvas JPEG frames from HTML directly (opaque L4 mode).
    - Mixes `voiceover_mp3` + auto-ducked `bgm_mp3` (via FFmpeg sidechaincompress) + optional beat transition SFX.
    """
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    total_frames = int(round(duration * fps))
    use_transparent_overlay = bool(bg_clips)

    if bgm_mp3 is None:
        bgm_mp3 = pick_bgm_track(out_mp4.stem)

    with tempfile.TemporaryDirectory(prefix="comp_") as tmpdir:
        tmp = Path(tmpdir)
        bg_track_mp4 = None
        if use_transparent_overlay and bg_clips:
            bg_track_mp4 = build_background_reel(bg_clips, tmp / "bg_track.mp4", width, height, duration, fps)

        sfx_wav = None
        if beat_times:
            sfx_wav = synthesize_transition_sfx(tmp / "beat_sfx.wav", duration, beat_times)

        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        # Input 0: Playwright frame pipe
        cmd += [
            "-f", "image2pipe",
            "-vcodec", "png" if use_transparent_overlay else "mjpeg",
            "-r", str(fps),
            "-i", "-",
        ]
        next_idx = 1
        bg_idx = None
        if bg_track_mp4:
            cmd += ["-i", str(bg_track_mp4)]
            bg_idx = next_idx
            next_idx += 1

        vo_idx = None
        if voiceover_mp3 and voiceover_mp3.exists():
            cmd += ["-i", str(voiceover_mp3)]
            vo_idx = next_idx
            next_idx += 1

        bgm_idx = None
        if bgm_mp3 and bgm_mp3.exists():
            cmd += ["-stream_loop", "-1", "-i", str(bgm_mp3)]
            bgm_idx = next_idx
            next_idx += 1

        sfx_idx = None
        if sfx_wav and sfx_wav.exists():
            cmd += ["-i", str(sfx_wav)]
            sfx_idx = next_idx
            next_idx += 1

        fc_parts = []
        if bg_idx is not None:
            fc_parts.append(f"[{bg_idx}:v][0:v]overlay=0:0:shortest=1,format=yuv420p[vout]")
            v_map = "[vout]"
        else:
            v_map = "0:v"

        # Audio mixing with automatic voiceover sidechain ducking + subtle transition SFX
        fade_out_st = max(0.0, duration - 1.0)
        if vo_idx is not None and bgm_idx is not None:
            if sfx_idx is not None:
                fc_parts.append(
                    f"[{vo_idx}:a]apad,atrim=0:{duration:.2f},volume=1.18,asplit=2[vo_out][vo_sc];"
                    f"[{bgm_idx}:a]atrim=0:{duration:.2f},volume={bgm_volume:.2f},"
                    f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_st:.2f}:d=1.0[bgm_raw];"
                    f"[bgm_raw][vo_sc]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=260[bgm_duck];"
                    f"[{sfx_idx}:a]atrim=0:{duration:.2f},volume=0.42[sfx_clean];"
                    f"[vo_out][bgm_duck][sfx_clean]amix=inputs=3:duration=first:dropout_transition=0:normalize=0[aout]"
                )
            else:
                fc_parts.append(
                    f"[{vo_idx}:a]apad,atrim=0:{duration:.2f},volume=1.18,asplit=2[vo_out][vo_sc];"
                    f"[{bgm_idx}:a]atrim=0:{duration:.2f},volume={bgm_volume:.2f},"
                    f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_st:.2f}:d=1.0[bgm_raw];"
                    f"[bgm_raw][vo_sc]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=260[bgm_duck];"
                    f"[vo_out][bgm_duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]"
                )
            a_map = "[aout]"
        elif vo_idx is not None:
            fc_parts.append(f"[{vo_idx}:a]apad,atrim=0:{duration:.2f},volume=1.18[aout]")
            a_map = "[aout]"
        elif bgm_idx is not None:
            fc_parts.append(
                f"[{bgm_idx}:a]atrim=0:{duration:.2f},volume=0.55,"
                f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_st:.2f}:d=1.0[aout]"
            )
            a_map = "[aout]"
        else:
            a_map = None

        if fc_parts:
            cmd += ["-filter_complex", ";".join(fc_parts)]
        cmd += ["-map", v_map]
        if a_map:
            cmd += ["-map", a_map, "-c:a", "aac", "-b:a", "192k"]

        cmd += [
            "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-t", f"{duration:.2f}",
            str(out_mp4),
        ]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                headless=True,
                args=["--no-sandbox", "--disable-gpu-sandbox", "--disable-dev-shm-usage"],
            )
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            if not page.evaluate("typeof window.setTime === 'function'"):
                browser.close()
                proc.stdin.close()
                proc.kill()
                raise RuntimeError(f"{html_path.name} missing window.setTime(t)")

            for i in range(total_frames):
                t = i / fps
                page.evaluate(f"window.setTime({t:.4f})")
                if use_transparent_overlay:
                    frame = page.screenshot(type="png", omit_background=True)
                else:
                    frame = page.screenshot(type="jpeg", quality=92)
                proc.stdin.write(frame)

            browser.close()

        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("FFmpeg compositing failed.")

    # Automated Broadcast QA Gate: verify zero decode errors AND zero pitch-black/blank frames
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(out_mp4), "-f", "null", "-"], check=True)
    from PIL import Image, ImageStat
    with tempfile.TemporaryDirectory(prefix="qa_") as qadir:
        for frac in (0.10, 0.30, 0.52, 0.76, 0.92):
            ts = max(0.2, duration * frac)
            qp = Path(qadir) / f"qa_{int(frac*100)}.jpg"
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", str(out_mp4), "-vframes", "1", str(qp)],
                check=True,
            )
            if qp.exists():
                im = Image.open(qp).convert("L")
                stat = ImageStat.Stat(im)
                mean_luma, std_luma = stat.mean[0], stat.stddev[0]
                if mean_luma < 8.0 or std_luma < 12.0:
                    raise RuntimeError(
                        f"QA FAILED: Frame at t={ts:.2f}s looks blank/pitch-black (mean={mean_luma:.1f}, std={std_luma:.1f})"
                    )
    print(f"[Compositor] QA PASSED (5-point luma + zero decode errors) -> {out_mp4.name} ({width}x{height} @ {fps}fps, {duration:.2f}s, BGM={bgm_mp3.name if bgm_mp3 else 'None'})")
    return out_mp4


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("html", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--voiceover", type=Path, default=None)
    ap.add_argument("--bgm", type=Path, default=None)
    ap.add_argument("--bg-clip", type=Path, action="append", default=None)
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    args = ap.parse_args()
    render_composite_video(
        args.html, args.output, args.voiceover, args.duration,
        fps=args.fps, width=args.width, height=args.height,
        bg_clips=args.bg_clip, bgm_mp3=args.bgm,
    )


if __name__ == "__main__":
    main()
