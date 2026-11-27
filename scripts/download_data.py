"""Download every raw dataset used by this project into data/raw/.

ACNE04 from Hugging Face (3 parquet files), the rest from Kaggle via kagglehub
(public datasets, no Kaggle login needed). Skips anything already present.

Run:  uv run python scripts/download_data.py
"""

import shutil
import urllib.request
from pathlib import Path

import kagglehub

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

ACNE04 = "https://huggingface.co/datasets/Layered-Labs/ACNE04/resolve/main/data/train-0000{i}-of-00003.parquet"
KAGGLE = [
    "osmankagankurnaz/acne-dataset-in-yolov8-format",                # detection
    "asmrgaming/deeplearning-ensemble-for-automated-acne-detection",  # acne types
    "asistaainun/sociolla-and-beautyhaul-skincare-products",          # products
    # downloaded for the audit only, excluded from training (see README):
    "hafsamahbub17/acne-wrinkles-and-eyebags-yolov8",
    "imtkaggleteam/acne-computer-vision",
]


def main():
    d = RAW / "acne04"
    d.mkdir(parents=True, exist_ok=True)
    for i in range(3):
        f = d / f"train-0000{i}-of-00003.parquet"
        if not f.exists():
            print("download", f.name)
            urllib.request.urlretrieve(ACNE04.format(i=i), f)

    for ref in KAGGLE:
        dst = RAW / ref.split("/")[1]
        if dst.exists():
            continue
        print("download", ref)
        shutil.copytree(kagglehub.dataset_download(ref), dst)


if __name__ == "__main__":
    main()
