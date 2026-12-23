from pathlib import Path
import json,re,subprocess,sys,os
folder=Path(__file__).resolve().parent/'Sprache'
repo='https://huggingface.co/Sams200/opus-mt-de-en/resolve/2208937e820c99e335e3be5f43de28eecffca51f/'
files=['config.json','shared_vocabulary.json','model.bin','source.spm','target.spm']
def ready():return (folder/'bereit').exists() and all((folder/n).is_file() for n in files)
def setup(notify):
    folder.mkdir(exist_ok=True)
    (folder/'bereit').unlink(missing_ok=True)
    notify('Installiere lokale CPU-Übersetzung')
    subprocess.run([sys.executable,'-m','pip','install','--only-binary=:all:','--upgrade','--target',str(folder/'libs'),'ctranslate2>=4.5,<5','sentencepiece>=0.2,<1'],check=True)
    for n in files:
        notify('OPUS-MT · '+n)
        part=folder/(n+'.part')
        subprocess.run(['curl.exe','-q','-fL','--proto','=https','--retry','3','-o',str(part),repo+n],check=True)
        part.replace(folder/n)
    notify('Test der deutschen Übersetzung')
    if not translate('Eine Katze sitzt am Fenster.'):raise ValueError('Sprachpaket prüfen.')
    (folder/'bereit').touch()
def translate(text):
    p=subprocess.run([sys.executable,'-I',str(Path(__file__).resolve())],input=text.encode(),capture_output=True,timeout=150,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode:raise ValueError('Übersetzung fehlgeschlagen. Sprachpaket prüfen. '+p.stderr.decode(errors='replace')[-300:])
    return p.stdout.decode('utf8').strip()
def run(text):
    sys.path.insert(0,str(folder/'libs'))
    import ctranslate2 as ct
    import sentencepiece as sp
    src=sp.SentencePieceProcessor(model_file=str(folder/'source.spm'))
    dst=sp.SentencePieceProcessor(model_file=str(folder/'target.spm'))
    translator=ct.Translator(str(folder),device='cpu',compute_type='int8',intra_threads=4)
    parts=[src.encode(x,out_type=str) for x in re.split(r'(?<=[.!?])\s+|\n+',text.strip()) if x.strip()]
    if any(len(x)>400 for x in parts):raise ValueError('Bitte kürzere Sätze eingeben.')
    outputs=translator.translate_batch(parts,beam_size=4,max_decoding_length=512)
    return ' '.join(dst.decode(r.hypotheses[0]) for r in outputs)
def polish(text,image=False):
    s=' '.join(text.split()).strip()
    if not s:raise ValueError('Bitte zuerst die Szene eingeben.')
    if s[-1] not in '.!?':s+='.'
    if not re.search(r'\b(cut|cuts|montage|transition|shots|scene change)\b',s,re.I):s+=' One continuous shot with smooth, coherent motion.'
    if image:s+=' Preserve the appearance and composition of the reference image.'
    return s
if __name__=='__main__':sys.stdout.buffer.write(run(sys.stdin.buffer.read().decode('utf8')).encode('utf8'))
