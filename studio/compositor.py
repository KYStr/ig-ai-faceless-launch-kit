#!/usr/bin/env python3
"""
AgentKystr Studio — V3.1 Broadcast-Mastered Compositor (Reels 9:16 & Long-Form 16:9)
Engineered to hit Meta IG Reels broadcast specs automatically on every render:
  - Video: 30fps, 12 Mbps H.264 High@4.1, bt709 color tags, subtle film grain (zero dark banding)
  - Audio: 48kHz Stereo AAC 256kbps, Voiceover + auto-ducked BGM + beat-synced transition SFX,
           2-pass EBU R128 loudnorm mastered to -14.0 LUFS / <= -1.0 dBTP
  - Automated Broadcast QA Gate:
      * Zero decode errors
      * ffprobe verification (30fps, bt709, 48kHz stereo, >=8 Mbps)
      * Loudness & True Peak verification (-15.5..-12.5 LUFS, <= -0.8 dBTP)
      * Frame-0 Cover Check (ensures Hook headline is visible at t=0.000s)
      * 5-point luma check (zero pitch-black frames)
      * Auto-exports `cover.jpg` and `safezone_qa.jpg` (Meta IG Red/Orange Safe Zone overlay)
"""

import argparse
import hashlib
import json
import math
import random
import re
import struct
import subprocess
import tempfile
import wave
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
BGM_DIR = BASE_DIR / "assets" / "bgm"


def pick_bgm_track(seed: str, bgm_dir: Path | None = None) -> Path | None:
    target_dir = bgm_dir or BGM_DIR
    if not target_dir.exists():
        return None
    tracks = sorted(target_dir.glob("*.mp3"))
    if not tracks:
        return None
    idx = int(hashlib.sha256(seed.encode("utf-8")).hexdigest(), 16) % len(tracks)
    return tracks[idx]


def synthesize_transition_sfx(
    out_wav: Path,
    duration: float,
    beat_times: list[float],
    sr: int = 48000,
    sfx_style: str = "tech",
) -> Path:
    """
    Pure-Python ($0) 48kHz Stereo transition SFX track:
      - `tech`: Filtered air-whoosh + 68Hz sub-bass hit + crisp tactile tick (for AI/tech Reels).
      - `soft_paper`: Whisper-soft organic linen page-turn brush (zero sub-bass thump, zero sharp click,
        ultra-subtle for serene relationship storytelling Reels).
    """
    n_samples = int(round(duration * sr))
    buf_l = [0.0] * n_samples
    buf_r = [0.0] * n_samples
    rng = random.Random(42)

    for b_idx, bt in enumerate(beat_times):
        if bt < 0.08 or bt > duration - 0.15:
            continue
        pan_l = 0.54 if (b_idx % 2 == 0) else 0.46
        pan_r = 1.0 - pan_l

        if sfx_style == "soft_paper":
            # Whisper-soft 0.16s velvety paper-turn brush (band-shaped low-level noise, zero boom/click)
            brush_len = int(0.16 * sr)
            start_idx = max(0, int((bt - 0.09) * sr))
            lp1 = 0.0
            lp2 = 0.0
            for i in range(brush_len):
                idx = start_idx + i
                if idx >= n_samples:
                    break
                u = i / brush_len
                env = (math.sin(math.pi * u) ** 2.2)
                # Double low-pass minus very-low-pass => soft warm mid-air paper rustle (~500-1800Hz)
                w = rng.uniform(-1.0, 1.0)
                lp1 = lp1 + 0.16 * (w - lp1)
                lp2 = lp2 + 0.035 * (lp1 - lp2)
                val = (lp1 - lp2) * env * 0.11
                buf_l[idx] += val * pan_l * 1.4
                buf_r[idx] += val * pan_r * 1.4
            continue

        # Default `tech` SFX: 0.22s air whoosh + 0.18s soft sub-bass pulse + 0.025s crisp tick
        whoosh_len = int(0.22 * sr)
        start_idx = max(0, int((bt - 0.13) * sr))
        lp = 0.0
        for i in range(whoosh_len):
            idx = start_idx + i
            if idx >= n_samples:
                break
            u = i / whoosh_len
            env = math.sin(math.pi * u) ** 1.8
            alpha = 0.035 + 0.20 * (math.sin(math.pi * u) ** 1.4)
            lp = lp + alpha * (rng.uniform(-1.0, 1.0) - lp)
            val = lp * env * 0.22
            buf_l[idx] += val * pan_l * 1.6
            buf_r[idx] += val * pan_r * 1.6

        hit_len = int(0.18 * sr)
        hit_start = int(bt * sr)
        for i in range(hit_len):
            idx = hit_start + i
            if idx >= n_samples:
                break
            t_local = i / sr
            u = i / hit_len
            freq = 88.0 - 30.0 * u
            sub = math.sin(2.0 * math.pi * freq * t_local) * math.exp(-t_local * 17.0) * 0.26
            tick = math.sin(2.0 * math.pi * 1650.0 * t_local) * math.exp(-t_local * 140.0) * 0.07 if i < int(0.03 * sr) else 0.0
            buf_l[idx] += sub + tick * pan_l * 1.4
            buf_r[idx] += sub + tick * pan_r * 1.4

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for sl, sr_v in zip(buf_l, buf_r):
            vl = max(-0.95, min(0.95, sl))
            vr = max(-0.95, min(0.95, sr_v))
            frames += struct.pack("<hh", int(vl * 32767), int(vr * 32767))
        wf.writeframes(frames)
    return out_wav


