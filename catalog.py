from pathlib import Path
import shutil, hashlib, subprocess
models=['Wan 2.2 · 5B','Wan 2.1 · 1.3B','Wan 2.1 · 14B','Wan 2.2 · A14B']
rows=[
('2.2','diffusion_models','wan2.2_ti2v_5B_fp16',10.1,'456f901338bd9eadbded3828b819109a9b68e8a525ca5cf8d0049a69fcfeca1e'),
('2.2','vae','wan2.2_vae',1.42,'e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156'),
('2.1','diffusion_models','wan2.1_t2v_14B_fp8_scaled',14.4,'2e39adde59c5e0e90edbb35873126b0d67928b5c11c501e384e976d6dc597cce'),
('2.1','diffusion_models','wan2.1_t2v_1.3B_fp16',2.85,'be531024cd9018cb5b48c40cfbb6a6191645b1c792eb8bf4f8c1c6e10f924dc5'),
('2.1','text_encoders','umt5_xxl_fp8_e4m3fn_scaled',6.75,'c3355d30191f1f066b26d93fba017ae9809dce6c627dda5f6a66eaa651204f68'),
('2.1','vae','wan_2.1_vae',.26,'2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b'),
('2.2','diffusion_models','wan2.2_t2v_high_noise_14B_fp8_scaled',14.4,'cad711ae211c8b23455ec68cd6a190a33a3d874234a77eb57266d73f8f0e6c9f'),
('2.2','diffusion_models','wan2.2_t2v_low_noise_14B_fp8_scaled',14.4,'e71b96d7c82e638694c5e7fb98fac4bfb0e4ddc5fbbb4b1df40da8f0f1278a97')]
sets=[[0,4,1],[3,4,5],[2,4,5],[6,4,5,7]]
models+=['LTX-Video · 2B 0.9.5','Wan 2.1 · Bild 480p','Wan 2.1 · Bild 720p']
rows.extend([
('ltx','checkpoints','ltx-video-2b-v0.9.5',6.35,'720d15c9f19f7d0f6b2a92bbbc34410e2cfb2f6856a100b38f734fbf973d4adf'),
('t5','text_encoders','t5xxl_fp16',9.8,'6e480b09fae049a72d2a8c5fbccb8d3e92febeb233bbe9dfe7256958a9167635'),
('2.1','diffusion_models','wan2.1_i2v_480p_14B_fp8_scaled',16.5,'b2de21b99b2e72cb0ff15253b07e926f26e7cf1b7e229efc32f94ad1f1ed9395'),
('2.1','diffusion_models','wan2.1_i2v_720p_14B_fp8_scaled',16.5,'6d7a34b63b70eb608324e546d979167a5e787ac6bca3528e63f54a11572d66aa'),
('2.1','clip_vision','clip_vision_h',1.27,'64a7ef761bfccbadbaa3da77366aac4185a6c58fa5de5f589b42a65bcc21f161')])
sets.extend([[8,9],[10,4,5,12],[11,4,5,12]])
def files(idx):
    return [(v,folder,name+'.safetensors',size,digest) for v,folder,name,size,digest in [rows[i] for i in sets[idx]]]
def download(idx,root,notify):
    for ver,sub,name,gb,sha in files(idx):
        p=root/sub/name
        p.parent.mkdir(parents=True,exist_ok=True)
        part=p.with_suffix('.safetensors.part')
        path=p if p.exists() else part
        if not p.exists():
            if shutil.disk_usage(p.parent).free+(part.stat().st_size if part.exists() else 0)<gb*1e9:raise ValueError('Zu wenig Speicher auf der SSD.')
            notify('Download · '+name)
            url='https://huggingface.co/Comfy-Org/Wan-'+ver+'/resolve/main/split_files/'+sub+'/'+name
            if ver=='ltx':url='https://huggingface.co/Lightricks/LTX-Video/resolve/main/'+name
            if ver=='t5':url='https://huggingface.co/Comfy-Org/Mochi-Preview/resolve/main/split_files/text_encoders/'+name
            ret=subprocess.run(['curl.exe','-q','-fL','--proto','=https','--retry','3','-C','-','-o',str(part),url])
            if ret.returncode and not part.exists():raise ValueError('Download fehlgeschlagen. Internetverbindung prüfen.')
        notify('Prüfe Datei · '+name)
        dig=hashlib.sha256()
        with path.open('rb') as f:
            for chunk in iter(lambda:f.read(8388608),b''):dig.update(chunk)
        if dig.hexdigest()!=sha:
            if path==part and ret.returncode:raise ValueError('Download unterbrochen. Zum Fortsetzen erneut starten.')
            raise ValueError('Prüfsumme falsch. Verschiebe diese Datei vor einem erneuten Versuch: '+str(path))
        if path==part:part.rename(p)
