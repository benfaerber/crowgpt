"""Refine hinge proposals by looking for two separated dark mandibles."""
import numpy as np
from numba import njit
import math


@njit(cache=True)
def refine(frame, point):
    q,cx,cy,x,y,w,g=point
    result=np.zeros(7)
    if q<22:
        return result
    side=1 if x>0 else -1
    size=math.hypot(x,y)
    # Search near the predicted head for the projected V. Require contrast
    # on both sides of each dark line and an unobstructed background ahead.
    for a in range(-4,6):
        dx,dy=math.cos(a*.17)*side, math.sin(a*.17)
        for length in (14,19,25,33,42):
            if length>size*1.8 or length<.52*size:
                continue
            for off in range(-10,11,3):
                hx=cx-.4*x+off*side+dx*length*.4
                for vertical in range(-10,11,3):
                    hy=cy-.4*y+vertical+dy*length*.4
                    if not (0<=hx<223 and 0<=hy<223 and 0<=hx+dx*length*1.25<223):
                        continue
                    base=frame[round(hy),round(hx)]
                    if base>135:
                        continue
                    for half in (.15,.22,.30,.40,.51):
                        evidence=0.
                        for d in (.5,.7,.87):
                            xx=hx+dx*length*d
                            yy=hy+dy*length*d
                            r=length*d*half
                            edge=r+length*.18
                            if min(xx,yy,223-xx,223-yy)<edge:
                                evidence=0.
                                break
                            gap=frame[round(yy),round(xx)]
                            if gap<base+10:
                                evidence=0.
                                break
                            up=frame[round(yy-dx*r),round(xx+dy*r)]
                            low=frame[round(yy+dx*r),round(xx-dy*r)]
                            dark=max(up,low)
                            if dark>base+65 or gap<dark+7:
                                evidence=0.
                                break
                            sky=frame[round(yy-dx*edge),round(xx+dy*edge)]
                            ground=frame[round(yy+dx*edge),round(xx-dy*edge)]
                            evidence+=min(gap-dark,sky-up,ground-low)
                        quality=evidence/3
                        if quality>max(result[0],12):
                            result[0]=quality
                            result[1]=hx
                            result[2]=hy
                            result[3]=dx*length
                            result[4]=dy*length
                            result[5]=half
                            result[6]=2*half*length
    return result
