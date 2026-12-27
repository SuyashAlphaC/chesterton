"""Render the dashboard's original line illustration. Run from web/."""
import math
import random
from pathlib import Path

r=random.Random(20)
out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 164" fill="none" stroke-linejoin="round" stroke-linecap="round">']
def line(coords,color='#32644e',w=.6,fill="none",op=1):
    pts=" ".join(f"{x:.1f},{y:.1f}" for x,y in coords)
    out.append(f'<polyline points="{pts}" fill="{fill}" stroke="{color}" stroke-width="{w}" opacity="{op}"/>')

def fir(x,y,h,c):
    line([(x,y),(x,y-h)],c,h*.024)
    for j in range(4,30):
        a=h*j/32
        for side in (-1,1):
            u=r.uniform(.09,.24)*a*side
            line([(x,y-h+a-h*.07),(x+u*.65,y-h+a),(x+u,y-h+a+r.random()*h*.045)],c,r.uniform(.4,1.4))

for x,y,s in [(235,40,6),(253,33,4),(283,47,5),(167,61,3)]:
    line([(x-s,y-2),(x-2,y-1),(x,y+1),(x+2,y-2),(x+s,y-3)],w=.95)
for x,y,l in [(383,25,85),(310,62,110),(110,47,80),(446,43,86)]:
    for j in range(8):
        a=x+r.random()*l
        line([(a,y+j),(a+r.random()*26,y+j)],'#9cb6a3',.5,op=.6)
for i,(base,c,fc) in enumerate([(84,"#a6bfae","#dbe9de"),(98,"#80a48e","#cfdfd1"),(114,"#58866e","#e1ead9"),(135,"#43765f","#d2e2cb")]):
    def ground(x):
        return base+12*math.sin(.018*x+i*2)+6*math.cos(.033*x+i)-.018*x
    top=[(x,ground(x)+r.uniform(-1,1)) for x in range(-1,570,2)]
    line(top+[(570,170),(-1,170)],c,.8,fc)
    for j in range(450):
        x=r.randrange(560)
        y=ground(x)+r.uniform(2,32)
        l=r.uniform(3,25)
        line([(x,y),(x+l,y+ground(x+l)-ground(x))],c,r.uniform(.3,.65),op=.77)
    if i in [1,2]:
        for x in range(50,560,3):
            if math.sin(x*.041+i*2)>.22:
                fir(x,ground(x)+1,r.uniform(4,16+i*5),c)
for x,h in [(370,42),(400,54),(421,80),(454,94),(484,65),(511,120),(542,90),(560,80)]:
    fir(x,137,h,"#527d64")
for x,h in [(395,44),(469,89),(502,72),(533,137),(554,102)]:
    fir(x,146,h,"#315c49")
line([(x,154-0.11*x+6*math.cos(.032*x)) for x in range(0,570,3)]+[(570,170),(0,170)],'#779780',1,'#deead9')
for j in range(1100):
    x=r.randrange(560)
    y=r.uniform(157-.11*x+6*math.cos(.032*x),177)
    line([(x,y),(x+r.uniform(-4,5),y-r.uniform(1,7))],r.choice(['#33614d','#759781','#91b199']),r.uniform(.35,.8))

posts=[(90,145,14),(122,143,17),(160,141,19),(206,140,23),(264,138,29),(335,136,37),(421,140,50),(526,151,73),(620,150,82)]
for ratio in (.32,.77):
    for (x,y,h),(a,b,k) in zip(posts,posts[1:]):
        coords=[(x,y-h*ratio),(a,b-k*ratio),(a,b-k*ratio+k*.1),(x,y-h*ratio+h*.1),(x,y-h*ratio)]
        line(coords,'#284e3d',1,'#42694e')
        line([(x,y-h*ratio+1),(a,b-k*ratio+1)],'#dce9ce',.8)
for x,y,h in posts:
    w=h*.087
    line([(x-w,y),(x-w,y-h),(x,y-h-2),(x+w,y-h),(x+w,y)],'#244d3b',1,'#325441')
    line([(x-w+1,y),(x-w+1,y-h),(x,y-h-1),(x,y-1)],'#8fab85',.6,'#a7ba8e')
    line([(x-w+2,y),(x-w+2,y-h+2)],'#244d3b',.6)
    for i in range(26):
        p=x+r.uniform(-w*3,w*3)
        line([(p,y+1),(p+r.uniform(-4,5),y-r.uniform(1,h*.2))], '#325441',.9)
out.append('</svg>')
Path("public/fence.svg").write_text("".join(out))
