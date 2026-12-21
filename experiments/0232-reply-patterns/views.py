"""Blind rereading of the first potential answer with the preceding call cropped out."""
from pathlib import Path
import sys,random,json
from PIL import Image,ImageFont,ImageDraw
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'0150-when-does-the-partner-enter'))
from timing import ROWS,marked
from display import stereo,colors,spec,F
OUT=F.DATA/'experiments'/HERE.name
def cases():
    g=[r for r in marked() if 'b' in r]
    random.Random(232).shuffle(g)
    return g
def page(ix,g,font,span=52):
    out=Image.new('RGB',(1052,150*len(g)),'#131725')
    d=ImageDraw.Draw(out,'RGBA')
    for i,r in enumerate(g):
        y=stereo(ROWS[r['rid']])
        origin=r['b']*160
        clip=y[origin-12*160:origin+750*160]
        assert len(clip)>0 and origin>=12*160
        h=i*150
        stop=int(round(len(clip)/160*1.3))
        out.paste(colors(spec(clip),span).resize((stop,126)),(39,h))
        if stop<990:d.rectangle((39+stop,h,1031,h+125),fill=(40,41,51,255))
        d.text((3,h+48),f'{ix+i+1:02}',fill='#ffce8b',font=font)
        for j in range(31):
            x=55+j*32.5
            d.line((x,h,x,h+125),fill=(240,185,91,190) if not j else (215,252,246,24 if j%2 else 60))
            if j%2==0:d.text((x-8,h+126),str(j/4),font=font,fill='#c1d9cf')
    return out
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    g=cases()
    font=ImageFont.truetype("DejaVuSans.ttf",12)
    for i in range(0,len(g),8):
        page(i,g[i:i+8],font).save(OUT/f'view{i//8}.png')
    (OUT/'key.json').write_text(json.dumps([r['name'] for r in g]))
    print(len(g),'reply views')
if __name__=='__main__':main()
