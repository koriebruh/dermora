"""Run the test scenarios for the report (BAB IV) through the real web API, in-process.

Each scenario has its input and EXPECTED result written here before running; the script records the
actual result, checks it, and writes:
  results/scenarios/scenarios.md     table: No, skenario, input, hasil yang diharapkan, hasil aktual, sesuai?
  results/scenarios/scenarios.json   full API responses (minus images)
  results/scenarios/S*_annotated.jpg annotated images for the screenshots

    uv run python scripts/run_scenarios.py          (needs the trained runs in app/vision/config.json)
"""

import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.recommend.recommender import load_products  # noqa: E402

OUT = ROOT / "results" / "scenarios"
IMG = ROOT / "data" / "acne04_yolo" / "images" / "test"
FIX = ROOT / "tests" / "fixtures" / "scenarios"
BASE_Q = {"skin_type": "normal", "texture": "smooth", "hydration": "normal", "duration": "1_6m"}


def jpg(path, blur=0):
    im = Image.open(path).convert("RGB")
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=92)
    return buf.getvalue()


def lm(stem):
    return json.load(open(FIX / f"{stem}.json"))["landmarks"]


def codes(r):
    return {c["code"] for c in r["expert"]["conclusions"]}


def product_ingredients(r):
    df = load_products().set_index("product_id")
    return [df.loc[p["product_id"], "ingredients"] for ps in r["recommendation"]["products"].values() for p in ps]


SCENARIOS = [
    dict(id="S1", name="Jerawat ringan, foto depan, kuesioner normal",
         image=("levle0_112", 0), landmarks="levle0_112", q={},
         expected="Keparahan ringan; kesimpulan K12 (perawatan mandiri); tidak dirujuk ke dokter",
         check=lambda r: r["vision"]["severity_label"] == "ringan" and "K12" in codes(r)
         and not r["expert"]["refer_to_doctor"]),
    dict(id="S2", name="Jerawat parah, foto samping, jerawat nyeri",
         image=("levle2_111", 0), landmarks="levle2_111", q={"pain": True},
         expected="Keparahan parah; dominan papula/pustula (K02); dirujuk ke dokter (K13)",
         check=lambda r: r["vision"]["severity_label"] in ("parah", "sangat_parah") and "K02" in codes(r)
         and r["expert"]["refer_to_doctor"]),
    dict(id="S3", name="Jerawat sangat parah, wajah tidak terdeteksi (tanpa landmark)",
         image=("levle3_1", 0), landmarks=None, q={"skin_type": "oily"},
         expected="Keparahan parah/sangat parah; peringatan 'wajah tidak terdeteksi'; dirujuk ke dokter",
         check=lambda r: r["vision"]["severity_label"] in ("parah", "sangat_parah")
         and any("Wajah tidak terdeteksi" in w for w in r["vision"]["quality_warnings"])
         and r["expert"]["refer_to_doctor"]),
    dict(id="S4", name="Pengguna hamil/menyusui",
         image=("levle0_112", 0), landmarks="levle0_112", q={"pregnant_or_breastfeeding": True},
         expected="Tidak ada retinoid di saran bahan maupun di produk; dirujuk ke dokter",
         check=lambda r: not any("retin" in i["name"].lower() or "adapalene" in i["name"].lower()
                                 for i in r["recommendation"]["ingredients"])
         and not any("retin" in ing for ing in product_ingredients(r)) and r["expert"]["refer_to_doctor"]),
    dict(id="S5", name="Gejala dugaan fungal acne (bintik kecil seragam yang gatal)",
         image=("levle0_112", 0), landmarks="levle0_112", q={"itchy": True, "uniform_small_bumps": True},
         expected="Muncul kesimpulan K04 (dugaan fungal acne)",
         check=lambda r: "K04" in codes(r)),
    dict(id="S6", name="Foto buram + ingin menghindari pewangi",
         image=("levle2_111", 8), landmarks="levle2_111", q={"avoid_fragrance": True},
         expected="Peringatan foto buram; tidak ada produk yang mengandung fragrance/parfum; jika keparahan "
                  "parah tapi tidak dirujuk, ada catatan 'hasil kurang pasti' (foto ulang / ke dokter)",
         check=lambda r: any("buram" in w for w in r["vision"]["quality_warnings"])
         and (r["expert"]["refer_to_doctor"] or r["vision"]["severity_label"] in ("ringan", "sedang")
              or any("Hasil kurang pasti" in n for n in r["recommendation"]["notes"]))
         and not any(t in ing for ing in product_ingredients(r) for t in ("fragrance", "parfum", "perfume"))),
]

