"""Create offline review evidence. Frame ranges are zero-based and half-open."""
import argparse
import hashlib
import os
from urllib.parse import quote
import json
import math
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


def run(*args):
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    log = p.stderr.decode("utf8", "replace")
    if p.returncode:
        raise ValueError(log[-1200:])
    return p.stdout, log


def probe(src):
    if not src.is_file():
        raise ValueError(f"缺少媒体 {src}")
    data = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format",
                          "-of", "json", str(src.resolve()))[0])
    videos = [s for s in data["streams"] if s["codec_type"] == "video"]
    if not videos:
        raise ValueError("没有视频轨")
    v = videos[0]
    rate = Fraction(v["r_frame_rate"])
    average = Fraction(v["avg_frame_rate"]) if v["avg_frame_rate"] != "0/0" else None
    if average and abs(average - rate) > rate / 1000:
        rate = average
    if rate <= 0:
        raise ValueError("无法读取帧率")
    return v, rate, data


def decoded_hash(src, start, end, crop=""):
    # Hash decoded pixels per frame, independent of the container and timestamps.
    data, _ = run("ffmpeg", "-v", "error", "-i", str(src.resolve()), "-an",
                  "-vf", f"trim=start_frame={start}:end_frame={end},format=rgb24{crop}",
                  "-fps_mode", "passthrough", "-f", "framehash", "-")
    hashes = [line.split(b",")[-1].strip() for line in data.splitlines()
              if line and not line.startswith(b"#")]
    if len(hashes) != end - start:
        raise ValueError("对比区间未完整解码")
    return hashes


def sound_hashes(path, data):
    tracks = []
    for s in data["streams"]:
        if s["codec_type"] != "audio":
            continue
        digest = run("ffmpeg", "-v", "error", "-i", str(path.resolve()), "-map", f"0:{s['index']}",
                     "-c", "copy", "-f", "hash", "-hash", "sha256", "-")[0]
        tracks.append({**{k: s.get(k) for k in ("codec_name", "channels", "sample_rate",
                                                "start_time", "duration")}, "payload": digest.decode().strip()})
    return tracks


def audio_window(path, data, rate, first, last):
    """Strict comparison on the video clock. Reject gaps instead of padding silence."""
    video = next(s for s in data["streams"] if s["codec_type"] == "video")
    origin = Fraction(video["start_pts"]) * Fraction(video["time_base"])
    tracks = []
    for s in data["streams"]:
        if s["codec_type"] != "audio":
            continue
        hz = int(s["sample_rate"])
        begin, end = (round((origin + Fraction(i, rate)) * hz) for i in (first, last))
        if end <= begin:
            raise ValueError("保护区间小于一个采样")
        if "duration_ts" in s and "start_pts" in s:
            stop = (s["start_pts"] + s["duration_ts"]) * Fraction(s["time_base"])
            if round(stop * hz) < end:
                raise ValueError("保护区间超过音轨时长")
        # Keep the original PTS. A delayed track must not silently slide to zero.
        filt = f"asettb=1/{hz},atrim=start_pts={begin}:end_pts={end},ashowinfo"
        digest, log = run("ffmpeg", "-v", "info", "-nostdin", "-nostats", "-xerror",
                          "-copyts", "-i", str(path.resolve()), "-map", f"0:{s['index']}",
                          "-af", filt, "-c:a", "pcm_f32le", "-f", "hash", "-hash", "sha256", "-")
        cursor = begin
        for pts, length in re.findall(r"Parsed_ashowinfo[^\n]*?\bpts:(-?\d+).*?\bnb_samples:(\d+)", log):
            if int(pts) != cursor:
                raise ValueError(f"保护音轨 {s['index']} 采样不连续，预期 {cursor}，得到 {pts}")
            cursor += int(length)
        if cursor != end:
            raise ValueError(f"保护音轨 {s['index']} 未完整解码，预期 {end}，得到 {cursor}")
        tracks.append(dict(rate=hz, channels=s["channels"], layout=s.get("channel_layout"),
                           samples=end-begin, pcm=digest.decode().strip()))
    return tracks


