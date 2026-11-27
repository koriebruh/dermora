"""Glue between the web layer and the AI modules.

analyze() runs the real pipeline:
    app.vision.pipeline.analyze_image(image_bytes, landmarks) -> (VisionResult, annotated_data_url)
    app.expert.engine.infer(vision, q)                         -> ExpertResult
    app.recommend.recommender.recommend(expert, q)             -> Recommendation

Only with env ACNE_FAKE=1 it returns a fake but schema-valid AnalysisResponse (fake_analyze),
for UI development. Without it, a missing/broken model is an error, never silently faked.
The ML modules are imported lazily, only in the real branch, so the fake mode never loads a model.
"""

import base64
import hashlib
import io
import logging
import os
import random

from PIL import Image, ImageDraw

from app.schemas import (
    ACNE_TYPE_ID, CONCLUSIONS, AnalysisResponse, Conclusion, ExpertResult, FiredRule,
    IngredientAdvice, Lesion, ProductMatch, Questionnaire, Recommendation, VisionResult, conclusion_name,
)

log = logging.getLogger(__name__)

TYPE_COLORS = {  # keep in sync with app/static/js/result.js
    "blackhead": "#475569", "whitehead": "#0ea5e9", "papule": "#f97316",
    "pustule": "#eab308", "nodule": "#dc2626",
}


def fake_mode() -> bool:
    return os.environ.get("ACNE_FAKE") == "1"


def analyze(image_bytes: bytes, landmarks: list[list[float]] | None, q: Questionnaire,
            seg=None) -> AnalysisResponse:
    """seg: optional segmentation category mask (numpy uint8) from the browser."""
    if fake_mode():
        return fake_analyze(image_bytes, landmarks, q)
    from app.expert.engine import infer
    from app.recommend.recommender import recommend
    from app.vision.pipeline import analyze_image

    vision, annotated = analyze_image(image_bytes, landmarks, seg)
    expert = infer(vision, q)
    rec = recommend(expert, q)
    return AnalysisResponse(vision=vision, expert=expert, recommendation=rec, annotated_image=annotated)


# ---------------------------------------------------------------- fake generator (demo only)

def _severity(total: int) -> tuple[int, str]:
    """Hayashi grade from lesion count: 0-5 ringan, 6-20 sedang, 21-50 parah, >50 sangat parah."""
    if total <= 5:
        return 0, "ringan"
    if total <= 20:
        return 1, "sedang"
    if total <= 50:
        return 2, "parah"
    return 3, "sangat_parah"


def _zone_of(cx: float, cy: float) -> str:
    if cy < 0.33:
        return "forehead"
    if cy > 0.72:
        return "chin"
    if 0.42 <= cx <= 0.58:
        return "nose"
    # image left = subject's right cheek (un-mirrored photo)
    return "right_cheek" if cx < 0.5 else "left_cheek"


def _cf_combine(a: float, b: float) -> float:
    return a + b * (1 - a)


