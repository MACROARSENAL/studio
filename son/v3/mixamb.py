import glob,os,subprocess,numpy as np
from lib import *
from scipy import signal
F=['/tmp/amb2/nocturne-21.mp3']+sorted(glob.glob('/tmp/amb3/*.mp3')); T=[]
for f in F:
    x=load(f); m=np.abs(x).max(1); on=np.nonzero(m>db(-45))[0]; x=x[max(0,on[0]-480):on[-1]]
    fr,p=signal.welch(x.mean(1),SR,nperseg=8192); t=p[fr>25].sum(); b=[round(float(10*np.log10(p[(fr>=a)&(fr<z)].sum()/t)),1) for a,z in((25,80),(80,200),(200,500),(500,2000),(2000,6000),(6000,16000))]
    e=np.sqrt(np.convolve(x.mean(1)**2,np.ones(9600)/9600,'same'))[::9600]; bars=''.join('▁▂▃▄▅▆▇█'[int(min(7,max(0,(20*np.log10(max(v,1e-4))+42)/5)))] for v in [e[i:i+30].mean() for i in range(0,len(e),30)])
    L=loudness(x); print(os.path.basename(f),round(len(x)/SR),[round(v,1) for v in L],b,bars)
    # équilibre commun : chaque morceau est ramené vers le même timbre, en douceur
    tg=(-4,-5,-8.5,-9.5,-18,-25); g=[float(np.clip((c-d)*.6,-5,5)) for c,d in zip(tg,b)]; y=eq(x,('lowshelf',70,g[0]),('peak',130,g[1],.9),('peak',320,g[2],.8),('peak',1000,g[3],.6),('peak',3500,g[4],.7),('highshelf',8000,g[5]))
    y,_=compress(y,-24,1.7,.03,.4); y=y*db(-20-loudness(y)[0]); T.append(y)
X=int(9*SR); w=np.linspace(0,1,X)[:,None]; out=T[0]
for y in T[1:]:
    n=out.copy(); n[-X:]=n[-X:]*np.cos(w*np.pi/2)+y[:X]*np.sin(w*np.pi/2); out=np.concatenate([n,y[X:]])
# boucle sans couture : la fin se fond dans le début
h=out[:X].copy(); out[-X:]=out[-X:]*np.cos(w*np.pi/2)+h*np.sin(w*np.pi/2); out=out[X:]
out=limiter(out.astype(np.float32),-2); save('/tmp/mix.wav',out); os.makedirs('/home/claude/ambiance',exist_ok=True); subprocess.run(['ffmpeg','-loglevel','error','-y','-i','/tmp/mix.wav','-b:a','160k','/home/claude/ambiance/Ambiance Lounge de nuit longue version.mp3'],check=True); print(round(len(out)/SR/60,1),'min',[round(v,1) for v in loudness('/tmp/mix.wav')])
