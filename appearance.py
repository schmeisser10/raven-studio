"""Desktop identity, persistent themes and a contextual help panel."""
import os,sys
import tkinter as tk
from tkinter import ttk,messagebox
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PREF=ROOT/'Design.txt'
def taskbar():
    if sys.platform=='win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('RavenStudio.Video.Desktop')
LIGHT=dict(bg='#ede9ff',card='#fbf9ff',field='#ffffff',line='#e7deff',txt='#1d113c',dim='#574b75',accent='#6511d3',warning='#ae4120',teal='#03624f',ink='#340d72',hero='#340d72',tip='#ceffe6',hover='#dac7ff')
DARK=dict(bg='#090721',card='#151034',field='#0c0927',line='#322657',txt='#f7f3ff',dim='#c6bde2',accent='#c7a6ff',warning='#ffbe86',teal='#60f9b9',ink='#f1eaff',hero='#300a78',tip='#12363d',hover='#493479')
TABS=[
('Studio','Hier entsteht dein Clip. Wähle ein Modell, beschreibe die Bewegung und bestimme Dauer und Format.',
 '1   Modell prüfen','Prüft GPU, Dateinamen und benötigte ComfyUI-Knoten. Teste danach zuerst zwei bis drei Sekunden mit kleiner Auflösung.',
 '2   Szene beschreiben','Für Textclips beschreibe Motiv, Bewegung und Ort. Für Bildclips wähle ein Startbild und beschreibe, was sich ändern soll. „Deutsch → Englisch“ zeigt nach der Einrichtung einen bearbeitbaren lokalen Vorschlag.',
 '3   Erstellen','„Video erstellen“ startet einen freien Auftrag. „In Warteschlange“ merkt sich alle aktuellen Optionen für den nächsten freien Platz. Der Fortschritt zählt Rechenschritte. Der Export folgt danach.'),
('Feinschliff','Hier steuerst du Bildstil, Kamerabewegung und die Berechnung. Die Dauer wählst du im Studio.',
 'Stil und Kamera','Raven ergänzt den Text mit englischen Regieanweisungen. Wähle „Wie beschrieben“, wenn du den Prompt unverändert lassen möchtest.',
 'Schritte und Textgewichtung','Mehr Schritte kosten Zeit. Sie machen das Video nicht länger. Zu viel Textgewicht kann Details verzerren. Für erste Versuche reichen oft 24 Schritte und „Ausgewogen“.',
 'Seed und Ausschlüsse','Die Startzahl macht Varianten besser vergleichbar. Leer lassen für eine neue Variante. Im Feld „Vermeiden“ kannst du unerwünschte Merkmale wie blurry oder subtitles nennen.'),
('Ton','Lege Musik und Sprechertext vor dem Rendern fest oder vertone eine bestehende MP4 als Kopie.',
 'Einmalig einrichten','„FFmpeg einrichten“ lädt die lokale Tonkomponente. Alternativ lege ffmpeg.exe neben Start.cmd.',
 'Musik und Stimme','Wähle eine Audiodatei oder eines der drei programmierten Musikstücke. Für reine Sprache wähle „Ohne Musik“ und gib Sprechertext ein. Halte den Text kurz, denn der Ton endet mit dem Bild. Für einen stummen Clip das Textfeld leeren.',
 'Export','Für einen neuen Film im Studio starten. „MP4 auswählen und vertonen“ ersetzt die Tonspur in einer Kopie. Die fertige Version findest du unter Projekte.'),
('Projekte','Suche nach Titel, Modell oder Prompt. Ein Doppelklick spielt die fertige MP4 ab.',
 'Öffnen und sichern','„Ordner“ öffnet den gewählten Clip samt Projektdateien. „Alle Projekte“ zeigt den gesamten Bestand. Für eine Sicherung den ganzen Ordner Projekte kopieren.',
 'Eine Variante erstellen','„Übernehmen“ lädt die Einstellungen eines kompatiblen Projekts. Das Original bleibt erhalten. Bei einem MP4-Import stehen frühere Einstellungen nicht zur Verfügung.',
 'Vor dem Teilen','Gib nur die gewünschte MP4 weiter. Projektdateien können Texte und lokale Dateipfade enthalten. Prüfe Rechte und erforderliche KI-Kennzeichnungen.'),
('Einrichtung','Verbinde ComfyUI, prüfe die Grafikkarte und lade nur das benötigte Modellpaket.',
 '1   ComfyUI verbinden','Wähle den portablen Ordner mit ComfyUI und python_embeded. Der lokale Server verwendet Port 8188. Die automatische Prüfung kann einige Sekunden dauern.',
 '2   GPU wählen','Jeweils eine Karte wird genutzt. Speicherprofil und verfügbare Knoten filtern die Modelle. Die Liste ist eine Vorauswahl, keine Garantie. Ein extern gestarteter Server muss vor einem expliziten GPU-Wechsel geschlossen werden.',
 '3   Modelle und Sprache','„Laden und prüfen“ lädt fehlende Dateien und prüft Prüfsummen. Eine .part-Datei bei Abbruch behalten. Der separate Übersetzer läuft nach der Installation auf der CPU. Bei Fehlern das Serverprotokoll prüfen.')]