def fake_analyze(image_bytes: bytes, landmarks: list[list[float]] | None, q: Questionnaire) -> AnalysisResponse:
    # Seeded by the image, so "Ubah jawaban" (same photo, new answers) keeps the same lesions.
    rng = random.Random(hashlib.sha256(image_bytes).digest())
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    w, h = img.size

    types = list(ACNE_TYPE_ID)
    lesions: list[Lesion] = []
    for i in range(rng.randint(4, 24)):
        cx, cy = rng.uniform(0.25, 0.75), rng.uniform(0.15, 0.85)
        s = rng.uniform(0.02, 0.05)
        t = rng.choices(types, weights=[3, 4, 4, 3, 1])[0]
        conf = round(rng.uniform(0.55, 0.97), 3)
        rest = [x for x in types if x != t]
        probs = {t: conf, **{x: round((1 - conf) / len(rest), 3) for x in rest}}
        lesions.append(Lesion(
            id=i, box=(round(cx - s / 2, 4), round(cy - s / 2, 4), round(cx + s / 2, 4), round(cy + s / 2, 4)),
            det_conf=round(rng.uniform(0.4, 0.95), 3), type=t, type_conf=conf, type_probs=probs,
            zone=_zone_of(cx, cy) if landmarks else "other",
        ))

    by_type: dict[str, int] = {}
    by_zone: dict[str, int] = {}
    for les in lesions:
        by_type[les.type] = by_type.get(les.type, 0) + 1
        by_zone[les.zone] = by_zone.get(les.zone, 0) + 1
    grade, label = _severity(len(lesions))

    draw = ImageDraw.Draw(img)
    lw = max(2, w // 400)
    for les in lesions:
        x1, y1, x2, y2 = les.box
        draw.rectangle((x1 * w, y1 * h, x2 * w, y2 * h), outline=TYPE_COLORS[les.type], width=lw)
        draw.text((x1 * w, y1 * h - 12), f"{les.id}:{les.type}", fill=TYPE_COLORS[les.type])
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    annotated = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

    warnings = [] if landmarks else ["Wajah tidak terdeteksi di browser; zona wajah tidak dapat ditentukan."]
    vision = VisionResult(
        image_width=w, image_height=h, face_detected=bool(landmarks), quality_warnings=warnings,
        lesions=lesions, total=len(lesions), counts_by_type=by_type, counts_by_zone=by_zone,
        severity_grade=grade, severity_label=label,
        model_info={"mode": "fake", "detector": "DEMO (bukan model asli)", "classifier": "DEMO (bukan model asli)"},
    )
    expert = _fake_expert(vision, q)
    return AnalysisResponse(vision=vision, expert=expert, recommendation=_fake_recommendation(expert, q),
                            annotated_image=annotated)


def _fake_expert(v: VisionResult, q: Questionnaire) -> ExpertResult:
    n = v.counts_by_type
    facts: dict[str, float] = {}
    names: dict[str, str] = {}

    def fact(code: str, name: str, cf: float) -> None:
        if cf > 0:
            facts[code], names[code] = round(cf, 2), name

    fact("F01", "Ada komedo (blackhead/whitehead)", min(1.0, 0.2 * (n.get("blackhead", 0) + n.get("whitehead", 0))))
    fact("F02", "Ada papula/pustula", min(1.0, 0.2 * (n.get("papule", 0) + n.get("pustule", 0))))
    fact("F03", "Ada nodul", min(1.0, 0.5 * n.get("nodule", 0)))
    fact("F04", "Jerawat terasa nyeri", 0.8 * q.pain)
    fact("F05", "Bintik kecil seragam dan gatal", 0.8 * q.uniform_small_bumps + 0.2 * q.itchy)
    fact("F06", "Memburuk menjelang haid", 0.8 * q.menstrual_flare)
    fact("F07", "Meninggalkan noda gelap", 0.8 * q.dark_marks)
    fact("F08", "Ada bekas bopeng", 0.8 * q.scars)
    fact("F09", "Kulit berminyak", {"oily": 0.8, "combination": 0.5}.get(q.skin_type, 0) or 0.6 * (q.hydration == "oily_shiny"))
    fact("F10", f"Keparahan Hayashi: {v.severity_label}", 1.0)

    sev_code = {"ringan": "K08", "sedang": "K09", "parah": "K10", "sangat_parah": "K11"}[v.severity_label]
    rules = [  # (id, premises, rule_cf, conclusion)
        ("R01", ["F01"], 0.8, "K01"), ("R02", ["F02"], 0.8, "K02"), ("R03", ["F02", "F04"], 0.6, "K02"),
        ("R04", ["F03"], 0.9, "K03"), ("R05", ["F05"], 0.7, "K04"), ("R06", ["F06"], 0.7, "K05"),
        ("R07", ["F07"], 0.8, "K06"), ("R08", ["F08"], 0.9, "K07"), ("R09", ["F10"], 1.0, sev_code),
        ("R10", ["F03"], 0.9, "K13"), ("R11", ["F08"], 0.6, "K13"),
    ]
    if v.severity_label in ("ringan", "sedang"):
        rules.append(("R12", ["F10"], 0.7, "K12"))
    else:
        rules.append(("R13", ["F10"], 0.9, "K13"))

    fired: list[FiredRule] = []
    combined: dict[str, float] = {}
    trace = [f"Fakta awal: {', '.join(f'{k}={c}' for k, c in facts.items())}"]
    for rid, prem, rcf, concl in rules:
        if not all(p in facts for p in prem):
            trace.append(f"{rid} dilewati: premis {', '.join(p for p in prem if p not in facts)} tidak terpenuhi")
            continue
        pcf = min(facts[p] for p in prem)
        res = round(pcf * rcf, 4)
        desc = f"JIKA {' DAN '.join(names[p] for p in prem)} MAKA {conclusion_name(concl)}"
        fired.append(FiredRule(id=rid, description=desc, premises=prem, premise_cf=pcf, rule_cf=rcf,
                               conclusion=concl, result_cf=res, source="DEMO"))
        old = combined.get(concl)
        combined[concl] = res if old is None else round(_cf_combine(old, res), 4)
        trace.append(f"{rid} aktif: CF = {pcf} x {rcf} = {res}"
                     + (f"; digabung dengan CF lama {old} -> {combined[concl]}" if old is not None else ""))

    conclusions = sorted(
        (Conclusion(code=c, name=conclusion_name(c), category=CONCLUSIONS[c][2], cf=cf, percent=round(cf * 100, 1),
                    description=f"{conclusion_name(c)} (data demo).",
                    advice="Konsultasikan ke dokter kulit." if c == "K13" else "")
         for c, cf in combined.items()),
        key=lambda c: c.cf, reverse=True)
    primary = next((c for c in conclusions if c.category == "jenis"), None)
    trace.append(f"Kesimpulan utama: {primary.name if primary else '-'}")
    return ExpertResult(facts=facts, fact_names=names, fired_rules=fired, conclusions=conclusions, trace=trace,
                        primary=primary, refer_to_doctor="K13" in combined)


def _fake_recommendation(e: ExpertResult, q: Questionnaire) -> Recommendation:
    codes = {c.code for c in e.conclusions}
    ing = [IngredientAdvice(name="Niacinamide", match_terms=["niacinamide"], priority=2, source="DEMO",
                            reason="Membantu mengontrol minyak dan meredakan kemerahan.")]
    if "K01" in codes or "K02" in codes:
        ing.insert(0, IngredientAdvice(name="Salicylic Acid (BHA)", match_terms=["salicylic acid"], priority=1,
                                       source="DEMO", reason="Membersihkan pori dari komedo.",
                                       caution="Hindari jika hamil/menyusui dalam dosis tinggi." if q.pregnant_or_breastfeeding else ""))
    if "K06" in codes:
        ing.append(IngredientAdvice(name="Azelaic Acid", match_terms=["azelaic acid"], priority=3, source="DEMO",
                                    reason="Membantu memudarkan noda pasca-inflamasi."))
    avoid = [IngredientAdvice(name="Fragrance / Parfum", match_terms=["fragrance", "parfum"], priority=1, source="DEMO",
                              reason="Dapat memicu iritasi pada kulit sensitif.")] if q.avoid_fragrance or q.sensitive else []
    flags = ["fragrance-free"] if q.avoid_fragrance else []
    products = {
        cat: [ProductMatch(brand="Merek Demo", name=f"{cat} Contoh {i + 1}", category=cat,
                           url="https://www.sociolla.com/", matched_ingredients=[ing[0].name], flags=flags,
                           score=round(0.9 - 0.1 * i, 2), reason=f"Mengandung {ing[0].name} (data demo).")
              for i in range(2)]
        for cat in ("Cleanser", "Treatment", "Moisturizer", "Suncare")
    }
    return Recommendation(
        ingredients=ing, avoid=avoid, products=products,
        routine={"pagi": ["Cleanser", "Moisturizer", "Sunscreen SPF 30+"],
                 "malam": ["Cleanser", "Treatment (bahan aktif)", "Moisturizer"]},
        notes=["Ini data DEMO, bukan hasil model asli.", "Mulai bahan aktif perlahan (2-3x seminggu)."],
    )
