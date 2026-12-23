import os,time,threading,subprocess,queue
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox as mb
import hardware as H,catalog as C,engine as E,prompt_local as P,media_tools as M
class Controls:
    def make_panel(self,p,buttons,note):
        self.devices=ttk.Combobox(p,state='readonly',width=22)
        self.devices.pack(fill='x',pady=5)
        buttons(p,('GPU auswählen',self.activate),('Neu prüfen',self.boot))
        self.info=note(p,'Die Geräteprüfung benötigt eine portable ComfyUI-Installation.')
        buttons(p,('Deutsch → Englisch einrichten',self.install_language))
        note(p,'OPUS-MT läuft lokal auf der CPU. Nur die Installation braucht Internet.')
    def install_language(self):
        if mb.askyesno('Offline-Übersetzung','OPUS-MT (ca. 299 MB) von Hugging Face sowie CTranslate2 und SentencePiece von PyPI installieren? Die Eingabe bleibt auf dem PC.'):
            self.work('Sprachpaket',lambda:P.setup(lambda s:E.update(stage=s)))
    def prepare_text(self):
        src=self.prompt.get('1.0','end').strip()
        if not src:return mb.showinfo('Prompt','Beschreibe zuerst Motiv, Bewegung und Umgebung.')
        if not P.ready():
            if self.running:return mb.showinfo('Raven','Laufende Aufgabe zuerst abschließen.')
            if not mb.askyesno('Offline-Übersetzung','OPUS-MT (ca. 299 MB) von Hugging Face sowie CTranslate2 und SentencePiece von PyPI installieren und deinen Text lokal übersetzen?'):return
            def setup_and_translate():
                P.setup(lambda s:E.update(stage=s))
                self.updates.put(('text',(src,P.translate(src))))
            return self.work('Sprachpaket',setup_and_translate)
        if self.running:return mb.showinfo('Raven','Laufende Aufgabe zuerst abschließen.')
        self.work('Übersetzung',lambda:self.updates.put(('text',(src,P.translate(src)))))
    def preview(self,src,en):
        top=tk.Toplevel(self);top.title('Prompt prüfen · lokal');top.transient(self)
        top.configure(bg=self.palette['card'],padx=16,pady=16)
        tk.Label(top,text='Vorschlag bearbeiten',font=('Segoe UI',14,'bold'),bg=self.palette['card'],fg=self.palette['ink']).pack(anchor='w')
        tk.Label(top,text=src[:320],wraplength=485,justify='left',bg=self.palette['card'],fg=self.palette['dim']).pack(anchor='w',pady=8)
        out=tk.Text(top,bg=self.palette['field'],fg=self.palette['txt'],insertbackground=self.palette['accent'],wrap='word',font=('Segoe UI',11),width=56,height=7)
        out.pack(fill='both',expand=True);out.insert('1.0',en)
        def apply():
            value=out.get('1.0','end').strip()
            if not value:return
            self.original=src
            self.prompt.edit_separator();self.prompt.delete('1.0','end');self.prompt.insert('1.0',value);self.prompt.edit_separator()
            top.destroy();self.advise()
        def smooth():
            text=out.get('1.0','end').strip()
            if not text:return
            out.delete('1.0','end');out.insert('1.0',P.polish(text,bool(self.image)))
        for text,cmd in [('Abbrechen',top.destroy),('Ruhige Bewegung ergänzen',smooth),('Übernehmen',apply)]:
            ttk.Button(top,text=text,command=cmd).pack(side='left',pady=10,padx=3)
        top.grab_set()
    def restore_text(self):
        if self.original:
            self.prompt.delete('1.0','end');self.prompt.insert('1.0',self.original);self.original='';self.advise()
        else:mb.showinfo('Original','Kein vorheriger deutscher Prompt vorhanden.')
    def options_for(self,ids):
        self.lost=0
        self.allowed=list(ids)
        for key in ['model','download']:
            w=self.choices[key];old=w.get()
            vals=[C.models[i] for i in ids]
            w.configure(values=vals,state='readonly' if vals else 'disabled')
            w.set(old if old in vals else vals[0] if vals else '')
        self.last_advice=None
        self.hints()
    def process_events(self):
        while not self.updates.empty():
            kind,value=self.updates.get()
            if kind=='text':self.preview(*value)
            elif kind=='cards':
                self.cards=value
                self.devices['values']=[f"GPU {d['index']}   ·   {d['name']}   ·   {d['total']/H.GIB:.1f} GiB   ·   {d['backend']}" for d in value]
                if value:self.devices.current(0)
                else:self.devices.set('')
            elif kind=='profile':
                card,ids=value
                if card and card in self.cards:self.devices.current(self.cards.index(card))
                self.info.config(text=(f"Aktiv · GPU {card['index']} · {card['name']} · {len(ids)} Modellpakete nach Speicher- und Knotenprüfung. Testclip empfohlen." if card else 'Keine bestätigte GPU. Ordner und Server prüfen.'))
                self.options_for(ids)
                self.last_profile=card
    def invalidate(self):
        E.selected=None;self.last_profile=None
        self.options_for([])
        self.info.config(text='Noch keine GPU bestätigt. Bei Fehler siehe Verlauf.')
    def boot(self):
        if self.running or self.waiting:return mb.showinfo('GPU','Zuerst laufende Aufträge und Warteschlange abschließen.')
        if not self.valid():self.select(4);return mb.showinfo('ComfyUI','Bitte den portablen Ordner mit python_embeded wählen.')
        self.invalidate()
        self.work('GPU-Prüfung',self.scan)
    def scan(self):
        self.updates.put(('cards',[]))
        cards=H.discover(self.portable)
        self.updates.put(('cards',cards))
        if not cards:raise ValueError('Keine CUDA- oder HIP-GPU mit erfolgreichem FP16-Test in diesem ComfyUI-Paket.')
        try:dev=H.active(E.api('system_stats'))
        except (OSError,ConnectionError):dev=None
        if dev:
            matching=[d for d in cards if H.matches(d,dev)]
            if not matching:raise ValueError('Der laufende Server passt nicht zur Installation. Externes ComfyUI beenden und neu prüfen.')
            if len(matching)>1 and not (self.proc and self.proc.poll() is None):
                raise ValueError('Identische Karten. Externes ComfyUI schließen, dann GPU auswählen.')
            target=self.launched if getattr(self,'launched',None) in matching else matching[0]
        else:target=cards[0]
        self.start_card(target)
    def activate(self):
        if self.running or self.waiting:return mb.showinfo('GPU','Zuerst laufende Aufträge abschließen.')
        index=self.devices.current()
        if not 0<=index<len(self.cards):return self.boot()
        card=self.cards[index]
        self.invalidate()
        self.work('GPU-Wechsel',lambda:self.start_card(card,True))
    def start_card(self,card,switch=False):
        if switch and self.proc and self.proc.poll() is None and self.launched!=card:
            q=E.api('queue')
            if q.get('queue_running') or q.get('queue_pending'):raise ValueError('ComfyUI ist beschäftigt. Bitte später wechseln.')
            self.proc.terminate();self.proc.wait(timeout=15)
        try:dev=H.active(E.api('system_stats'))
        except OSError:dev=None
        if dev and switch and (not self.proc or self.proc.poll() is not None):
            raise ValueError('Für eine explizite GPU-Auswahl den externen Server schließen und erneut wählen.')
        if not dev:
            with (E.home/'ComfyUI.log').open('ab') as log:
                self.proc=subprocess.Popen([str(self.portable/'python_embeded/python.exe'),'-u','-s','ComfyUI/main.py','--windows-standalone-build','--disable-auto-launch'],cwd=self.portable,env=H.environment(card),stdout=log,stderr=subprocess.STDOUT,creationflags=M.flags)
                self.launched=card
            for _ in range(120):
                if self.proc.poll() is not None:raise ValueError('Server beendet. ComfyUI.log prüfen.')
                try:dev=H.active(E.api('system_stats'));break
                except OSError:time.sleep(1)
        if not dev or not H.matches(card,dev):raise ValueError('Server meldet eine andere GPU. Auswahl gesperrt.')
        ids=H.admitted(card,E.api('object_info'))
        E.selected=card
        self.updates.put(('profile',(card,ids)))
        if not ids:raise ValueError('Kein passendes Modellprofil. VRAM und ComfyUI-Version prüfen.')
    def ensure(self):
        if not E.selected or not H.matches(E.selected,H.active(E.api('system_stats'))):
            raise ValueError('GPU nicht bestätigt. Einrichtung → Neu prüfen.')
