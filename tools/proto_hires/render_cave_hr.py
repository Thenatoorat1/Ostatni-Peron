"""Render hi-res cave window via the game's __op.hiRender (headless Chromium). Usage: render_cave_hr.py OUTDIR [S=3] [W=420] [H=300] [noCry=1] [x y]"""
import sys,json,base64,asyncio
from playwright.async_api import async_playwright
OUT=sys.argv[1];S=int(sys.argv[2]) if len(sys.argv)>2 else 3;W=int(sys.argv[3]) if len(sys.argv)>3 else 420;H=int(sys.argv[4]) if len(sys.argv)>4 else 300
NOCRY=(sys.argv[5]!='0') if len(sys.argv)>5 else True
POS=(float(sys.argv[6]),float(sys.argv[7])) if len(sys.argv)>7 else None
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch();pg=await b.new_page(viewport={'width':1100,'height':700})
        pg.on('pageerror',lambda e:print('ERR',e))
        await pg.goto('http://localhost:8765/index.html');await pg.wait_for_timeout(2500)
        info=await pg.evaluate("""async(pos)=>{const o=window.__op;o.enterMap('jaskinia');await new Promise(r=>setTimeout(r,2500));
          const C=o.CAVE,N=C.N;let best=null;
          if(!pos){let sx=0,sy=0,n=0;for(let i=0;i<N*N;i++)if(C.mt[i]===4&&(C.fl[i]&1)){sx+=i%N;sy+=((i/N)|0);n++;}pos=n?[sx/n-8,sy/n-8]:[o.player.x,o.player.y];}
          return {pos,z:o.caveH(pos[0],pos[1])};}""",POS)
        print(info)
        x,y=info['pos'];z=info['z']
        r=await pg.evaluate("async([x,y,z,S,W,H,n])=>{const r=await window.__op.hiRender(S,x,y,z,W,H,true,n);return r}",[x,y,z,S,W,H,NOCRY])
        import os;os.makedirs(OUT,exist_ok=True)
        open(OUT+'/t3n.png','wb').write(base64.b64decode(r['png'].split(',')[1]))
        open(OUT+'/t3n_liq.png','wb').write(base64.b64decode(r['liq'].split(',')[1]))
        json.dump({'X0':r['X0'],'Y0':r['Y0'],'cry':r['cry']},open(OUT+'/cry.json','w'))
        print(r['w'],r['h'],len(r['cry']));await b.close()
asyncio.run(main())
