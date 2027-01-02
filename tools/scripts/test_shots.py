"""Regression cases use synthetic local signals and artwork only."""
import hashlib
import json
import runpy
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SHOT = runpy.run_path(str(HERE/"shot_review.py"))


class Shots(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=ROOT/"runtime")
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def save(self, name, obj):
        path = self.d / name
        path.write_text(json.dumps(obj),encoding="utf8")
        return path

    def tool(self, code, name, *args):
        p = sp.run([sys.executable,"-I","-B","-X","utf8",HERE/name,*args], capture_output=True)
        self.assertEqual(code,p.returncode, p.stderr.decode("utf8","replace"))

    def test_locked(self):
        sha = hashlib.sha256(b"pose").hexdigest()
        f = self.d/"main.js"
        data = dict(id="shot",entry=f.name,required=["host"],roles={"host":"cast"},files={f.name:sha,"cast":sha})
        p = self.save("shots.json",{"shots":[data]})
        (self.d/"cast").write_bytes(b"pose")
        (self.d/"previous.js").write_bytes(b"pose")
        with self.assertRaises(ValueError):
            SHOT["sources"](p)
        f.write_bytes(b"pose")
        self.assertEqual(SHOT["sources"](p)["checked"],1)
        (self.d/"cast").write_bytes(b"other")
        with self.assertRaises(ValueError):
            SHOT["sources"](p)

    def test_independent_events(self):
        files = {}
        for name in ("main.js","guest.png","screen.js","clock.json"):
            (self.d/name).write_bytes(name.encode())
            files[name] = hashlib.sha256(name.encode()).hexdigest()
        shot = dict(id="desk",frames=[0,30],entry="main.js",files=files,
                    required=["guest"],roles={"guest":"guest.png"})
        event = dict(id="choose",shot="desk",frames=[5,14],focus=10,role="guest",
                     source="guest.png",sha256=files["guest.png"],check="谁打开抽屉？")
        spec = self.save("cue",dict(events=[event]))
        for change in (dict(roles={"guest":"screen.js"}), dict(roles={"guest":"clock.json"}),
                       dict(roles={}, required=[]), dict(frames=[0,1]), dict(frames=[5,5])):
            f = self.save("render",dict(shots=[{**shot, **change}]))
            with self.assertRaises(ValueError):
                SHOT["sources"](f,spec)
        f = self.save("render",dict(shots=[shot]))
        self.tool(0,"shot_review.py","sources",f,"--expect",spec)
        self.tool(1,"shot_review.py","sources",f,"--expect",
                  self.save("bad",dict(events=[dict(event,sha256="stale")])))
        video = self.d/"clip.mp4"
        SHOT["ff"]("-f","lavfi","-i","testsrc2=s=128x96:r=30:d=1","-c:v","libx264",video)
        # A captioned detail shot may have no actor requirement.
        detail = dict(id="read",shot="desk",frames=[29,30],crop=[0,0,80,40],check="有效时间还剩多久？")
        valid = self.save("actions",dict(events=[event,detail]))
        self.tool(0,"shot_review.py","evidence",video,f,valid,self.d/"review")
        out = SHOT["read"](self.d/"review/report.json")
        self.assertEqual([r["sampled"] for r in out["events"]],[[5,10,13],[29]])
        self.assertEqual(SHOT["probe"](self.d/"review/event-002.png")["height"],488)
        detail["crop"][0] = 52
        self.tool(1,"shot_review.py","evidence",video,f,
                  self.save("invalid",dict(events=[detail])),self.d/"bad-out")

    def test_protected_sound(self):
        ff = SHOT["ff"]
        def make(name,fx="anull",hz=48000):
            target=self.d/(name+".mov")
            ff("-f","lavfi","-i","color=c=white:s=96x64:r=25:d=2","-f","lavfi","-i",
               f"sine=frequency=221:sample_rate={hz}:duration=2","-af",fx,
               "-c:v","libx264","-c:a","pcm_s16le",target)
            return target
        old = make("base")
        rule = dict(id="keep",frames=[0,25],audio=True)
        plan = self.save("rules",dict(shots=[rule]))
        def check(path,tag,code):
            self.tool(code,"review_video.py",path,self.d/tag,"--compare",old,
                      "--compare-only","--protect",plan)
        check(make("tail","volume=0:enable='gte(t,1.1)'"),"ok",0)
        check(make("head","volume=0:enable='lt(t,0.3)'"),"changed",1)
        check(make("other",hz=44100),"sr",1)
        check(make("short","atrim=end=0.5"),"short-audio",2)
        check(make("late","asetpts=PTS+0.08/TB"),"late-audio",2)
        rule.update(old_start=0,frames=[5,30])
        self.save("rules",dict(shots=[rule]))
        check(make("shift","adelay=200:all=1"),"moved",0)
        check(old,"misaligned",1)
        rule.update(frames=[10,20])
        self.save("rules",dict(shots=[rule]))
        check(make("shift44","adelay=400:all=1",44100),"diff-rate",1)

    def test_render(self):
        srt = self.d/"demo.srt"
        srt.write_text("1\n00:00:00,000 --> 00:00:01,000\n见到的光\n\n2\n00:00:01,000 --> 00:00:02,000\n停\n", encoding="utf8")
        first = dict(id=1,startMs=0,endMs=1000,text="见到的光",keyword="光",accent="#ffaa00")
        second = dict(id=2,startMs=1000,endMs=2000,text="停",keyword=None)
        plan=self.save("plan.json",[first,second])
        for patch in ({},{"keyword":"的"},{"accent":"red"},{"keyword":None},{"text":"别的"}):
            observed=self.save("drawn.json",[{**first,**patch},second])
            self.tool(int(bool(patch)),"check_captions.py",srt,"--cue-plan",plan,"--rendered",observed)

    def test_lag(self):
        self.assertEqual(SHOT["displacement"]([0]*1000,[0]*1000), ([],[0]))
        x = [(k*k%331)**2 for k in range(1000)]
        self.assertEqual(SHOT["displacement"](x,[0]*23+x[:-23])[0],[[0,23]])

    def test_boards_and_audio(self):
        src=self.d/"test.mp4"
        ff=SHOT["ff"]
        ff("-f","lavfi","-i","testsrc2=size=160x120:rate=20:duration=2",
           "-f","lavfi","-i","anoisesrc=seed=5:duration=2:amplitude=0.3",
           "-af","afade=t=in:d=1.3","-c:v","libx264","-c:a","aac",src)
        entry=dict(id="test",frames=[2,8],crop=[0,0,60,60],to=[100,60])
        plan=self.save("moves.json",{"windows":[entry,dict(entry,id="overlap",frames=[5,6])]})
        self.tool(0,"shot_review.py","boards",src,plan,self.d/"good","--before",src)
        self.assertEqual(SHOT["probe"](self.d/"good/test.png")["width"],1926)
        self.tool(1,"shot_review.py","boards",src,plan,self.d/"good")
        entry["to"]=[101,60]
        plan=self.save("bad.json",{"windows":[entry]})
        self.tool(1,"shot_review.py","boards",src,plan,self.d/"bad")
        track=self.d/"test.wav"
        ff("-i",src,"-af","volume=0.8",track)
        self.tool(0,"shot_review.py","replace",src,track,self.d/"out")
        self.tool(1,"shot_review.py","replace",src,track,self.d/"peaks","--ceiling","-60")
        ff("-i",track,"-af","adelay=25:all=1,atrim=end=2",self.d/"late.wav")
        self.tool(1,"shot_review.py","replace",src,self.d/"late.wav",self.d/"mismatch")
        r=json.loads((self.d/"mismatch/report.json").read_text())
        self.assertFalse(r["technical"])


if __name__=="__main__":
    unittest.main()
