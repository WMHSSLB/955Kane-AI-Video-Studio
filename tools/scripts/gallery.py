"""Index reviewed style entries and build an offline gallery with portable previews."""
import argparse
from fractions import Fraction
from datetime import date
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
           "-show_entries", "stream=codec_type,duration,width,height,avg_frame_rate:format=duration",
           "-of", "json", str(ROOT/name)]
    try:
        data = json.loads(subprocess.check_output(cmd, timeout=20))
        stream = next(s for s in data["streams"] if s["codec_type"] == "video")
        return stream, data.get("format", {})
    except (StopIteration, KeyError, OSError, subprocess.SubprocessError, ValueError) as exc:
        raise ValueError(f"请检查本机 ffprobe 和媒体 {name}") from exc


def describe(name, stream):
    w, h = stream["width"], stream["height"]
    ratio = Fraction(w, h).limit_denominator(32)
    result = dict(width=w, height=h, ratio=f"{ratio.numerator}:{ratio.denominator}",
                  bytes=(ROOT/name).stat().st_size)
    rate = stream.get("avg_frame_rate")
    if rate and rate != "0/0" and name.lower().endswith((".mp4", ".webm")):
        result["fps"] = round(float(Fraction(rate)), 3)
    return result


def enrich(item, tax):
    uid = item["id"]
    rating = item.setdefault("rating", "未评价")
    if rating not in tax["ratings"]:
        raise ValueError(f"{uid} 未知认可状态")
    for key in ("also", "subject", "technology", "used", "blend"):
        vals = item.get(key, [])
        if not isinstance(vals, list) or any(not isinstance(v, str) or not v.strip() for v in vals):
            raise ValueError(f"{uid} {key} 需要标签列表")
    for used in item.get("used", []):
        date.fromisoformat(used)
    if item.get("cost") is not None and item["cost"] not in ("低", "中", "高"):
        raise ValueError(f"{uid} 未知复杂度")
    if item.get("also") and item["category"] != "表现手法":
        raise ValueError(f"{uid} 关联手法分组仅用于表现手法")
    # Normalize old combined dimensions in memory without changing user's source files.
    dims = item["dimensions"]
    for old, new in (("B02","B05"), ("B01","B02"), ("D03","D05")):
        for tag in dims.get(old, [])[:]:
            if tag in tax["dimensions"][new]["tags"]:
                dims[old].remove(tag)
                if tag not in dims.setdefault(new, []):
                    dims[new].append(tag)
        if old in dims and not dims[old]:
            del dims[old]
    if item.get("technique") == "镜头语言":
        item["technique"] = "景别与视角" if "B05" in dims else "镜头运动"
    if item.get("technique") == "场景调度":
        item["technique"] = "构图与场面调度"
    words = [item[k] for k in ("id","category","title","why","method","risk","state","technique",
                               "free","subject","technology","cost","feature","also","blend","intent","scope") if k in item]
    for key, values in dims.items():
        words.extend([tax["dimensions"][key]["name"], *values])
    text = json.dumps(words, ensure_ascii=False).casefold()
    for key, aliases in tax["aliases"].items():
        group = [key, *aliases]
        if any(word.casefold() in text for word in group):
            text += " " + " ".join(group).casefold()
    item["searchText"] = text


def classify(item):
    uid = item["id"]
    item["mediaInfo"] = {}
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
            item["mediaInfo"][ratio] = describe(name, stream)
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
        item["mediaInfo"]["clip"] = describe(name, stream)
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
        item.setdefault("kind", "实际案例")
        item.setdefault("intent", [])
        item.setdefault("dimensions", {})
        for key, choices in [("kind","kinds"), ("state","states")]:
            if item[key] not in tax[choices]:
                raise ValueError(f"{uid} {key}")
        for key in ("title","why","risk","method"):
            if not isinstance(item[key], str) or not item[key].strip():
                raise ValueError(f"{uid} {key}")
        if not isinstance(item["dimensions"],dict):
            raise ValueError(f"{uid} 缺少维度")
        for key in item["dimensions"]:
            if key not in tax["dimensions"]:
                raise ValueError(f"{uid} 未知维度 {key}")
        for values in [item["scope"],*item["dimensions"].values()] + ([] if item["intent"] == [] else [item["intent"]]):
            if not isinstance(values,list) or not values or not all(isinstance(s,str) and s.strip() for s in values):
                raise ValueError(f"{uid} 需要非空标签列表")
        if not set(item["scope"]).issubset(tax["scopes"]):
            raise ValueError(f"{uid} 使用范围不符")
        if item["state"] in ("已验证","已试验") and not item.get("evidence"):
            raise ValueError(f"{uid} 缺少试验证据")
        classify(item)
        enrich(item, tax)
        if not isinstance(item.get("approval",{}),dict):
            raise ValueError(f"{uid} 认可范围须按项记录")
        if not isinstance(item.get("related",[]),list):
            raise ValueError(f"{uid} 关联项须为列表")
        entries.append(item)
    for item in entries:
        if not set(item.get("related",[])).issubset(ids):
            raise ValueError(f"{item['id']} 关联条目不存在")
    return {"taxonomy":tax,"items":entries}


