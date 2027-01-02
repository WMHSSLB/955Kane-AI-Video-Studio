"""检索本地素材，核对载入器记录的依赖。"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
BASE="library/"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def safe(name):
    path = Path(name)
    if (not name or path.is_absolute() or path.as_posix()!=name or ".." in path.parts
            or ":" in name or "\\" in name or not path.parts):
        raise ValueError("素材路径不合法 "+name)


def load(name):
    safe(name)
    f=ROOT/BASE/name
    if f.resolve()!=f:
        raise ValueError("拒绝链接 "+name)
    return f.read_bytes()


def search(query):
    catalog=json.loads(load("catalog.json"))
    found=[]
    for name,r in catalog.items():
        fields=" ".join([name,r["id"],r.get("sequence",""),*r.get("tags",[])]).casefold()
        if all(q in fields for q in query.casefold().split()):
            found.append((r.get("sequence",""),r.get("step",0),r["id"],name,r.get("tags",[])))
    for seq,step,uid,name,tags in sorted(found):
        print(uid, f"{seq}/{step}" if seq else "", " ".join(tags), BASE+name)
    return int(not found)


def tracking(paths):
    # Do not infer a backup from a readable file or a parent repository.
    if not (ROOT/".git").exists():
        return {}
    try:
        tracked=set(git("ls-files","-z","--",BASE).decode().split("\0"))
        p=subprocess.run(["git","check-ignore","--stdin","-z"], cwd=ROOT,
                         input=("\0".join(paths)+"\0").encode(),capture_output=True)
        if p.returncode not in (0,1):
            return {}
        ignored=set(p.stdout.decode().split("\0"))
        return {n:"tracked" if n in tracked else "ignored" if n in ignored else "untracked" for n in paths}
    except (OSError,subprocess.CalledProcessError):
        return {}


def audit(args):
    catalog=json.loads(load("catalog.json"))
    doc=json.loads(args.dependencies.read_text(encoding="utf-8-sig"))
    if isinstance(doc,dict):
        doc=[dict(path=n,sha256=h) for n,h in doc.items()]
    if not isinstance(doc,list) or not doc:
        raise ValueError("缺少实际依赖")
    names={}
    for row in doc:
        n,h=row["path"],row["sha256"]
        if not n.startswith(BASE) or not re.fullmatch("[0-9a-f]{64}",h) or n in names:
            raise ValueError("需唯一的 library/ 路径和 SHA-256 "+n)
        safe(n[len(BASE):])
        names[n]=h
    state=tracking(names)
    records=[]
    for n,expected in names.items():
        key=n[len(BASE):]
        ref=catalog.get(key,{})
        problems=[]
        digest=None
        try:
            content=load(key)
            digest=hashlib.sha256(content).hexdigest()
            if digest!=expected:
                problems.append("实际文件与快照不符")
            if ref and (digest!=ref["sha256"] or len(content)!=ref["bytes"]):
                problems.append("实际文件与素材库不符")
        except (OSError,ValueError):
            problems.append("缺失或不可安全读取")
        if not ref and key not in {"catalog.json"}:
            problems.append("未登记")
        status=state.get(n,"unknown")
        if args.require_tracked and status!="tracked":
            problems.append("无法确认 Git 跟踪")
        records.append(dict(path=n,id=ref.get("id"),expected=expected,sha256=digest,git=status,
                            usage=ref.get("usage","用途未声明，请核对授权"),errors=problems))
    groups = {}
    for name, item in catalog.items():
        groups.setdefault(item["sha256"],set()).add(BASE+name)
    for item in records:
        if item["sha256"]:
            groups.setdefault(item["sha256"],set()).add(item["path"])
    duplicates = {r["path"]: sorted(groups[r["sha256"]]-{r["path"]})
                  for r in records if r["sha256"] and len(groups[r["sha256"]])>1}
    summary = dict(unreadable=sum(r["sha256"] is None for r in records),
                   local_only=sum(r["sha256"] is not None and r["git"] in ("ignored","untracked") for r in records),
                   registered=sum(r["path"][len(BASE):] in catalog for r in records),
                   tracked=sum(r["git"]=="tracked" for r in records),
                   unverified=sum(r["git"]=="unknown" for r in records))
    result=dict(files=records,failed=sum(bool(r["errors"]) for r in records),
                summary=summary, same_content=duplicates)
    text=json.dumps(result,ensure_ascii=False,indent=2)
    if args.report:
        with args.report.open("x",encoding="utf8") as out:
            out.write(text+"\n")
        for r in records:
            if r["errors"]:
                print(r["path"],*r["errors"])
        print("状态计数",summary,"同内容路径数",len(duplicates))
        print(len(records),"项，失败",result["failed"],"未确认跟踪",sum(r["git"]!="tracked" for r in records))
    else:
        print(text)
    return int(bool(result["failed"]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--find",help="按编号、路径、动作检索，多词取交集")
    mode.add_argument("--dependencies",type=Path,help="核对实际使用的本地素材快照")
    parser.add_argument("--report",type=Path)
    parser.add_argument("--require-tracked",action="store_true")
    args=parser.parse_args()
    if (args.report or args.require_tracked) and not args.dependencies:
        parser.error("报告及跟踪检查需要 --dependencies")
    try:
        if args.find is not None:
            sys.exit(search(args.find))
        if args.dependencies:
            sys.exit(audit(args))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
