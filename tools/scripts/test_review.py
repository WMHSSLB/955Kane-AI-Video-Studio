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


if __name__ == "__main__":
    unittest.main()
