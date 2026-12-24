import argparse, random
from pathlib import Path
import numpy as np
import torch
from torch import nn
from PIL import Image
from common import CLASSES, MODEL_PATH, BrainCNN, preprocess, to_tensor


def load(split):
    X, y = [], []
    for i, c in enumerate(CLASSES):
        for f in sorted(Path("data", split, c).glob("*.jpg")):
            X.append(preprocess(Image.open(f)))
            y.append(i)
    return to_tensor(np.stack(X))[:, None], torch.tensor(y)


def augment(x):
    n = len(x)
    ang = (torch.rand(n) - 0.5) * 0.5              # rotation (radians)
    sc = 1 + (torch.rand(n) - 0.5) * 0.2           # zoom
    m = torch.zeros(n, 2, 3)
    m[:, 0, 0] = ang.cos() * sc
    m[:, 0, 1] = -ang.sin() * sc
    m[:, 1, 0] = ang.sin() * sc
    m[:, 1, 1] = ang.cos() * sc
    m[:, :, 2] = (torch.rand(n, 2) - 0.5) * 0.15   # shift
    m[:, 0] *= torch.where(torch.rand(n, 1) < 0.5, -1.0, 1.0)  # left-right flip
    grid = nn.functional.affine_grid(m, x.shape, align_corners=False)
    x = nn.functional.grid_sample(x + 1, grid, align_corners=False) - 1
    return x * (0.9 + 0.2 * torch.rand(n, 1, 1, 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=18)
    args = ap.parse_args()
    random.seed(42); torch.manual_seed(42)         # same results ravadaniki
    (Xtr, ytr), (Xva, yva) = load("train"), load("val")
    model = BrainCNN()
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.02)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-3, total_steps=args.epochs * (len(Xtr) // 64))
    loss_fn = nn.CrossEntropyLoss()
    best = 0
    Path("models").mkdir(exist_ok=True)
    for ep in range(args.epochs):
        model.train()
        order = torch.randperm(len(Xtr))           # shuffle
        for b in range(len(Xtr) // 64):
            idx = order[b * 64:(b + 1) * 64]       # 64 images batch
            opt.zero_grad()
            loss = loss_fn(model(augment(Xtr[idx])), ytr[idx])  # entha tappu
            loss.backward()                        # gradients
            opt.step()                             # weights update
            sch.step()
        model.eval()
        with torch.no_grad():
            p = torch.cat([model(x) for x in Xva.split(128)]).softmax(1)
        acc = (p.argmax(1) == yva).float().mean().item()
        print(f"epoch {ep + 1}: loss {loss.item():.3f}  val_acc {acc:.3f}", flush=True)
        if acc >= best:                            # best model matrame save
            best = acc
            ab = 1 - p[:, CLASSES.index("notumor")]
            tumor = ab[yva != CLASSES.index("notumor")]
            thr = float(min(0.5, max(0.05, np.quantile(tumor.numpy(), 0.02))))
            torch.save({"model": model.state_dict(), "threshold": thr}, MODEL_PATH)
    print("best val_acc", round(best, 3))


if __name__ == "__main__":
    main()
