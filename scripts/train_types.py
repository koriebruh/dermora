"""Train + evaluate the acne-type classifier on lesion crops (data/types), metrics to results/<name>/.

    uv run python scripts/train_types.py --name T_effb0_160
    uv run python scripts/train_types.py --name smoke_types --epochs 1

Model: timm EfficientNet-B0 (ImageNet pretrained). Imbalance (nodule 120 vs papule 1093 train
crops) is handled with a class-balanced sampler; the checkpoint is picked on val macro-F1.

Saved in results/<name>/:
  metrics.json        accuracy, balanced accuracy, macro/weighted F1, per-class P/R/F1/support,
                      ROC-AUC and PR-AUC (one-vs-rest, per class + macro) for val and test
  confusion_<split>.csv / .png, roc_<split>.png, pr_<split>.png
  probs_<split>.csv   per-crop class probabilities (recompute any metric later)
  history.csv, env.json
"""

import argparse
import csv
import json
import platform
import random
import shutil
from pathlib import Path

import matplotlib
import numpy as np
import timm
import torch
from PIL import Image
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score,
                             classification_report, confusion_matrix, f1_score, precision_recall_curve,
                             roc_auc_score, roc_curve)
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
from torchvision import transforms as T

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "types"
CLASSES = ["blackhead", "whitehead", "papule", "pustule", "nodule"]
SEED = 0
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


class Crops(Dataset):
    def __init__(self, split, tf):
        self.items = [(p, i) for i, c in enumerate(CLASSES) for p in sorted((DATA / split / c).glob("*.jpg"))]
        self.tf = tf

    def __len__(self):
        return len(self.items)

    def __getitem__(self, k):
        p, y = self.items[k]
        return self.tf(Image.open(p).convert("RGB")), y


@torch.no_grad()
def predict(model, loader, device):
    model.eval()
    probs, ys = [], []
    for x, y in loader:
        with torch.autocast("cuda", enabled=device == "cuda"):
            probs.append(model(x.to(device)).float().softmax(1).cpu())
        ys.append(y)
    return torch.cat(probs).numpy(), torch.cat(ys).numpy()


