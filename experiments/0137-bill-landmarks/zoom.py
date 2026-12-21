"""Exploratory second pass, localize the tips at finer spatial resolution."""
from concurrent.futures import ProcessPoolExecutor

import torch
from torch import nn
from torch.nn import functional as F
import numpy as np

from points import dataset, OUT, frames
from sample import Run
from network import block, warp, augment


class Detail(nn.Module):
    def __init__(self):
        super().__init__()
        self.local = nn.Sequential(block(1,12),block(12,16,2),block(16,16))
        self.mid = nn.Sequential(block(16,24,2),block(24,24))
        self.ctx = nn.Sequential(block(24,36,2),block(36,36),block(36,24))
        self.up = nn.Sequential(block(48,24),block(24,20))
        self.out = nn.Sequential(block(36,24),block(24,16),nn.Conv2d(16,3,1))

    def forward(self,x):
        def up(v):
            return F.interpolate(v,scale_factor=2,mode="bilinear",align_corners=False)
        a = self.local(x)
        b = self.mid(a)
        z = self.up(torch.cat([b,up(self.ctx(b))],dim=1))
        return self.out(torch.cat([a,up(z)],dim=1))


def crop(pixels,center):
    x = torch.from_numpy(pixels).float()[:,None]/255
    center = torch.as_tensor(center,dtype=torch.float32)
    a = torch.arange(64)-31.5
    grid = torch.stack(torch.meshgrid(a,a,indexing="xy"),dim=-1)
    coords = (center[:,None,None,:]+grid+.5)/112-1
    return F.grid_sample(x,coords,padding_mode="border",align_corners=False)


def train(images,points,seed):
    torch.manual_seed(seed)
    ok = np.isfinite(points[:,1:3]).all(axis=(1,2))
    center = points[ok,1:3].mean(1)
    x = crop(images[ok],center)
    xy = torch.from_numpy((points[ok,1:]-center[:,None])/32)
    model = Detail()
    opt = torch.optim.AdamW(model.parameters(),lr=.003)
    lr = torch.optim.lr_scheduler.OneCycleLR(opt,.004,400,pct_start=.12)
    axis = torch.arange(32).float()
    for _ in range(400):
        idx = torch.randint(len(x),(16,))
        batch,p = augment(x[idx],xy[idx])
        valid = (p.abs()<1).all(2)
        z = ((p.nan_to_num()+1)*32-1)/2
        horizontal = (axis-z[:,:,0,None]).square()
        vertical = (axis-z[:,:,1,None]).square()
        target = (-(horizontal[:,:,None,:]+vertical[:,:,:,None])/1.65).flatten(2).softmax(-1)
        logits = model((batch-.4)*3).flatten(2)
        loss = -(target*logits.log_softmax(-1)).sum(2)
        loss = (loss*valid).sum()/valid.sum().clamp_min(1)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        lr.step()
    return model.eval()


@torch.no_grad()
def refine(model,images,base):
    center = base[:,1:3,:2].mean(1)
    x = (crop(images,center)-.4)*3
    maps = (model(x)+model(x.flip(3)).flip(3))/2
    prob = maps.flatten(2).softmax(-1)
    peak = prob.argmax(-1,keepdim=True)
    axis = torch.arange(32*32)
    near = ((axis%32-peak%32).abs()<=2)&((axis//32-peak//32).abs()<=2)
    weights = prob*near
    grid = torch.stack([axis%32,axis//32],dim=1).float()
    xy = (weights@grid)/weights.sum(2,keepdim=True)
    result = base.copy()
    result[:,1:,:2] = (xy.numpy()-15.5)*2+center[:,None]
    result[:,1:,2] = weights.sum(2).numpy()
    return result


def worker(f):
    torch.set_num_threads(2)
    items,x,y,fold,split = dataset()
    use = fold!=f
    model = train(x[use],y[use],1137+f)
    torch.save(model.state_dict(),OUT/f"zoom{f}.pt")
    if f:
        with np.load(OUT/f"pred{f}.npz") as raw:
            bank = {t:refine(model,frames(t),raw[t]) for t,k in split.items() if k==f}
        np.savez(OUT/f"detail{f}.npz",**bank)
    return f


if __name__=="__main__":
    with Run("0137 close-up",["fit"]).stage("fit") as stage, ProcessPoolExecutor(3) as pool:
        for i,f in enumerate(pool.map(worker,[1,2,3,4,5,0]),1):
            stage.update(i,total=6)
