"""Index reviewed style entries and build an offline gallery under runtime."""
import argparse
import json
import re
import sys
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
        if item.get("image"):
            item["image"] = media(item["image"], {".jpg",".jpeg",".webp",".png",".gif"})
        if item.get("clip"):
            item["clip"] = media(item["clip"], {".mp4",".webm"})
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
            'media-src \'self\' file:"><title>风格画廊 · AI Video Studio</title>'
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
                print("有效风格",len(data["items"]))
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
