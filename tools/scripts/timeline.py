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


def recap(root, library, baseline=None):
    """Review only source folders. Never infer reuse rights or viewer approval."""
    types = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".wav", ".mp3",
             ".m4a", ".mp4", ".mov", ".py", ".js", ".ts", ".tsx", ".cjs", ".jsx", ".mjs"}
    def scan(base, folders):
        files = []
        for folder in folders:
            for f in folder.rglob("*"):
                if f.is_file() and f.suffix.lower() in types and not f.is_symlink():
                    rel = f.relative_to(base)
                    if not set(rel.parts).intersection({"node_modules", ".git", ".venv", "cache", "runtime"}):
                        files.append(rel.as_posix())
        return inventory(base, sorted(files)) if files else {}

    if not root.is_dir() or not library.is_dir():
        raise ValueError("需要已有项目和资源库")
    assets = scan(library, [library])
    known = {}
    for name, digest in assets.items():
        known.setdefault(digest, name)
    source = scan(root, [root/d for d in ("artwork", "animation", "audio", "storyboard")])
    if not source:
        raise ValueError("没有可检查的项目源文件")
    old = load(baseline) if baseline else {}
    if not isinstance(old, dict):
        raise ValueError("基线须为 snapshot 生成的相对路径与哈希表")
    lines = ["# 本期复盘候选", "", "仅供本机审查。内容相同只代表字节一致，授权、有效性和用户反馈需单独核对。", "",
             "| 源文件 | 基线比较 | 库内或本期复用 |", "|---|---|---|"]
    def cell(value):
        return value.replace("|", "｜").replace("\n", " ").replace("<", "＜").replace(">", "＞")
    first = {}
    for name, digest in source.items():
        status = "未比较" if not baseline else ("新增" if name not in old else
                  "相同" if old[name] == digest else "修改")
        match = "库内 " + known[digest] if digest in known else (
                "同本期 " + first[digest] if digest in first else "待筛选")
        first.setdefault(digest, name)
        lines.append(f"| {cell(name)} | {status} | {cell(match)} |")
    lines += ["", "## 人工判定", ""]
    for question in ("选哪些新增素材，来源和授权是什么", "哪些代码能跨题材复用",
                     "哪些功能已有实现，应该合并到哪里", "反馈对应什么版本、镜头和证据",
                     "哪些仅限单期，哪些已确认长期沿用", "哪些是风格案例，哪些是可独立试用的手法",
                     "重复文件、缺失依赖、本机路径如何处理", "哪些留本地、仅限私有或可脱敏公开",
                     "干净副本能否换题材出样，哪些部分仍未验证"):
        lines.append("- [ ] " + question)
    return "\n".join(lines) + "\n"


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
    p = sub.add_parser("recap")
    p.add_argument("root", type=Path)
    p.add_argument("library", type=Path)
    p.add_argument("report", type=Path)
    p.add_argument("--baseline", type=Path)
    a = parser.parse_args()
    if a.mode == "recap":
        report = recap(a.root, a.library, a.baseline)
        with a.report.open("x", encoding="utf8") as out:
            out.write(report)
        print(a.report)
        return 0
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
