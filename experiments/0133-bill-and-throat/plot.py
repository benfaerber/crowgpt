"""Draw aggregate traces after the post-hoc repeated footage check."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from evaluate import load
from inventory import HERE, OUT, read
from crossposts import groups
from signals import signals


def main():
    solo=read(OUT/"inventory.json")["solo"]
    data=[load(solo[g[0]]) for g in groups(solo)]
    sound=np.stack([db for _,db in data])
    visual=[signals(series[0]) for series,_ in data]
    fig,axes=plt.subplots(3,1,figsize=(9,6.2),sharex=True)
    fig.subplots_adjust(left=.21,right=.95,top=.80,bottom=.17,hspace=.26)
    ink="#172d41"
    grey="#4e6173"
    fig.text(.055,.912,"Bill opening peaks near the caw midpoint",color=ink,size=19,weight="bold")
    fig.text(.055,.86,f"Average across {len(data)} single-bird clips after filtering likely reposts",size=12,color=grey)
    t=np.arange(-20,21)*40
    entries=[("Audio","700–4500 Hz, dB",sound,"#375272"),
             ("Bill opening","mean score",np.stack([s["gape"] for s in visual]),"#007969"),
             ("Throat motion","mean score",np.stack([s["throat"] for s in visual]),"#aa501a")]
    for i,(ax,(label,units,values,color)) in enumerate(zip(axes,entries)):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,pad=7,colors=grey)
        ax.set_axisbelow(True)
        ax.grid(axis="y",color="#e9eff3")
        ax.set_xlim(-560,560)
        if i:
            ax.set_ylim(0,.18)
            ax.set_yticks([0,.08,.16])
        else:
            ax.set_ylim(-54,-28)
            ax.set_yticks([-50,-40,-30])
        ax.axvspan(-140,140,color="#fff4d8",zorder=-1)
        for x in (-320,320):
            ax.axvspan(x-140,x+140,color="#edf2f6",zorder=-1)
        ax.axvline(0,color="#ca8a12",linestyle=":",lw=1)
        ax.plot(t,values.mean(axis=0),color=color,linewidth=2.4,marker="o",markersize=3)
        ax.text(-.235,.55,label,transform=ax.transAxes,size=11,color=color,weight="bold")
        ax.text(-.235,.37,units,transform=ax.transAxes,size=9,color=grey)
    axes[-1].set_xticks([-480,-320,-160,0,160,320,480])
    axes[-1].set_xlabel("Time from the caw midpoint (ms)",color=ink,labelpad=8)
    fig.text(.055,.035,"Gold marks the central 280 ms. Gray marks the comparison windows. Missing visual evidence scores zero.",color=grey,size=9)
    fig.savefig(HERE/"timing.png",dpi=160)


if __name__=="__main__":
    main()
