"""Preview: hi-res cave window (t3n.png + cry.json from __op.hiRender noCry) + crystal sprites (render_crystal.py) + soft floor glow + acid mist. Output: GIF."""
import json,sys,numpy as np
from PIL import Image,ImageFilter
from scipy.ndimage import gaussian_filter,shift as ndshift
D=sys.argv[1];CR=sys.argv[2];OUT=sys.argv[3];MIST=float(sys.argv[4]) if len(sys.argv)>4 else .3
d=json.load(open(D+'/cry.json'));X0,Y0=d['X0'],d['Y0']
base=Image.open(D+'/t3n.png').convert('RGBA');Wd,Ht=base.size
bg=Image.new('RGBA',base.size,(0,0,0,255));bg.alpha_composite(base);B=np.asarray(bg.convert('RGB')).astype(float)
cs={'cyan':Image.open(CR+'/crystal_cyan_3.png').convert('RGBA').resize((384,384),Image.LANCZOS),'violet':Image.open(CR+'/crystal_violet_7.png').convert('RGBA').resize((384,384),Image.LANCZOS)}
cols={'cyan':np.array([90,220,255.]),'violet':np.array([170,100,255.])}
pts=[]
for c in d['cry']:
    sx=((c['x']-c['y'])*2-X0)*3;sy=((c['x']+c['y']-2*c['gz'])-Y0)*3
    if -40<sx<Wd+40 and -40<sy<Ht+160:pts.append((sx,sy,'cyan' if c['k']%2 else 'violet'))
import os
if os.path.exists(D+'/t3n_liq.png'):liq=gaussian_filter(np.asarray(Image.open(D+'/t3n_liq.png').convert('RGBA').split()[3]).astype(float)/255,2)
else:
    r,g,b=B[...,0],B[...,1],B[...,2];liq=gaussian_filter(((b>r+35)&(g>r+25)).astype(float),2)
liqs=gaussian_filter(liq,3)
yy,xx=np.mgrid[0:Ht,0:Wd]
nz=lambda sd,s:gaussian_filter(np.random.default_rng(s).random((Ht,Wd)),sd)
N1,N2=nz(14,1),nz(22,2);N1/=N1.max();N2/=N2.max()
up=np.zeros_like(liq)
for dy in range(0,46,3):up=np.maximum(up,ndshift(liq,(-dy,0),order=1)*(1-dy/50))
up=gaussian_filter(up,8)
def frame(t):
    img=B.copy();pulse=.85+.15*np.sin(t*2*np.pi);L=np.zeros_like(img)
    for sx,sy,k in pts:L+=np.exp(-(((xx-sx))**2+((yy-(sy-45))/.75)**2)/(2*70**2))[...,None]*cols[k]*.5*pulse
    img=img+L*.9
    m=np.clip((np.roll(N1,int(t*Wd*.5),1)*.6+np.roll(N2,-int(t*Wd*.35),1)*.6-.55)*2.4,0,1)
    mist=np.clip(up*1.3,0,1)*(.2+.8*m)*MIST
    img=img*(1-mist[...,None])+np.array([185,255,205.])*mist[...,None]
    im=Image.fromarray(np.clip(img,0,255).astype('uint8')).convert('RGBA')
    # reflections of the crystals in the liquid (mirrored, wobbling, only where there is liquid)
    for sx,sy,k in pts:
        x0,x1,y0,y1=int(max(0,sx-30)),int(min(Wd,sx+30)),int(max(0,sy-2)),int(min(Ht,sy+60))
        if x1<=x0 or y1<=y0 or liq[y0:y1,x0:x1].max()<.25:continue
        sp=cs[k].resize((330,330),Image.LANCZOS).transpose(Image.FLIP_TOP_BOTTOM)
        rl=Image.new('RGBA',im.size,(0,0,0,0));rl.alpha_composite(sp,(int(sx-165),int(sy-72)))
        ra=np.asarray(rl).astype(float);wob=int(3*np.sin(t*2*np.pi*1))
        ra=np.roll(ra,wob,axis=1);m_=np.clip(liqs*2.2,0,1)*np.clip(1-np.maximum(0,(yy-sy))/110,0,1)*.5*(.8+.2*pulse)
        ra[...,3]*=m_;ra=gaussian_filter(ra,(1.2,1.2,0))
        im.alpha_composite(Image.fromarray(np.clip(ra,0,255).astype('uint8'),'RGBA'))
    for sx,sy,k in sorted(pts,key=lambda p:p[1]):
        sp=cs[k].resize((330,330),Image.LANCZOS);gl=Image.new('RGBA',im.size,(0,0,0,0));gl.alpha_composite(sp,(int(sx-165),int(sy-258)))
        ga=np.asarray(gl.split()[3].filter(ImageFilter.GaussianBlur(14))).astype(float)/255
        a=np.zeros((Ht,Wd,4));a[...,:3]=cols[k];a[...,3]=np.clip(ga*.8*pulse,0,1)*255
        im.alpha_composite(Image.fromarray(a.astype('uint8'),'RGBA'));im.alpha_composite(gl)
    return im.convert('RGB')
fr=[frame(i/12) for i in range(12)]
fr[0].save(OUT+'.png');fr[0].save(OUT+'.gif',save_all=True,append_images=fr[1:],duration=110,loop=0)
