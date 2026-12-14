import tempfile
import unittest
from pathlib import Path
from engine import FF, run, analyze, export, probe


class Pipeline(unittest.TestCase):
    def test_events(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder)/"游戏 01.mp4"
            dst = Path(folder)/"out.mp4"
            run(FF+["-f","lavfi","-i","testsrc2=s=320x180:r=24:d=26",
                    "-f","lavfi","-i","sine=f=400:d=26",
                    "-vf","drawbox=color=black:t=fill:enable='not(between(t,5,7)+between(t,19,21))'",
                    "-af","volume='between(t,5,7)+between(t,19,21)':eval=frame",src])
            _, audio, _, clips = analyze(src, 2, 5)
            self.assertTrue(audio)
            self.assertEqual(len(clips), 2)
            for event, (a,b,_) in zip([6,20], clips):
                self.assertTrue(a < event < b)
            export(src, clips, dst)
            self.assertAlmostEqual(probe(dst)[0], 10, delta=.2)
            self.assertTrue(probe(dst)[1])
            with self.assertRaises(ValueError):
                export(src, clips[:1], dst)

    def test_silent(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder)/"silent.mp4"
            dst = Path(folder)/"vertical.mp4"
            run(FF+["-f","lavfi","-i","color=black:s=320x180:r=12:d=3",src])
            self.assertEqual(analyze(src)[3], [])
            export(src, [[0,1]], dst, True)
            self.assertFalse(probe(dst)[1])
            self.assertIn(b"1080x1920",run(["ffprobe","-v","error","-show_entries",
                "stream=width,height","-of","csv=s=x:p=0",dst]))

def demo(dst):
    cue = "between(t,3,4.5)+between(t,12,13)"
    run(FF+["-f","lavfi","-i","testsrc2=s=768x432:r=20:d=16",
            "-vf",f"drawbox=x=300:y=36:w=168:h=58:color=black:t=fill:enable='{cue}',"
                  f"drawbox=x=330:y=65:w=108:h=15:color=gold:t=fill:enable='{cue}',"
                  f"drawbox=x=330:y=50:w=18:h=20:color=gold:t=fill:enable='{cue}',"
                  f"drawbox=x=375:y=45:w=18:h=25:color=gold:t=fill:enable='{cue}',"
                  f"drawbox=x=420:y=50:w=18:h=20:color=gold:t=fill:enable='{cue}'",
            "-preset","ultrafast",dst])


class Hud(unittest.TestCase):
    def test_repeated_banner(self):
        from engine import snapshot, find_events
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder)/"banner.mp4"
            demo(src)
            frame = snapshot(src,3.5)
            clips = find_events(src,frame,(302,38,464,90),3,5)[3]
            self.assertEqual(len(clips),2)
            for t,(a,b,_) in zip([3,12],clips):
                self.assertLess(a,t)
                self.assertGreater(b,t)
            with self.assertRaises(ValueError):
                find_events(src,frame,(0,0,2,3),3,5)
            with self.assertRaises(ValueError):
                find_events(src,frame*0,(0,0,40,40),3,5)


