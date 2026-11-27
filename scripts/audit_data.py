"""Audit the raw detection datasets before merging them.

1. Per dataset/split stats: images, unique source photos, unreadable images,
   missing/empty/invalid labels, boxes per image, median box area, class histogram.
2. Exact ACNE04 copies in other datasets, matched by original filename
   (Roboflow keeps it: 'levle1_100_jpg.rf.<hash>.jpg' == ACNE04 'levle1_100.jpg').
3. Near-duplicate photos across all datasets via DINOv2 image embeddings,
   max cosine over 4 rotations (Roboflow augments with 90-degree turns).
   A cheap 64/256-bit dHash was tried first: it could not separate augmented
   copies from different faces, so it was dropped.
   The threshold is calibrated on known duplicates (same Roboflow source,
   and the filename-matched ACNE04 copies) vs random different-source pairs.

Writes to data/audit/:
  audit.json        stats + calibration
  embeddings.npz    paths + embeddings (reused by build_detection.py)
  near_dups.csv     every pair with cosine >= 0.80

Run:  uv run python scripts/audit_data.py
"""

import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from sources import ALL, ROOT, items  # noqa: E402

OUT = ROOT / "data" / "audit"
PAIR_FLOOR = 0.80


def stats(its):
    st, cls, per_img, areas = Counter(), Counter(), [], []
    for it in its:
        st["images"] += 1
        st["invalid_box_lines"] += it.bad_lines
        if not it.has_label:
            st["missing_label"] += 1
            continue
        if not it.boxes:
            st["empty_label"] += 1
        per_img.append(len(it.boxes))
        for c, _, _, w, h in it.boxes:
            cls[c] += 1
            areas.append(w * h)
    d = dict(st)
    d["sources"] = len({it.source for it in its})
    d["boxes"] = sum(per_img)
    d["boxes_per_img_mean"] = round(statistics.mean(per_img), 2) if per_img else 0
    d["box_area_median"] = round(statistics.median(areas), 5) if areas else None
    d["classes"] = dict(cls)
    return d


