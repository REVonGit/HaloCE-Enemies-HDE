"""devtools/pose_view.py ANIM OUT.png [FRAME]: the Elite (blue; its leg and arm bones red and orange) over HDE-Maps' Spartan
(green) in one frame of a seat animation, from the side, the front and above: how marine_seats.py sat him."""
import sys, os
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.join(HERE,'..','generator'),os.path.join(HERE,'..','generator','lib')]
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import marine_seats as ms
from iqm import read_iqm
def skin(J,M,frame):
    B=ms.world(J); P=ms.world(J,frame); out=[]
    for m in M:
        pos=np.asarray(m['pos'],float); bi=np.asarray(m['bidx']); bw=np.asarray(m['bw'],float)/255.0
        res=np.zeros_like(pos)
        for k in range(4):
            for b in np.unique(bi[:,k]):
                sel=(bi[:,k]==b)&(bw[:,k]>0)
                if not sel.any(): continue
                bt,bq=B[b]; pt,pq=P[b]
                loc=np.array([ms.qrot(ms.qconj(bq),v-bt) for v in pos[sel]])
                res[sel]+=bw[sel,k][:,None]*np.array([pt+ms.qrot(pq,v) for v in loc])
        out.append((res,np.asarray(m['tris'])))
    return out,P
def draw(ax,sk,a,b,color,alpha):
    for res,tris in sk:
        ax.triplot(res[:,a],res[:,b],tris,color=color,lw=0.25,alpha=alpha)
def main(anim, out, elite_frames=None, fi=0):
    HJ,HM,HA=read_iqm(ms.SRC+'.iqm'); EJ,EM,EA=read_iqm(ms.ELITES[0])
    ef=(elite_frames or EA)[anim]; 
    hs,HP=skin(HJ,HM,HA[anim][min(fi,len(HA[anim])-1)]); es,EP=skin(EJ,EM,ef[min(fi,len(ef)-1)])
    fig,axs=plt.subplots(1,3,figsize=(21,7))
    for ax,(a,b,t) in zip(axs,[(0,2,'side (x fwd, z up)'),(1,2,'front (y left, z up)'),(0,1,'top')]):
        draw(ax,hs,a,b,'green',0.5); draw(ax,es,a,b,'blue',0.6)
        en=[j[0] for j in EJ]
        for sd,c in (('l','red'),('r','orange')):
            ch=[en.index('bip01 %s %s'%(sd,x)) for x in ('thigh','calf','horselink','foot')]
            ax.plot([EP[i][0][a] for i in ch],[EP[i][0][b] for i in ch],'-o',color=c,lw=2,ms=4)
            ch=[en.index('bip01 %s %s'%(sd,x)) for x in ('upperarm','forearm','hand')]
            ax.plot([EP[i][0][a] for i in ch],[EP[i][0][b] for i in ch],'-o',color=c,lw=1.5,ms=3)
        ax.set_aspect('equal'); ax.set_title(anim+' '+t); ax.grid(True,lw=0.3)
    fig.tight_layout(); fig.savefig(out,dpi=70); print(out)
    lo=min(r[:,2].min() for r,_ in es); hl=min(r[:,2].min() for r,_ in hs); print('lowest z: elite %.3f spartan %.3f'%(lo,hl))
if __name__=='__main__': main(sys.argv[1], sys.argv[2], None, int(sys.argv[3]) if len(sys.argv)>3 else 0)
