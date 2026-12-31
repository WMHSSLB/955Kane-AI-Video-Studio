"""Index reviewed style entries and build an offline gallery under runtime."""
import argparse
import json
import re
import sys
import subprocess
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
STYLES = ROOT / "knowledge/styles"


def read(p):
    return p.read_text(encoding="utf-8-sig")


def media(name, extensions):
    if not isinstance(name, str) or "\\" in name or ":" in name or ".." in name.split("/"):
        raise ValueError(f"非法资源路径 {name}")
    f = (ROOT/name).resolve(strict=True)
    if ROOT not in f.parents or f.suffix.lower() not in extensions or not f.is_file():
        raise ValueError(f"资源类型或位置错误 {name}")
    return "../"+quote(f.relative_to(ROOT).as_posix())


RATIOS = ("16:9", "9:16", "4:3", "3:4")
IMAGES = {".jpg", ".jpeg", ".webp", ".png", ".gif"}


def probe(name):
    # Only inspect local media, never resolve a network playlist.
    cmd = ["ffprobe", "-v", "error", "-protocol_whitelist", "file",
           "-format_whitelist", "mov,matroska,webm,image2,jpeg_pipe,png_pipe,webp_pipe,gif",
           "-show_entries", "stream=codec_type,duration,width,height:format=duration",
           "-of", "json", str(ROOT/name)]
    try:
        data = json.loads(subprocess.check_output(cmd, timeout=20))
        stream = next(s for s in data["streams"] if s["codec_type"] == "video")
        return stream, data.get("format", {})
    except (StopIteration, KeyError, OSError, subprocess.SubprocessError, ValueError) as exc:
        raise ValueError(f"请检查本机 ffprobe 和媒体 {name}") from exc


def classify(item):
    uid = item["id"]
    category = item.setdefault("category", "表现手法")
    if category not in ("视频风格", "封面风格", "表现手法"):
        raise ValueError(f"{uid} 分类无效")
    if category == "封面风格":
        covers = item.get("covers")
        if item.get("clip") or not isinstance(covers, dict) or set(covers) != set(RATIOS):
            raise ValueError(f"{uid} 需要四种封面画幅")
        for ratio in RATIOS:
            name = covers[ratio]
            covers[ratio] = media(name, IMAGES)
            stream, _ = probe(name)
            w, h = stream["width"], stream["height"]
            a, b = map(int, ratio.split(":"))
            if min(w,h) <= 0 or abs(w*b-h*a) > max(a,b):
                raise ValueError(f"{uid} {ratio} 尺寸错误 {w}×{h}")
        item["image"] = covers["16:9"]
        return
    if "covers" in item:
        raise ValueError(f"{uid} 封面应单独登记")
    if item.get("image"):
        item["image"] = media(item["image"], IMAGES)
    if category == "视频风格":
        if not item.get("clip") or not isinstance(item.get("feature"), str) or not item["feature"].strip():
            raise ValueError(f"{uid} 需要 10 秒样片和核心特点")
    else:
        group = item.setdefault("technique", "其他")
        if not isinstance(group, str) or not group.strip():
            raise ValueError(f"{uid} 缺少手法分组")
    if item.get("clip"):
        name = item["clip"]
        item["clip"] = media(name, {".mp4", ".webm"})
        stream, info = probe(name)
        seconds = float(stream.get("duration", info.get("duration", 0)))
        length = float(info.get("duration", seconds))
        if not 0 < seconds < float("inf"):
            raise ValueError(f"{uid} 无有效时长")
        if category == "视频风格" and not all(abs(n-10) <= 0.001 for n in (seconds, length)):
            raise ValueError(f"{uid} 样片必须为 10 秒，当前画面 {seconds:g} 秒，容器 {length:g} 秒")
        item["seconds"] = round(seconds, 3)


def collect():
    tax = json.loads(read(STYLES/"taxonomy.json"))
    entries, ids = [], set()
    for path in sorted(STYLES.glob("entries/*/style.json")):
        if STYLES not in path.resolve().parents:
            raise ValueError("条目越界")
        item = json.loads(read(path))
        uid = item["id"]
        if not re.fullmatch("[a-z0-9-]+", uid) or uid != path.parent.name or uid in ids:
            raise ValueError(f"检查风格编号 {uid}")
        ids.add(uid)
        for key, choices in [("kind","kinds"), ("state","states")]:
            if item[key] not in tax[choices]:
                raise ValueError(f"{uid} {key}")
        for key in ("title","why","risk","method"):
            if not isinstance(item[key], str) or not item[key].strip():
                raise ValueError(f"{uid} {key}")
        if not isinstance(item["dimensions"],dict) or not item["dimensions"]:
            raise ValueError(f"{uid} 缺少维度")
        for key in item["dimensions"]:
            if key not in tax["dimensions"]:
                raise ValueError(f"{uid} 未知维度 {key}")
        for values in [item["intent"],item["scope"],*item["dimensions"].values()]:
            if not isinstance(values,list) or not values or not all(isinstance(s,str) and s.strip() for s in values):
                raise ValueError(f"{uid} 需要非空标签列表")
        if not set(item["scope"]).issubset(tax["scopes"]):
            raise ValueError(f"{uid} 使用范围不符")
        if item["state"] in ("已验证","已试验") and not item.get("evidence"):
            raise ValueError(f"{uid} 缺少试验证据")
        classify(item)
        if not isinstance(item.get("approval",{}),dict):
            raise ValueError(f"{uid} 认可范围须按项记录")
        if not isinstance(item.get("related",[]),list):
            raise ValueError(f"{uid} 关联项须为列表")
        entries.append(item)
    for item in entries:
        if not set(item.get("related",[])).issubset(ids):
            raise ValueError(f"{item['id']} 关联条目不存在")
    return {"taxonomy":tax,"items":entries}


def build():
    data = collect()
    out = ROOT/"runtime"
    out.mkdir(exist_ok=True)
    if out.resolve() != out:
        raise ValueError("输出目录不可重定向")
    js = read(Path(__file__).with_name("gallery.js"))
    payload = json.dumps(data,ensure_ascii=False).replace("<",r"\u003c")
    html = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
            'style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; img-src \'self\' file:; '
            'media-src \'self\' file:"><title>创作参考库 · AI Video Studio</title>'
            '<body><script>const catalog='+payload+';\n'+js+'</script></body></html>')
    (out/"styles.local.json").write_text(payload,encoding="utf8")
    (out/"gallery.html").write_text(html,encoding="utf8")
    print("runtime/gallery.html",len(data["items"]),"条")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["check","build","search"])
    p.add_argument("terms",nargs="*")
    a=p.parse_args()
    try:
        if a.action=="build":
            build()
        else:
            data=collect()
            if a.action=="check":
                print("有效参考",len(data["items"]))
            else:
                for row in data["items"]:
                    text=json.dumps(row,ensure_ascii=False)
                    for key,aliases in data["taxonomy"]["aliases"].items():
                        if key in text:
                            text+=" "+" ".join(aliases)
                    if all(t.casefold() in text.casefold() for t in a.terms):
                        print(row["id"],row["title"],row["state"])
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
        sys.exit(f"风格库检查失败 {exc}")
