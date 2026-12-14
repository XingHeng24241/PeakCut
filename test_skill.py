import os,sys,json,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
sys.path.insert(0,str(Path(__file__).parent/"peakcut"/"scripts"))
import cut

class VisionTest(unittest.TestCase):
    @patch.dict(os.environ,PEAKCUT_API_KEY="fake-test",PEAKCUT_MODEL="test",PEAKCUT_API_URL="https://example.invalid/v1/chat/completions")
    @patch("cut.request.build_opener")
    def test_request(self,opener):
        api=opener.return_value.open
        api.return_value.__enter__.return_value.read.return_value=json.dumps({"choices":[{"message":{"content":"[2]"}}]})
        self.assertEqual(cut.select([b"a",b"b"],"highlights",1),[2])
        req=api.call_args.args[0]
        self.assertNotIn(b"fake-test",req.data)
        self.assertEqual(req.get_header("Authorization"),"Bearer fake-test")
        self.assertEqual(req.data.count(b"data:image/jpeg;base64,"),2)

    def test_reject(self):
        for ids in ([0],[3],[True],["1"],[1,1],None):
            with self.assertRaises(ValueError):
                cut.validate(ids,2,2)

class LocalEditing(unittest.TestCase):
    def test_pipeline(self):
        import subprocess, tempfile, engine
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            src=root/"播客.mp4"
            dst=root/"out.mp4"
            srt=root/"example.srt"
            engine.run(engine.FF+["-f","lavfi","-i","color=blue:s=320x180:r=25:d=8",
                        "-f","lavfi","-i","sine=f=450:d=8","-af",
                        "volume='between(t,1,2)+between(t,5,7)':eval=frame",src])
            script=Path(__file__).parent/"peakcut/scripts/edit.py"
            def invoke(*args):
                return json.loads(subprocess.check_output([sys.executable,script,src,*args]))
            plan=invoke("--remove-silence","--pad","0","--out",dst)
            self.assertEqual(len(plan["intervals"]),2)
            self.assertAlmostEqual(engine.probe(dst)[0],3,delta=.18)
            srt.write_text("1\n00:00:01,200 --> 00:00:02,500\n高光\n\n2\n00:00:05,000 --> 00:00:06,000\nTest\n",encoding="utf8")
            self.assertEqual(invoke("--srt",srt,"--keyword","高光","--before","0","--after","0",
                                    "--keep","00:01.5","3")["intervals"],[[1.5,2.5]])
            self.assertEqual(invoke("--srt",srt,"--keyword","missing")["intervals"],[])
            self.assertEqual(invoke("--keep","0","2","--keep","1","4")["seconds"],4)

class ReviewTest(unittest.TestCase):
    def test_roundtrip(self):
        import tempfile,subprocess
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            src=root/"demo.mp4"
            cut.engine.run(cut.engine.FF+["-f","lavfi","-i","testsrc2=s=320x180:r=20:d=6",
                "-f","lavfi","-i","sine=f=400:d=6","-vf","drawbox=t=fill:enable='lt(t,3)'",src])
            cmd=[sys.executable,cut.__file__,src]
            review=root/"review"
            subprocess.check_output(cmd+["--review",review,"--seconds","2","--count","1"])
            self.assertTrue((review/"1.jpg").read_bytes().startswith(b"\xff\xd8"))
            for mute in [False,True]:
                output=root/f"{mute}.mp4"
                subprocess.check_output(cmd+["--reuse",review,"--pick","1","--out",output,
                                             "--fade","0.25"]+(["--mute"] if mute else []))
                duration,audio=cut.engine.probe(output)
                self.assertEqual(audio,not mute)
                self.assertAlmostEqual(duration,2,delta=.12)
            src.touch()
            os.utime(src,(1000,1000))
            with self.assertRaises(ValueError):
                cut.load_review(review,src)
