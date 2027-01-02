"""Check numbered SRT cues, text and optional pixel bounds from the renderer."""
import argparse
import json
import math
import re
import sys
from pathlib import Path


def read(path):
    return path.read_text(encoding="utf-8-sig").strip()


def clean(text):
    return re.sub(r"[\W_]", "", text).casefold()


def ms(stamp):
    h, m, s, n = map(int, re.split("[:,]", stamp))
    if m > 59 or s > 59:
        raise ValueError(stamp)
    return ((h*60+m)*60+s)*1000+n


def planned(script, path, roles):
    """Validate the line map against the original before excluding screen-only text."""
    mapping = json.loads(read(roles)) if roles else {}
    if not isinstance(mapping, dict) or any(
            not k.strip() or not isinstance(v, str) or not v.strip() or v == "display"
            for k, v in mapping.items()):
        raise ValueError("角色映射应为非空名称到配音角色的对象")
    raw = [s.strip() for s in read(script).splitlines() if s.strip()]
    rows = json.loads(read(path))
    if not isinstance(rows, list) or not rows or len(rows) != len(raw):
        raise ValueError("分行表须与原稿非空行一一对应")
    dialogue, display = [], []
    for i, (line, row) in enumerate(zip(raw, rows)):
        if not isinstance(row, dict) or row.get("id") != i:
            raise ValueError(f"分行表顺序错误，预期 id {i}")
        voice = row.get("voice")
        if not isinstance(voice, str) or not voice.strip():
            raise ValueError(f"{i} 缺少角色")
        label = re.match(r"^\*\*([^*：\n（]+)(?:（[^）]*）)?：\*\*\s*", line)
        screen = re.match(r"^[（(](?:仅展示|输入的内容，不需要生成音频)：[)）]\s*", line)
        if label and mapping.get(label[1], label[1]) != voice:
            raise ValueError(f"{i} 原稿标签与配音角色不一致")
        if bool(screen) != (voice == "display"):
            raise ValueError(f"{i} 仅展示标记和角色不一致")
        prefix = screen or label
        text = line[prefix.end():] if prefix else line
        if not text or text != row.get("text"):
            raise ValueError(f"{i} 台词偏离原稿")
        if screen:
            if "file" in row or "spoken" in row:
                raise ValueError(f"{i} 仅展示行带有配音")
            display.append(i)
        else:
            if clean(row.get("spoken", text)) != clean(text):
                raise ValueError(f"{i} 配音文本偏离原稿")
            dialogue.append(text)
    return "".join(dialogue), display


