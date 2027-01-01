"""Check the blank and populated library in isolation."""
import importlib.util
import json
import tempfile
import subprocess
from pathlib import Path

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gallery", here/"gallery.py")
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)
with tempfile.TemporaryDirectory(dir=app.ROOT/"runtime") as td:
    taxonomy = (app.STYLES/"taxonomy.json").read_bytes()
    app.ROOT = Path(td).resolve()
    app.STYLES = app.ROOT/"knowledge/styles"
    directory = app.STYLES/"entries/test"
    directory.mkdir(parents=True)
    (app.STYLES/"taxonomy.json").write_bytes(taxonomy)
    assert app.collect()["items"] == []
    row = dict(id="test", title="</script>", scope=["角色"], kind="表现手法",
               intent=["制造反差"], state="候选", dimensions={"A02":["几何"]},
               why="大小差异", risk="不可读", method="测试")
    def write(**extra):
        (directory/"style.json").write_text(json.dumps(dict(row, **extra)), encoding="utf8")
    page = app.STYLES/"README.md"
    page.write_text("intro"+app.BEGIN+app.END+"tail", encoding="utf8")
    write()
    app.build()
    app.build(verify=True)
    portable = app.STYLES.parent/"gallery.html"
    assert ('"id": "test"' in app.read(portable)) == app.PACKAGE_ENTRIES
    assert app.read(page).startswith("intro") and app.read(page).endswith("tail")
    portable.write_text("changed", encoding="utf8")
    try:
        app.build(verify=True)
    except ValueError:
        pass
    else:
        raise AssertionError("stale gallery")
    assert "</script>" not in (app.ROOT/"runtime/styles.local.json").read_text(encoding="utf8")
    def make(filename, dimensions, *options):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "color=s="+dimensions+":r=10", *options, str(app.ROOT/filename)], check=True)
        return filename

    covers = {ratio: make(ratio.replace(":", "-")+".png", "x".join(
        str(int(v)*10) for v in ratio.split(":")), "-frames:v", "1") for ratio in app.RATIOS}
    write(category="封面风格", covers=covers)
    assert len(app.collect()["items"][0]["covers"]) == 4
    clip = make("ten.mp4", "160x90", "-t", "10", "-c:v", "libx264")
    short = make("short.mp4", "160x90", "-t", "1", "-c:v", "libx264")
    write(category="视频风格", feature="对照", clip=clip)
    assert app.collect()["items"][0]["seconds"] == 10
    write(category="表现手法", clip=short, technique="镜头语言")
    assert app.collect()["items"][0]["seconds"] == 1
    item = app.collect()["items"][0]
    assert item["rating"] == "未评价" and item["mediaInfo"]["clip"]["fps"] == 10
    write(dimensions={"B02":["肩后"]}, also=["角色表演"], used=["2026-12-29"])
    item = app.collect()["items"][0]
    assert "过肩" in item["searchText"] and "肩后" in item["dimensions"]["B05"]
    for invalid in [dict(cost="未知"), dict(used=["2026-02-30"]), dict(rating="猜测"),
                    dict(category="视频风格", clip=short, feature="对照"),
                    dict(category="视频风格", clip=clip), dict(category="视频风格", feature="对照"),
                    dict(category="封面风格", covers={}), dict(category="未知"),
                    dict(category="封面风格", covers={**covers, "4:3": covers["3:4"]}),
                    dict(category="封面风格", covers={**covers, "3:4": "../outside.jpg"}),
                    dict(related=["missing"]), dict(image="../outside.png"),
                    dict(state="已验证"), dict(dimensions={"Z00":["?"]}), dict(id="missing")]:
        write(**invalid)
        try:
            app.collect()
        except ValueError:
            continue
        raise AssertionError(invalid)
print("风格库隔离检查通过")
