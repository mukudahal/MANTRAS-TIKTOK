import copy,json, tempfile, unittest
from pathlib import Path
import numpy as np
from dialogue import align, reduce_gaps, save
from engine import F,bed

class Renderer(unittest.TestCase):
    def setUp(self):
        self.d=[{'id':'ne01','spoken':'हे अर्जुन।'},{'id':'ne02','spoken':'मन फर्काऊ।'}]
        self.w=[{'text':w,'offset':a,'duration':2_000_000}
                for w,a in zip(['हे','अर्जुन','मन','फर्काऊ'],[0,3_000_000,17_000_000,20_000_000],strict=True)]

    def test_ordered_word_alignment(self):
        a=align(self.d,self.w)
        self.assertEqual([z[0] for z in a],['ne01','ne01','ne02','ne02'])
        self.assertEqual(a[2][2],1.7)

    def test_wrong_word_rejected(self):
        w=copy.deepcopy(self.w);w[-1]['text']='हटाऊ'
        with self.assertRaises(ValueError):align(self.d,w)

    def test_duplicate_or_missing_word_rejected(self):
        with self.assertRaises(ValueError):align(self.d,self.w+[self.w[-1]])
        with self.assertRaises(ValueError):align(self.d,self.w[:-1])

    def test_backward_audio_boundary_rejected(self):
        w=copy.deepcopy(self.w);w[2]['offset']=2_000_000
        with self.assertRaises(ValueError):align(self.d,w)

    def test_silent_gap_trim_remaps_both_ends(self):
        y=np.zeros(round(2.4*F),'f4');b=align(self.d,self.w)
        z,t,n=reduce_gaps(y,b)
        self.assertEqual(n,1);self.assertLess(len(z),len(y))
        self.assertAlmostEqual(t[2][2]-t[1][3],.42,places=3)

    def test_gap_with_audio_not_deleted(self):
        y=np.full(round(2.4*F),.07,'f4')
        z,_,n=reduce_gaps(y,align(self.d,self.w))
        self.assertEqual(n,0);self.assertEqual(len(y),len(z))

    def test_clipping_fails_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'clip.wav'
            with self.assertRaises(ValueError):save(p,np.array([1.01]))
            self.assertFalse(p.exists())

    def test_score_returns_distinct_instrument_stems(self):
        a,b=bed(6,separate=True)
        self.assertEqual(a.shape,b.shape)
        self.assertGreater(float(np.max(np.abs(b))),.001)
        self.assertFalse(np.array_equal(a,b))

    def test_example_has_12_distinct_shots_and_no_silent_fallback(self):
        d=json.loads(Path(__file__).with_name('episode.json').read_text())
        s=d['shots']
        self.assertEqual(len(s),12)
        self.assertEqual(len({(x['board'],x['panel']) for x in s}),12)
        self.assertEqual(s[-1]['to'],68)
        self.assertEqual([r['from'] for r in s],[0]+[r['to'] for r in s[:-1]])
        self.assertEqual(len(d['chant']['segments']),2)

if __name__=='__main__':unittest.main()
