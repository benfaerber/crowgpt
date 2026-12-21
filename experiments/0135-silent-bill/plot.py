"""Aggregate plot only. No example footage or private recording identifiers."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from cohort import HERE, read

def main():
    d = read(HERE/"audit.json")
    ink,grey,teal,orange = "#162d43","#475e74","#007666","#b54918"
    fig,(a,b) = plt.subplots(2,1,figsize=(9.4,6.35),sharex=True,
                             gridspec_kw={"height_ratios":[1,1.6]})
    fig.subplots_adjust(left=.108,right=.952,top=.785,bottom=.183,hspace=.29)
    fig.text(.052,.918,"Visible bill openings cluster near the caw midpoint",
             weight="bold",fontsize=17,color=ink)
    fig.text(.052,.862,"75 single-bird clips  /  40 ms per sample  /  exploratory comparison",color=grey,fontsize=11.5)
    time = np.arange(-15,16)*40
    for ax in (a,b):
        ax.set_xlim(-600,600)
        ax.spines[:].set_visible(False)
        ax.tick_params(colors=grey,length=0,pad=7)
        ax.set_axisbelow(True)
        ax.grid(axis="y",color="#e5ecf2")
        for t in (-320,0,320):
            ax.axvline(t,color="#92a5b7" if t else "#18374e",lw=1,linestyle="--")
    a.plot(time,d["audio_db"],color=ink,lw=2.6)
    a.text(0,1.05,"Mean audio level (700–4500 Hz, dB)",color=ink,transform=a.transAxes,weight="bold")
    b.text(0,1.07,"Clips with an open bill",color=ink,transform=b.transAxes,weight="bold")
    b.set_ylim(0,36)
    for name,color,label in [("visual_open",teal,"Silent AI review"),("automatic_open",orange,"Detector")]:
        vals = d[name]
        b.plot(time,vals,color=color,lw=2.4,label=label)
        for i in [7,15,23]:
            b.scatter(time[i],vals[i],color=color,edgecolor="white",s=68,zorder=4)
            offset = 10 if name=="visual_open" else -16
            b.annotate(str(vals[i]),(time[i],vals[i]),xytext=(0,offset),
                       textcoords="offset points",color=color,weight="bold",ha="center")
    b.legend(loc="upper right",frameon=False,fontsize=10)
    b.set_xticks([-480,-320,-160,0,160,320,480])
    b.set_xlabel("Time relative to the detected caw midpoint (ms)",color=ink,labelpad=9)
    fig.text(.052,.044,"Vertical lines mark the midpoint and ±320 ms controls. Unreadable strips contribute no visual marks.",
             color=grey,fontsize=9.5)
    fig.savefig(HERE/"alignment.png",dpi=155)

if __name__=="__main__":
    main()