def protect(a, v, original, data):
    plan = json.loads(a.protect.read_text(encoding="utf-8-sig"))
    if (not isinstance(plan, dict) or set(plan)-{"shots", "audio"} or
            not isinstance(plan.get("audio", False), bool) or
            not isinstance(plan.get("shots"), list) or not plan["shots"]):
        raise ValueError("请提供非空 shots 数组，audio 可选")
    results = {}
    report = dict(reference=a.compare.name, candidate=a.video.name, shots=results, passed=True)
    if plan.get("audio"):
        old, new = sound_hashes(a.compare, original), sound_hashes(a.video, data)
        report.update(audio=dict(reference=old, candidate=new, passed=bool(old) and old == new))
        report["passed"] = report["audio"]["passed"]
    ff = ["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-i", str(a.compare.resolve()),
          "-i", str(a.video.resolve()), "-an", "-filter_complex"]
    for number, rule in enumerate(plan["shots"], 1):
        if not isinstance(rule, dict) or set(rule)-{"id","frames","old_start","region","max_rmse","audio"}:
            raise ValueError("未知镜头字段")
        uid = rule["id"]
        if not isinstance(uid, str) or not uid.strip() or uid in results:
            raise ValueError("镜头编号缺失或重复")
        start, end = rule["frames"]
        old = rule.get("old_start", start)
        x, y, w, h = rule.get("region", [0, 0, v["width"], v["height"]])
        limit = rule.get("max_rmse", 0)
        if (any(type(i) is not int for i in (start, end, old, x, y, w, h)) or
                min(old, start, x, y) < 0 or start >= end or min(w,h) < 2 or
                x+w > v["width"] or y+h > v["height"] or
                type(limit) not in (int,float) or not 0 <= limit < 255):
            raise ValueError("镜头范围或容差无效 "+uid)
        if type(rule.get("audio", False)) is not bool:
            raise ValueError("镜头 audio 需要布尔值")
        n = end-start
        crop = f",crop={w}:{h}:{x}:{y}:exact=1"
        def inputs(offset, length):
            return "".join(f"[{i}:v:0]trim=start_frame={k+offset}:end_frame={k+offset+length},"
                           f"format=gbrp{crop},settb=1/30,setpts=N[v{i}];"
                           for i,k in enumerate((old,start)))+"[v0][v1]"
        # PSNR stats v1 rounds MSE. Use the RGB hashes for strict mode.
        graph = inputs(0,n)+"psnr=stats_file=-:shortest=1:repeatlast=0"
        stats = run(*ff, graph, "-f", "null", "-")[0]
        errors = [math.sqrt(float(r)) for r in re.findall(rb"mse_avg:([0-9.]+)",stats)]
        if len(errors) != n:
            raise ValueError("镜头未完整解码 "+uid)
        if limit:
            failed = [i for i,e in enumerate(errors) if e > limit]
        else:
            left = decoded_hash(a.compare, old, old+n, crop)
            right = decoded_hash(a.video, start, end, crop)
            failed = [i for i,(l,r) in enumerate(zip(left,right)) if l != r]
        peak = max(failed or range(n), key=errors.__getitem__)
        lo, hi = max(0,peak-1), min(n,peak+2)
        image = f"pair-{number}.png"
        graph = (inputs(lo,hi-lo)+"hstack=shortest=1,scale=1120:640:force_original_aspect_ratio=decrease,"
                 f"tile=1x{hi-lo}:nb_frames={hi-lo}")
        run(*ff,graph,"-frames:v","1",str(a.out/image))
        if not (a.out/image).is_file():
            raise ValueError("缺少对照图")
        results[uid] = dict(frames=[start,end], old_start=old, region=[x,y,w,h], max_rmse=limit,
                            peak_rmse=round(errors[peak],4), peak_frame=start+peak,
                            failed=len(failed), first_failures=[start+i for i in failed[:20]],
                            pair=image, pair_frames=[start+lo,start+hi])
        if rule.get("audio"):
            rate = Fraction(v["r_frame_rate"])
            ref = next(s for s in original["streams"] if s["codec_type"] == "video")
            if any(Fraction(track[key]) != rate for track in (v, ref)
                   for key in ("avg_frame_rate", "r_frame_rate")):
                raise ValueError("按帧保护音频需要一致的恒定帧率")
            before = audio_window(a.compare, original, rate, old, old+n)
            after = audio_window(a.video, data, rate, start, end)
            same = bool(before) and before == after
            results[uid]["audio"] = dict(reference=before, candidate=after, passed=same)
            if not same:
                report["passed"] = False
        if failed:
            report["passed"] = False
    return report


