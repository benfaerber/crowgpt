"""Train one model per held-out split plus one final research model."""
from concurrent.futures import ProcessPoolExecutor
import torch
import numpy as np
from points import dataset,frames,OUT
from sample import Run
from network import fit,infer


def worker(f):
    torch.set_num_threads(2)
    items,x,y,fold,split = dataset()
    train = fold!=f
    model = fit(x[train],y[train],137+f)
    torch.save(model.state_dict(),OUT/f"fold{f}.pt")
    if f:
        predictions = {t:infer(model,frames(t)) for t,k in split.items() if k==f}
        np.savez(OUT/f"pred{f}.npz",**predictions)
    return f


if __name__=="__main__":
    with Run("0137 heatmaps",["fit"]).stage("fit") as stage, ProcessPoolExecutor(3) as pool:
        for i,f in enumerate(pool.map(worker,[1,2,3,4,5,0]),1):
            stage.update(i,total=6)
