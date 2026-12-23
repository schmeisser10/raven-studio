import hashlib,shutil,subprocess
from pathlib import Path
from tkinter import filedialog,messagebox
import tkinter as tk
weights={f'wan2.2_t2v_{part}_noise_14B_fp8_scaled.safetensors':digest for part,digest in [
('high','cad711ae211c8b23455ec68cd6a190a33a3d874234a77eb57266d73f8f0e6c9f'),
('low','e71b96d7c82e638694c5e7fb98fac4bfb0e4ddc5fbbb4b1df40da8f0f1278a97')]}
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(8388608),b''):h.update(chunk)
    return h.hexdigest()
def download(folder):
    for name,expected in weights.items():
        dest=folder/name
        part=folder/(name+'.part')
        if dest.exists():
            print('Prüfe',name)
            if digest(dest)!=expected:raise ValueError('Abweichende Datei bitte manuell verschieben: '+str(dest))
            continue
        if shutil.disk_usage(folder).free < 15_000_000_000-(part.stat().st_size if part.exists() else 0):
            raise ValueError('Zu wenig freier Speicher.')
        print('Lade',name,flush=True)
        url='https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/diffusion_models/'+name
        result=subprocess.run(['curl.exe','-q','-fL','--proto','=https','--retry','3','-C','-','-o',str(part),url])
        if result.returncode and (not part.exists() or part.stat().st_size<14_000_000_000):
            raise ValueError('Download unterbrochen. Zum Fortsetzen erneut starten.')
        print('Prüfe SHA-256 …',flush=True)
        if digest(part)!=expected:raise ValueError('Prüfsumme falsch. Verschiebe diese Teildatei und versuche es erneut: '+str(part))
        part.rename(dest)
def install():
    root=tk.Tk()
    root.withdraw()
    path=filedialog.askdirectory(title='ComfyUI_windows_portable auswählen',initialdir=str(Path.home()/'Documents'/'KI Video'))
    if not path:return
    for folder in [Path(path)/'ComfyUI/models/diffusion_models',Path(path)/'models/diffusion_models',Path(path)]:
        if folder.is_dir() and folder.name=='diffusion_models':break
    else:return messagebox.showerror('Ordner fehlt','Wähle den Ordner ComfyUI_windows_portable mit dem Unterordner ComfyUI.')
    if not messagebox.askyesno('Wan 2.2 · 14B','Bis zu 28,6 GB von Hugging Face herunterladen?\n'+str(folder)):return
    try:download(folder)
    except Exception as e:return messagebox.showerror('Download',str(e))
    messagebox.showinfo('Modelle geprüft','Beide Dateien sind vorhanden. ComfyUI neu starten, dann Start.cmd öffnen.')
