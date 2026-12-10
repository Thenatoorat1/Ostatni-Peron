import numpy as np
from PIL import Image
def key(im,lo=.22,hi=.75):
    a=np.asarray(im.convert('RGB')).astype(np.float32)
    R,G,B=a[...,0],a[...,1],a[...,2]
    m=np.clip((np.minimum(R,B)-G)/255.0,0,1)          # "magentowość"
    al=1-np.clip((m-lo)/(hi-lo),0,1)
    out=a.copy()
    e=(al>0.02)&(al<0.98)
    M=np.array([255,0,255],np.float32)
    for c in range(3):
        f=(a[...,c]-(1-al)*M[c])/np.maximum(al,.05)
        out[...,c]=np.where(e,np.clip(f,0,255),a[...,c])
    # resztki magenty w pełnych pikselach: ściągnij R/B do G
    full=al>=.98
    ex=np.clip(np.minimum(out[...,0],out[...,2])-out[...,1]-8,0,255)
    out[...,0]=np.where(full,out[...,0]-ex*.7,out[...,0]);out[...,2]=np.where(full,out[...,2]-ex*.7,out[...,2])
    rgba=np.dstack([np.clip(out,0,255),al*255]).astype(np.uint8)
    return Image.fromarray(rgba,'RGBA')
