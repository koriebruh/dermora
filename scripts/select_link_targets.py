"""Pick the products the recommender is most likely to show -> data/products/link_targets.csv.

Runs app.recommend.recommend over a fixed set of varied expert/questionnaire scenarios and counts how
often each product appears. Those products are the ones worth collecting marketplace links for.
    uv run --no-sync python -m scripts.select_link_targets
"""
import csv
from collections import Counter
from pathlib import Path

from app.recommend.recommender import recommend
from app.schemas import CONCLUSIONS, Conclusion, ExpertResult, Questionnaire, product_id

OUT = Path(__file__).resolve().parents[1] / "data/products/link_targets.csv"


def expert(refer=False, **cfs) -> ExpertResult:
    cs = [Conclusion(code=k, name=CONCLUSIONS[k][1], category=CONCLUSIONS[k][2], cf=v, percent=v * 100,
                     description="") for k, v in sorted(cfs.items(), key=lambda kv: -kv[1])]
    return ExpertResult(facts={}, fact_names={}, fired_rules=[], conclusions=cs, trace=[], refer_to_doctor=refer)


Q = Questionnaire
SCENARIOS = [
    (expert(K01=0.8, K08=0.7), Q(skin_type="oily", hydration="oily_shiny")),
    (expert(K01=0.7, K08=0.6), Q(skin_type="combination", texture="bumpy")),
    (expert(K01=0.6, K08=0.6), Q(skin_type="dry", hydration="dehydrated")),
    (expert(K02=0.75, K09=0.6), Q(sensitive=True, avoid_fragrance=True)),
    (expert(K02=0.8, K09=0.7), Q(skin_type="oily", pain=True)),
    (expert(K02=0.7, K06=0.6, K09=0.6), Q(skin_type="normal", dark_marks=True)),
    (expert(K03=0.8, K10=0.7, K13=0.8, refer=True), Q(skin_type="oily", pain=True, duration="gt_6m")),
    (expert(K04=0.7, K08=0.5), Q(itchy=True, uniform_small_bumps=True, skin_type="oily")),
    (expert(K05=0.7, K02=0.6, K09=0.5), Q(menstrual_flare=True, skin_type="combination")),
    (expert(K06=0.8, K08=0.5), Q(dark_marks=True, skin_type="dry")),
    (expert(K07=0.7, K06=0.5), Q(scars=True, dark_marks=True, skin_type="normal")),
    (expert(K01=0.7, K02=0.5, K09=0.6), Q(pregnant_or_breastfeeding=True, skin_type="combination")),
    (expert(K02=0.6, K08=0.6), Q(skin_type="dry", sensitive=True, avoid_alcohol=True, hydration="dehydrated")),
    (expert(K01=0.5, K08=0.5, K12=0.8), Q()),
    (expert(K02=0.85, K11=0.8, K13=0.9, refer=True), Q(sensitive=True, pain=True, avoid_fragrance=True)),
]


def main():
    seen: Counter = Counter()
    info: dict[str, tuple[str, str, str]] = {}
    for e, q in SCENARIOS:
        for cat, items in recommend(e, q, top_k=5).products.items():
            for p in items:
                pid = product_id(p.brand, p.name)
                seen[pid] += 1
                info[pid] = (p.brand, p.name, cat)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["product_id", "brand", "name", "category", "times_recommended"])
        for pid, n in seen.most_common():
            w.writerow([pid, *info[pid], n])
    print(f"{len(seen)} products, {len({b for b, _, _ in info.values()})} brands -> {OUT}")


if __name__ == "__main__":
    main()