def watch_page(video, out, tracks):
    if not tracks:
        raise ValueError("原速带声审片需要音轨")
    digest = hashlib.sha256()
    with video.open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            digest.update(block)
    try:
        href = quote(Path(os.path.relpath(video.resolve(), out.resolve())).as_posix())
    except ValueError:  # Windows 跨盘
        href = video.resolve().as_uri()
    media = dict(name=video.name, sha256=digest.hexdigest(), href=href, audio=tracks)
    template = Path(__file__).with_name("watch.html").read_text(encoding="utf8")
    encoded = json.dumps(media, ensure_ascii=False).replace("<", r"\u003c")
    (out/"watch.html").write_text(template.replace("__MEDIA__", encoded), encoding="utf8")
    return media["sha256"]


def review(a):
    v, rate, data = probe(a.video)
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"]
    meta = {"fps": str(rate), "average_fps": v["avg_frame_rate"], "size": [v["width"], v["height"]],
            "frames": v.get("nb_frames"), "codec": v["codec_name"],
            "seconds": data["format"].get("duration"), "audio_tracks": len(audio),
            "audio": [{k: s.get(k) for k in ("codec_name", "start_time", "duration", "channels")}
                      for s in audio], "visual_review": "未判定，需实际查看"}
    start, end = a.frames or (0, int(v.get("nb_frames", 0)))
    if not a.protect and (a.frames or a.compare) and (start < 0 or end <= start or end > int(v.get("nb_frames", end))):
        raise ValueError("帧区间无效，未知总帧数时请指定 --frames")
    if a.crop:
        x, y, w, h = a.crop
        if min(x, y) < 0 or min(w, h) < 2 or x+w > v["width"] or y+h > v["height"]:
            raise ValueError("裁切越界")
    if a.count < 1 or a.count > 120 or a.slow < 1 or not math.isfinite(a.slow):
        raise ValueError("抽帧数量限 1–120，慢放倍数至少为 1")
    if a.compare and not a.frames and not a.protect:
        other = probe(a.compare)[0]
        if int(other.get("nb_frames", 0)) != end:
            raise ValueError("整片比较要求帧数已知且一致，局部请指定 --frames")
    a.out.mkdir(parents=True, exist_ok=False)
    src = str(a.video.resolve())
    ff = ["ffmpeg", "-nostdin", "-n", "-hide_banner", "-nostats", "-xerror", "-i", src]
    if a.watch:
        meta["sha256"] = watch_page(a.video, a.out, len(audio))
    if not a.skip_scan:
        af = ["-map", "0:a:0", "-af", "ebur128=peak=true:framelog=verbose"] if audio else []
        _, log = run(*ff, "-map", "0:v:0", *af, "-vf",
                     "blackdetect=d=0.03,freezedetect=n=-60dB:d=1.5", "-f", "null", "-")
        (a.out/"scan.log").write_text(log, encoding="utf8")
        meta["flags"] = [s for s in log.splitlines() if re.search("black_start|freeze_", s)]
        meta["audio_summary"] = log.split("Summary:")[-1].split("[out#")[0].strip() if "Summary:" in log else None
    if a.compare:
        other, fps, original = probe(a.compare)
        if rate != fps or any(v[k] != other[k] for k in ("width", "height")):
            raise ValueError("对比要求同帧率、同尺寸")
        if a.protect:
            meta["protection"] = protect(a, v, original, data)
        else:
            old = decoded_hash(a.compare, start, end)
            new = decoded_hash(a.video, start, end)
            changed = [i for i, (x, y) in enumerate(zip(old, new), start) if x != y]
            meta["compare"] = {"range": [start, end], "different_frames": len(changed),
                               "first_changes": changed[:20]}
    if a.frames and not a.compare_only:
        n = min(a.count, end-start)
        ids = [start + round(i*(end-start-1)/max(n-1, 1)) for i in range(n)]
        meta["sample_frames"] = ids
        cols = min(4, n)
        crop = ("crop=%d:%d:%d:%d:exact=1," % (w, h, x, y)) if a.crop else ""
        pick = "+".join(f"eq(n,{i})" for i in ids)
        vf = (f"select='{pick}',{crop}scale=480:320:force_original_aspect_ratio=decrease,"
              f"pad=480:320:(ow-iw)/2:(oh-ih)/2,tile={cols}x{math.ceil(n/cols)}:nb_frames={n}")
        run(*ff, "-an", "-vf", vf, "-frames:v", "1", str(a.out/"sheet.png"))
        if not (a.out/"sheet.png").is_file():
            raise ValueError("无抽帧结果")
        slow_rate = rate / Fraction(str(a.slow))
        vf = (f"trim=start_frame={start}:end_frame={end},{crop}"
              f"pad=ceil(iw/2)*2:ceil(ih/2)*2,settb={1/slow_rate},setpts=N")
        run(*ff, "-an", "-vf", vf, "-r", str(slow_rate), "-fps_mode", "cfr",
            "-enc_time_base", str(1/slow_rate), "-c:v", "libx264", "-pix_fmt",
            "yuv420p", str(a.out/"motion.mp4"))
        clip, _, _ = probe(a.out/"motion.mp4")
        if int(clip.get("nb_frames", 0)) != end-start:
            raise ValueError("慢放片段未覆盖完整区间")
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    (a.out/"report.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf8")
    if a.protect:
        return int(not meta["protection"]["passed"])
    return int(a.expect_same and bool(meta["compare"]["different_frames"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("out", type=Path, help="全新目录")
    p.add_argument("--frames", type=int, nargs=2)
    p.add_argument("--count", type=int, default=12)
    p.add_argument("--crop", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    p.add_argument("--slow", type=float, default=2)
    p.add_argument("--protect", type=Path, help="按镜头比较，JSON 内指定范围、容差与音轨")
    p.add_argument("--compare", type=Path)
    p.add_argument("--compare-only", action="store_true", help="跳过扫描和预览")
    p.add_argument("--expect-same", action="store_true")
    p.add_argument("--skip-scan", action="store_true")
    p.add_argument("--watch", action="store_true", help="生成引用整片原文件的本地带声审片页")
    args = p.parse_args()
    if args.protect and (not args.compare or args.frames or args.expect_same):
        p.error("--protect 需要 --compare，范围和容差从规则读取")
    if args.watch and args.compare_only:
        p.error("--watch 不与 --compare-only 同用")
    if args.compare_only:
        args.skip_scan = True
        if not args.compare or args.crop:
            p.error("--compare-only 需要 --compare，不能与 --crop 同用")
    if args.expect_same and not args.compare or args.crop and not args.frames:
        p.error("--expect-same 需要 --compare，--crop 需要 --frames")
    try:
        sys.exit(review(args))
    except (OSError, KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        p.exit(2, f"检查失败 {exc}\n")