@torch.no_grad()
def embed(paths, device):
    model = timm.create_model("vit_small_patch14_dinov2.lvd142m", pretrained=True, num_classes=0, img_size=224)
    model.eval().to(device)
    mean = torch.tensor([0.485, 0.456, 0.406], device=device).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225], device=device).view(1, 3, 1, 1)
    embs, ok = np.zeros((len(paths), 4, 384), np.float32), np.ones(len(paths), bool)
    batch, idx = [], []

    def flush():
        x = torch.from_numpy(np.stack(batch)).to(device).permute(0, 3, 1, 2).float() / 255
        x = (x - mean) / std
        for k in range(4):
            e = model(torch.rot90(x, k, dims=(2, 3)))
            embs[idx, k] = torch.nn.functional.normalize(e, dim=1).cpu().numpy()
        batch.clear(), idx.clear()

    for i, p in enumerate(paths):
        try:
            with Image.open(p) as im:
                im.draft("RGB", (448, 448))
                batch.append(np.asarray(im.convert("RGB").resize((224, 224), Image.BICUBIC)))
                idx.append(i)
        except Exception:
            ok[i] = False
        if len(batch) == 64:
            flush()
        if i % 1000 == 0:
            print(f"  embedded {i}/{len(paths)}", flush=True)
    if batch:
        flush()
    return embs, ok


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    all_items = {n: list(items(n)) for n in ALL}
    report = {n: {s: stats([it for it in its if it.split == s]) for s in ("train", "val", "test")}
              for n, its in all_items.items()}

    # 2. filename match against ACNE04
    acne_split = {it.source: it.split for it in all_items["acne04"]}
    name_match = {}
    for n, its in all_items.items():
        if n == "acne04":
            continue
        c = Counter(acne_split.get(it.source, "not_acne04") for it in its)
        name_match[n] = dict(c)
    report["_acne04_copies_by_filename"] = name_match

    # 3. embeddings
    flat = [it for n in ALL for it in all_items[n]]
    paths = [str(it.path.relative_to(ROOT)) for it in flat]
    cache = OUT / "embeddings.npz"
    if cache.exists() and list(np.load(cache)["paths"]) == paths:
        z = np.load(cache)
        embs, ok = z["embs"], z["ok"]
    else:
        embs, ok = embed([ROOT / p for p in paths], "cuda" if torch.cuda.is_available() else "cpu")
        np.savez(cache, paths=np.array(paths), embs=embs, ok=ok)
    report["_unreadable"] = [p for p, o in zip(paths, ok) if not o]

    E0 = torch.from_numpy(embs[:, 0]).cuda() if torch.cuda.is_available() else torch.from_numpy(embs[:, 0])
    ER = E0.new_tensor(embs)  # (N, 4, D)

    def sim_rows(i0, i1):
        return torch.einsum("ad,nkd->ank", E0[i0:i1], ER).amax(dim=2)  # (chunk, N)

    pairs, nn = [], np.zeros(len(flat), np.float32)
    for i0 in range(0, len(flat), 512):
        s = sim_rows(i0, i0 + 512)
        s[torch.arange(s.shape[0]), torch.arange(i0, i0 + s.shape[0])] = -1
        nn[i0 : i0 + s.shape[0]] = s.max(dim=1).values.cpu().numpy()
        for a, b in torch.nonzero(s >= PAIR_FLOOR).cpu().numpy():
            if i0 + a < b:
                pairs.append((i0 + a, int(b), float(s[a, b])))

    def sim(i, j):
        return float((ER[j] @ E0[i]).max())

    # calibration
    key = [(it.dataset, it.source) for it in flat]
    groups = defaultdict(list)
    for i, k in enumerate(key):
        groups[k].append(i)
    pos_aug = [(g[0], g[1]) for g in groups.values() if len(g) > 1]
    acne_idx = {it.source: i for i, it in enumerate(flat) if it.dataset == "acne04"}
    pos_copy = [(acne_idx[it.source], i) for i, it in enumerate(flat)
                if it.dataset != "acne04" and it.source in acne_idx]
    rng = np.random.default_rng(0)
    neg = [tuple(rng.choice(len(flat), 2, replace=False)) for _ in range(5000)]
    neg = [(i, j) for i, j in neg if flat[i].source != flat[j].source]
    pct = lambda xs, qs: {q: round(float(np.percentile(xs, q)), 3) for q in qs}  # noqa: E731
    sa = [sim(i, j) for i, j in pos_aug]
    sc = [sim(i, j) for i, j in pos_copy]
    sn = [sim(i, j) for i, j in neg]
    report["_calibration"] = {
        "same_roboflow_source": {"n": len(sa), "pct": pct(sa, (0, 1, 5, 50))},
        "acne04_filename_copies": {"n": len(sc), "pct": pct(sc, (0, 1, 5, 50))},
        "random_diff_source": {"n": len(sn), "pct": pct(sn, (50, 95, 99, 99.9, 100))},
        "nearest_neighbour_hist": {f">={t}": int((nn >= t).sum()) for t in (0.80, 0.85, 0.90, 0.95)},
    }

    with open(OUT / "near_dups.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path_a", "path_b", "cosine"])
        for i, j, s in sorted(pairs, key=lambda x: -x[2]):
            w.writerow([paths[i], paths[j], round(s, 4)])

    (OUT / "audit.json").write_text(json.dumps(report, indent=2))

    print(f"{'dataset':7s} {'split':5s} {'imgs':>5s} {'src':>5s} {'miss':>4s} {'empty':>5s} {'badln':>5s} "
          f"{'boxes':>6s} {'b/img':>6s} {'area_med':>8s}  classes")
    for n in ALL:
        for s, d in report[n].items():
            print(f"{n:7s} {s:5s} {d.get('images', 0):5d} {d['sources']:5d} {d.get('missing_label', 0):4d} "
                  f"{d.get('empty_label', 0):5d} {d.get('invalid_box_lines', 0):5d} {d['boxes']:6d} "
                  f"{d['boxes_per_img_mean']:6.2f} {str(d['box_area_median']):>8s}  {d['classes']}")
    print("\nACNE04 copies by filename:", json.dumps(name_match))
    print("unreadable:", report["_unreadable"])
    print("calibration:", json.dumps(report["_calibration"], indent=1))
    print(f"pairs >= {PAIR_FLOOR}: {len(pairs)}")


if __name__ == "__main__":
    main()
