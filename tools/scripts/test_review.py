"""Synthetic smoke tests. Run from repository root, no production assets needed."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Review(unittest.TestCase):
    def test_recap(self):
        artwork = self.root / "artwork"
        library = self.root / "library"
        artwork.mkdir()
        library.mkdir()
        (artwork/"a.png").write_bytes(b"image")
        (artwork/"b.png").write_bytes(b"image")
        (library/"ref.png").write_bytes(b"image")
        report = self.root/"report.md"
        cmd = [sys.executable, str(HERE/"timeline.py"), "recap", str(self.root), str(library), str(report)]
        subprocess.run(cmd, check=True)
        self.assertEqual(report.read_text(encoding="utf8").count("库内 ref.png"), 2)
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE.parents[1]/"runtime")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, file, data):
        (self.root/file).write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf8")

    def call(self, script, *args, code=0):
        p = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", HERE/(script+".py"), *args],
                           cwd=self.root, capture_output=True, encoding="utf8")
        self.assertEqual(p.returncode, code, p.stdout+p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p.stdout

    def test_captions(self):
        s = "1\n00:00:00,000 --> 00:00:01,000\n你好 AI\n"
        self.write("字幕.srt", s)
        self.write("script", "你好，AI！")
        sample = {"id": 1, "ink": [1, 2, 8, 8], "plate": [0, 0, 10, 10], "safe": [0, 0, 10, 10]}
        self.write("boxes", [sample])
        args = ("check_captions", "字幕.srt", "--script", "script", "--bounds", "boxes")
        self.call(*args)
        sample["ink"][0] = -1
        self.write("boxes", [sample])
        self.call(*args, code=1)
        self.write("字幕.srt", s+"\n"+s.replace("1\n", "2\n", 1))
        self.call("check_captions", "字幕.srt", code=1)
        self.write("字幕.srt", "broken")
        self.call("check_captions", "字幕.srt", code=2)

    def test_source_roles(self):
        self.write("src", "API！\n(仅展示：)完成。\n**讲解员：** 完成。")
        rows = [dict(id=0, text="API！", voice="intro", spoken="A P I"),
                dict(id=1, text="完成。", voice="display"),
                dict(id=2, text="完成。", voice="speaker2")]
        self.write("s", "1\n00:00:00,000 --> 00:00:01,000\nAPI 完成")
        args = ("check_captions", "s", "--script", "src", "--lines", "map")
        self.write("map", rows)
        self.call(*args, code=2)
        self.write("roles", {"讲解员": "speaker2"})
        args += ("--roles", "roles")
        self.assertEqual(json.loads(self.call(*args))["display_ids"], [1])
        self.write("roles", {"讲解员": "display"})
        self.call(*args, code=2)
        self.write("roles", {"讲解员": "speaker2"})
        for i, change in [(1,dict(file=1)), (2,dict(voice="display")), (2,dict(voice="host")),
                          (0,dict(spoken="加词")), (2,dict(text="换词")), (1,dict(id=0))]:
            bad = list(rows)
            bad[i] = {**bad[i], **change}
            self.write("map", bad)
            self.call(*args, code=2)
        self.write("map", rows)
        self.write("s", "1\n00:00:00,000 --> 00:00:01,000\nAPI 完成 完成")
        self.call(*args, code=1)

    def test_dependencies(self):
        import hashlib
        from shutil import copyfile
        script = self.root/"tools/scripts/verify_pack.py"
        script.parent.mkdir(parents=True)
        copyfile(HERE/"verify_pack.py",script)
        (self.root/"library").mkdir()
        sha = hashlib.sha256(b"ok").hexdigest()
        self.write("library/a.png","ok")
        self.write("library/catalog.json",{"a.png":{"sha256":sha,"bytes":2,"id":"a"}})
        self.write("used",{"library/a.png":sha})
        args = (str(script.with_suffix("")),"--dependencies","used")
        self.assertEqual(json.loads(self.call(*args))["files"][0]["git"],"unknown")
        self.call(*args,"--require-tracked",code=1)
        self.write("library/copy.png","ok")
        self.write("used",{"library/a.png":sha,"library/copy.png":sha,"library/missing.png":sha})
        info=json.loads(self.call(*args,code=1))
        self.assertEqual(info["summary"]["registered"],1)
        self.assertEqual(info["summary"]["unreadable"],1)
        self.assertEqual(info["same_content"]["library/a.png"],["library/copy.png"])
        self.write("used",{"library/a.png":sha})
        self.write("library/a.png","changed")
        self.call(*args,code=1)
        self.write("used",[{"path":"library/b.png","sha256":sha}])
        self.assertEqual(len(json.loads(self.call(*args,code=1))["files"][0]["errors"]),2)
        self.write("used",{"library/../x":sha})
        self.call(*args,code=1)

    def test_versions(self):
        row = dict(kind="shot", id="a", start=0, end=30, track="main")
        doc = dict(fps="30000/1001", total=60, items=[row])
        self.write("old", doc)
        row.update(start=10, end=50)
        self.write("new", doc)
        result = self.call("timeline", "locate", "old", "new", "15")
        self.assertEqual(json.loads(result)[0]["candidate_frame"], 30)
        doc["items"].append(dict(row, id="b"))
        self.write("bad", doc)
        self.call("timeline", "check", "bad", code=1)
        self.call("timeline", "snapshot", ".", "manifest", "old", "new")
        self.call("timeline", "verify", ".", "manifest")
        self.write("old", "different")
        self.call("timeline", "verify", ".", "manifest", code=1)
        self.call("timeline", "snapshot", ".", "manifest", "old", code=1)

    def test_media(self):
        for color in ("black", "white"):
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            f"color={color}:s=128x96:r=25:d=2", "-c:v", "libx264",
                            color+".mp4"], cwd=self.root, check=True)
        args = ("review_video", "black.mp4")
        self.call(*args, "silent", "--watch", "--skip-scan", code=2)
        subprocess.run(["ffmpeg", "-v", "error", "-i", "white.mp4", "-f", "lavfi",
                        "-i", "sine=d=2", "-c:v", "copy", "-c:a", "aac", "看 #1.mp4"],
                       cwd=self.root, check=True)
        info = json.loads(self.call("review_video", "看 #1.mp4", "watch", "--watch", "--skip-scan"))
        html = (self.root/"watch/watch.html").read_text(encoding="utf8")
        self.assertIn(info["sha256"], html)
        self.assertIn("%20%231.mp4", html)
        self.assertNotIn("__MEDIA__", html)
        out = self.call(*args, "scan", "--frames", "3", "15", "--crop", "8", "8", "48", "48")
        report = json.loads(out)
        self.assertEqual(report["sample_frames"], list(range(3, 15)))
        self.assertTrue(report["flags"])
        self.assertTrue((self.root/"scan/motion.mp4").is_file())
        clip = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                                        "-of", "json", "scan/motion.mp4"], cwd=self.root)
        self.assertAlmostEqual(float(json.loads(clip)["streams"][0]["duration"]), 24/25, places=2)
        self.assertTrue((self.root/"scan/sheet.png").is_file())
        self.call(*args, "scan", code=2)
        self.call(*args, "bad", "--frames", "0", "51", code=2)
        self.call(*args, "same", "--compare-only", "--compare", "black.mp4", "--expect-same")
        self.call(*args, "changed", "--compare-only", "--compare", "white.mp4", "--expect-same", code=1)
        plan = {"shots": [{"id":"screen", "frames":[1,10], "region":[2,3,89,81], "old_start":0}]}
        self.write("plan",plan)
        rule = ("--compare-only","--compare","看 #1.mp4","--protect","plan")
        self.call("review_video","white.mp4","match",*rule)
        plan["audio"] = True
        self.write("plan",plan)
        self.call("review_video","white.mp4","mute",*rule,code=1)
        self.call("review_video","看 #1.mp4","sound",*rule)
        plan["shots"][0]["max_rmse"] = 3
        self.write("plan",plan)
        info = json.loads(self.call(*args,"diff",*rule,code=1))
        self.assertEqual(info["protection"]["shots"]["screen"]["failed"],9)
        self.assertTrue((self.root/"diff/pair-1.png").exists())
        plan["shots"][0]["old_start"] = 49
        self.write("plan",plan)
        self.call(*args,"outside",*rule,code=2)


if __name__ == "__main__":
    unittest.main()
