"""Review moving subject crops, locked inputs and a replacement soundtrack."""
import argparse
import array
import hashlib
import json
import math
import re
import subprocess as sp
import sys
from fractions import Fraction
from pathlib import Path


def read(f):
    return json.loads(f.read_text(encoding="utf-8-sig"))


def ff(*args):
    return sp.check_output(["ffmpeg", "-nostdin", "-v", "error", "-n", *args])


def require(value, reason):
    if not value:
        raise ValueError(reason)


def sources(plan):
    """References use exact relative paths. No alternate scene selection."""
    root = plan.resolve().parent
    seen = set()
    rows = read(plan)["shots"]
    require(isinstance(rows, list) and rows, "空镜头表")
    for row in rows:
        name = row["id"]
        require(name and name not in seen, "缺少或重复镜头编号")
        seen.add(name)
        files = row["files"]
        require(files and row["entry"] in files, f"{name} 未锁定入口")
        for role in row.get("required", []):
            require(row["roles"].get(role) in files, f"{name} 缺少角色 {role}")
        for rel, expected in files.items():
            f = (root / rel).resolve()
            require(root in f.parents and not Path(rel).is_absolute(), "路径越界")
            require(f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == expected,
                    f"{name} 缺件或摘要不符 {rel}")
    return {"checked": len(rows), "scope": "inputs"}


def probe(f):
    data = json.loads(sp.check_output(["ffprobe", "-v", "error", "-show_streams",
                                      "-of", "json", f]))["streams"]
    return next(x for x in data if x["codec_type"] == "video")


def geometry(info):
    return info["width"], info["height"], Fraction(info["avg_frame_rate"])


def boards(video, plan, folder, before):
    info = probe(video)
    w, h, fps = geometry(info)
    count = int(info["nb_frames"])
    if before:
        ref = probe(before)
        require(geometry(ref) == (w, h, fps) and int(ref["nb_frames"]) == count,
                "对比需要同尺寸、帧率和帧数")
    folder.mkdir(parents=True, exist_ok=False)
    report = []
    for row in read(plan)["windows"]:
        name = row["id"]
        require(re.fullmatch("[a-zA-Z0-9_-]+", name) and name not in [r["id"] for r in report],
                "窗口编号重复或不合法")
        a, b = row["frames"]
        x, y, cw, ch = row["crop"]
        u, v = row.get("to", [x, y])
        require(all(type(i) is int for i in (a,b,x,y,cw,ch,u,v)), "需整数帧与像素")
        require(0 <= a < b <= count and b-a <= 120, "窗口超出范围或超过 120 帧")
        require(min(x,u,y,v) >= 0 and cw > 0 and ch > 0
                and max(x,u)+cw <= w and max(y,v)+ch <= h, "裁框越界")
        n = b-a
        cols = min(n, 4 if before else 6)
        inputs, graph = [], []
        for i, f in enumerate([before,video] if before else [video]):
            inputs.extend(["-noautorotate","-i",f])
            graph.append(f"[{i}:v]trim=start_frame={a}:end_frame={b},setpts=N/TB,"
                         f"crop={cw}:{ch}:{x}+({u-x})*n/{max(n-1,1)}:{y}+({v-y})*n/{max(n-1,1)}:exact=1,"
                         f"scale=240:200:force_original_aspect_ratio=decrease,pad=240:200:(ow-iw)/2:(oh-ih)/2,"
                         f"setsar=1[c{i}]")
        source = "[c0][c1]hstack=inputs=2," if before else "[c0]"
        graph.append(source+f"tile={cols}x{math.ceil(n/cols)}:nb_frames={n}:padding=2[out]")
        ff(*inputs, "-filter_complex", ";".join(graph), "-map","[out]","-frames:v","1",folder/(name+".png"))
        require((folder/(name+".png")).stat().st_size, "没有输出")
        report.append(dict(row, columns=cols, order="before,after" if before else "single"))
    require(report, "未提供动作窗口")
    return {"windows":report, "fps":str(fps), "review":"需人工复核动作和相邻切点"}