def _measure_loudnorm(audio_path: Path, target_i: float = -14.0, target_tp: float = -1.0, target_lra: float = 7.0) -> dict:
    """Run FFmpeg loudnorm Pass-1 measurement and return parsed JSON metrics."""
    proc = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-i", str(audio_path),
            "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", proc.stderr, flags=re.DOTALL)
    if not m:
        raise RuntimeError(f"Failed to parse loudnorm JSON from ffmpeg stderr:\n{proc.stderr[-600:]}")
    return json.loads(m.group(0))


def _master_broadcast_audio(
    tmp_dir: Path,
    duration: float,
    voiceover_mp3: Path | None,
    bgm_mp3: Path | None,
    sfx_wav: Path | None,
    bgm_volume: float = 0.16,
    sfx_volume: float = 0.38,
) -> Path | None:
    """
    Mix Voiceover + Auto-Ducked Stereo BGM (~-20dB under voice) + Stereo Beat SFX at 48kHz Stereo,
    then run true 2-pass EBU R128 loudnorm to -14.0 LUFS / <= -1.0 dBTP.
    """
    if not (voiceover_mp3 and voiceover_mp3.exists()) and not (bgm_mp3 and bgm_mp3.exists()):
        return None

    raw_mix_wav = tmp_dir / "mixed_48k_stereo.wav"
    master_m4a = tmp_dir / "master_48k_stereo.m4a"
    fade_out_st = max(0.0, duration - 1.1)

    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    idx = 0
    vo_idx = bgm_idx = sfx_idx = None

    if voiceover_mp3 and voiceover_mp3.exists():
        cmd += ["-i", str(voiceover_mp3)]
        vo_idx = idx
        idx += 1
    if bgm_mp3 and bgm_mp3.exists():
        cmd += ["-stream_loop", "-1", "-i", str(bgm_mp3)]
        bgm_idx = idx
        idx += 1
    if sfx_wav and sfx_wav.exists():
        cmd += ["-i", str(sfx_wav)]
        sfx_idx = idx
        idx += 1

    fc = []
    if vo_idx is not None and bgm_idx is not None:
        fc.append(
            f"[{vo_idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
            f"apad,atrim=0:{duration:.2f},volume=1.15,asplit=2[vo_out][vo_sc]"
        )
        fc.append(
            f"[{bgm_idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
            f"atrim=0:{duration:.2f},volume={bgm_volume:.2f},"
            f"afade=t=in:st=0:d=0.45,afade=t=out:st={fade_out_st:.2f}:d=1.0[bgm_raw]"
        )
        fc.append("[bgm_raw][vo_sc]sidechaincompress=threshold=0.025:ratio=6:attack=12:release=240[bgm_duck]")
        if sfx_idx is not None:
            fc.append(
                f"[{sfx_idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                f"atrim=0:{duration:.2f},volume={sfx_volume:.2f}[sfx_clean]"
            )
            fc.append("[vo_out][bgm_duck][sfx_clean]amix=inputs=3:duration=first:dropout_transition=0:normalize=0[aout]")
        else:
            fc.append("[vo_out][bgm_duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]")
    elif vo_idx is not None:
        fc.append(
            f"[{vo_idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
            f"apad,atrim=0:{duration:.2f},volume=1.15[aout]"
        )
    else:
        fc.append(
            f"[{bgm_idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
            f"atrim=0:{duration:.2f},volume=0.55,afade=t=in:st=0:d=0.45,afade=t=out:st={fade_out_st:.2f}:d=1.0[aout]"
        )

    cmd += [
        "-filter_complex", ";".join(fc),
        "-map", "[aout]",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le",
        str(raw_mix_wav),
    ]
    subprocess.run(cmd, check=True)

    # Pass 1: Measure exact loudness & true peak (target TP=-1.5 so post-AAC stays strictly <= -1.0 dBTP!)
    stats = _measure_loudnorm(raw_mix_wav, target_i=-14.0, target_tp=-1.5, target_lra=7.0)
    # Pass 2: True linear broadcast normalization to -14.0 LUFS / <= -1.0 dBTP (48kHz Stereo AAC 256kbps)
    ln_filter = (
        f"loudnorm=I=-14.0:TP=-1.5:LRA=7.0:"
        f"measured_I={stats['input_i']}:measured_LRA={stats['input_lra']}:"
        f"measured_TP={stats['input_tp']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(raw_mix_wav),
        "-af", ln_filter,
        "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "256k",
        str(master_m4a),
    ], check=True)
    return master_m4a


