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


def check(a):
    stamp = r"(\d{2,}:\d\d:\d\d,\d{3})"
    cues, errors, warnings = {}, [], []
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
        if not text or start < prev or start >= end or (a.duration_ms and end > a.duration_ms):
            errors.append(f"{n} 空白、重叠、逆序或越界")
        if start-prev > a.gap_ms:
            warnings.append(f"{n} 前留白 {start-prev} ms")
        if len(clean(text))*1000 > a.cps*(end-start):
            warnings.append(f"{n} 阅读时间偏短")
        if re.search(r"^[，。！？、；：]", text):
            warnings.append(f"{n} 标点起句")
        prev = end
    if a.script and clean(read(a.script)) != clean("".join(cues.values())):
        errors.append("字幕与同版台词稿不符（忽略标点、大小写与空格）")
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
    print(json.dumps({"cues": len(cues), "measured": len(measured), "errors": errors,
                      "warnings": warnings, "visual_review": "需另看实片"}, ensure_ascii=False))
    return int(bool(errors))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("srt", type=Path)
    p.add_argument("--script", type=Path)
    p.add_argument("--bounds", type=Path)
    p.add_argument("--duration-ms", type=int)
    p.add_argument("--gap-ms", type=int, default=1200)
    p.add_argument("--cps", type=int, default=12)
    p.add_argument("--tolerance", type=int, default=3)
    args = p.parse_args()
    if min(args.gap_ms, args.tolerance) < 0 or args.cps < 1 or (args.duration_ms is not None and args.duration_ms < 1):
        p.error("阈值无效")
    try:
        sys.exit(check(args))
    except (ValueError, KeyError, OSError, TypeError) as exc:
        p.exit(2, f"字幕检查失败 {exc}\n")
