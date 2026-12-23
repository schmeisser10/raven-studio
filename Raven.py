import os,time,threading,subprocess,traceback,json,shutil,sys
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog as fd, messagebox as mb
from advisor import suggest
import engine as E, media_tools as M, catalog as C

HOME=E.home
settings=HOME/'Lokal.json'
BG='#e6e9fa'; CARD='#f8f8ff'; FIELD='#ffffff'; LINE='#e1ddfb'; TXT='#212349'; DIM='#545879'; GREEN='#5936c6'; GOLD='#ae4120'; TEAL='#006e68'; INK='#30265e'
def frame(p,color=CARD):return tk.Frame(p,bg=color)
def label(p,s='',size=10,fg=TXT,bold=False,**kw):
    return tk.Label(p,text=s,bg=p['bg'],fg=fg,font=('Segoe UI',size,'bold' if bold else 'normal'),anchor='w',justify='left',**kw)
def button(p,text,cmd,primary=False):
    a=GREEN if primary else LINE
    return tk.Button(p,text=text,command=cmd,bg=a,fg='white' if primary else INK,activebackground='#4624ad' if primary else '#cec6fa',activeforeground='white' if primary else INK,font=('Segoe UI',10,'bold'),relief='flat',bd=0,padx=12,pady=8,cursor='hand2')
def row(p,fill='x',**opts):
    f=frame(p,p['bg']);f.pack(fill=fill,**opts);return f
def buttons(p,*pairs):
    f=row(p,pady=5)
    for t,fn in pairs:button(f,t,fn).pack(side='left',padx=(0,5))
def note(p,s,wrap=540):
    a=label(p,s,10,DIM,wraplength=wrap);a.pack(fill='x',pady=4);return a
def entry(p):
    return tk.Entry(p,bg=FIELD,fg=TXT,insertbackground=GREEN,font=('Segoe UI',11),relief='flat',width=12)
def write(w,s):
    w.delete(0,'end');w.insert(0,s)
def runthread(fn):threading.Thread(target=fn,daemon=True).start()
def launch(p):
    if not p.exists():return mb.showerror('Raven','Datei oder Ordner fehlt.')
    try:os.startfile(str(p))
    except OSError as e:mb.showerror('Raven',str(e))
def gpuwatch():
    while True:
        try:
            dev=next(d for d in E.api('system_stats')['devices'] if d['type']!='cpu')
            t=dev['vram_total'];free=dev['vram_free']
            E.update(vram=t/2**30,device=dev['name'].replace('cuda:0 ','')+'   ·   %.1f / %.1f GiB belegt'%((t-free)/2**30,t/2**30))
        except Exception:E.update(vram=0,device='ComfyUI offline  ·  Einrichtung öffnen')
        time.sleep(4)

