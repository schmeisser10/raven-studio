import sys,subprocess
import catalog,media_tools,hardware
import json, random, threading, time, urllib.request, urllib.error
from pathlib import Path
from urllib.parse import urlencode

base='http://127.0.0.1:8188'
cancelled=threading.Event()
def logline(line):
    with (home/'Raven.log').open('a',encoding='utf8') as f:f.write(time.strftime('%Y-%m-%d %H:%M:%S ')+line+'\n')
def upload(path):
    p=Path(path)
    if p.suffix.lower() not in ('.png','.jpg','.jpeg','.webp') or p.stat().st_size>30_000_000:raise ValueError('PNG, JPG oder WebP bis 30 MB wählen.')
    boundary=uuid.uuid4().hex
    name='raven_'+uuid.uuid4().hex+p.suffix.lower()
    data=(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()+p.read_bytes()+f'\r\n--{boundary}--\r\n'.encode()
    req=urllib.request.Request(base+'/upload/image',data,{'Content-Type':'multipart/form-data; boundary='+boundary})
    with urllib.request.urlopen(req,timeout=90) as r:return json.load(r)['name']
def api(path,data=None):
    req=urllib.request.Request(base+'/'+path,None if data is None else json.dumps(data).encode(),{'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=60) as r:return json.load(r)
    except urllib.error.HTTPError as e:raise RuntimeError(e.read().decode()[:450])

def graph(prompt,w,h,n,models,steps=30,seed=1,negative="",cfg=None,idx=0,image=None):
    g={}
    def add(kind,**inputs):
        key=str(len(g)+1)
        g[key]=dict(class_type=kind,inputs=inputs)
        return [key,0]
    if idx==4:
        ck=add('CheckpointLoaderSimple',ckpt_name=models[0])
        enc=add('CLIPLoader',clip_name=models[1],type='ltxv')
        pos=add('CLIPTextEncode',clip=enc,text=prompt)
        neg=add('CLIPTextEncode',clip=enc,text=negative)
        cond=add('LTXVConditioning',positive=pos,negative=neg,frame_rate=24.)
        latent=add('EmptyLTXVLatentVideo',width=w,height=h,length=n,batch_size=1)
        add('SamplerCustom',model=ck,add_noise=True,noise_seed=seed,cfg=cfg or 3.,positive=cond,negative=['5',1],sampler=['8',0],sigmas=['9',0],latent_image=latent)
        add('KSamplerSelect',sampler_name='res_multistep')
        add('LTXVScheduler',steps=steps,max_shift=2.05,base_shift=.95,stretch=True,terminal=.1,latent=latent)
        frames=add('VAEDecode',samples=['7',0],vae=['1',2])
        movie=add('CreateVideo',images=frames,fps=24.)
        add('SaveVideo',video=movie,filename_prefix='Raven/Clip',format='mp4',codec='h264')
        return g
    unet,clip,vae=models[:3]
    big=idx==3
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
    if idx==0:
        args=dict(vae=v,width=w,height=h,length=n,batch_size=1)
        if image:args['start_image']=add('LoadImage',image=image)
        g['6']=dict(class_type='Wan22ImageToVideoLatent',inputs=args)
        g['2']['inputs']['shift']=5.
        g['7']['inputs'].update(sampler_name='uni_pc',scheduler='simple')
    if idx in (5,6):
        photo=add('LoadImage',image=image)
        vision=add('CLIPVisionLoader',clip_name=models[3])
        encoded=add('CLIPVisionEncode',clip_vision=vision,image=photo,crop='center')
        g['6']=dict(class_type='WanImageToVideo',inputs=dict(positive=pos,negative=neg,vae=v,width=w,height=h,length=n,batch_size=1,start_image=photo,clip_vision_output=encoded))
        g['7']['inputs'].update(positive=['6',0],negative=['6',1],latent_image=['6',2])
        g['2']['inputs']['shift']=5.
    frames=add('VAEDecode',samples=out,vae=v)
    movie=add('CreateVideo',images=frames,fps=24.0 if idx==0 else 16.0)
    add('SaveVideo',video=movie,filename_prefix='Raven/Clip',format='mp4',codec='h264')
    return g

selected=None
def check(idx):
    devices=api('system_stats')['devices']
    gpu=hardware.active({'devices':devices})
    if not gpu:raise RuntimeError('Keine GPU in ComfyUI erkannt.')
    info=api('object_info')
    if not selected or not hardware.matches(selected,gpu) or idx not in hardware.admitted(selected,info):raise ValueError('Modell für die aktive Grafikkarte nicht freigegeben. GPU erneut prüfen.')
    fileset=[x[2] for x in catalog.files(idx)]
    models=[]
    loaders=[('UNETLoader','unet_name'),('CLIPLoader','clip_name'),('VAELoader','vae_name'),('UNETLoader','unet_name')]
    if idx==4:loaders[0]=('CheckpointLoaderSimple','ckpt_name')
    if idx in (5,6):loaders[3]=('CLIPVisionLoader','clip_name')
    for (name,key),file in zip(loaders,fileset):
        options=info[name]['input']['required'][key][0]
        match=next((x for x in options if x.replace(chr(92),'/').split('/')[-1].lower()==file.lower()),None)
        if not match:raise RuntimeError('Modell fehlt: '+file+' – Modellwahl prüfen. Danach ComfyUI neu starten.')
        models.append(match)
    for node in graph('test',832,480,33,models,idx=idx).values():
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


import shutil,re,datetime
home=Path(__file__).resolve().parent
projects=home/'Projekte'
projects.mkdir(exist_ok=True)
lock=threading.RLock()
state=dict(busy=False,stage='Bereit',gpu='ComfyUI · noch ungeprüft',done=0,total=0,elapsed=0,log=[])
def update(**kw):
    with lock:
        if 'stage' in kw:
            logline(kw['stage'])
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
styles=['','cinematic live-action film, natural lighting','photorealistic documentary footage','hand-drawn animation','stylized 3D animation']
cameras=['','locked camera, steady framing','slow camera push in','slow camera pull back','smooth tracking shot following the subject','slow pan to the right']
def render(c,mode):

    idx=catalog.models.index(c['model'])
    big=idx==3
    models,gpu=check(idx)
    update(gpu=gpu)
    if mode=='check':return update(stage=c['model']+' · alle Modelldateien gefunden')
    w,h=[(640,352),(832,480),(1280,704)][int(c['size'])]
    if c['aspect']=='Hochformat':w,h=h,w
    if c['aspect']=='Quadrat':w=h=[480,640,960][int(c['size'])]
    secs=int(c['seconds'])
    steps=int(c['steps'])
    seed=int(c['seed']) if c['seed'] else random.randrange(2**40)
    if secs not in (2,3,5,6,8,10,12) or steps not in (16,24,30,40,50) or not 0<=seed<2**53:raise ValueError('Einstellungen prüfen. Seed muss eine positive ganze Zahl oder 0 sein.')
    if not c['prompt'].strip():raise ValueError('Beschreibung fehlt.')
    cfg=([5.,6.,5.,3.5,3.,5.,5.][idx])+float(c['strength'])
    prompt='. '.join(x for x in [c['prompt'].strip(),styles[int(c['style'])],cameras[int(c['camera'])]] if x)
    image=None
    if idx in (5,6) and not c.get('image'):raise ValueError('Startbild fehlt.')
    if c.get('image'):
        if idx not in (0,5,6):raise ValueError('Modell unterstützt kein Startbild.')
        image=upload(c['image'])
    fps=24 if idx in (0,4) else 16
    g=graph(prompt,w,h,fps*secs+1,models,steps,seed,c['negative'],cfg,idx,image)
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
        if cancelled.is_set():raise ValueError('Abgebrochen')
        key=api('prompt',{'prompt':g,'client_id':client})['prompt_id']
        update(key=key)
        data['job']=key
        save(folder,data)
        update(stage='Warteschlange · '+c['model'])
        first=None
        poll=0
        labels=phases if big else phases[:7]+['Video berechnen']+(['Startbild laden'] if image else [])+phases[11:]
        if idx==4:labels=['','LTX laden','Textmodell laden','Beschreibung','Ausschlüsse','Bildrate','Bildfolge','Video berechnen','Sampler','Zeitplan']+phases[11:]
        if idx in (5,6):labels=phases[:6]+['Bild vorbereiten','Video berechnen','Bilddecoder','Startbild','Bildmodell','Bild analysieren']+phases[11:]
        misses=0
        while True:
            if cancelled.is_set():
                q=api('queue')
                if any(a[1]==key for a in q.get('queue_running',[])):api('interrupt',{'prompt_id':key})
                elif any(a[1]==key for a in q.get('queue_pending',[])):api('queue',{'delete':[key]})
                raise ValueError('Abbruch angefordert')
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
            if not job:
                q=api('queue')
                active=q.get('queue_running',[])+q.get('queue_pending',[])
                misses=0 if any(a[1]==key for a in active) else misses+1
                if misses>4:raise RuntimeError('Auftrag nicht mehr auf dem Server. ComfyUI-Protokoll prüfen.')
                continue
            status=job.get('status',{})
            if status.get('status_str')=='error':
                for kind,d in reversed(status.get('messages',[])):
                    if kind=='execution_error':raise RuntimeError(d.get('exception_message','ComfyUI-Fehler'))
                raise RuntimeError('Abgebrochen. ComfyUI-Konsole prüfen.')
            record=job.get('prompt')
            if isinstance(record,list) and len(record)>2 and isinstance(record[2],dict):
                data['confirmed']=[x['inputs'].get('unet_name',x['inputs'].get('ckpt_name')) for x in record[2].values() if x.get('class_type') in ('UNETLoader','CheckpointLoaderSimple')]
            for output in job['outputs'].values():
                for items in output.values():
                    if not isinstance(items,list):continue
                    for item in items:
                        if not isinstance(item,dict) or not item.get('filename','').lower().endswith('.mp4'):continue
                        update(stage='MP4 ins Projekt kopieren',done=steps,eta='',key='')
                        url=base+'/view?'+urlencode({k:item.get(k,'') for k in ('filename','subfolder','type')})
                        temp=folder/'Video.part'
                        with urllib.request.urlopen(url,timeout=120) as src,temp.open('wb') as out:
                            shutil.copyfileobj(src,out)
                        if not temp.stat().st_size:raise ValueError('MP4 leer')
                        temp.rename(folder/'Video.mp4')
                        if c['audio']!=media_tools.AUDIO[0] or c.get('voice'):
                            update(stage='Tonspur einfügen')
                            try:
                                media_tools.mix(folder/'Video.mp4',folder/'Mix.mp4',c)
                                (folder/'Mix.mp4').replace(folder/'Video.mp4')
                            except Exception as e:
                                data.update(status='Stumm',error=str(e))
                                save(folder,data)
                                raise ValueError('Video ohne Ton gesichert. '+str(e))
                        data.update(status='Fertig',duration=round(time.monotonic()-state['start']),source=item['filename'])
                        save(folder,data)
                        update(stage='Fertig · '+title,video=folder.name)
                        return
            raise RuntimeError('MP4 nicht gefunden. Prüfe ComfyUI/output/Raven.')
    except Exception as e:
        if data['status']!='Stumm':data.update(status='Fehler',error=str(e)[:600])
        save(folder,data)
        raise
    finally:stop.set()
