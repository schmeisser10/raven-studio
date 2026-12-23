"""Conservative admission for short previews; no pooling across devices."""
import subprocess,json,re,os
GIB=1024**3
MIN=(12,8,18,24,10,20,24)
PROBE="""
import torch,json
found=[]
for i in range(torch.cuda.device_count()):
 try:
  p=torch.cuda.get_device_properties(i)
  a=torch.ones((16,16),device='cuda:'+str(i),dtype=torch.float16)
  if (a@a)[0,0].item()!=16:continue
  found.append(dict(index=i,name=p.name,backend='HIP' if torch.version.hip else 'CUDA',total=p.total_memory,cap=p.major))
 except Exception:continue
print(json.dumps(found))
"""
def discover(folder):
    result=subprocess.run([str(folder/'python_embeded/python.exe'),'-s','-c',PROBE],cwd=folder,capture_output=True,timeout=80,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:raise ValueError('ComfyUI-Python konnte die Grafikkarten nicht prüfen. '+result.stderr.decode(errors='replace')[-250:])
    return json.loads(result.stdout.splitlines()[-1])
def active(stats):
    ds=[d for d in stats['devices'] if d.get('type') in ('cuda','hip','rocm') and d.get('vram_total',0)>0]
    if len(ds)!=1:raise ValueError('ComfyUI muss genau eine aktive CUDA- oder HIP-Karte melden.')
    return ds[0]
def matches(card,d):
    norm=lambda s:re.sub('[^a-z0-9]','',s.casefold())
    return norm(card['name']) in norm(d['name']) and abs(card['total']-d['vram_total'])<.55*GIB
def admitted(card,nodes):
    if card.get('backend') not in ('CUDA','HIP') or not nodes:return []
    if card['backend']=='CUDA' and card.get('cap',0)<7:return []
    gb=card['total']/GIB
    basic={'CLIPLoader','CLIPTextEncode','VAEDecode','CreateVideo','SaveVideo'}
    wan={'UNETLoader','VAELoader','ModelSamplingSD3'}
    extra=[{'Wan22ImageToVideoLatent','KSampler','LoadImage'},{'EmptyHunyuanLatentVideo','KSampler'},{'EmptyHunyuanLatentVideo','KSampler'},{'EmptyHunyuanLatentVideo','KSamplerAdvanced'},{'CheckpointLoaderSimple','LTXVConditioning','EmptyLTXVLatentVideo','LTXVScheduler','KSamplerSelect','SamplerCustom'}]
    extra+=[{'CLIPVisionLoader','CLIPVisionEncode','LoadImage','WanImageToVideo','KSampler'}]*2
    return [i for i,n in enumerate(MIN) if gb+.12>=n and (basic|extra[i]|(wan if i!=4 else set()))<=set(nodes)]
def environment(card):
    env=os.environ.copy()
    if card['backend']=='HIP':
        env['HIP_VISIBLE_DEVICES']=str(card['index'])
        env.pop('CUDA_VISIBLE_DEVICES',None)
    else:env['CUDA_VISIBLE_DEVICES']=str(card['index'])
    return env
