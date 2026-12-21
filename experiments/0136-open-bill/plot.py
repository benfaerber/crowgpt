"""Visualize all out-of-fold predictions on strips with marked openings."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np

from clips136 import HERE, OUT, corpus, masks
from classifier import postprocess


def main():
    _,ref = corpus()
    with np.load(OUT/"held_out.npz") as f:
        tags = f["tags"]
        active = postprocess(f["scores"]>=f["cutoffs"][:,None])
    y = np.stack([masks(ref[t]) for t in tags])
    overlap = (y&active).any(1)
    n = int(y.any(1).sum())
    missed = int((y.any(1)&~overlap).sum())
    ink,slate = "#122f43","#506479"
    colors = ["#edf1f4","#e69c3e","#9464ac","#007969"]
    fig,axes = plt.subplots(1,2,figsize=(10.4,6.9))
    fig.subplots_adjust(left=.055,right=.945,top=.73,bottom=.185,wspace=.13)
    fig.text(.053,.916,f"The classifier missed every opening in {missed} of {n} clips",
             size=19,weight="bold",color=ink)
    fig.text(.055,.864,"Each row shows one 2.04-second clip. Each cell represents 40 ms of silent video.",
             size=12,color=slate)
    keys = [Patch(color=colors[i],label=name) for i,name in
            [(3,"Found"),(1,"Missed"),(2,"False alarm"),(0,"Neither marked open")]]
    fig.legend(handles=keys,ncol=4,frameon=False,bbox_to_anchor=(.044,.847),loc="upper left",
               fontsize=10.5,labelcolor=ink)
    for ax,positive,name in zip(axes,(True,False),("At least one open frame found","No open frames found")):
        ids = np.where(y.any(1)&(overlap==positive))[0]
        ids = sorted(ids,key=lambda i:y[i].argmax())
        cells = y[ids].astype(int)+2*active[ids].astype(int)
        ax.pcolormesh(np.arange(52)*.04,np.arange(len(ids)+1),cells,cmap=ListedColormap(colors),
                      vmin=0,vmax=3,edgecolors="white",linewidth=.32)
        ax.set_ylim(23,0)
        ax.set_yticks([])
        ax.set_title(f"{name}  ·  {len(ids)}",loc="left",fontsize=11.5,pad=9,color=ink,weight="bold")
        ax.set_xticks([0,.5,1,1.5,2])
        ax.set_xlabel("Seconds from clip start",color=slate,labelpad=6)
        ax.tick_params(length=0,pad=6,colors=slate)
        ax.spines[:].set_visible(False)
    fig.text(.055,.055,"Reference marks come from a silent AI review. The 15 clips with no marked opening are omitted.",
             size=10,color=slate)
    fig.savefig(HERE/"openings.png",dpi=160)


if __name__=="__main__":
    main()
