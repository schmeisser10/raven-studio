import sys
from models22 import weights,install
if __name__=="__main__" and "--install" in sys.argv:
    install()
    sys.exit()
import json, random, threading, time, urllib.request, urllib.error, webbrowser
from pathlib import Path
from urllib.parse import urlencode

base='http://127.0.0.1:8188'
def api(path,data=None):
    req=urllib.request.Request(base+'/'+path,None if data is None else json.dumps(data).encode(),{'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=60) as r:return json.load(r)
    except urllib.error.HTTPError as e:raise RuntimeError(e.read().decode()[:450])

def graph(prompt,w,h,n,models,steps=30,seed=1,negative="",cfg=None):
    g={}
    def add(kind,**inputs):
        key=str(len(g)+1)
        g[key]=dict(class_type=kind,inputs=inputs)
        return [key,0]
    unet,clip,vae=models[:3]
    big=len(models)==4
    net=add('UNETLoader',unet_name=unet,weight_dtype='default')
    net=add('ModelSamplingSD3',model=net,shift=5.0 if big else 8.0)
    enc=add('CLIPLoader',clip_name=clip,type='wan')
    pos=add('CLIPTextEncode',clip=enc,text=prompt)
    neg=add('CLIPTextEncode',clip=enc,text=negative)
    latent=add('EmptyHunyuanLatentVideo',width=w,height=h,length=n,batch_size=1)
    if big:
        low=models[3]
        low_net=add('UNETLoader',unet_name=low,weight_dtype='default')
        low_net=add('ModelSamplingSD3',model=low_net,shift=5.0 if big else 8.0)
        common=dict(noise_seed=seed,positive=pos,negative=neg,steps=steps,cfg=cfg or 3.5,sampler_name='euler',scheduler='simple')
        mid=add('KSamplerAdvanced',model=net,latent_image=latent,add_noise='enable',start_at_step=0,end_at_step=steps//2,return_with_leftover_noise='enable',**common)
        out=add('KSamplerAdvanced',model=low_net,latent_image=mid,add_noise='disable',start_at_step=steps//2,end_at_step=steps,return_with_leftover_noise='disable',**common)
    else:
        g['7']=dict(class_type='KSampler',inputs=dict(model=net,positive=pos,negative=neg,latent_image=latent,seed=seed,steps=steps,cfg=cfg or 6.,sampler_name='uni_pc',scheduler='simple',denoise=1.))
        out=['7',0]
    v=add('VAELoader',vae_name=vae)
    frames=add('VAEDecode',samples=out,vae=v)
    movie=add('CreateVideo',images=frames,fps=16.0)
    add('SaveVideo',video=movie,filename_prefix='Raven/Clip',format='mp4',codec='h264')
    return g

files=[list(weights)[0],'umt5_xxl_fp8_e4m3fn_scaled.safetensors','wan_2.1_vae.safetensors',list(weights)[1]]
folders=['diffusion_models','text_encoders','vae']
def check(big):
    devices=api('system_stats')['devices']
    gpu=next((d for d in devices if d['type']!='cpu' and d['vram_total']>0),None)
    if not gpu:raise RuntimeError('Keine GPU in ComfyUI erkannt.')
    info=api('object_info')
    fileset=files if big else ["wan2.1_t2v_1.3B_fp16.safetensors",*files[1:3]]
    models=[]
    for name,key,file in zip(['UNETLoader','CLIPLoader','VAELoader','UNETLoader'],['unet_name','clip_name','vae_name','unet_name'],fileset):
        options=info[name]['input']['required'][key][0]
        match=next((x for x in options if x.replace(chr(92),'/').split('/')[-1].lower()==file.lower()),None)
        if not match:raise RuntimeError('Modell fehlt: '+file+' – Modellwahl prüfen. Danach ComfyUI neu starten.')
        models.append(match)
    for node in graph('test',832,480,33,models).values():
        if node['class_type'] not in info:raise RuntimeError('ComfyUI aktualisieren. Es fehlt '+node['class_type'])
    return models,gpu['name']+' · %.1f GiB VRAM'%(gpu['vram_total']/2**30)

import select, os, base64, socket, uuid, queue, hashlib
from contextlib import closing

events=queue.Queue()
def post(*args):events.put(args)

def listen(client,inbox,ready,stop):
    try:
        with socket.create_connection(('127.0.0.1',8188),4) as s:
            token=base64.b64encode(os.urandom(16)).decode()
            s.sendall((f'GET /ws?clientId={client} HTTP/1.1\r\nHost: 127.0.0.1:8188\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {token}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
            with s.makefile('rb',buffering=0) as f:
                if b' 101 ' not in f.readline():return
                accept=base64.b64encode(hashlib.sha1((token+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest())
                if not any(accept in line for line in list(iter_headers(f))):return
                ready.set()
                def read(n):
                    data=bytearray()
                    while len(data)<n:
                        chunk=f.read(n-len(data))
                        if not chunk:raise EOFError
                        data.extend(chunk)
                    if len(data)!=n:raise EOFError
                    return data
                s.settimeout(15)
                msg=bytearray()
                while not stop.is_set():
                    if not select.select([s],[],[],1)[0]:continue
                    a,b=read(2)
                    size=b&127
                    if size>=126:size=int.from_bytes(read(2 if size==126 else 8),'big')
                    if size>32000000:return
                    data=read(size)
                    op=a&15
                    if op==8:return
                    if op==9:
                        mask=os.urandom(4)
                        s.sendall(bytes([138,128+size])+mask+bytes(v^mask[i%4] for i,v in enumerate(data)))
                    if op in (0,1):
                        msg.extend(data)
                        if a&128:
                            if msg:inbox.put(json.loads(msg))
                            msg.clear()
    except (OSError,ValueError,EOFError):pass
    finally:
        inbox.put(None)
        ready.set()

def iter_headers(f):
    for i in range(100):
        line=f.readline(8192)
        if line in (b'',b'\r\n'):break
        yield line

phases=['','Videomodell laden','Modell vorbereiten','Textmodell laden','Beschreibung verarbeiten','Negativprompt verarbeiten','Bildfolge vorbereiten','Detailmodell laden','Detailmodell vorbereiten','1/2 · Bewegung und Bildaufbau','2/2 · Details verfeinern','Bilddecoder laden','Einzelbilder erzeugen','Video zusammensetzen','MP4 speichern']
def clock(t):return '%02d:%02d'%divmod(int(t),60)

from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import shutil,re,datetime
home=Path(__file__).resolve().parent
projects=home/'Projekte'
projects.mkdir(exist_ok=True)
lock=threading.RLock()
state=dict(busy=False,stage='Bereit',gpu='ComfyUI · noch ungeprüft',done=0,total=0,elapsed=0,log=[])
def update(**kw):
    with lock:
        if 'stage' in kw:
            state['log']=(state['log']+[time.strftime('%H:%M:%S')+'   '+kw['stage']])[-30:]
        state.update(kw)
def save(folder,data):
    temp=folder/'Projekt.tmp'
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    temp.replace(folder/'Projekt.json')
def inventory():
    result=[]
    for f in projects.iterdir():
        if not f.is_dir() or f.is_symlink():continue
        try:
            d=json.loads((f/'Projekt.json').read_text(encoding='utf8'))
            d['id']=f.name
            d['ready']=(f/'Video.mp4').is_file()
            result.append(d)
        except (OSError,ValueError,TypeError):pass
    return sorted(result,key=lambda d:d['id'],reverse=True)
def create(title):
    clean=re.sub(r'[^\w -]','',title).strip()[:48] or 'Clip'
    f=projects/(time.strftime('%Y-%m-%d_%H-%M-%S')+'_'+clean+'_'+uuid.uuid4().hex[:5])
    f.mkdir()
    return f
def import_old():
    import tkinter as tk
    from tkinter import filedialog
    root=tk.Tk()
    root.withdraw()
    root.attributes('-topmost',True)
    items=filedialog.askopenfilenames(title='Alte Raven-Videos auswählen',filetypes=[('Video','*.mp4')],initialdir=str(Path.home()/'Documents'/'KI Video'/'ComfyUI_windows_portable'/'ComfyUI'/'output'/'Raven'))
    root.destroy()
    for path in items:
        p=Path(path)
        if p.suffix.lower()!='.mp4':continue
        folder=create(p.stem)
        shutil.copyfile(p,folder/'Video.mp4')
        save(folder,dict(title=p.stem,model='Import',status='Importiert'))
    update(stage=f'{len(items)} Videos importiert')
styles=['','cinematic live-action film, natural lighting','photorealistic documentary footage','hand-drawn animation','stylized 3D animation']
cameras=['','locked camera, steady framing','slow camera push in','slow camera pull back','smooth tracking shot following the subject','slow pan to the right']
def render(c,mode):
    if mode=='import':return import_old()
    big=c['model']=='Wan 2.2 A14B'
    models,gpu=check(big)
    update(gpu=gpu)
    if mode=='check':return update(stage=c['model']+' · alle Modelldateien gefunden')
    w,h=[(640,352),(832,480),(1280,720)][int(c['size'])]
    if c['aspect']=='Hochformat':w,h=h,w
    if c['aspect']=='Quadrat':w=h=[480,624,960][int(c['size'])]
    secs=int(c['seconds'])
    steps=int(c['steps'])
    seed=int(c['seed']) if c['seed'] else random.randrange(2**40)
    if secs not in (2,3,5,6,8,10,12) or steps not in (16,24,30,40,50) or not 0<=seed<2**53:raise ValueError('Einstellungen prüfen. Seed muss eine positive ganze Zahl oder 0 sein.')
    if not c['prompt'].strip():raise ValueError('Beschreibung fehlt.')
    cfg=(3.5 if big else 6.)+float(c['strength'])
    prompt='. '.join(x for x in [c['prompt'].strip(),styles[int(c['style'])],cameras[int(c['camera'])]] if x)
    g=graph(prompt,w,h,16*secs+1,models,steps,seed,c['negative'],cfg)
    title=c['title'].strip() or c['prompt'][:36]
    folder=create(title)
    g[str(len(g))]['inputs']['filename_prefix']='Raven/Clip_'+uuid.uuid4().hex[:10]
    data=dict(c,title=title,seed=str(seed),resolution=f'{w} × {h}',sent=prompt,status='In Arbeit',requested=models,confirmed=[],cfg=cfg)
    save(folder,data)
    (folder/'Workflow.json').write_text(json.dumps(g,indent=2,ensure_ascii=False),encoding='utf8')
    (folder/'Prompt.txt').write_text(prompt,encoding='utf8')
    update(total=steps,project=folder.name)
    stop=threading.Event()
    try:
        client=uuid.uuid4().hex
        inbox=queue.Queue()
        ready=threading.Event()
        def connect():threading.Thread(target=listen,args=(client,inbox,ready,stop),daemon=True).start()
        connect()
        ready.wait(4)
        key=api('prompt',{'prompt':g,'client_id':client})['prompt_id']
        data['job']=key
        save(folder,data)
        update(stage='Warteschlange · '+c['model'])
        first=None
        poll=0
        labels=phases if big else phases[:7]+['Video berechnen']+phases[11:]
        while True:
            try:event=inbox.get(timeout=.35)
            except queue.Empty:event={}
            if event is None:
                update(stage='Live-Verbindung unterbrochen · prüfe Verlauf')
                time.sleep(2)
                connect()
                event={}
            d=event.get('data') or {}
            if isinstance(d,dict) and d.get('prompt_id')==key:
                node=str(d.get('node'))
                kind=event['type']
                if kind=='executing' and node in g:update(stage=labels[int(node)],eta='')
                if kind=='progress' and node in (('9','10') if big else ('7',)):
                    v=int(d['value'])
                    if node=='10' and d.get('max',steps)<=steps//2:v+=steps//2
                    end=steps//2 if node=='9' else steps
                    now=time.monotonic()
                    if not first or first[0]!=node:first=(node,now,v)
                    diff=v-first[2]
                    eta=clock((now-first[1])*max(0,end-v)/diff) if diff>=2 else ''
                    update(done=min(v,steps),eta=eta)
                if kind in ('execution_error','execution_interrupted'):raise RuntimeError(d.get('exception_message') or 'Abgebrochen')
                if kind=='execution_success':poll=0
            if time.monotonic()<poll:continue
            poll=time.monotonic()+3
            job=api('history/'+key).get(key)
            if not job:continue
            status=job.get('status',{})
            if status.get('status_str')=='error':
                for kind,d in reversed(status.get('messages',[])):
                    if kind=='execution_error':raise RuntimeError(d.get('exception_message','ComfyUI-Fehler'))
                raise RuntimeError('Abgebrochen. ComfyUI-Konsole prüfen.')
            record=job.get('prompt')
            if isinstance(record,list) and len(record)>2 and isinstance(record[2],dict):
                data['confirmed']=[x['inputs']['unet_name'] for x in record[2].values() if x.get('class_type')=='UNETLoader']
            for output in job['outputs'].values():
                for items in output.values():
                    if not isinstance(items,list):continue
                    for item in items:
                        if not isinstance(item,dict) or not item.get('filename','').lower().endswith('.mp4'):continue
                        update(stage='MP4 ins Projekt kopieren',done=steps,eta='')
                        url=base+'/view?'+urlencode({k:item.get(k,'') for k in ('filename','subfolder','type')})
                        temp=folder/'Video.part'
                        with urllib.request.urlopen(url,timeout=120) as src,temp.open('wb') as out:
                            shutil.copyfileobj(src,out)
                        if not temp.stat().st_size:raise ValueError('MP4 leer')
                        temp.rename(folder/'Video.mp4')
                        data.update(status='Fertig',duration=round(time.monotonic()-state['start']),source=item['filename'])
                        save(folder,data)
                        update(stage='Fertig · '+title,video=folder.name)
                        return
            raise RuntimeError('MP4 nicht gefunden. Prüfe ComfyUI/output/Raven.')
    except Exception as e:
        data.update(status='Fehler',error=str(e)[:600])
        save(folder,data)
        raise
    finally:stop.set()
def run(c,mode):
    try:render(c,mode)
    except Exception as e:update(stage='Fehler',error=str(e)[:600])
    finally:update(busy=False,elapsed=int(time.monotonic()-state['start']),eta='')
token=uuid.uuid4().hex
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,obj,code=200,html=False):
        b=obj if html else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if self.path!='/'+token:return self.send_error(404)
        self.reply((home/'Studio.html').read_bytes(),html=True)
    def do_POST(self):
        if self.path!='/'+token or self.headers.get('X-Raven')!=token or self.headers.get('Origin')!=origin:return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<60000:raise ValueError('Ungültige Eingabe')
            q=json.loads(self.rfile.read(n))
            op=q['op']
            if op=='list':return self.reply(inventory())
            if op=='state':
                with lock:
                    snap=dict(state)
                    if state['busy']:snap['elapsed']=int(time.monotonic()-state['start'])
                return self.reply(snap)
            if op in ('open','folder','root'):
                p=projects
                if op!='root':
                    p=p/next(a['id'] for a in inventory() if a['id']==q['id'])
                    if op=='open':p=p/'Video.mp4'
                if not p.resolve().is_relative_to(projects.resolve()) or p.is_symlink():raise ValueError('Ungültiger Pfad')
                os.startfile(str(p))
            elif op in ('check','render','import'):
                with lock:
                    if state['busy']:raise ValueError('Raven ist beschäftigt.')
                    update(busy=True,start=time.monotonic(),video='',project='',log=[],error='',done=0,total=0,stage='Video auswählen' if op=='import' else 'GPU und Modelle prüfen')
                    threading.Thread(target=run,args=(q.get('config',{}),op),daemon=True).start()
            else:raise ValueError('Unbekannter Befehl')
            self.reply({})
        except Exception as e:self.reply({'error':str(e)},400)
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    origin='http://127.0.0.1:'+str(server.server_port)
    url=origin+'/'+token
    print('Raven Studio 0.4 | Fenster offen lassen. Beenden mit Strg+C.\n'+url,flush=True)
    webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