def measure(f):
    p = sp.run(["ffmpeg","-nostdin","-hide_banner","-nostats","-i",f,"-map","0:a:0",
                "-af","loudnorm=print_format=json","-f","null","-"],stderr=sp.PIPE,check=True)
    result = json.loads(p.stderr[p.stderr.rindex(b"{"):p.stderr.rindex(b"}")+1])
    return {k:result[k] for k in ("input_i","input_tp","input_lra")}


def envelope(f):
    raw = array.array("h", ff("-i", f, "-map","0:a:0","-ar","8000","-ac","1","-f","s16le","-"))
    if sys.byteorder != "little":
        raw.byteswap()
    return [sum(abs(x) for x in raw[i:i+8])/8 for i in range(0,len(raw),8)]


def displacement(ref, got):
    # Coarse energy check. Ambiguous beats or silence need human review.
    require(abs(len(ref)-len(got)) <= 40, "音频长度不符")
    offsets, unknown = [], []
    for a in range(0,min(len(ref),len(got)),1000):
        lo = max(80,a)
        hi = min(a+1000,len(ref)-80,len(got)-80)
        x = ref[lo:hi]
        if len(x) < 200 or max(x)<32:
            unknown.append(a)
            continue
        mean = sum(x)/len(x)
        x = [z-mean for z in x]
        norm = math.sqrt(sum(z*z for z in x))
        def score(lag):
            y = got[lo+lag:hi+lag]
            mu = sum(y)/len(y)
            den = norm*math.sqrt(sum((z-mu)**2 for z in y))
            return sum(u*v for u,v in zip(x,y))/den if den else -1
        scores = [(score(k),k) for k in range(-80,81)]
        best, lag = max(scores)
        if best < .65 or any(s >= best-.02 and abs(k-lag)>5 for s,k in scores):
            unknown.append(a)
        else:
            offsets.append([a,lag])
    return offsets, unknown


def replace(video, track, folder, ceiling):
    folder.mkdir(parents=True, exist_ok=False)
    out = folder/"preview.mp4"
    ff("-i",video,"-i",track,"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac",
       "-b:a","192k","-movflags","+faststart",out)
    def hashes(f):
        return ff("-i",f,"-map","0:v:0","-c","copy","-f","framehash","-")
    def clocks(f):
        return json.loads(sp.check_output(["ffprobe","-v","error","-show_entries",
          "stream=codec_type,start_time,duration","-of","json",f]))["streams"]
    require(hashes(video)==hashes(out),"视频包或时间戳变化")
    streams = clocks(out)
    require(abs(float(streams[0]["duration"])-float(streams[1]["duration"]))<.04 and
            abs(float(streams[0]["start_time"])-float(streams[1]["start_time"]))<.01, "音画起止不符")
    fx = measure(out)
    ref = envelope(track)
    offsets, unknown = displacement(ref,envelope(out))
    previous, skipped = displacement(envelope(video),ref)
    status = bool(offsets and previous and math.isfinite(float(fx["input_tp"])) and
                  float(fx["input_tp"]) <= ceiling and all(abs(k)<=3 for _,k in offsets+previous))
    return dict(output=out.name, video_packets_equal=True, measurements=fx, ceiling=ceiling,
                encoding_ms=offsets, prior_ms=previous, encoding_unverified_ms=unknown,
                prior_unverified_ms=skipped, technical=status, needs_listening=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="mode", required=True)
    cmd.add_parser("sources").add_argument("plan",type=Path)
    for mode in ("boards","replace"):
        p = cmd.add_parser(mode)
        p.add_argument("video",type=Path)
        p.add_argument("input",type=Path)
        p.add_argument("out",type=Path)
        if mode=="boards":
            p.add_argument("--before",type=Path)
        else:
            p.add_argument("--ceiling",type=float,default=-1)
    a=parser.parse_args()
    if a.mode=="sources":
        print(json.dumps(sources(a.plan)))
        return 0
    if a.mode=="boards":
        result=boards(a.video,a.input,a.out,a.before)
    else:
        result=replace(a.video,a.input,a.out,a.ceiling)
    (a.out/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    return 0 if result.get("technical",True) else 1


if __name__=="__main__":
    try:
        sys.exit(main())
    except (ValueError,TypeError,KeyError,IndexError,StopIteration,ZeroDivisionError,
            OSError,sp.CalledProcessError) as e:
        sys.exit(f"检查未完成 {e}")
