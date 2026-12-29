"""Offline inventory. Reports available commands without installing software."""
import argparse
import datetime
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
WIN = os.name == "nt"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def find(name, folder, local):
    if name in local:
        candidate = ROOT / local[name]
        return str(candidate.resolve()) if candidate.is_file() else None
    exe = name + (".cmd" if name == "npm" else ".exe") if WIN else name
    base = TOOLS / folder / "app"
    for path in (base / "bin" / exe, base / exe):
        if path.is_file():
            return str(path)
    if name == "python":
        return sys.executable
    return shutil.which(exe)


def inventory():
    spec = load(TOOLS / "manifest.json")
    path = ROOT / "config/local.json"
    local = load(path).get("commands", {}) if path.exists() else {}
    rows = []

    def add(name, status, detail):
        fields = [str(x).replace("|", "/").replace("\n", " ") for x in (name, status, detail)]
        rows.append("| " + " | ".join(fields) + " |")

    for name, (folder, arg) in spec["commands"].items():
        binary = find(name, folder, local)
        if not binary:
            add(name, "未找到", "请检查本机覆盖路径" if name in local else "独立目录及 PATH")
            continue
        try:
            env = dict(os.environ, npm_config_update_notifier="false", npm_config_offline="true",
                       npm_config_logs_max="0", npm_config_cache=str(TOOLS/"node/cache/npm"),
                       PYTHONDONTWRITEBYTECODE="1")
            result = subprocess.run([binary, arg], capture_output=True, timeout=12, env=env)
            lines = (result.stdout or result.stderr).decode(errors="replace").splitlines()
            status = "版本检测通过" if lines and result.returncode == 0 else "待复核"
            add(name, status, f"{binary} · {lines[0][:110] if lines else result.returncode}")
        except (OSError, subprocess.TimeoutExpired) as error:
            add(name, "受限", error)

    for name, folder in spec["apps"].items():
        binary = find(name, folder, local)
        add(name, "找到待验证" if binary else "未找到", binary or "未启动图形程序，仅查约定位置")

    projects = sorted(p for p in (ROOT/"projects").iterdir() if p.is_dir())
    if not projects:
        add("项目依赖", "未立项", "跳过 Node 工程与项目虚拟环境")
    for project in projects:
        locations = [project/"animation/remotion", project/"animation"]
        for pkg in spec["nodePackages"]:
            paths = [d/"node_modules"/pkg/"package.json" for d in locations]
            found = next((p for p in paths if p.is_file()), None)
            if found:
                try:
                    version = load(found).get("version", "版本未知")
                except (ValueError, OSError, AttributeError):
                    version = "清单无法读取"
                add(f"{project.name} / {pkg}", "找到待验证", f"{version} · {found}")
            else:
                add(f"{project.name} / {pkg}", "未找到", "按实际工程技术选择")
    groups = [("当前解释器", [Path(x) for x in sys.path if Path(x).name in ("site-packages", "dist-packages")])]
    for project in projects:
        base = project/".venv"
        groups.append((project.name, [base/"Lib/site-packages", *(base/"lib").glob("python*/site-packages")]))
    for label, locations in groups:
        for pkg in spec["pythonPackages"]:
            found = next((d/pkg for d in locations if (d/pkg/"__init__.py").is_file()), None)
            add(f"{label} / {pkg}", "找到待验证" if found else "未找到", found or "仅检查包目录")
    fonts = [TOOLS/"fonts/app/SourceHanSansSC-Regular.otf"]
    if WIN and os.environ.get("WINDIR"):
        fonts.append(Path(os.environ["WINDIR"])/"Fonts/msyh.ttc")
    hits = [str(p) for p in fonts if p.is_file()]
    add("中文字体", "找到待验证" if hits else "待人工核对", "、".join(hits) or "仅抽查指定字体")
    for name, note in [("Canvas / SVG / WebGL", "在实际渲染器验证"),
                       ("生成服务与模型", "未检查账号、额度、模型与使用权限"),
                       ("角色动画", "按方案实测绑定、逐帧或生成效果"),
                       ("渲染及质量", "需用真实工程验证编码、同步和媒体读取")]:
        add(name, "未实测", note)
    return "\n".join(["# 本机能力检查", "", datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                      f"{platform.system()} {platform.machine()} · 脚本解释器 {sys.executable}", "",
                      "版本检查仅证明命令可启动。未找到不代表整台电脑缺失。", "",
                      "| 工具 | 状态 | 证据与范围 |", "|---|---|---|", *rows, "",
                      "[工具说明](../../tools/README.md)", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true", help="更新本机报告")
    args = parser.parse_args()
    result = inventory()
    print(result)
    if args.report:
        target = ROOT/"runtime/reports/REPORT.md"
        if target.resolve() != target:
            sys.exit("报告路径指向外部位置")
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(result.encode("utf8"))
