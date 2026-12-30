"""Check the blank and populated library in isolation."""
import importlib.util
import json
import tempfile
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
    write()
    app.build()
    assert "</script>" not in (app.ROOT/"runtime/styles.local.json").read_text(encoding="utf8")
    for invalid in [dict(related=["missing"]), dict(image="../outside.png"),
                    dict(state="已验证"), dict(dimensions={"Z00":["?"]}), dict(id="missing")]:
        write(**invalid)
        try:
            app.collect()
        except ValueError:
            continue
        raise AssertionError(invalid)
print("风格库隔离检查通过")
