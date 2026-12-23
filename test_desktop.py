"""Desktop smoke test. No GPU, models, downloads or running server needed."""
import unittest
from unittest.mock import patch
from advisor import suggest

class Advice(unittest.TestCase):
    def test_examples(self):
        for prompt,kw,expect in [
            ('Vorschau',{},1),('Macro photo',{'vram':20},2),
            ('Nahaufnahme',{'vram':8},1),('Test',{'image':True},0),
            ('mehrere Tänzer laufen',{'camera':3,'vram':20},0),
            ('several dancers running',{'vram':24},3),
            ('Nahaufnahme',{'seconds':8,'vram':20},0),
            ('Nahaufnahme',{'vram':20,'camera':2},0)]:
            self.assertEqual(suggest(prompt,**kw)[0],expect)
    def test_models(self):
        import catalog,engine
        for i in range(4):
            graph=engine.graph('test',640,352,49,[x[2] for x in catalog.files(i)],idx=i)
            self.assertEqual(len([v for v in graph.values() if v['class_type']=='UNETLoader']),2 if i==3 else 1)

class Desktop(unittest.TestCase):
    def test_navigation(self):
        import Raven as r
        with patch.object(r,'runthread'),patch.object(r.Studio,'valid',return_value=False):
            ui=r.Studio()
            import appearance, tempfile, tkinter
            from pathlib import Path
            with tempfile.TemporaryDirectory() as d,patch.object(appearance,'PREF',Path(d)/'Design.txt'):
                ui.choose_theme('Dunkel')
                self.assertEqual(ui.prompt.cget('background'),appearance.DARK['field'])
                self.assertEqual(ui.render_button.cget('background'),'#57fba8')
                ui.toggle.invoke()
                self.assertEqual(appearance.PREF.read_text(),'Hell')
                self.assertEqual(ui.prompt.cget('background'),appearance.LIGHT['field'])
                ui.choose_theme('Dunkel')
                self.assertTrue(ui.logo.width()>0)
                for i in range(5):
                    ui.select(i)
                    ui.help_page()
                    child=ui.grab_current()
                    self.assertIn(appearance.TABS[i][0],child.title())
                    child.destroy()
            self.assertFalse(ui.allowed)
            ui.options_for([0,1,4])
            self.assertNotIn(r.C.models[3],ui.choices['download']['values'])
            try:
                for size in ('980x640','1200x820'):
                    ui.geometry(size)
                    ui.update()
                    pos=lambda:[(b.winfo_rootx(),b.winfo_rooty(),b.winfo_height()) for b in ui.nav]
                    initial=pos()
                    self.assertTrue(all(b.winfo_ismapped() for b in ui.nav))
                    for i in [0,4,4,2,1,3,4,0]:
                        ui.nav[i].invoke()
                        ui.update()
                        self.assertEqual(i,ui.current_page)
                        self.assertEqual(pos(),initial)
                        self.assertLess(ui.canvases[i].yview()[0],0.01)
                ui.prompt.insert('1.0','Vorschau')
                ui.advise()
                self.assertEqual(ui.choices['model'].current(),0)
                ui.use.invoke()
                self.assertEqual(ui.get_options()['model'],r.C.models[1])
                ui.setimage('photo.png')
                self.assertEqual(ui.recommended,0)
                ui.voice.insert(0,'Guten Morgen')
                ui.hints()
                self.assertIn('Sprecher',ui.summary['text'])
            finally:ui.destroy()
if __name__=='__main__':unittest.main()
