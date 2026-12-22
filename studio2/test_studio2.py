import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from lesson import research
from speech import align
from master import captions
from produce import local,match_luma

class StudioTests(unittest.TestCase):
    def test_calculation(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(research(Path(d),'gravity',30)),9)
            report=json.loads(Path(d,'Research.json').read_text())
            self.assertAlmostEqual(report['radial_gap_m'],.42394,4)
            self.assertAlmostEqual(report['speed_m_s'],465.1,1)
            with self.assertRaises(ValueError):research(Path(d),'unverified topic',15)
    def test_ballpoint(self):
        with tempfile.TemporaryDirectory() as d:
            lesson=research(Path(d),'ballpoint',15)
            self.assertEqual([k for k,_ in lesson],['stroke','socket','feed','roll','transfer','signature'])
            report=json.loads(Path(d,'Research.json').read_text())
            self.assertEqual(report['radius_scene_units']*report['angle_radians_per_unit'],1)
            with self.assertRaises(ValueError):research(Path(d),'ballpoint',30)

    def test_benchmark(self):
        import cv2
        from benchmark import benchmark
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'cut.avi'
            output=Path(d)/'private'
            writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),24,(90,160))
            for f in range(48):writer.write(np.full((160,90,3),35 if f<24 else 220,np.uint8))
            writer.release()
            result=benchmark(path,output,speech=False)
            self.assertEqual(result['cut_frames'],[24])
            self.assertTrue((output/'storyboard.jpg').exists())
            self.assertIsNone(result['median_motion_per_s'])

    def test_privacy(self):
        with patch.dict(os.environ,GITHUB_ACTIONS='true'):
            for name in ['https://localhost/voice','/etc/passwd','https://raw.githubusercontent.com/voice?token=private']:
                with self.assertRaises(ValueError):local(name,Path('.'),'sample')
    def test_time(self):
        aligned=align('One then three',[['ONE',.1],['three',.9]],1.5)
        self.assertEqual(aligned[1]['time'],.5)
        for fps in [24,30]:
            with tempfile.TemporaryDirectory() as d:
                captions(Path(d),[dict(start=1,end=2*fps,text='One then three',words=aligned)],fps,'en')
                self.assertTrue(all(abs((r['frame']-1)/fps-r['time'])<=.5/fps+.0001 for r in aligned))
    def test_reference(self):
        _,res=match_luma(np.full((64,64,3),128,dtype='uint8'),95)
        self.assertLess(abs(res[-1]),abs(res[0]))

if __name__=='__main__':unittest.main()