def report(probs, y, out, tag, paths):
    pred = probs.argmax(1)
    yb = np.eye(len(CLASSES))[y]
    m = {
        "n": int(len(y)),
        "accuracy": float(accuracy_score(y, pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
        "macro_f1": float(f1_score(y, pred, average="macro")),
        "weighted_f1": float(f1_score(y, pred, average="weighted")),
        "roc_auc_macro_ovr": float(roc_auc_score(y, probs, multi_class="ovr", average="macro")),
        "pr_auc_macro": float(average_precision_score(yb, probs, average="macro")),
        "per_class": classification_report(y, pred, target_names=CLASSES, output_dict=True, zero_division=0),
        "roc_auc_per_class": {c: float(roc_auc_score(yb[:, i], probs[:, i])) for i, c in enumerate(CLASSES)},
        "pr_auc_per_class": {c: float(average_precision_score(yb[:, i], probs[:, i])) for i, c in enumerate(CLASSES)},
    }
    cm = confusion_matrix(y, pred, labels=range(len(CLASSES)))
    with open(out / f"confusion_{tag}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["true\\pred", *CLASSES])
        for c, row in zip(CLASSES, cm):
            w.writerow([c, *row])
    with open(out / f"probs_{tag}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "true", "pred", *CLASSES])
        for p, t, pr in zip(paths, y, probs):
            w.writerow([str(p.relative_to(ROOT)), CLASSES[t], CLASSES[pr.argmax()], *pr.round(5)])

    fig, ax = plt.subplots(figsize=(6, 5))
    cmn = cm / cm.sum(1, keepdims=True)
    ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
    for i in range(len(CLASSES)):
        for j in range(len(CLASSES)):
            ax.text(j, i, f"{cm[i, j]}\n{cmn[i, j]:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if cmn[i, j] > 0.5 else "black")
    ax.set_xticks(range(len(CLASSES)), CLASSES, rotation=30)
    ax.set_yticks(range(len(CLASSES)), CLASSES)
    ax.set_xlabel("prediksi")
    ax.set_ylabel("label asli")
    ax.set_title(f"Confusion matrix ({tag})")
    fig.tight_layout()
    fig.savefig(out / f"confusion_{tag}.png", dpi=150)
    plt.close(fig)

    for kind in ("roc", "pr"):
        fig, ax = plt.subplots(figsize=(6, 5))
        for i, c in enumerate(CLASSES):
            if kind == "roc":
                a, b, _ = roc_curve(yb[:, i], probs[:, i])
                ax.plot(a, b, label=f"{c} AUC={m['roc_auc_per_class'][c]:.3f}")
            else:
                b, a, _ = precision_recall_curve(yb[:, i], probs[:, i])
                ax.plot(a, b, label=f"{c} AP={m['pr_auc_per_class'][c]:.3f}")
        if kind == "roc":
            ax.plot([0, 1], [0, 1], "k--", lw=0.8)
        ax.set_xlabel("False positive rate" if kind == "roc" else "Recall")
        ax.set_ylabel("True positive rate" if kind == "roc" else "Precision")
        ax.set_title(f"{kind.upper()} one-vs-rest ({tag})")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(out / f"{kind}_{tag}.png", dpi=150)
        plt.close(fig)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--model", default="efficientnet_b0.ra_in1k")
    ap.add_argument("--imgsz", type=int, default=160)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    a = ap.parse_args()

    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    out = ROOT / "results" / a.name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)

    train_tf = T.Compose([
        T.RandomResizedCrop(a.imgsz, scale=(0.6, 1.0), ratio=(0.85, 1.15)),
        T.RandomHorizontalFlip(), T.RandomVerticalFlip(), T.RandomRotation(20),
        T.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.15, hue=0.0),  # keep lesion hue
        T.ToTensor(), T.Normalize(MEAN, STD)])
    eval_tf = T.Compose([T.Resize((a.imgsz, a.imgsz)), T.ToTensor(), T.Normalize(MEAN, STD)])

    tr = Crops("train", train_tf)
    counts = np.bincount([y for _, y in tr.items], minlength=len(CLASSES))
    weights = [1.0 / counts[y] for _, y in tr.items]
    g = torch.Generator().manual_seed(SEED)
    train_dl = DataLoader(tr, a.batch, sampler=WeightedRandomSampler(weights, len(tr), generator=g),
                          num_workers=6, pin_memory=True, drop_last=True)
    evals = {s: Crops(s, eval_tf) for s in ("val", "test")}
    eval_dl = {s: DataLoader(d, 128, num_workers=6) for s, d in evals.items()}

    model = timm.create_model(a.model, pretrained=True, num_classes=len(CLASSES)).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.05)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, a.lr, total_steps=a.epochs * len(train_dl), pct_start=0.1)
    scaler = torch.amp.GradScaler(enabled=device == "cuda")
    loss_fn = torch.nn.CrossEntropyLoss(label_smoothing=0.1)

    best, history = -1.0, []
    ckpt = ROOT / "runs" / "types" / a.name / "best.pt"
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    for ep in range(1, a.epochs + 1):
        model.train()
        tot = 0.0
        for x, y in train_dl:
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            with torch.autocast("cuda", enabled=device == "cuda"):
                loss = loss_fn(model(x), y)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            sched.step()
            tot += loss.item()
        probs, y = predict(model, eval_dl["val"], device)
        mf1 = f1_score(y, probs.argmax(1), average="macro")
        history.append({"epoch": ep, "train_loss": tot / len(train_dl), "val_macro_f1": mf1,
                        "val_acc": accuracy_score(y, probs.argmax(1))})
        print(history[-1], flush=True)
        if mf1 > best:
            best = mf1
            torch.save(model.state_dict(), ckpt)

    with open(out / "history.csv", "w", newline="") as f:
        w = csv.DictWriter(f, history[0].keys())
        w.writeheader()
        w.writerows(history)
    model.load_state_dict(torch.load(ckpt, map_location=device, weights_only=True))
    metrics = {"name": a.name, "model": a.model, "imgsz": a.imgsz, "weights": str(ckpt.relative_to(ROOT)),
               "train_counts": dict(zip(CLASSES, counts.tolist()))}
    for s in ("val", "test"):
        probs, y = predict(model, eval_dl[s], device)
        metrics[s] = report(probs, y, out, s, [p for p, _ in evals[s].items])
    (out / "env.json").write_text(json.dumps({
        "seed": SEED, "torch": torch.__version__, "timm": timm.__version__, "python": platform.python_version(),
        "epochs": a.epochs, "batch": a.batch, "lr": a.lr, "sampler": "class-balanced",
        "label_smoothing": 0.1}, indent=2))
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps({s: {k: v for k, v in metrics[s].items() if k != "per_class"} for s in ("val", "test")}, indent=2))


if __name__ == "__main__":
    main()