# Only the private edition packages reviewed references.
PACKAGE_ENTRIES = False
BEGIN = "<!-- gallery:start -->"
END = "<!-- gallery:end -->"


def preview(items):
    from html import escape

    def label(value):
        return re.sub(r"([^\w ·，。！？、：“”《》（）…—])", lambda m: f"&#{ord(m[0])};",
                      " ".join(value.split()))

    rows = [BEGIN, "", "## 风格预览", ""]
    active = [x for x in items if x["state"] != "已停用"]
    if not active:
        rows.extend(["当前为空白库。下载后打开交互画廊，点「组合创作」即可从零搭配风格。",
                     "按[模板](template.md)添加素材后，在本机重新构建即可预览。", ""])
    for category in ("视频风格", "封面风格", "表现手法"):
        group = [x for x in active if x["category"] == category]
        if not group:
            continue
        rows.extend([f"### {category}", ""])
        for x in group:
            title = label(x["title"])
            tags = [x.get("technique"), *x["intent"]]
            rows.extend([f'**[{title}](entries/{x["id"]}/style.json)**　' +
                         " · ".join(label(v) for v in tags if v), ""])
            if "covers" in x:
                rows.extend([" | ".join(RATIOS), " | ".join(["---"]*4),
                             " | ".join(f'[![{k}](../{x["covers"][k]})](../{x["covers"][k]})'
                                        for k in RATIOS), ""])
            else:
                link = x.get("clip") or x.get("image")
                if x.get("image"):
                    rows.extend([f'[<img src="../{escape(x["image"])}" width="400" alt="{title}">](../{link})', ""])
                if x.get("clip"):
                    rows.extend([f'[查看 {x["seconds"]:g} 秒片段](../{link})', ""])
            rows.extend([label(x.get("feature") or x["why"]), ""])
    return "\n".join(rows + [END])


def bundled(data, html, verify):
    path = STYLES/"README.md"
    text = read(path)
    if text.count(BEGIN) != 1 or text.count(END) != 1 or text.index(BEGIN) > text.index(END):
        raise ValueError("请检查风格说明中的画廊标记")
    updated = text.split(BEGIN)[0] + preview(data["items"]) + text.split(END)[1]
    for target, value in [(STYLES.parent/"gallery.html", html), (path, updated)]:
        if target.resolve() != target or ROOT not in target.resolve().parents:
            raise ValueError("画廊输出不可重定向")
        if verify:
            if not target.is_file() or read(target) != value:
                raise ValueError(f"{target.name} 已过期，请运行 gallery.py build")
        else:
            target.write_bytes(value.encode("utf8"))


def render(data):
    js = read(Path(__file__).with_name("gallery.js"))
    payload = json.dumps(data,ensure_ascii=False).replace("<",r"\u003c")
    html = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
            'style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; img-src \'self\' file:; '
            'media-src \'self\' file:"><title>创作参考库 · AI Video Studio</title>'
            '<body><script>const catalog='+payload+';\n'+js+'</script></body></html>')
    return html, payload


def build(verify=False):
    data = collect()
    html, payload = render(data)
    package = data if PACKAGE_ENTRIES else dict(data, items=[])
    bundled(package, render(package)[0], verify)
    if verify:
        return
    out = ROOT/"runtime"
    out.mkdir(exist_ok=True)
    if out.resolve() != out:
        raise ValueError("输出目录不可重定向")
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
                package = data if PACKAGE_ENTRIES else dict(data, items=[])
                bundled(package, render(package)[0], True)
                print("有效参考",len(data["items"]))
            else:
                for row in data["items"]:
                    text = row["searchText"]+" "+row["rating"]
                    if all((t[1:].casefold() not in text) if t.startswith("!") else
                           (t.casefold() in text) for t in a.terms):
                        print(row["id"],row["title"],row["state"])
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
        sys.exit(f"风格库检查失败 {exc}")