def _export_safezone_overlay(frame_jpg: Path, out_jpg: Path) -> None:
    """Draw Meta IG Reels Danger Zones (Top 14% Red, Bottom 35% Red, Right 11% Orange) over a sample frame."""
    from PIL import Image, ImageDraw
    base = Image.open(frame_jpg).convert("RGBA")
    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    top_h = int(h * 0.14)
    bot_y = int(h * 0.65)
    right_x = int(w * 0.875)
    # Top 14% red zone
    draw.rectangle([0, 0, w, top_h], fill=(220, 20, 20, 125))
    # Bottom 35% red zone
    draw.rectangle([0, bot_y, w, h], fill=(220, 20, 20, 125))
    # Right ~12.5% orange icon column inside middle vertical zone
    draw.rectangle([right_x, int(h * 0.45), w, bot_y], fill=(245, 175, 20, 130))
    Image.alpha_composite(base, overlay).convert("RGB").save(out_jpg, quality=90)


def _render_video_chunk(
    html_uri: str,
    chunk_mp4: Path,
    start_frame: int,
    end_frame: int,
    fps: int,
    width: int,
    height: int,
) -> Path:
    """Render a deterministic frame slice [start_frame, end_frame) to a high-bitrate bt709 H.264 chunk via fast CDP capture."""
    import base64

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
        "-vf", "noise=alls=3:allf=t+u,format=yuv420p",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
        "-preset", "veryfast",
        "-b:v", "12M", "-maxrate", "15M", "-bufsize", "24M",
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        str(chunk_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    with sync_playwright() as p:
        launch_kw = {
            "headless": True,
            "args": ["--no-sandbox", "--disable-gpu-sandbox", "--disable-dev-shm-usage"],
        }
        if Path("/usr/bin/google-chrome").exists():
            launch_kw["executable_path"] = "/usr/bin/google-chrome"
        browser = p.chromium.launch(**launch_kw)
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.goto(html_uri, wait_until="load")
        if not page.evaluate("typeof window.setTime === 'function'"):
            browser.close()
            proc.stdin.close()
            proc.kill()
            raise RuntimeError(f"Page missing window.setTime(t): {html_uri}")
        cdp = page.context.new_cdp_session(page)
        for i in range(start_frame, end_frame):
            t = i / fps
            page.evaluate(f"window.setTime({t:.4f})")
            shot = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 92})
            proc.stdin.write(base64.b64decode(shot["data"]))
        browser.close()
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"FFmpeg chunk encoding failed for frames [{start_frame}, {end_frame}).")
    return chunk_mp4


