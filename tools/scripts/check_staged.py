"""Inspect the Git index only. No network access or changes to staged content."""
import re
import subprocess
import sys
from pathlib import PurePosixPath as Path


def git(*args):
    return subprocess.check_output(["git", *args])


def names(*args):
    return {p.decode("utf8") for p in git(*args).split(b"\0") if p}


TEXT = {".md", ".txt", ".py", ".json", ".html", ".css", ".js", ".ts",
        ".tsx", ".jsx", ".mjs", ".yml", ".yaml", ".sh", ".ps1", ".toml"}
SPECIAL = {".gitignore", ".gitattributes", "LICENSE", "tools/scripts/hooks/pre-commit"}
SENSITIVE = re.compile(
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|"
    r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{40,}|sk-[\w-]{28,}|AKIA[A-Z0-9]{16})|"
    r"https?://[^/\s:@]+:[^/\s@]+@|"
    r"""(?im:^[ \t]*["']?(?:api[_-]?key|access[_-]?token|password|secret|github_token)["']?\s*[:=]\s*["']?[^\s"'$<]{10,})|"""
    r"(?i:data:[^\s;]+;base64,|\b[a-z]:[\\/](?:users|workspace|documents and settings)[\\/]|/(?:Users|home)/[\w.-]+/)"
)


def reason(name, mode, oid, ignored):
    path = Path(name)
    parts = [part.casefold() for part in path.parts]
    leaf = parts[-1]
    if mode not in ("100644", "100755"):
        return "禁止链接或嵌套仓库"
    if name in ignored:
        return "命中忽略规则，包括强制暂存文件"
    if parts[0] in {"projects", "modules", "runtime"} and name != parts[0] + "/README.md":
        return "单期或本机数据"
    if ({"private", ".runtime", ".venv", "node_modules", "__pycache__"} & set(parts)
            or leaf.startswith(".env") or ".local." in leaf or leaf in
            {"local.json", "credentials.json", "secrets.json", ".npmrc", "id_rsa"}):
        return "本机配置或私有资料"
    if name not in SPECIAL and path.suffix.lower() not in TEXT:
        return "媒体、归档或非白名单格式"
    if int(git("cat-file", "-s", oid)) > 2 * 1024 * 1024:
        return "文本超过 2 MiB"
    data = git("cat-file", "blob", oid)
    if b"\0" in data or data.startswith(b"version https://git-lfs.github.com/spec/"):
        return "二进制或 LFS 指针"
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return "需要 UTF-8 文本"
    if name == "knowledge/creator.md" and any(
            line.startswith("- ") and len(line.split()) > 1 and line not in (
                "- 目标受众与发布平台", "- 已确认的画面和动画品质要求", "- 角色与声音的本地资源编号",
                "- 偏好、禁用项和允许自由发挥的部分", "- 已认可风格的依据与适用范围")
            for line in text.splitlines()):
        return "公开偏好模板请保持空白，个人偏好写入 creator.local.md"
    if SENSITIVE.search(text):
        return "可能含凭据、本机路径或内嵌媒体"


def main():
    git("diff", "--cached", "--check")
    changed = names("diff", "--cached", "--name-only", "--no-renames", "--diff-filter=ACMT", "-z")
    ignored = names("ls-files", "-ci", "--exclude-standard", "-z")
    problems = []
    for line in git("ls-files", "--stage", "-z").split(b"\0"):
        if not line:
            continue
        info, raw = line.split(b"\t", 1)
        mode, oid, stage = info.decode().split()
        name = raw.decode("utf8")
        if stage != "0":
            sys.exit("存在未解决的冲突")
        if name in changed:
            issue = reason(name, mode, oid, ignored)
            if issue:
                problems.append(f"{name} — {issue}")
    if problems:
        sys.exit("提交已阻止，请检查暂存区，不会删除本地文件。\n" + "\n".join(problems))
    print(f"暂存区检查通过，检查 {len(changed)} 个新增或变更文件。")


if __name__ == "__main__":
    main()