INVALID = [
    dict(id="S7", name="File bukan gambar (teks)", files={"image": ("a.txt", b"bukan gambar", "text/plain")},
         q=BASE_Q, expected_status=415),
    dict(id="S8", name="Gambar terlalu kecil (100x100 px)", small=True, q=BASE_Q, expected_status=400),
    dict(id="S9", name="Jawaban kuesioner tidak valid (tipe kulit 'xyz')", valid_image=True,
         q={**BASE_Q, "skin_type": "xyz"}, expected_status=422),
    dict(id="S10", name="Landmark rusak (bukan 478 titik)", valid_image=True, q=BASE_Q,
         landmarks_raw=json.dumps([[0.1, 0.2]] * 5), expected_status=422),
]


def summarize(r):
    v, e = r["vision"], r["expert"]
    types = ", ".join(f"{k} {n}" for k, n in v["counts_by_type"].items() if n)
    top = ", ".join(f'{c["code"]} {c["percent"]:.0f}%' for c in e["conclusions"][:4])
    uncertain = any("Hasil kurang pasti" in n for n in r["recommendation"]["notes"])
    return (f'{v["total"]} jerawat ({types or "-"}); keparahan {v["severity_label"]}; '
            f'kesimpulan {top}; rujuk dokter: {"ya" if e["refer_to_doctor"] else "tidak"}'
            + ("; catatan: hasil kurang pasti, foto ulang/ke dokter" if uncertain else "")
            + (f'; peringatan: {"; ".join(v["quality_warnings"])}' if v["quality_warnings"] else ""))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    client = TestClient(app)
    rows, dump = [], {}
    for s in SCENARIOS:
        stem, blur = s["image"]
        data = {"questionnaire": json.dumps({**BASE_Q, **s["q"]})}
        if s["landmarks"]:
            data["landmarks"] = json.dumps(lm(s["landmarks"]))
        resp = client.post("/api/analyze", files={"image": ("f.jpg", jpg(IMG / f"{stem}.jpg", blur), "image/jpeg")},
                           data=data)
        r = resp.json()
        if resp.status_code != 200:
            actual, ok = f"HTTP {resp.status_code}: {r}", False
        else:
            actual, ok = summarize(r), bool(s["check"](r))
            (OUT / f'{s["id"]}_annotated.jpg').write_bytes(base64.b64decode(r["annotated_image"].split(",")[1]))
            dump[s["id"]] = {k: v for k, v in r.items() if k != "annotated_image"}
        inp = f'foto {stem}{" (diburamkan)" if blur else ""}, {"dengan" if s["landmarks"] else "tanpa"} landmark, kuesioner {s["q"] or "normal"}'
        rows.append((s["id"], s["name"], inp, s["expected"], actual, ok))

    small = io.BytesIO()
    Image.new("RGB", (100, 100), (200, 150, 130)).save(small, "JPEG")
    for s in INVALID:
        if "files" in s:
            files = s["files"]
        elif s.get("small"):
            files = {"image": ("s.jpg", small.getvalue(), "image/jpeg")}
        else:
            files = {"image": ("f.jpg", jpg(IMG / "levle0_112.jpg"), "image/jpeg")}
        data = {"questionnaire": json.dumps(s["q"])}
        if "landmarks_raw" in s:
            data["landmarks"] = s["landmarks_raw"]
        resp = client.post("/api/analyze", files=files, data=data)
        detail = resp.json().get("detail")
        detail = detail if isinstance(detail, str) else json.dumps(detail, ensure_ascii=False)[:160]
        rows.append((s["id"], s["name"], "lihat nama skenario", f'Ditolak dengan HTTP {s["expected_status"]} + pesan jelas',
                     f"HTTP {resp.status_code}: {detail}", resp.status_code == s["expected_status"]))

    md = ["| No | Skenario | Input | Hasil yang diharapkan | Hasil aktual | Sesuai |", "|---|---|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} | {e.replace('|', '/')} | {'Ya' if f else 'Tidak'} |" for a, b, c, d, e, f in rows]
    (OUT / "scenarios.md").write_text("\n".join(md) + "\n")
    (OUT / "scenarios.json").write_text(json.dumps(dump, indent=2, ensure_ascii=False))
    print("\n".join(md))
    print(f"\n{sum(r[5] for r in rows)}/{len(rows)} sesuai")


if __name__ == "__main__":
    main()
