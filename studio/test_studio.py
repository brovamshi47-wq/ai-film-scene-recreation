"""Fast local tests. No network or rendering needed."""
import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import numpy as np
import engine
from film import match_luma,split,choose
from post import stamp,caption

class StudioTests(unittest.TestCase):
    def test_cuts(self):
        data=json.loads((engine.HERE/'astronaut.json').read_text())
        frames=[i for l in data for i in range(l['start'],l['end']+1)]
        self.assertEqual(frames,list(range(1,241)))
        self.assertEqual(stamp(240),'00:00:10,000')
        for line in data:
            self.assertEqual(' '.join(line['lines']),line['text'])
            overlay=caption(line)
            self.assertEqual(overlay.shape,(640,360,4))
            self.assertGreater(overlay[:,:,3].max(),230)

    def test_planner(self):
        text='A sudden flash. We landed on the Moon. Earth came into view.'
        self.assertEqual([choose(word,i) for i,word in enumerate(split(text))],
                         ['portrait','surface','orbit'])

    def test_correction(self):
        gain,errors=match_luma(np.full((40,40,3),110,dtype=np.uint8),90)
        self.assertLess(gain,1)
        self.assertLess(abs(errors[-1]),abs(errors[0]))

    def test_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)
            engine.save(out/'plan.json',dict(shots=[dict(end=3)]))
            for name in ('earth.png','sky.png'): (out/name).write_bytes(b'mock')
            calls=[]
            def fake(out,stage,frames=()):
                if stage=='scene':
                    (out/'film.blend').write_bytes(b'generated')
                    return
                calls.append(frames)
                (out/'frames').mkdir(exist_ok=True)
                for i in frames:
                    Image.new('RGB',(360,640),'ivory').save(engine.frame(out,i))
                    if len(calls)==1: raise RuntimeError('interrupted')
            with patch.object(engine,'blender',fake):
                engine.run(out)
                engine.run(out)
                engine.frame(out,2).write_bytes(b'broken')
                engine.run(out)
                self.assertEqual(calls,[[1,2,3],[2,3],[2]])
                (out/'film.blend').write_bytes(b'manual edit')
                with self.assertRaisesRegex(RuntimeError,'Edited project'): engine.run(out)

if __name__=='__main__': unittest.main()
