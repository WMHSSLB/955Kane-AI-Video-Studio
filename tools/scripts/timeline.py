"""Validate a timeline, locate earlier feedback, or inventory recovery files."""
import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def index(path):
    doc = load(path)
    items = {}
    if Fraction(str(doc["fps"])) <= 0 or type(doc["total"]) != int or doc["total"] <= 0:
        raise ValueError("无效帧率或总帧数")
    for row in doc["items"]:
        uid, a, b = row["id"], row["start"], row["end"]
        if not isinstance(uid, str) or not uid.strip() or uid in items:
            raise ValueError(f"编号无效或重复 {uid}")
        if type(a) != int or type(b) != int or not 0 <= a < b <= doc["total"]:
            raise ValueError(f"区间越界 {uid}")
        if row["kind"] not in ("speech", "shot", "action", "sound"):
            raise ValueError(f"类型无效 {uid}")
        items[uid] = row
    if not items:
        raise ValueError("空时间轴")
    for uid, row in items.items():
        for ref in row.get("links", []):
            if ref == uid or ref not in items:
                raise ValueError(f"无效关联 {uid} → {ref}")
        if row.get("track") and not isinstance(row["track"], str):
            raise ValueError(f"无效轨道 {uid}")
    tails = {}
    for row in sorted(items.values(), key=lambda r: r["start"]):
        track = row.get("track")
        if not track:
            continue
        if row["start"] < tails.get(track, 0) and not row.get("overlap_reason"):
            raise ValueError(f"同轨重叠未注明原因 {row['id']}")
        tails[track] = max(row["end"], tails.get(track, 0))
    return doc, items


def locate(old, new, frame):
    source, rows = index(old)
    target, current = index(new)
    if not 0 <= frame < source["total"]:
        raise ValueError("旧版帧号越界")
    found = []
    for uid, row in rows.items():
        if row["start"] <= frame < row["end"]:
            dest = current.get(uid)
            if not dest or dest["kind"] != row["kind"]:
                found.append({"id": uid, "status": "无同类对应项，请人工定位"})
                continue
            offset = Fraction(frame-row["start"], row["end"]-row["start"])
            f = dest["start"] + int(offset*(dest["end"]-dest["start"]))
            found.append({"id": uid, "candidate_frame": f,
                          "seconds": float(f/Fraction(str(target["fps"]))),
                          "links": dest.get("links", [])})
    if not found:
        raise ValueError("旧版此处无记录")
    return found


def inventory(root, paths):
    root = root.resolve(strict=True)
    result = {}
    for name in paths:
        if not isinstance(name, str) or Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("仅允许根目录内相对文件")
        f = (root/name).resolve(strict=True)
        if root not in f.parents or not f.is_file():
            raise ValueError(f"文件越界或无效 {name}")
        digest = hashlib.sha256()
        with f.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1048576), b""):
                digest.update(chunk)
        result[name] = digest.hexdigest()
    if not result:
        raise ValueError("文件清单为空")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("check").add_argument("file", type=Path)
    p = sub.add_parser("locate")
    p.add_argument("old", type=Path)
    p.add_argument("new", type=Path)
    p.add_argument("frame", type=int)
    for cmd in ("snapshot", "verify"):
        p = sub.add_parser(cmd)
        p.add_argument("root", type=Path)
        p.add_argument("manifest", type=Path)
        if cmd == "snapshot":
            p.add_argument("files", nargs="+")
    a = parser.parse_args()
    if a.mode == "check":
        print("有效条目", len(index(a.file)[1]))
    elif a.mode == "locate":
        result = locate(a.old, a.new, a.frame)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(any("status" in r for r in result))
    elif a.mode == "snapshot":
        saved = inventory(a.root, a.files)
        with a.manifest.open("x", encoding="utf8") as out:
            json.dump(saved, out, ensure_ascii=False, indent=2)
        print("已登记", len(saved))
    else:
        saved = load(a.manifest)
        if not isinstance(saved, dict):
            raise ValueError("清单格式无效")
        actual = inventory(a.root, saved)
        changed = [name for name in saved if saved[name] != actual[name]]
        if changed:
            raise ValueError(f"文件发生变化 {changed}")
        print("已核对", len(actual))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, ZeroDivisionError, TypeError) as exc:
        sys.exit(f"时间轴或依赖检查失败 {exc}")
