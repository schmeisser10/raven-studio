import unittest,hardware as h, engine, catalog, prompt_local as p
class Filter(unittest.TestCase):
    def setUp(self):
        self.nodes=set()
        for i in range(7):
            models=[row[2] for row in catalog.files(i)]
            g=engine.graph('x',640,352,49,models,idx=i,image='photo.png' if i in (0,5,6) else None)
            self.nodes.update(v['class_type'] for v in g.values())
            seen=set()
            def walk(k,parents):
                self.assertNotIn(k,parents)
                seen.add(k)
                for x in g[k]['inputs'].values():
                    if isinstance(x,list):walk(x[0],parents+[k])
            walk(str(len(g)),[])
            self.assertEqual(seen,set(g))
    def test_cards(self):
        for backend in ('CUDA','HIP'):
            for gb,expected in [(4,[]),(8,[1]),(10,[1,4]),(12,[0,1,4]),(16,[0,1,4]),(19.98,[0,1,2,4,5]),(24,list(range(7)))]:
                card=dict(total=int(gb*h.GIB),cap=8,backend=backend)
                self.assertEqual(h.admitted(card,self.nodes),expected)
                self.assertNotIn(4,h.admitted(card,self.nodes-{'LTXVScheduler'}))
                self.assertNotIn(5,h.admitted(card,self.nodes-{'CLIPVisionLoader'}))
        self.assertEqual(h.admitted(dict(backend='unknown'),self.nodes),[])
    def test_ambiguity(self):
        d=dict(name='cuda:0 AMD Radeon RX 7900 XT : native',type='cuda',vram_total=20464*1024**2)
        self.assertTrue(h.matches(dict(name='AMD Radeon RX 7900 XT',total=20*h.GIB),d))
        self.assertFalse(h.matches(dict(name='Nvidia',total=20*h.GIB),d))
        with self.assertRaises(ValueError):h.active(dict(devices=[d,d]))
    def test_prompt(self):
        self.assertTrue(p.polish('Bird flying').startswith('Bird flying.'))
        self.assertIn('reference',p.polish('Bird flying',True))
