"""Offline project manager for 955Kane AI Video Studio."""
import argparse
import datetime
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
AREAS = ("modules", "projects")
WORK = ROOT / "workflows"
TEMPLATES = WORK / "templates"


def read(path):
    return path.read_text(encoding="utf-8-sig")


def require(test, message):
    if not test:
        raise ValueError(str(message))


def layout():
    data = json.loads(read(ROOT / "config/studio.json"))
    mods = data["modules"]
    dirs = data["projects"]
    require(len(set(mods)) == len(mods) == len(dirs) == 10, "检查模块和目录数量")
    for i, name in enumerate(mods, 1):
        require(re.fullmatch(f"{i:02}-[a-z-]+", name), "模块顺序或名称错误")
    for name in dirs:
        require(re.fullmatch("[a-z-]+", name), "工作目录名无效")
    return mods, dirs, data["trial"]


def keys(area):
    base = ROOT / area
    require(base.resolve() == base, "项目区不支持重定向路径")
    return {p.name for p in base.iterdir() if p.is_dir()}


def listing():
    left, right = map(keys, AREAS)
    for key in sorted(left | right):
        print(key, "已配对" if key in left & right else "缺少对应目录")
    require(left == right, "请核对 modules 与 projects")
    return sorted(left)


def template(name, **values):
    raw = read(TEMPLATES / (name + ".md"))
    for field, value in values.items():
        raw = raw.replace("{{" + field + "}}", value)
    require("{{" not in raw, "模板字段未填 " + name)
    return raw


def pages(key):
    mods, dirs, trial = layout()
    result = {}
    links = [f"# {key} · 执行记录\n", f"[模块区](../README.md) · [项目状态](../../projects/{key}/README.md)\n"]
    for name in mods:
        title = read(WORK / "modules" / (name + ".md")).splitlines()[0].lstrip("# ")
        links.append(f"- [{title}]({name}/README.md)")
        result[("modules", name)] = template("module", key=key, title=title, navigation=(
            f"[本期模块](../README.md) · [通用制作方法](../../../workflows/modules/{name}.md) · "
            f"[项目状态](../../../projects/{key}/README.md)"))
    result[("modules", "")] = "\n".join(links)
    links = []
    for name, purpose in dirs.items():
        links.append(f"- [{name}/]({name}/README.md)　{purpose}")
        result[("projects", name)] = f"# {name}\n\n{purpose}。\n\n[本期首页](../README.md)"
    suggestion = "{variants} 套，每套约 {seconds} 秒，{width}×{height}，{fps} fps".format(**trial)
    result[("projects", "")] = template("project", key=key, trial=suggestion, navigation=(
        f"[项目区](../README.md) · [本期模块](../../modules/{key}/README.md) · "
        "[制作路线](../../workflows/production.md)"), folders="\n".join(links))
    return result


def create(name):
    require(re.fullmatch(r"[\w.-]+", name) and not name.endswith("."), "请使用中英文、数字、下划线、点或短横线，末尾不用点")
    key = f"{datetime.date.today()}-{name}"
    documents = pages(key)
    for area in AREAS:
        require(key.casefold() not in {k.casefold() for k in keys(area)}, "项目已存在，请沿用或追加编号")
    created = []
    try:
        for area in AREAS:
            dest = ROOT / area / key
            dest.mkdir()
            created.append(dest)
        for (area, sub), content in documents.items():
            dest = ROOT / area / key / sub
            if sub:
                dest.mkdir()
                created.append(dest)
            file = dest / "README.md"
            with file.open("x", encoding="utf8", newline="\n") as f:
                created.append(file)
                f.write(content.strip() + "\n")
    except OSError:
        for p in reversed(created):
            try:
                if p.is_dir():
                    p.rmdir()
                else:
                    p.unlink()
            except OSError as exc:
                print("检查未清理路径", exc, file=sys.stderr)
        raise
    print(key)


def check():
    docs = {ROOT/"GIT.md", ROOT/"tools/scripts/hooks/README.md", ROOT/"GUIDE.md", ROOT/"README.md", ROOT/"AGENTS.md", ROOT/"CHANGELOG.md"}
    for name in "config tools tools/scripts workflows workflows/modules workflows/templates modules projects library references knowledge runtime".split():
        docs.add(ROOT/name/"README.md")
    for area in ("library", "knowledge"):
        docs.update(p/"README.md" for p in (ROOT/area).iterdir() if p.is_dir() and not p.name.startswith("."))
    docs.update(WORK.rglob("*.md"))
    docs.update((ROOT/"tools").glob("*.md"))
    docs.add(ROOT/"knowledge/creator.md")
    json.loads(read(ROOT/"tools/manifest.json"))
    key_list = listing()
    for key in key_list:
        require(re.fullmatch(r"\d{4}-\d\d-\d\d-[\w.-]+", key), "名称异常 "+key)
        datetime.date.fromisoformat(key[:10])
        for area, sub in pages(key):
            docs.add(ROOT/area/key/sub/"README.md")
    pages("2000-01-01-check")
    for p in sorted(docs):
        text = read(p)
        require(text.strip(), f"空文件 {p}")
        for link in re.findall(r"\]\(([^)]+)\)", text):
            if link.startswith(("https:", "http:", "#")):
                continue
            target = (p.parent / link.split("#")[0]).resolve()
            require(ROOT in target.parents and target.exists(), f"断链 {p} -> {link}")
    print(f"结构检查通过 · {len(docs)} 份文档 · {len(key_list)} 个配对项目")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("check")
    sub.add_parser("list")
    sub.add_parser("new").add_argument("name")
    args = cli.parse_args()
    if args.action == "new":
        create(args.name)
    elif args.action == "check":
        check()
    elif not listing():
        print("尚未立项")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(str(exc))