class Studio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.configure(bg=BG);self.title('Raven Studio   /   0.6')
        self.geometry('%dx%d'%(min(1220,self.winfo_screenwidth()-40),min(840,self.winfo_screenheight()-90)))
        self.minsize(960,620)
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.waiting=[];self.running=False;self.image='';self.sound='';self.choices={};self.proc=None
        try:self.portable=Path(json.loads(settings.read_text(encoding='utf8'))['portable'])
        except Exception:self.portable=Path.home()/'Documents'/'KI Video'/'ComfyUI_windows_portable'
        st=ttk.Style(self);st.theme_use('clam')
        st.configure('.',font=('Segoe UI',10),background=CARD,foreground=TXT)
        st.configure('TNotebook',background=CARD,borderwidth=0)
        st.configure('TNotebook.Tab',background=CARD,foreground=DIM,padding=(11,9))
        st.map('TNotebook.Tab',foreground=[('selected',GREEN)],background=[('selected',LINE)])
        st.configure('TCombobox',fieldbackground=FIELD,background=LINE,foreground=TXT,arrowcolor=GREEN,bordercolor=LINE,padding=6)
        st.map('TCombobox',fieldbackground=[('readonly',FIELD)],foreground=[('readonly',TXT)],selectbackground=[('readonly',FIELD)],selectforeground=[('readonly',TXT)])
        self.option_add('*TCombobox*Listbox.background',FIELD);self.option_add('*TCombobox*Listbox.foreground',TXT)
        st.configure('Horizontal.TProgressbar',background='#078d80',troughcolor='#d9eee9',borderwidth=0)
        top=frame(self,INK);top.pack(fill='x',ipadx=12,ipady=11,pady=(0,12))
        label(top,'  ◈   RAVEN',18,'#b3f9e3',True).pack(side='left')
        label(top,'   STUDIO    /    0.6',10,'#dedaff').pack(side='left')
        self.gpu=label(top,'Suche ComfyUI …',10,'#e1ddff');self.gpu.pack(side='right',padx=18)
        main=row(self,'both',expand=True,padx=16,pady=(0,14))
        left=frame(main);left.pack(side='left',fill='both',expand=True)
        right=frame(main);right.pack(side='right',fill='both',padx=(12,0));right.configure(width=340);right.pack_propagate(False)
        side=frame(right);side.pack(fill='both',expand=True,padx=14,pady=12)
        foot=frame(left);foot.pack(side='bottom',fill='x',padx=14,pady=10)
        button(foot,'Modell prüfen',self.check).pack(side='left')
        button(foot,'＋  In Warteschlange',lambda:self.submit(True)).pack(side='right',padx=(6,0))
        button(foot,'Video erstellen',lambda:self.submit(False),True).pack(side='right')
        self.canvases=[]
        self.pages=[];self.nav=[];self.current_page=0
        strip=frame(left,LINE);strip.pack(side='top',fill='x')
        stack=frame(left);stack.pack(fill='both',expand=True)
        for title in ['Studio','Feinschliff','Ton','Projekte','Einrichtung']:
            i=len(self.pages)
            strip.columnconfigure(i,weight=1,uniform='nav')
            b=button(strip,title,lambda n=i:self.select(n))
            b.configure(width=1,padx=0,pady=11,highlightthickness=0,relief='flat',overrelief='flat')
            b.grid(row=0,column=i,sticky='nsew')
            self.nav.append(b)
            f=frame(stack);f.place(x=0,y=0,relwidth=1,relheight=1);self.pages.append(f)
            canvas=tk.Canvas(f,bg=CARD,highlightthickness=0,width=100,height=100)
            self.canvases.append(canvas)
            bar=ttk.Scrollbar(f,command=canvas.yview);bar.pack(side='right',fill='y')
            canvas.configure(yscrollcommand=bar.set);canvas.pack(fill='both',expand=True)
            content=frame(canvas);win=canvas.create_window(0,0,anchor='nw',window=content)
            canvas.bind('<Configure>',lambda e,c=canvas,i=win:c.itemconfigure(i,width=e.width))
            content.bind('<Configure>',lambda e,c=canvas:c.configure(scrollregion=c.bbox('all')))
            body=row(content,padx=16,pady=12)
            setattr(self,'page'+str(i),body)
        self.bind_all('<MouseWheel>',self.scroll)
        self.buildstudio();self.otherpages();self.select(0)
        label(side,'RENDERSTATUS',10,TEAL,True).pack(fill='x')
        self.stage=label(side,'Bereit',14,TXT,True,wraplength=302);self.stage.pack(fill='x',pady=5)
        self.progress=ttk.Progressbar(side,maximum=100);self.progress.pack(fill='x',pady=5)
        self.stats=note(side,'',300)
        self.stopbtn=button(side,'Auftrag abbrechen',self.stop);self.stopbtn.pack(fill='x',pady=3)
        label(side,'WARTESCHLANGE',10,GREEN,True).pack(fill='x',pady=(12,4))
        self.qlist=self.listbox(side,3)
        buttons(side,('Entfernen',self.remove),('Leeren',self.clear))
        label(side,'VERLAUF',10,TEAL,True).pack(fill='x',pady=(9,3))
        self.history=tk.Text(side,bg=FIELD,fg=DIM,wrap='word',font=('Segoe UI',10),padx=8,pady=6,height=4,width=15,relief='flat',state='disabled')
        self.history.pack(fill='both',expand=True)
        buttons(side,('Letzter Clip',self.last),('Protokoll',lambda:launch(HOME/'Raven.log')))
        self.refresh();self.hints();self.monitor()
        E.logline('Raven 0.6 gestartet')
        runthread(gpuwatch)
        if self.valid():self.after(350,self.boot)
        else:self.select(4)
    def select(self,i):
        self.current_page=i
        self.pages[i].tkraise()
        self.canvases[i].yview_moveto(0)
        for j,b in enumerate(self.nav):
            b.configure(bg=GREEN if i==j else LINE,fg='white' if i==j else INK,
                        activebackground=GREEN if i==j else '#cec6fa',activeforeground='white' if i==j else INK)
        if i==4:
            self.choices['download'].current(self.choices['model'].current())
            self.hints()
    def scroll(self,e):
        if not str(e.widget).startswith(str(self.pages[self.current_page])):return
        if isinstance(e.widget,(tk.Text,tk.Listbox,ttk.Combobox)):return
        c=self.canvases[self.current_page]
        if c.bbox('all') and c.bbox('all')[3]>c.winfo_height():c.yview_scroll(-int(e.delta/120),'units')
    def listbox(self,p,h):
        w=tk.Listbox(p,bg=FIELD,fg=TXT,selectbackground='#34665f',selectforeground='white',font=('Segoe UI',10),height=h,width=18,relief='flat',exportselection=False)
        w.pack(fill='x',ipady=4);return w
    def choose(self,p,*pairs):
        f=row(p,pady=4)
        for i,(name,t,values,index) in enumerate(pairs):
            col=frame(f);col.grid(row=0,column=i,sticky='ew',padx=(0,6));f.columnconfigure(i,weight=1,uniform='x')
            label(col,t,10,DIM).pack(fill='x',pady=(0,3))
            w=ttk.Combobox(col,values=values,state='readonly',width=8)
            w.current(index);w.pack(fill='x');w.bind('<<ComboboxSelected>>',lambda e:self.hints())
            w.bind('<MouseWheel>',lambda e:'break')
            self.choices[name]=w
    def buildstudio(self):
        p=self.page0
        label(p,'Neuer Clip',18,TXT,True).pack(fill='x')
        self.choose(p,('model','Videomodell',C.models,0))
        self.mhint=note(p,'')
        label(p,'Projektname · optional',10,DIM).pack(fill='x')
        self.name=entry(p);self.name.pack(fill='x',ipady=6,pady=(3,8))
        label(p,'Was soll sich bewegen?   ·   Englisch empfohlen',10,DIM).pack(fill='x')
        self.prompt=tk.Text(p,bg=FIELD,fg=TXT,insertbackground=GREEN,wrap='word',height=4,width=10,font=('Segoe UI',11),relief='flat',padx=10,pady=8,undo=True)
        self.prompt.pack(fill='x',pady=4)
        buttons(p,('Startbild wählen',self.pickimage),('Ohne Bild',lambda:self.setimage('')),('Beispiel',self.example))
        self.imglabel=note(p,'')
        panel=frame(p,'#d7f3ed');panel.pack(fill='x',pady=6)
        self.tip=label(panel,'',10,TEAL,True,wraplength=460)
        self.use=button(panel,'Übernehmen',self.apply_advice)
        self.use.pack(side='right',padx=8,pady=8)
        self.tip.pack(side='left',fill='x',expand=True,padx=10,pady=8)
        self.tip.bind('<Configure>',lambda e:self.tip.configure(wraplength=max(180,e.width-4)))
        self.last_advice=None
        self.prompt.bind('<KeyRelease>',lambda e:self.advise())
        self.choose(p,('seconds','Länge',[str(i)+' s' for i in [2,3,5,6,8,10,12]],1),('aspect','Format',['Querformat','Hochformat','Quadrat'],0),('size','Auflösung',['Klein','Mittel','Groß'],0))
        self.summary=note(p,'')
        self.summary.configure(fg=GREEN)
    def advise(self):
        w=self.choices
        if 'seconds' not in w:return
        a=(self.prompt.get('1.0','end').strip(),bool(self.image),int(w['seconds'].get().split()[0]),
           E.state.get('vram',0),w['style'].current(),w['camera'].current(),w['model'].current())
        if a==self.last_advice:return
        self.last_advice=a
        self.recommended,why=suggest(*a[:-1])
        self.tip.config(text='Tipp   /   '+C.models[self.recommended]+'\n'+why)
        selected=self.recommended==a[-1]
        self.use.config(text='Gewählt' if selected else 'Übernehmen',state='disabled' if selected else 'normal')
    def apply_advice(self):
        self.advise()
        self.choices['model'].current(self.recommended)
        self.hints()
    def example(self):
        if self.prompt.get('1.0','end').strip() and not mb.askyesno('Beispiel','Aktuellen Text ersetzen?'):return
        self.prompt.delete('1.0','end');self.prompt.insert('1.0','A sailboat glides across a calm blue lake at sunrise. Gentle ripples form behind the boat. Steady wide shot.')
    def otherpages(self):
        p=self.page1
        label(p,'Feinschliff',18,TXT,True).pack(fill='x')
        self.choose(p,('style','Stil',['Wie beschrieben','Kinofilm','Naturgetreu','Gezeichnet','3D-Animation'],0),('camera','Kamera',['Wie beschrieben','Fester Blick','Näher heran','Zurückfahren','Motiv verfolgen','Rechtsschwenk'],0))
        note(p,'Diese Vorgaben ergänzen deine Beschreibung auf Englisch. Bei „Wie beschrieben“ bleibt sie unverändert.')
        self.choose(p,('steps','Rechenschritte',['16','24','30','40','50'],2),('strength','Textgewichtung',['Freier','Ausgewogen','Stärker'],1))
        note(p,'Mehr Schritte kosten Zeit. Die Länge bleibt gleich. Zu hohe Textgewichtung kann das Bild verzerren.')
        label(p,'Seed · leer für neue Zufallswerte').pack(fill='x',pady=(10,3))
        self.seed=entry(p);self.seed.pack(fill='x',ipady=7)
        label(p,'Vermeiden · negative Beschreibung').pack(fill='x',pady=(10,3))
        self.neg=entry(p);self.neg.pack(fill='x',ipady=7)
        write(self.neg,'blurry, distorted, watermark, subtitles, static image')
        buttons(p,('Speichersparendes Profil',self.eco))
        note(p,'Wählt 3 Sekunden, kleine Auflösung und 24 Schritte. Bei wenig Speicher zuerst Länge und Auflösung senken.')
        p=self.page2
        label(p,'Tonstudio',18,TXT,True).pack(fill='x')
        note(p,'Für neue Clips hier die Tonspur auswählen, danach im Studio auf „Video erstellen“ klicken. Für fertige Filme unten die MP4 wählen.')
        self.audioinfo=note(p,'')
        buttons(p,('FFmpeg einrichten',self.install_audio))
        self.choose(p,('audio','Hintergrund für den nächsten Clip',M.AUDIO,0))
        note(p,'Die drei Musikstücke werden lokal aus Tönen und Rhythmen aufgebaut. Für Stimme, Effekte oder eigene Musik kannst du eine Datei auswählen.')
        buttons(p,('Audiodatei wählen',self.picksound))
        self.filehint=note(p,'')
        label(p,'Lautstärke in Prozent').pack(fill='x')
        self.volume=tk.Scale(p,from_=0,to=150,orient='horizontal',bg=CARD,fg=GREEN,troughcolor=FIELD,highlightthickness=0,activebackground=GREEN)
        self.volume.set(70);self.volume.pack(fill='x')
        self.loop=tk.BooleanVar(value=False)
        tk.Checkbutton(p,text='Kurze Audiodatei wiederholen',variable=self.loop,bg=CARD,fg=TXT,activebackground=CARD,activeforeground=GREEN,selectcolor=FIELD).pack(anchor='w')
        label(p,'Sprechertext · Windows-Standardstimme',11,TXT,True).pack(fill='x',pady=(10,3))
        self.voice=entry(p);self.voice.bind('<KeyRelease>',lambda e:self.hints());self.voice.pack(fill='x',ipady=6)
        note(p,'Optional. Bei 5 Sekunden etwa 8 bis 10 Wörter. Längere Sprache wird abgeschnitten. Für Sprache allein „Ohne Musik“ wählen und Text eingeben.')
        label(p,'Fertige Videos vertonen',14,TXT,True).pack(fill='x',pady=(12,0))
        note(p,'Ersetzt den Ton in einer neuen MP4-Kopie. Das Original bleibt erhalten. Der Ton endet mit dem Video.')
        buttons(p,('MP4 auswählen und vertonen',self.remix))
        p=self.page3
        label(p,'Meine Projekte',18,TXT,True).pack(fill='x')
        self.search=entry(p);self.search.pack(fill='x',ipady=6,pady=6);self.search.bind('<KeyRelease>',lambda e:self.refresh())
        note(p,'Suche nach Titel, Modell oder Prompt. Doppelklick startet den Film im Windows-Player.')
        self.library=self.listbox(p,9);self.library.bind('<Double-Button-1>',lambda e:self.openproject())
        self.library.bind('<<ListboxSelect>>',lambda e:self.describe())
        buttons(p,('Abspielen',self.openproject),('Ordner',lambda:self.openproject(True)),('Übernehmen',self.reuse))
        buttons(p,('MP4 importieren',self.importclip),('Aktualisieren',self.refresh),('Alle Projekte',lambda:launch(E.projects)))
        self.description=note(p,'')
        p=self.page4
        label(p,'Einrichtung',18,TXT,True).pack(fill='x')
        note(p,'Wähle einmal den Ordner ComfyUI_windows_portable. Raven merkt ihn sich und startet ComfyUI künftig ohne Browser, sofern es noch nicht läuft.')
        self.pathlabel=note(p,str(self.portable));self.pathlabel.configure(fg=GREEN)
        buttons(p,('Ordner wählen',self.folder),('ComfyUI starten',self.boot))
        label(p,'Modelle verwalten',14,TXT,True).pack(fill='x',pady=(16,2))
        self.choose(p,('download','Modellpaket',C.models,0))
        self.dlinfo=note(p,'')
        buttons(p,('Laden und prüfen',self.download))
        note(p,'Raven prüft vorhandene Dateien im Standardordner. Die große A14B-Variante ist speicherintensiv. Probiere zuerst 5B. Eine laufende ComfyUI-Instanz bei Bedarf nach dem Download neu starten.')
        buttons(p,('Serverprotokoll',lambda:launch(HOME/'ComfyUI.log')),('Anleitung',lambda:launch(HOME/'Anleitung.txt')))
    def hints(self):
        self.advise()
        w=self.choices;i=w['model'].current()
        self.mhint.config(text=['Text oder Startbild · 24 fps · eigener Wan-2.2-Decoder','Schnelle Entwürfe · Text · 16 fps','Text · 16 fps · höherer Speicherbedarf','Zwei Phasen · 16 fps · hoher Speicherbedarf'][i])
        self.imglabel.config(text=Path(self.image).name if self.image else 'Ohne Startbild · Text zu Video')
        self.filehint.config(text=Path(self.sound).name if self.sound else 'Keine eigene Datei ausgewählt')
        self.audioinfo.config(text='FFmpeg bereit' if M.binary() else 'Für Videos mit Ton einmal FFmpeg einrichten.')
        size=w['size'].current();x,y=[(640,352),(832,480),(1280,704)][size]
        if w['aspect'].current()==1:x,y=y,x
        if w['aspect'].current()==2:x=y=[480,640,960][size]
        audio=w['audio'].get()
        if self.voice.get().strip():audio='Sprecher' if w['audio'].current()==0 else audio+' + Sprecher'
        self.summary.config(text=f"{x} × {y}   /   {w['steps'].get()} Schritte   /   {audio}"+('   ·   Experimentelle Dauer' if w['seconds'].current()>2 else ''))
        j=w['download'].current()
        fs=C.files(j)
        missing=sum(z[3] for z in fs if not (self.portable/'ComfyUI/models'/z[1]/z[2]).exists())
        self.dlinfo.config(text=f'Fehlende Dateien ca. {missing:.1f} GB  ·  Quelle: Comfy-Org auf Hugging Face')
    def valid(self):return (self.portable/'python_embeded/python.exe').is_file() and (self.portable/'ComfyUI/main.py').is_file()
    def folder(self):
        path=fd.askdirectory(title='ComfyUI_windows_portable wählen')
        if not path:return
        old=self.portable;self.portable=Path(path)
        if not self.valid():
            self.portable=old;return mb.showerror('Ordner','Wähle den Ordner mit python_embeded und ComfyUI.')
        settings.write_text(json.dumps({'portable':path}),encoding='utf8')
        self.pathlabel.configure(text=path);self.hints();self.boot()
    def boot(self):
        if not self.valid():self.select(4);return mb.showinfo('ComfyUI','Bitte den portablen ComfyUI-Ordner wählen.')
        self.work('ComfyUI starten',self.ensure)
    def ensure(self):
        try:E.api('system_stats');return
        except Exception:pass
        if not self.valid():raise ValueError('ComfyUI nicht erreichbar. Unter Einrichtung den portablen Ordner wählen.')
        if not self.proc or self.proc.poll() is not None:
            with (HOME/'ComfyUI.log').open('ab') as log:
                self.proc=subprocess.Popen([str(self.portable/'python_embeded/python.exe'),'-u','-s','ComfyUI/main.py','--windows-standalone-build','--disable-auto-launch'],cwd=self.portable,stdout=log,stderr=subprocess.STDOUT,creationflags=M.flags)
        for _ in range(120):
            if self.proc.poll() is not None:raise ValueError('ComfyUI wurde beendet. Siehe ComfyUI.log.')
            try:E.api('system_stats');return
            except Exception:time.sleep(1)
        raise ValueError('Serverstart dauert zu lange. Siehe ComfyUI.log.')
    def install_audio(self):
        if mb.askyesno('FFmpeg','FFmpeg über das Python-Paket imageio-ffmpeg 0.6.0 von PyPI in Raven/Tools installieren?'):self.work('FFmpeg installieren',M.setup)
    def download(self):
        if not self.valid():return mb.showinfo('Einrichtung','Zuerst den ComfyUI-Ordner wählen.')
        i=self.choices['download'].current()
        if mb.askyesno(C.models[i],self.dlinfo['text']+'\nJetzt herunterladen und prüfen?'):
            self.choices['model'].current(i);self.hints()
            self.work('Modelldateien prüfen',lambda:C.download(i,self.portable/'ComfyUI/models',lambda t:E.update(stage=t)))
    def eco(self):
        for k,i in [('seconds',1),('steps',1),('size',0)]:self.choices[k].current(i)
        self.select(0);self.hints()
    def setimage(self,path):
        self.image=path
        if path:self.choices['model'].current(0)
        self.hints()
    def pickimage(self):
        p=fd.askopenfilename(filetypes=[('Startbild','*.png *.jpg *.jpeg *.webp')])
        if p:self.setimage(p)
    def picksound(self):
        p=fd.askopenfilename(filetypes=[('Audio','*.mp3 *.wav *.aac *.m4a *.flac *.ogg')])
        if p:self.sound=p;self.choices['audio'].current(1);self.hints()
    def get_options(self):
        a=self.choices
        c={k:v.current() for k,v in a.items()}
        for k in ('model','audio','aspect','steps'):c[k]=a[k].get()
        c.update(voice=self.voice.get().strip(),seconds=a['seconds'].get().split()[0],strength=c['strength']-1,seed=self.seed.get().strip(),title=self.name.get().strip(),prompt=self.prompt.get('1.0','end').strip(),negative=self.neg.get(),volume=self.volume.get(),loop=self.loop.get(),image=self.image,sound=self.sound if c['audio']==M.AUDIO[1] else '')
        return c
    def audio_ok(self,c):
        if c['audio']==M.AUDIO[0] and not c['voice']:return True
        if not M.binary():self.select(2);mb.showinfo('Ton','Bitte FFmpeg einrichten.');return False
        if c['audio']==M.AUDIO[1] and not Path(c['sound']).is_file():mb.showwarning('Ton','Bitte Audiodatei wählen.');return False
        return True
    def work(self,t,fn,job=False):
        if self.running:return mb.showinfo('Raven','Bitte laufende Aufgabe abwarten oder Video in die Warteschlange legen.')
        self.running=True
        E.cancelled.clear();E.update(stage=t,done=0,total=0,error='',eta='',key='',busy=True,start=time.monotonic(),video='')
        def worker():
            try:
                fn()
                if not job:E.update(stage=t+' · fertig')
            except Exception as e:
                reason=str(e)
                if 'out of memory' in reason.lower():reason='Grafikspeicher knapp. Klein und 2 Sekunden testen. '+reason
                E.logline(traceback.format_exc());E.update(stage='Auftrag gestoppt',error=reason[:500])
            finally:E.update(busy=False,elapsed=int(time.monotonic()-E.state['start']))
        runthread(worker)
    def check(self):
        c=self.get_options()
        self.work('Prüfen',lambda:(self.ensure(),E.render(c,'check')),True)
    def submit(self,enqueue):
        c=self.get_options()
        if not c['prompt']:self.select(0);return mb.showwarning('Raven','Bitte die Bewegung beschreiben.')
        if c['image'] and c['model']!=C.models[0]:return mb.showwarning('Startbild','Bitte Wan 2.2 · 5B oder „Ohne Bild“ wählen.')
        if c['seed'] and (not c['seed'].isascii() or not c['seed'].isdigit() or len(c['seed'])>16 or int(c['seed'])>=2**53):return mb.showwarning('Seed','Ganze Zahl zwischen 0 und 9007199254740991 wählen.')
        if not self.audio_ok(c):return
        if self.running and not enqueue:return mb.showinfo('Raven','Für weitere Clips „In Warteschlange“ wählen.')
        self.waiting.append(c);self.queueview();self.nextjob()
    def nextjob(self):
        if self.running or not self.waiting:return
        c=self.waiting.pop(0);self.queueview()
        self.work(c['model']+' · vorbereiten',lambda:(self.ensure(),E.render(c,'render')),True)
    def queueview(self):
        self.qlist.delete(0,'end')
        for c in self.waiting:self.qlist.insert('end',c['seconds']+' s  ·  '+(c['title'] or c['prompt'])[:32])
    def remove(self):
        sel=self.qlist.curselection()
        if sel:self.waiting.pop(sel[0]);self.queueview()
    def clear(self):self.waiting.clear();self.queueview()
    def stop(self):
        if E.state.get('key') and self.running:
            E.cancelled.set();E.update(stage='Abbruch angefordert')
    def refresh(self):
        query=self.search.get().lower()
        self.items=[d for d in E.inventory() if query in ' '.join(str(d.get(k,'')) for k in ('model','title','prompt')).lower()]
        self.library.delete(0,'end')
        for d in self.items:self.library.insert('end',('▶  ' if d['ready'] else '–  ')+d['title'][:35]+'   ·   '+d.get('model','')+'  ·  '+d.get('status',''))
        if self.items:self.library.selection_set(0)
        self.describe()
    def selected(self):
        idx=self.library.curselection()
        return self.items[idx[0]] if idx else None
    def describe(self):
        d=self.selected()
        self.description.config(text=('   ·   '.join(str(d.get(k,'')) for k in ['resolution','audio','status'] if d.get(k))+'\n'+str(d.get('error') or d.get('sent',''))[:260]) if d else 'Keine Projekte gefunden.')
    def openproject(self,folder=False):
        d=self.selected()
        if d:launch(E.projects/d['id']/('' if folder else 'Video.mp4'))
    def last(self):
        d=next((x for x in E.inventory() if x['ready']),None)
        if d:launch(E.projects/d['id']/'Video.mp4')
        else:mb.showinfo('Raven','Noch kein fertiger Clip.')
    def reuse(self):
        d=self.selected()
        if not d or not d.get('prompt'):return mb.showinfo('Raven','Keine gespeicherten Renderdaten.')
        for name,w in self.choices.items():
            val=d.get(name)
            if name=='model':val={'Wan 2.1 1.3B':C.models[1],'Wan 2.2 A14B':C.models[3]}.get(val,val)
            if name=='seconds':val=str(val)+' s'
            if name=='strength':val=int(val)+1
            if name in ['camera','style','strength','size','download']:w.current(int(val or 0))
            elif str(val) in w['values']:w.set(str(val))
            else:w.current(0)
        self.prompt.delete('1.0','end');self.prompt.insert('1.0',d['prompt'])
        write(self.voice,d.get('voice',''));write(self.seed,d.get('seed',''));write(self.name,d['title']);write(self.neg,d.get('negative',''))
        self.image=d.get('image','');self.sound=d.get('sound','');self.volume.set(d.get('volume',70));self.loop.set(d.get('loop',False))
        self.hints();self.select(0)
    def importclip(self):self.copymovie(False)
    def remix(self):self.copymovie(True)
    def copymovie(self,audio):
        c=self.get_options()
        if audio and c['audio']==M.AUDIO[0] and not c['voice']:return mb.showinfo('Ton','Wähle eine Tonspur aus.')
        if audio and not self.audio_ok(c):return
        path=fd.askopenfilename(filetypes=[('Video','*.mp4')])
        if not path:return
        def copy():
            title=Path(path).stem+(' · Ton' if audio else '')
            dest=E.create(title)
            if audio:M.mix(path,dest/'Video.mp4',c)
            else:shutil.copyfile(path,dest/'Video.mp4')
            E.save(dest,dict(title=title,status='Fertig',model='Import',audio=c['audio'] if audio else 'Original'))
        self.work('Ton einfügen' if audio else 'Import',copy)
    def monitor(self):
        self.advise()
        with E.lock:s=dict(E.state)
        self.gpu.config(text=s.get('device','GPU prüfen …')[:65])
        self.stage.config(text=s['stage'][:75],fg=GOLD if s.get('error') else TXT)
        self.progress['value']=100*s['done']/max(1,s['total'])
        elapsed=time.monotonic()-s['start'] if s['busy'] else s.get('elapsed',0)
        self.stats.config(text=E.clock(elapsed)+(f"    {s['done']} / {s['total']} Schritte" if s['total'] else '')+('    Rest ~'+s['eta'] if s['busy'] and s.get('eta') else ''))
        self.stopbtn.config(state='normal' if s['busy'] and s.get('key') and not E.cancelled.is_set() else 'disabled')
        text='\n'.join(s['log'])+'\n'+s.get('error','')
        if getattr(self,'lasttext',None)!=text:
            self.history.config(state='normal');self.history.delete('1.0','end');self.history.insert('end',text);self.history.see('end');self.history.config(state='disabled');self.lasttext=text
        if self.running and not s['busy']:
            self.running=False;self.refresh();self.hints()
            if self.waiting:self.after(600,self.nextjob)
        self.after(350,self.monitor)
    def close(self):
        if (self.running or self.waiting) and not mb.askyesno('Raven','Aktive Verarbeitung und Warteschlange verlassen? Noch nicht gespeicherte Ergebnisse können verloren gehen.'):return
        if self.proc and self.proc.poll() is None and mb.askyesno('ComfyUI','Auch den von Raven gestarteten ComfyUI-Server beenden? Laufende Aufträge werden gestoppt.'):self.proc.terminate()
        self.destroy()
if __name__=='__main__':Studio().mainloop()
