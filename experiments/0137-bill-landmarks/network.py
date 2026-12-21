"""Sparse landmark heatmaps on a silent 224 x 224 bird crop."""
import torch
from torch import nn
from torch.nn import functional as F
import numpy as np

SIZE = 160
SIDE = 40
STEPS = 360


def block(a,b,stride=1):
    return nn.Sequential(nn.Conv2d(a,b,3,stride,1,bias=False),
                         nn.BatchNorm2d(b), nn.SiLU(inplace=True))


class Locator(nn.Module):
    def __init__(self):
        super().__init__()
        self.fine = nn.Sequential(block(1,12,2),block(12,20,2),block(20,20))
        self.middle = nn.Sequential(block(20,32,2),block(32,32))
        self.context = nn.Sequential(block(32,48,2),block(48,48),block(48,32))
        self.merge = nn.Sequential(block(64,32),block(32,24))
        self.output = nn.Sequential(block(44,24),block(24,16),nn.Conv2d(16,4,1))

    def forward(self,x):
        fine = self.fine(x)
        mid = self.middle(fine)
        def up(z):
            return F.interpolate(z,scale_factor=2,mode="bilinear",align_corners=False)
        fused = self.merge(torch.cat([mid,up(self.context(mid))],1))
        return self.output(torch.cat([fine,up(fused)],1))


def resize(pixels):
    x = torch.from_numpy(np.ascontiguousarray(pixels)).float()[:,None]/255
    return F.interpolate(x,size=(SIZE,SIZE),mode="bilinear",align_corners=False,antialias=True)


def warp(x,xy,rot,offset):
    # rot maps input points to their output locations. affine_grid needs
    # the inverse mapping for sampling the source image.
    transformed = xy @ rot.transpose(1,2) + offset[:,None,:]
    inv = torch.linalg.inv(rot)
    mat = torch.cat([inv,-inv@offset[:,:,None]],dim=2)
    grid = F.affine_grid(mat,x.shape,align_corners=False)
    return F.grid_sample(x,grid,align_corners=False,padding_mode="border"),transformed


def augment(x,xy):
    n = len(x)
    theta = (torch.rand(n)-.5)*.85
    cos,sin = theta.cos(),theta.sin()
    flip = torch.randint(0,2,(n,))*2-1
    rot = torch.stack([cos*flip,-sin,sin*flip,cos],dim=1).reshape(n,2,2)
    rot *= (.80+.38*torch.rand(n,1,1))
    x,xy = warp(x,xy,rot,(torch.rand(n,2)-.5)*.36)
    x = x.clamp(0,1).pow(.65+torch.rand(n,1,1,1)*.85)
    x = x*(.75+.45*torch.rand(n,1,1,1))+.09*torch.rand(n,1,1,1)
    return x.clamp(0,1),xy


def objective(logits,xy):
    ok = torch.isfinite(xy).all(2) & (xy.abs()<=1).all(2)
    p = ((xy.nan_to_num()+1)*SIDE-1)/2
    axis = torch.arange(SIDE).float()
    gx = (axis-p[:,:,0,None]).square()
    gy = (axis-p[:,:,1,None]).square()
    kernel = (-(gx[:,:,None,:]+gy[:,:,:,None])/(2*.82**2)).flatten(2).softmax(-1)
    losses = -(kernel*logits.flatten(2).log_softmax(-1)).sum(2)
    return (losses*ok).sum()/ok.sum().clamp_min(1)


def fit(images,points,seed):
    torch.manual_seed(seed)
    use = np.isfinite(points).all(-1).any(-1)
    x = resize(images[use])
    xy = (torch.from_numpy(points[use])+.5)/112-1
    model = Locator()
    opt = torch.optim.AdamW(model.parameters(),lr=.003,weight_decay=.01)
    lr = torch.optim.lr_scheduler.OneCycleLR(opt,.004,total_steps=STEPS,pct_start=.12)
    for _ in range(STEPS):
        idx = torch.randint(len(x),(16,))
        batch,target = augment(x[idx],xy[idx])
        opt.zero_grad(set_to_none=True)
        loss = objective(model((batch-.4)*3),target)
        loss.backward()
        opt.step()
        lr.step()
    return model.eval()


def decode(logits):
    # Subpixel center of mass in a neighborhood of the most likely peak.
    prob = logits.flatten(2).softmax(-1)
    peak = prob.argmax(-1,keepdim=True)
    u = torch.arange(SIDE*SIDE)
    near = ((u%SIDE-peak%SIDE).abs()<=2)&((u//SIDE-peak//SIDE).abs()<=2)
    local = prob*near
    mass = local.sum(-1)
    grid = torch.stack([u%SIDE,u//SIDE],dim=1).float()
    points = (local@grid)/mass[:,:,None]
    return (points+.5)*(224/SIDE)-.5,mass


@torch.no_grad()
def infer(model,images):
    result = []
    for j in range(0,len(images),32):
        x = (resize(images[j:j+32])-.4)*3
        logits = (model(x)+model(x.flip(3)).flip(3))/2
        p,mass = decode(logits)
        result.append(torch.cat([p,mass[:,:,None]],dim=-1).numpy())
    return np.concatenate(result)
