"""Verify exported behavior on a browser-recorded clip, independently of the tracker."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/"skills/tweenprint/scripts/tweenprint.py"
CLIP=APP.parents[1]/"assets/orbit.mp4"


class TweenPrint(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work=Path(folder.name)

    def invoke(self,*args,fail=False):
        out=self.work/"out"
        p=subprocess.run([sys.executable,str(APP),*map(str,args),"--out",str(out)],
                         capture_output=True,text=True,timeout=30)
        if fail:
            self.assertEqual(p.returncode,2,p.stderr)
            self.assertNotIn("Traceback",p.stderr)
            self.assertFalse(out.exists())
            return p.stderr
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertNotIn("objc[",p.stderr)
        return json.loads((out/"motion.json").read_text())

    def test_real_encoded_browser_clip_tracks_direction_duration_and_overshoot(self):
        result=self.invoke("demo","--lang","zh")
        self.assertEqual(len(result["samples"]),61)
        self.assertAlmostEqual(result["duration"],1000,delta=0.1)
        self.assertAlmostEqual(result["samples"][-1]["x"],519,delta=1)
        self.assertAlmostEqual(result["overshoot"],33,delta=1.5)
        self.assertLessEqual(result["error"],1.26)
        self.assertLess(len(result["keys"]),35)
        self.assertTrue((self.work/"out/motion.css").is_file())

    def test_pixels_are_scaled_and_original_frames_stay_out_by_default(self):
        result=self.invoke("track",CLIP,"--box","80,193,64,64","--dpr","2")
        self.assertAlmostEqual(result["samples"][-1]["x"],259.5,delta=0.5)
        html=(self.work/"out/index.html").read_text()
        self.assertNotIn("data:image/jpeg;base64,",html)
        self.assertNotIn(str(CLIP),html)

    def clip(self,offsets,duplicate=False,durations=None,dim=False):
        from PIL import Image,ImageDraw
        frames=[]
        for idx,x in enumerate(offsets):
            img=Image.new("RGB",(180,100),(30+idx,32,48))
            draw=ImageDraw.Draw(img)
            if x is not None:
                for left in ([x,145] if duplicate else [x]):
                    draw.rectangle((left,20,left+23,43),fill=(245,250,235))
                    draw.polygon([(left+3,23),(left+10,40),(left+20,30)],fill=(10,10,12))
            frames.append(img)
        path=self.work/"test.gif"
        frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations or 80,loop=0)
        return path

    def test_variable_frame_delays_are_preserved_even_after_resampling(self):
        path=self.clip([10,30,50,70,90],durations=[40,160,30,90,120])
        result=self.invoke("track",path,"--box","10,20,24,24","--stride","2")
        self.assertEqual([p["t"] for p in result["samples"]],[0,200,320])
        self.assertEqual([p["x"] for p in result["samples"]],[0,40,80])

    def test_occluded_target_has_no_confident_export(self):
        self.assertIn("Lost",self.invoke("track",self.clip([10,20,None,50]),"--box","10,20,24,24",fail=True))

    def test_duplicate_icons_have_no_confident_export(self):
        self.assertIn("Ambiguous",self.invoke("track",self.clip([10,20,35],True),"--box","10,20,24,24",fail=True))

    def test_uniform_area_fails_early(self):
        self.assertIn("detail",self.invoke("track",self.clip([10,20,35]),"--box","110,40,22,22",fail=True))

    def test_round_trip_does_not_invent_overshoot(self):
        result=self.invoke("track",self.clip([10,80,10]),"--box","10,20,24,24")
        self.assertIsNone(result["overshoot"])
        self.assertEqual(result["keys"][1]["x"],70)

    def test_stationary_target_is_not_a_motion(self):
        self.assertIn("No measurable",self.invoke("track",self.clip([10,10,10]),"--box","10,20,24,24",fail=True))

    def test_box_must_fit_reference(self):
        self.assertIn("box",self.invoke("track",CLIP,"--box","799,20,80,80",fail=True))

    def test_clip_range_is_measured_from_first_retained_frame(self):
        result=self.invoke("track",CLIP,"--box","80,193,64,64","--start-ms","50","--end-ms","900")
        self.assertEqual(result["start"],50)
        self.assertEqual(result["duration"],850)

    def test_contact_sheet_helps_locate_the_requested_gesture(self):
        target=self.work/"sheets"
        process=subprocess.run([sys.executable,str(APP),"inspect",str(CLIP),"--overview",
                                "--out",str(target)],text=True,capture_output=True)
        self.assertEqual(process.returncode,0,process.stderr)
        data=json.loads(process.stdout)
        self.assertTrue((target/"first.png").is_file())
        self.assertTrue((target/"overview.jpg").is_file())
        self.assertEqual(len(data["overview_ms"]),6)
        self.assertEqual((data["overview_ms"][0],data["overview_ms"][-1]),(0,1000))

    def test_vertical_retina_clip_avoids_embedded_frames(self):
        result=self.invoke("track",ROOT/"examples/saved-2x.mov","--box","70,962,92,92","--dpr","2")
        self.assertAlmostEqual(result["duration"],800,delta=0.01)
        self.assertAlmostEqual(result["samples"][-1]["y"],-156,delta=0.6)
        self.assertAlmostEqual(result["overshoot"],14,delta=0.6)
        self.assertEqual(len(result["samples"]),25)
        self.assertNotIn("data:image/",(self.work/"out/index.html").read_text())