class Appearance:
    def identity(self,top):
        self.logo=tk.PhotoImage(file=str(ROOT/'Raven.png'))
        self.small=self.logo.subsample(5,5)
        self.iconphoto(True,self.logo,self.small)
        if sys.platform=='win32':
            self.iconbitmap(default=str(ROOT/'Raven.ico'))
            self.iconbitmap(str(ROOT/'Raven.ico'))
        tk.Label(top,image=self.small,bg=LIGHT['hero'],bd=0).pack(side='left',padx=(14,4))
    def choose_theme(self,mode,persist=True):
        self.mode.set(mode)
        dark=mode=='Dunkel'
        pal=DARK if dark else LIGHT
        self.palette=pal
        self.active_fill='#711bef' if dark else '#6110d9'
        mapping={LIGHT[k]:pal[k] for k in LIGHT if k!='hero'}
        def visit(w):
            if isinstance(w,tk.Toplevel):return
            if not isinstance(w,ttk.Widget):
                if not hasattr(w,'_raven_colors'):
                    defaults={}
                    for key in ('background','foreground','activebackground','activeforeground','insertbackground','selectcolor','troughcolor','disabledforeground'):
                        if key in w.keys():defaults[key]=str(w.cget(key))
                    w._raven_colors=defaults
                colors={}
                for key,v in w._raven_colors.items():
                    new=mapping.get(v,v)
                    if key=='background' and v==LIGHT['hero']:new=pal['hero']
                    if w is self.render_button:
                        new={'background':'#57fba8','foreground':'#0a052b','activebackground':'#9dffd0','activeforeground':'#0a052b'}.get(key,new)
                    elif isinstance(w,tk.Button) and key=='background' and v==LIGHT['accent']:new=self.active_fill
                    if key=='disabledforeground':new='#a8abc9' if dark else '#625878'
                    if key=='foreground' and v=='white':new='white'
                    colors[key]=new
                if colors:w.configure(**colors)
            for child in w.winfo_children():visit(child)
        visit(self)
        st=ttk.Style(self)
        st.configure('.',background=pal['card'],foreground=pal['txt'])
        st.configure('TCombobox',fieldbackground=pal['field'],background=pal['line'],foreground=pal['txt'],arrowcolor=pal['accent'],bordercolor=pal['line'])
        st.map('TCombobox',fieldbackground=[('readonly',pal['field'])],foreground=[('readonly',pal['txt'])],selectbackground=[('readonly',pal['field'])],selectforeground=[('readonly',pal['txt'])])
        st.configure('Vertical.TScrollbar',background=pal['line'],troughcolor=pal['card'],arrowcolor=pal['dim'])
        st.configure('Horizontal.TProgressbar',background=pal['teal'],troughcolor=pal['tip'])
        st.map('TButton',background=[('active',pal['hover'])])
        self.option_add('*TCombobox*Listbox.background',pal['field'])
        self.option_add('*TCombobox*Listbox.foreground',pal['txt'])
        for w in [*self.choices.values(),self.devices]:
            try:
                pop=w.tk.call('ttk::combobox::PopdownWindow',str(w))
                w.tk.call(str(pop)+'.f.l','configure','-background',pal['field'],'-foreground',pal['txt'],'-selectbackground',self.active_fill,'-selectforeground','white')
            except tk.TclError:pass
        self.paint_nav()
        self.toggle.config(text='☀  Hell' if dark else '☾  Dunkel')
        for mode_name,item in self.theme_controls.items():
            item.config(bg=self.active_fill if mode_name==mode else pal['line'],fg='white' if mode_name==mode else pal['ink'])
        if persist:
            try:PREF.write_text(mode,encoding='utf8')
            except OSError:messagebox.showwarning('Design','Ordner nicht beschreibbar. Design gilt nur für diese Sitzung.')
    def init_theme(self):
        try:mode=PREF.read_text(encoding='utf8').strip()
        except OSError:mode='Dunkel'
        self.choose_theme(mode if mode in ('Hell','Dunkel') else 'Dunkel',False)
        self.bind('<F1>',lambda e:self.help_page())
    def paint_nav(self):
        for j,b in enumerate(self.nav):
            on=self.current_page==j
            b.configure(bg=self.active_fill if on else self.palette['line'],fg='white' if on else self.palette['ink'],
                activebackground=self.active_fill if on else self.palette['hover'],activeforeground='white' if on else self.palette['ink'])
    def help_page(self):
        p=self.palette
        info=TABS[self.current_page]
        modal=tk.Toplevel(self);modal.title('Raven · '+info[0]);modal.configure(bg=p['card'])
        modal.transient(self);modal.geometry('600x520')
        ttk.Button(modal,text='Schließen',command=modal.destroy).pack(side='bottom',pady=12)
        text=tk.Text(modal,wrap='word',bg=p['card'],fg=p['txt'],font=('Segoe UI',11),width=45,relief='flat',padx=20,pady=14)
        text.pack(fill='both',expand=True)
        text.tag_configure('title',foreground=p['accent'],font=('Segoe UI',18,'bold'))
        text.tag_configure('heading',foreground=p['teal'],font=('Segoe UI',11,'bold'))
        for i,line in enumerate(info):
            text.insert('end',line+('\n' if i%2==0 else '\n\n'),'title' if i==0 else 'heading' if i%2==0 else 'body')
        text.configure(state='disabled')
        modal.bind('<Escape>',lambda e:modal.destroy());modal.grab_set();modal.focus_set()
