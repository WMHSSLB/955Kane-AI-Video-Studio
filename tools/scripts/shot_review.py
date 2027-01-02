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


def frame_range(pair):
    require(isinstance(pair, list) and len(pair)==2 and all(type(i) is int for i in pair)
            and 0 <= pair[0] < pair[1], "需有效的左闭右开帧区间")
    return pair


def expectations(rows, spec):
    """Check an independent storyboard, never infer intent from the render list."""
    by_id = {row["id"]:row for row in rows}
    events = spec["events"]
    require(isinstance(events,list) and events, "缺少复看事件")
    seen = set()
    for event in events:
        require(isinstance(event,dict) and not set(event)-{
            "id","shot","frames","role","source","sha256","check","crop","focus"}, "未知复看字段")
        name = event["id"]
        require(isinstance(name,str) and name.strip() and name not in seen, "缺失或重复事件编号")
        seen.add(name)
        require(isinstance(event["check"],str) and event["check"].strip(), f"{name} 缺少复看问题")
        row = by_id[event["shot"]]
        start, end = frame_range(row["frames"])
        a,b = frame_range(event["frames"])
        focus = event.get("focus", (a+b-1)//2)
        require(type(focus) is int and start<=a<=focus<b<=end, f"{name} 复看事件在镜头外")
        if any(k in event for k in ("role","source","sha256")):
            role, src = event["role"], event["source"]
            require(role in row.get("required",[]) and row["roles"].get(role)==src and src in row["files"],
                    f"{name} 出演依赖不符 {role}")
            if "sha256" in event:
                require(row["files"][src]==event["sha256"], f"{name} 出演版本不符")
    return events


def sources(plan, expected=None):
    """References use exact relative paths. No alternate scene selection."""
    root = plan.resolve().parent
    seen = set()
    rows = read(plan)["shots"]
    require(isinstance(rows, list) and rows, "空镜头表")
    for row in rows:
        name = row["id"]
        require(name and name not in seen, "缺少或重复镜头编号")
        seen.add(name)
        if "frames" in row:
            frame_range(row["frames"])
        files = row["files"]
        require(files and row["entry"] in files, f"{name} 未锁定入口")
        for role in row.get("required", []):
            require(row["roles"].get(role) in files, f"{name} 缺少角色 {role}")
        for rel, digest in files.items():
            f = (root / rel).resolve()
            require(root in f.parents and not Path(rel).is_absolute(), "路径越界")
            require(f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == digest,
                    f"{name} 缺件或摘要不符 {rel}")
    result = {"checked": len(rows), "scope": "inputs"}
    if expected:
        result["expected_events"] = len(expectations(rows, read(expected)))
    return result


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


def evidence(video, plan, expected, folder):
    result = sources(plan, expected)
    events = read(expected)["events"]
    info = probe(video)
    width,height,fps = geometry(info)
    count = int(info["nb_frames"])
    require(fps>0 and Fraction(info["r_frame_rate"])==fps, "仅支持恒帧率正向成片")
    for event in events:
        require(event["frames"][1]<=count, "事件超过成片长度")
        if "crop" in event:
            x,y,w,h = event["crop"]
            require(all(type(i) is int for i in (x,y,w,h)) and min(x,y)>=0 and min(w,h)>1
                    and x+w<=width and y+h<=height, "复看区域超出画面")
    folder.mkdir(parents=True, exist_ok=False)
    results = []
    for number, event in enumerate(events,1):
        a,b = event["frames"]
        ids = sorted({a,event.get("focus",(a+b-1)//2),b-1})
        pick = "+".join(f"eq(n,{i})" for i in ids)
        tile = f"tile={len(ids)}x1:nb_frames={len(ids)}:padding=2"
        def row(label, size):
            w,h = size
            return (f"[{label}]scale={w}:{h}:force_original_aspect_ratio=decrease,"
                    f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,{tile}")
        graph = f"[0:v:0]select='{pick}',"
        if "crop" in event:
            x,y,w,h = event["crop"]
            crop = f"{w}:{h}:{x}:{y}"
            graph += (f"split[full][src];[src]crop={crop}:exact=1[detail];"
                      +row("full",(440,272))+"[top];"+row("detail",(440,216))
                      +"[bottom];[top][bottom]vstack=shortest=1[out]")
        else:
            graph += "null[full];"+row("full",(440,272))+"[out]"
        target = folder/f"event-{number:03}.png"
        ff("-xerror","-noautorotate","-i",video,"-filter_complex",graph,
           "-map","[out]","-frames:v","1",target)
        require(target.is_file() and target.stat().st_size, "抽帧失败")
        results.append(dict(event, sampled=ids, sheet=target.name))
    return dict(result, events=results, fps=str(fps), video=video.name,
                review="待人工复看角色、动作、数字及前后镜头。图中左至右为抽样帧，下排为可选裁框。")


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
    source = cmd.add_parser("sources")
    source.add_argument("plan",type=Path)
    source.add_argument("--expect",type=Path,help="独立台本事件清单")
    ev = cmd.add_parser("evidence",help="按台本核对输入并输出成片复看图")
    for name in ("video","plan","expect","out"):
        ev.add_argument(name,type=Path)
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
        print(json.dumps(sources(a.plan,a.expect)))
        return 0
    if a.mode=="evidence":
        result=evidence(a.video,a.plan,a.expect,a.out)
    elif a.mode=="boards":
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
