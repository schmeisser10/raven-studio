import os,sys,shutil,tempfile,subprocess,math,wave,array,random
from pathlib import Path
HOME=Path(__file__).resolve().parent
AUDIO=['Ohne Musik','Eigene Audiodatei','Abendlicht · ruhig','Puls · elektronisch','Horizont · filmisch']
def binary():
    for path in [HOME/'ffmpeg.exe',*(HOME/'Tools/imageio_ffmpeg/binaries').glob('ffmpeg*.exe')]:
        if path.is_file():return str(path)
    return shutil.which('ffmpeg')
flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
def setup():
    subprocess.run([sys.executable,'-m','pip','install','--only-binary=:all:','--no-deps','--target',str(HOME/'Tools'),'--upgrade','imageio-ffmpeg==0.6.0'],check=True,creationflags=flags)
    if not binary():raise RuntimeError('FFmpeg fehlt. ffmpeg.exe neben Start.cmd ablegen.')
def compose(path,kind):
    rate=24000
    beat=[.76,.49,.62][kind]
    seq=[[57,53,60,55],[45,48,41,43],[50,46,53,48]][kind]
    buf=array.array('h')
    rng=random.Random(137)
    for i in range(round(16*beat*rate)):
        t=i/rate
        step=int(t/beat)
        u=t%beat
        chord=step//4
        f=math.tau*440*2**((seq[chord]-69)/12)
        a=t%(4*beat)
        notes=[1,2**((3 if chord==0 else 4)/12),1.498307]
        env=min(1,a*6,(beat*4-a)*4)
        y=.12*env*sum(math.sin(a*f*p) for p in notes)
        y+=.16*math.sin(f*a*.5)*env
        y+=.2*math.sin(2*f*u*notes[[0,2,1,2][step%4]])*math.exp(-4*u)
        if kind==1:
            y+=.34*math.sin(320*u+12*(1-math.exp(-45*u)))*math.exp(-13*u)
            y+=rng.uniform(-.13,.13)*math.exp(-65*((u+beat*.5)%beat))
        if kind==2:y+=.18*math.sin(2*f*a)*env*math.sin(a*1.1)
        buf.append(int(29500*y))
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,rate,0,'NONE','NONE'))
        out.writeframes(buf.tobytes())
def speak(text,dest):
    script='''$ErrorActionPreference="Stop"
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
 $s.SetOutputToWaveFile($env:RAVEN_WAVE)
 $s.Speak($env:RAVEN_LINE)
} finally { $s.Dispose() }'''
    env=dict(os.environ,RAVEN_WAVE=str(dest),RAVEN_LINE=text[:1000])
    subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],env=env,check=True,creationflags=flags,timeout=120)
def mix(src,dest,c):
    tool=binary()
    if not tool:raise ValueError('Bitte zuerst im Bereich Ton FFmpeg einrichten.')
    mode=AUDIO.index(c['audio'])
    voice=c.get('voice','').strip()
    if not mode and not voice:raise ValueError('Tonquelle auswählen.')
    with tempfile.TemporaryDirectory() as temp:
        cmd=[tool,'-hide_banner','-v','error','-nostdin','-y','-i',str(src)]
        if mode:
            sound=Path(c['sound']) if mode==1 else Path(temp)/'score.wav'
            if mode>1:compose(sound,mode-2)
            if not sound.is_file():raise ValueError('Audiodatei fehlt.')
            if mode>1 or c.get('loop',False):cmd+=['-stream_loop','-1']
            cmd+=['-i',str(sound)]
        if voice:
            speech=Path(temp)/'voice.wav'
            speak(voice,speech)
            cmd+=['-i',str(speech)]
        vol=int(c['volume'])/100
        if mode and voice:
            cmd+=['-filter_complex',f'[1:a]volume={vol*0.3},apad[bg];[bg][2:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]','-map','0:v:0','-map','[a]']
        else:
            cmd+=['-map','0:v:0','-map','1:a:0','-af',f'volume={vol},afade=t=in:d=0.10,apad']
        cmd+=['-c:v','copy','-c:a','aac','-b:a','192k','-ac','2','-ar','48000','-shortest','-movflags','+faststart',str(dest)]
        p=subprocess.run(cmd,capture_output=True,creationflags=flags,timeout=600)
        if p.returncode:raise ValueError(p.stderr.decode(errors='replace')[-350:])
