#!/usr/bin/env python3
"""Tnie arkusze wariantów z mag/ na ikony assets/warianty/<id>_<n>.png (n od 1; 0 = oryginalna ikona z atlasu).
Klucz koloru: magenta/róż -> przezroczystość. Rozmiar dopasowany do pola przedmiotu (komórki × CELL px)."""
import json,os,sys
import numpy as np
from PIL import Image
CELL=128
R=json.load(open('assets/items.json'))['rects']
W='mag/przedmioty_warianty/'
# (plik, kolumny, rzędy, id_gry, pole [w,h] jeśli brak w atlasie, wybór komórek None=wszystkie)
SPEC=[
 ('siekierka_4_stany',2,2,'hatchet'),('noz_kuchenny_4_stany',2,2,'kitchen_knife'),('lom_4_stany',2,2,'crowbar'),
 ('klucz_do_rur_4_stany',2,2,'pipe_wrench'),('kij_baseballowy_4_stany',2,2,'baseball_bat'),('granat_4_stany',2,2,'grenade'),
 ('ogniwo_energetyczne_4_stany',2,2,'energy_cell',[1,1]),
 ('kanister_czerwony_4_stany',2,2,'fuel_can'),('kanister_4_kolory',2,2,'fuel_can'),('kanister_6_wariantow',3,2,'fuel_can'),
 ('manierka_4_kolory',2,2,'canteen'),('manierka_6_wariantow',3,2,'canteen'),
 ('apteczka_4_stany',2,2,'first_aid_kit'),('radio_4_stany',2,2,'walkie_talkie'),('puszka_konserwa_4_stany',2,2,'canned_food'),
 ('czolowka_oliwkowa_wojskowa',1,1,'headlamp'),('czolowka_czerwona_a',1,1,'headlamp'),('czolowka_czerwona_b',1,1,'headlamp'),
 ('czolowka_czerwona_c',1,1,'headlamp'),('czolowka_oliwkowa_a',1,1,'headlamp'),('czolowka_oliwkowa_b',1,1,'headlamp'),
 ('latarka_czarna_otwarta_z_nakretka',1,1,'flashlight'),('latarka_taktyczna_czarna',1,1,'flashlight'),
 ('bateria_aa_zuzyta',1,1,'batteries'),('bateria_aa_skorodowana',1,1,'batteries'),('bateria_duza_skorodowana',1,1,'batteries'),
 ('baterie_zardzewiale_w_tasmie',1,1,'batteries'),
 ('ramka_zdjecie_czerwona_a',1,1,'family_photo'),('ramka_zdjecie_czerwona_b',1,1,'family_photo'),
 ('ramka_zdjecie_oliwkowa_a',1,1,'family_photo'),('ramka_zdjecie_oliwkowa_b',1,1,'family_photo'),
 # bronie (siatki 4x3 z Magnific): tylko wybrane komórki (kol,rząd), 0-indeks
 ('../bronie_warianty/strzelba_siatka_seedream',4,3,'shotgun',None,[(0,0),(0,1),(0,2)]),
 ('../bronie_warianty/pistolet_siatka_seedream',4,3,'pistol',[2,1],[(0,1),(0,2)]),
 ('../bronie_warianty/karabin_siatka_seedream',4,3,'rifle',None,[(1,0),(1,1)]),
]
def keyed(im):
    a=np.asarray(im.convert('RGB')).astype(np.float32)
    r,g,b=a[...,0],a[...,1],a[...,2]
    m=(r>150)&(b>150)&(g<130)&(np.abs(r-b)<90)          # magenta/róż
    # miękka maska: odległość od (255,0,255)
    d=np.sqrt((r-255)**2+g**2+(b-255)**2)
    al=np.clip((d-70)/60,0,1); al[~m & (d>130)]=1
    al[m&(d<=70)]=0
    out=np.dstack([a,al*255]).astype(np.uint8)
    # odbarwienie krawędzi: usuń różowy odcień z półprzezroczystych pikseli
    e=(al>0)&(al<1)
    out[...,0][e]=np.minimum(out[...,0][e],out[...,2][e]*0.6+out[...,1][e]*0.4)
    return Image.fromarray(out,'RGBA')
os.makedirs('assets/warianty',exist_ok=True)
count={};log=[]
for sp in SPEC:
    f,cols,rows,iid=sp[:4];fp=sp[4] if len(sp)>4 else None;pick=sp[5] if len(sp)>5 else None
    p=W+f+('.webp' if os.path.exists(W+f+'.webp') else '.png')
    im=Image.open(p).convert('RGB');cw,ch=im.width//cols,im.height//rows
    fw,fh=(fp or (R[iid][4],R[iid][5]))
    cells=pick or [(c,r) for r in range(rows) for c in range(cols)]
    for (c,r) in cells:
        m=10 if (cols>1 or rows>1) else 0
        t=keyed(im.crop((c*cw+m,r*ch+m,(c+1)*cw-m,(r+1)*ch-m)))
        bb=t.getchannel('A').point(lambda v:255 if v>40 else 0).getbbox()
        if not bb: print('PUSTA',f,c,r);continue
        t=t.crop(bb);bw,bh=fw*CELL,fh*CELL;pad=.04
        s=min(bw*(1-2*pad)/t.width,bh*(1-2*pad)/t.height);nt=t.resize((max(1,round(t.width*s)),max(1,round(t.height*s))),Image.LANCZOS)
        o=Image.new('RGBA',(bw,bh),(0,0,0,0));o.paste(nt,((bw-nt.width)//2,(bh-nt.height)//2),nt)
        count[iid]=count.get(iid,0)+1;o.save(f'assets/warianty/{iid}_{count[iid]}.png',optimize=True)
json.dump(count,open('assets/warianty/_liczba.json','w'),indent=0)
print(count)