def check(a):
    stamp = r"(\d{2,}:\d\d:\d\d,\d{3})"
    cues, errors, warnings = {}, [], []
    times = {}
    prev = 0
    for block in re.split(r"\n[ \t]*\n+", read(a.srt)):
        lines = block.splitlines()
        if len(lines) < 3 or not lines[0].isdigit():
            raise ValueError(f"SRT 块格式错误 {block[:40]}")
        n = int(lines[0])
        match = re.fullmatch(stamp+r"\s*-->\s*"+stamp, lines[1].strip())
        if not match or n in cues:
            raise ValueError(f"编号重复或时间格式错误 {n}")
        start, end = map(ms, match.groups())
        text = "".join(lines[2:]).strip()
        cues[n] = text
        times[n] = (start,end)
        if not text or start < prev or start >= end or (a.duration_ms and end > a.duration_ms):
            errors.append(f"{n} 空白、重叠、逆序或越界")
        if start-prev > a.gap_ms:
            warnings.append(f"{n} 前留白 {start-prev} ms")
        if len(clean(text))*1000 > a.cps*(end-start):
            warnings.append(f"{n} 阅读时间偏短")
        if re.search(r"^[，。！？、；：]", text):
            warnings.append(f"{n} 标点起句")
        prev = end
    dialogue, display = (planned(a.script, a.lines, a.roles) if a.lines else
                         (read(a.script) if a.script else "", []))
    if a.script and clean(dialogue) != clean("".join(cues.values())):
        errors.append("字幕与同版台词稿不符（忽略标点、大小写与空格）")
    if a.cue_plan:
        expected = json.loads(read(a.cue_plan))
        drawn = json.loads(read(a.rendered))
        if len(expected) != len(cues) or len(drawn) != len(cues):
            errors.append("计划、实绘记录和字幕条数不符")
        for i, plan, actual in zip(cues, expected, drawn):
            if (plan["id"] != i or actual["id"] != i or plan["text"] != cues[i]
                    or (plan["startMs"],plan["endMs"]) != times[i]):
                errors.append(f"{i} 字幕与计划不符")
            key = plan["keyword"]
            if key is not None and (not isinstance(key,str) or not key.strip() or key not in cues[i]):
                errors.append(f"{i} 无效强调词")
            if actual["text"] != cues[i] or actual["keyword"] != key:
                errors.append(f"{i} 实绘文字或强调词偏离计划")
            if key is not None and actual["accent"] != plan["accent"]:
                errors.append(f"{i} 实绘强调色偏离计划")
    measured = set()
    if a.bounds:
        for sample in json.loads(read(a.bounds)):
            i = sample["id"]
            if i not in cues:
                raise ValueError(f"未知字幕编号 {i}")
            measured.add(i)
            boxes = [sample[k] for k in ("ink", "plate", "safe")]
            for rect in boxes:
                if len(rect) != 4 or not all(math.isfinite(x) for x in rect):
                    raise ValueError(f"边界无效 {i}")
                if rect[0] >= rect[2] or rect[1] >= rect[3]:
                    raise ValueError(f"矩形为空 {i}")
            for small, big in zip(boxes, boxes[1:]):
                if any(small[j] < big[j] or small[j+2] > big[j+2] for j in (0, 1)):
                    errors.append(f"{i} 字形或底板越界")
            ink, plate, _ = boxes
            if abs(ink[1]+ink[3]-plate[1]-plate[3]) > 2*a.tolerance:
                warnings.append(f"{i} 字形垂直偏移")
            if sample.get("clipped") or sample.get("font_loaded") is False:
                errors.append(f"{i} 裁切或字体未加载")
    print(json.dumps({"cues": len(cues), "measured": len(measured), "display_ids": display, "errors": errors,
                      "warnings": warnings, "visual_review": "需另看实片"}, ensure_ascii=False))
    return int(bool(errors))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("srt", type=Path)
    p.add_argument("--script", type=Path)
    p.add_argument("--lines", type=Path, help="配合 --script 核对逐行角色、朗读与纯展示内容")
    p.add_argument("--bounds", type=Path)
    p.add_argument("--duration-ms", type=int)
    p.add_argument("--gap-ms", type=int, default=1200)
    p.add_argument("--cps", type=int, default=12)
    p.add_argument("--tolerance", type=int, default=3)
    p.add_argument("--roles", type=Path, help="可选的原稿标签到 voice 的 JSON 对象")
    p.add_argument("--cue-plan", type=Path, help="独立确认的逐句样式表")
    p.add_argument("--rendered", type=Path, help="实绘回调记录")
    args = p.parse_args()
    if bool(args.cue_plan) != bool(args.rendered):
        p.error("--cue-plan 需配合 --rendered")
    if args.roles and not args.lines:
        p.error("--roles 需要 --lines")
    if args.lines and not args.script:
        p.error("--lines 需要 --script 原稿")
    if min(args.gap_ms, args.tolerance) < 0 or args.cps < 1 or (args.duration_ms is not None and args.duration_ms < 1):
        p.error("阈值无效")
    try:
        sys.exit(check(args))
    except (ValueError, KeyError, OSError, TypeError, AttributeError) as exc:
        p.exit(2, f"字幕检查失败 {exc}\n")