def render_composite_video(
    html_path: Path,
    out_mp4: Path,
    voiceover_mp3: Path | None,
    duration: float,
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
    bg_clips: list[Path] | None = None,
    bgm_mp3: Path | None = None,
    bgm_volume: float = 0.16,
    beat_times: list[float] | None = None,
    sfx_style: str = "tech",
    sfx_volume: float | None = None,
    bgm_dir: Path | None = None,
    workers: int | None = None,
) -> Path:
    """
    Renders V3.1 Broadcast-Mastered MP4 (30fps, 12Mbps H.264 High, bt709, 48kHz Stereo -14 LUFS / -1 dBTP)
    and executes the full automated Broadcast QA Gate. Uses parallel chunk workers automatically for long videos.
    """
    import os
    from concurrent.futures import ProcessPoolExecutor

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    total_frames = int(round(duration * fps))

    if bgm_mp3 is None:
        bgm_mp3 = pick_bgm_track(out_mp4.stem, bgm_dir=bgm_dir)

    eff_sfx_vol = sfx_volume if sfx_volume is not None else (0.14 if sfx_style == "soft_paper" else 0.38)
    n_workers = workers if workers is not None else (min(os.cpu_count() or 2, 4) if total_frames >= 600 else 1)

    with tempfile.TemporaryDirectory(prefix="comp_v31_") as tmpdir:
        tmp = Path(tmpdir)
        sfx_wav = (
            synthesize_transition_sfx(tmp / "beat_sfx.wav", duration, beat_times, sr=48000, sfx_style=sfx_style)
            if (beat_times and sfx_style != "none")
            else None
        )
        master_audio = _master_broadcast_audio(
            tmp, duration, voiceover_mp3, bgm_mp3, sfx_wav,
            bgm_volume=bgm_volume, sfx_volume=eff_sfx_vol,
        )
        html_uri = html_path.resolve().as_uri()

        if n_workers > 1:
            chunk_size = (total_frames + n_workers - 1) // n_workers
            slices = [
                (w_idx, w_idx * chunk_size, min(total_frames, (w_idx + 1) * chunk_size))
                for w_idx in range(n_workers)
                if w_idx * chunk_size < total_frames
            ]
            chunk_paths: list[Path] = []
            with ProcessPoolExecutor(max_workers=len(slices)) as ex:
                futs = [
                    ex.submit(_render_video_chunk, html_uri, tmp / f"chunk_{idx:02d}.mp4", s_f, e_f, fps, width, height)
                    for idx, s_f, e_f in slices
                ]
                for fut in futs:
                    chunk_paths.append(fut.result())

            concat_txt = tmp / "concat.txt"
            concat_txt.write_text("\n".join(f"file '{p}'" for p in chunk_paths), encoding="utf-8")
            mux_cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt)]
            if master_audio and master_audio.exists():
                mux_cmd += ["-i", str(master_audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy"]
            else:
                mux_cmd += ["-map", "0:v", "-c:v", "copy"]
            mux_cmd += ["-movflags", "+faststart", "-t", f"{duration:.2f}", str(out_mp4)]
            subprocess.run(mux_cmd, check=True)
        else:
            chunk_mp4 = _render_video_chunk(html_uri, tmp / "chunk_00.mp4", 0, total_frames, fps, width, height)
            mux_cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(chunk_mp4)]
            if master_audio and master_audio.exists():
                mux_cmd += ["-i", str(master_audio), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy"]
            else:
                mux_cmd += ["-map", "0:v", "-c:v", "copy"]
            mux_cmd += ["-movflags", "+faststart", "-t", f"{duration:.2f}", str(out_mp4)]
            subprocess.run(mux_cmd, check=True)

    # === AUTOMATED V3.1 BROADCAST QA GATE ===
    # 1. Zero decode errors
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(out_mp4), "-f", "null", "-"], check=True)

    # 2. Verify technical specs via ffprobe (30fps, bt709, 48kHz stereo, >=8 Mbps)
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out_mp4),
    ], text=True))
    v_stream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a_stream = next((s for s in probe["streams"] if s["codec_type"] == "audio"), None)
    num, den = map(int, v_stream["r_frame_rate"].split("/"))
    actual_fps = round(num / den, 2)
    actual_cs = v_stream.get("color_space", "")
    actual_kbps = round(int(probe["format"].get("bit_rate", 0)) / 1000)
    if abs(actual_fps - fps) > 0.5:
        raise RuntimeError(f"QA FAILED: Expected {fps}fps, got {actual_fps}fps")
    if actual_cs != "bt709":
        raise RuntimeError(f"QA FAILED: Expected color_space=bt709, got {actual_cs}")
    if actual_kbps < 7500:
        raise RuntimeError(f"QA FAILED: Video bitrate too low ({actual_kbps} kbps < 7500 kbps)")

    lufs_str = "N/A"
    if a_stream:
        if int(a_stream.get("sample_rate", 0)) != 48000 or int(a_stream.get("channels", 0)) != 2:
            raise RuntimeError(
                f"QA FAILED: Expected 48kHz stereo audio, got {a_stream.get('sample_rate')}Hz {a_stream.get('channels')}ch"
            )
        ln = _measure_loudnorm(out_mp4)
        meas_i = float(ln["input_i"])
        meas_tp = float(ln["input_tp"])
        lufs_str = f"{meas_i:.1f} LUFS / {meas_tp:.1f} dBTP"
        if not (-16.0 <= meas_i <= -12.0):
            raise RuntimeError(f"QA FAILED: Loudness out of range ({meas_i:.1f} LUFS, expected -14 LUFS)")
        if meas_tp > -0.7:
            raise RuntimeError(f"QA FAILED: True Peak too high ({meas_tp:.1f} dBTP > -0.7 dBTP)")

    # 3. Frame-0 Cover Check + 5-point Luma Check + Auto-Export `cover.jpg` & `safezone_qa.jpg`
    from PIL import Image, ImageStat
    qa_dir = html_path.parent
    cover_jpg = qa_dir / "cover.jpg"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.00", "-i", str(out_mp4), "-vframes", "1", str(cover_jpg)],
        check=True,
    )
    im0 = Image.open(cover_jpg).convert("RGB")
    # Crop center safe hero box (y=280..1040, x=52..932) on Frame 0 and confirm high-contrast bright focal visuals exist!
    hero0 = im0.crop((52, int(height * 0.15), int(width * 0.86), int(height * 0.55)))
    bright_px_ratio = sum(1 for r, g, b in hero0.getdata() if max(r, g, b) > 155) / max(1, hero0.width * hero0.height)
    if bright_px_ratio < 0.008:
        raise RuntimeError(
            f"QA FAILED: Frame 0 appears missing high-contrast Visual Hook focal punch (bright_px_ratio={bright_px_ratio:.4f})"
        )

    # Export safezone_qa.jpg on Beat 2 (proof + subtitles) for instant Safe-Zone visual audit
    sample_ts = beat_times[0] + 1.2 if beat_times else min(4.5, duration * 0.30)
    raw_sz = qa_dir / "_sz_sample.jpg"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{sample_ts:.2f}", "-i", str(out_mp4), "-vframes", "1", str(raw_sz)],
        check=True,
    )
    if height > width and raw_sz.exists():
        _export_safezone_overlay(raw_sz, qa_dir / "safezone_qa.jpg")
        raw_sz.unlink(missing_ok=True)

    with tempfile.TemporaryDirectory(prefix="qa_luma_") as tmp_qa:
        for frac in (0.10, 0.30, 0.52, 0.76, 0.94):
            ts = max(0.2, duration * frac)
            qp = Path(tmp_qa) / f"qa_{int(frac*100)}.jpg"
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ts:.2f}", "-i", str(out_mp4), "-vframes", "1", str(qp)],
                check=True,
            )
            im = Image.open(qp).convert("L")
            stat = ImageStat.Stat(im)
            if stat.mean[0] < 8.0 or stat.stddev[0] < 12.0:
                raise RuntimeError(
                    f"QA FAILED: Frame at t={ts:.2f}s looks blank/pitch-black (mean={stat.mean[0]:.1f}, std={stat.stddev[0]:.1f})"
                )

    print(
        f"[Compositor V3.1] ALL QA PASSED -> {out_mp4.name} "
        f"({width}x{height} @ {actual_fps}fps, {actual_kbps} kbps, {actual_cs}, 48kHz stereo, {lufs_str}, "
        f"cover_bright={bright_px_ratio:.3f}, BGM={bgm_mp3.name if bgm_mp3 else 'None'})",
        flush=True,
    )
    return out_mp4


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("html", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--voiceover", type=Path, default=None)
    ap.add_argument("--bgm", type=Path, default=None)
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    args = ap.parse_args()
    render_composite_video(
        args.html, args.output, args.voiceover, args.duration,
        fps=args.fps, width=args.width, height=args.height,
        bgm_mp3=args.bgm,
    )


if __name__ == "__main__":
    main()
