"""Expert system: forward chaining + certainty factor (MYCIN-style, positive CFs only).

The knowledge base (facts, rules, conclusion texts, sources, calibration numbers) lives in
knowledge_base.json; this module only extracts facts and runs the inference.

Vision fact CFs (see `vision_facts`):
- q = quality factor: 0.85 per quality warning, x0.8 if no face detected, floor 0.5.
- lesion-type fact: min(cap, 1 - prod(1 - det_conf * type_conf)) * q  (noisy-OR over lesions of that type).
- severity fact: precision of the predicted Hayashi grade (P(true grade = predicted)) on ACNE04 val, * q.
- dominance facts (comedonal / inflammatory share, chin / forehead share): share of lesions * q.
- "no nodule" fact: (1 - CF(nodule)) * q.
Questionnaire facts are user-reported: CF 1.0 when answered yes.

Output language follows app.i18n.current() ("id" default, "en"): names, descriptions and the trace use the
"*_en" fields of the knowledge base and the TXT templates below. The Indonesian output never changes.
"""

import json
from functools import lru_cache
from pathlib import Path

from app import i18n
from app.schemas import (CONCLUSIONS, Conclusion, ExpertResult, FiredRule, Questionnaire, VisionResult,
                         conclusion_name)

KB_PATH = Path(__file__).with_name("knowledge_base.json")
TYPE_FACT = {"blackhead": "F01", "whitehead": "F02", "papule": "F03", "pustule": "F04", "nodule": "F05"}
SEVERITY_FACT = {0: "F06", 1: "F07", 2: "F08", 3: "F09"}
NO_FACE_PREFIXES = ("Wajah tidak terdeteksi", "Face not detected")   # vision's no-face warning, both languages

# Trace / rule text per language. "id" is the original wording and must stay byte-for-byte the same.
TXT = {
    "id": {
        "if": "JIKA", "and": " DAN ", "then": "MAKA",
        "iter": "Iterasi {it}: agenda = {agenda}",
        "fire": "  {id} aktif: JIKA {prem} MAKA {then} | CF = min = {pcf} x {cf} = {res}",
        "new": "    {code} ({name}) baru, CF = {res}",
        "merge": "    {code} digabung: CF = {old} + {res} x (1 - {old}) = {new}",
        "stop": "Tidak ada aturan lain yang dapat aktif. Inferensi berhenti setelah {it} iterasi; "
                "{fired} aturan aktif, {dead} aturan tidak terpenuhi.",
        "quality": "Faktor kualitas gambar = {q} ({n} peringatan kualitas, wajah {face}).",
        "face_yes": "terdeteksi", "face_no": "tidak terdeteksi",
        "no_lesions": "Tidak ada lesi jerawat yang terdeteksi pada gambar.",
        "facts": "Fakta awal (ambang CF premis = {thr}):",
        "result": "Hasil akhir: ", "none": "tidak ada",
        "no_primary": "Tidak ada kesimpulan jenis jerawat yang dapat ditarik.",
    },
    "en": {
        "if": "IF", "and": " AND ", "then": "THEN",
        "iter": "Iteration {it}: agenda = {agenda}",
        "fire": "  {id} fires: IF {prem} THEN {then} | CF = min = {pcf} x {cf} = {res}",
        "new": "    {code} ({name}) new, CF = {res}",
        "merge": "    {code} combined: CF = {old} + {res} x (1 - {old}) = {new}",
        "stop": "No other rule can fire. Inference stopped after {it} iterations; "
                "{fired} rules fired, {dead} rules not satisfied.",
        "quality": "Image quality factor = {q} ({n} quality warnings, face {face}).",
        "face_yes": "detected", "face_no": "not detected",
        "no_lesions": "No acne lesions were detected in the image.",
        "facts": "Initial facts (premise CF threshold = {thr}):",
        "result": "Final result: ", "none": "none",
        "no_primary": "No acne-type conclusion could be drawn.",
    },
}


def _en() -> bool:
    return i18n.current() == "en"


def _txt() -> dict:
    return TXT["en" if _en() else "id"]


@lru_cache(maxsize=1)
def load_kb(path: Path = KB_PATH) -> dict:
    kb = json.loads(path.read_text(encoding="utf-8"))
    assert set(kb["conclusions"]) == set(CONCLUSIONS), "KB conclusions must match app.schemas.CONCLUSIONS"
    known = set(kb["facts"]) | set(kb["intermediate"]) | set(CONCLUSIONS)
    for r in kb["rules"]:
        assert set(r["if"]) | {r["then"]} <= known, f"unknown code in {r['id']}"
        assert r["source"] in kb["sources"], f"unknown source in {r['id']}"
    return kb


def combine(cf1: float, cf2: float) -> float:
    """MYCIN combination for two positive CFs."""
    return cf1 + cf2 * (1 - cf1)


def names(kb: dict) -> dict[str, str]:
    en = _en()
    out = {k: v.get("name_en", v["name"]) if en else v["name"] for k, v in kb["facts"].items()}
    out.update(kb["intermediate"])
    if en:
        out.update(kb.get("intermediate_en", {}))
    out.update({k: conclusion_name(k) for k in CONCLUSIONS})
    return out


def quality_factor(v: VisionResult, p: dict) -> float:
    # the "no face" warning is penalized once, via no_face_penalty, not again as a quality warning
    n = sum(not w.startswith(NO_FACE_PREFIXES) for w in v.quality_warnings)
    q = p["quality_penalty_per_warning"] ** n
    if not v.face_detected:
        q *= p["no_face_penalty"]
    return max(p["quality_floor"], q)


def vision_facts(v: VisionResult, p: dict) -> dict[str, float]:
    q = quality_factor(v, p)
    facts: dict[str, float] = {}
    raw: dict[str, float] = {}
    for t, code in TYPE_FACT.items():
        miss = 1.0
        for les in v.lesions:
            if les.type == t:
                miss *= 1 - les.det_conf * les.type_conf
        raw[t] = min(p["type_cf_cap"], 1 - miss)
        if raw[t] > 0:
            facts[code] = raw[t] * q
    grade = min(3, max(0, v.severity_grade))
    facts[SEVERITY_FACT[grade]] = p["severity_precision"][str(grade)] * q
    n = len(v.lesions)
    if n:
        by_type = {t: sum(1 for les in v.lesions if les.type == t) for t in TYPE_FACT}
        facts["F12"] = (by_type["blackhead"] + by_type["whitehead"]) / n * q
        facts["F13"] = (by_type["papule"] + by_type["pustule"] + by_type["nodule"]) / n * q
        if n >= p["zone_pattern_min_lesions"]:
            facts["F10"] = sum(1 for les in v.lesions if les.zone == "chin") / n * q
            facts["F11"] = sum(1 for les in v.lesions if les.zone == "forehead") / n * q
    facts["F14"] = (1 - raw["nodule"]) * q
    return facts


def questionnaire_facts(qn: Questionnaire) -> dict[str, float]:
    oily = 1.0 if qn.skin_type == "oily" or qn.hydration == "oily_shiny" else 0.6 if qn.skin_type == "combination" else 0.0
    return {
        "F15": oily,
        "F16": float(qn.pain),
        "F17": float(qn.itchy),
        "F18": float(qn.uniform_small_bumps),
        "F19": float(qn.dark_marks),
        "F20": float(qn.scars),
        "F21": float(qn.menstrual_flare),
        "F22": float(qn.duration == "gt_6m"),
        "F23": float(qn.pregnant_or_breastfeeding),
        "F24": float(qn.texture in ("rough", "bumpy")),
    }


def f(x: float) -> str:
    return f"{x:.3f}"


def forward_chain(facts: dict[str, float], kb: dict, trace: list[str]) -> tuple[dict[str, float], list[dict]]:
    """Fire rules until no rule is eligible. A rule is eligible when every premise is final (no rule that
    could still change it is pending) and has CF >= threshold. Each rule fires at most once."""
    thr = kb["params"]["min_premise_cf"]
    rules = kb["rules"]
    nm = names(kb)
    T = _txt()
    wm = dict(facts)
    producers: dict[str, list[dict]] = {}
    for r in rules:
        producers.setdefault(r["then"], []).append(r)
    fired: set[str] = set()
    dead: set[str] = set()
    log: list[dict] = []
    it = 0
    while True:
        # Settle finality: a derived fact is final once all its producer rules have fired or are dead.
        changed = True
        while changed:
            changed = False
            final = {c for c in nm if all(r["id"] in fired | dead for r in producers.get(c, []))}
            for r in rules:
                if r["id"] not in fired | dead and any(c in final and wm.get(c, 0) < thr for c in r["if"]):
                    dead.add(r["id"])
                    changed = True
        agenda = [r for r in rules if r["id"] not in fired | dead and all(c in final for c in r["if"])]
        if not agenda:
            break
        it += 1
        trace.append(T["iter"].format(it=it, agenda=", ".join(r["id"] for r in agenda)))
        for r in agenda:  # rules are listed in id order in the KB
            pcf = min(wm[c] for c in r["if"])
            res = pcf * r["cf"]
            fired.add(r["id"])
            prem = T["and"].join(f"{c} ({f(wm[c])})" for c in r["if"])
            trace.append(T["fire"].format(id=r["id"], prem=prem, then=r["then"], pcf=f(pcf), cf=r["cf"], res=f(res)))
            old = wm.get(r["then"])
            if old is None:
                wm[r["then"]] = res
                trace.append(T["new"].format(code=r["then"], name=nm[r["then"]], res=f(res)))
            else:
                wm[r["then"]] = combine(old, res)
                trace.append(T["merge"].format(code=r["then"], old=f(old), res=f(res), new=f(wm[r["then"]])))
            log.append({**r, "premise_cf": pcf, "result_cf": res, "iteration": it})
    trace.append(T["stop"].format(it=it, fired=len(fired), dead=len(dead)))
    return wm, log


def infer(vision: VisionResult, q: Questionnaire) -> ExpertResult:
    kb = load_kb()
    p = kb["params"]
    nm = names(kb)
    T = _txt()
    en = _en()
    trace: list[str] = []

    qf = quality_factor(vision, p)
    trace.append(T["quality"].format(q=f(qf), n=len(vision.quality_warnings),
                                     face=T["face_yes"] if vision.face_detected else T["face_no"]))
    if not vision.lesions:
        trace.append(T["no_lesions"])
    facts = {k: v for k, v in {**vision_facts(vision, p), **questionnaire_facts(q)}.items() if v > 0}
    trace.append(T["facts"].format(thr=p["min_premise_cf"]))
    trace += [f"  {k} {nm[k]}: CF = {f(v)}" for k, v in sorted(facts.items())]

    wm, log = forward_chain(facts, kb, trace)

    fired = [FiredRule(
        id=r["id"],
        description=f'{T["if"]} ' + T["and"].join(nm[c] for c in r["if"]) + f' {T["then"]} ' + nm[r["then"]],
        premises=r["if"], premise_cf=round(r["premise_cf"], 4), rule_cf=r["cf"], conclusion=r["then"],
        result_cf=round(r["result_cf"], 4), source=r["source"]) for r in log]

    sfx = "_en" if en else ""
    kc = kb["conclusions"]
    conclusions = sorted((Conclusion(
        code=k, name=nm[k], category=CONCLUSIONS[k][2], cf=round(v, 4), percent=round(v * 100, 1),
        description=kc[k].get("description" + sfx, kc[k]["description"]), advice=kc[k].get("advice" + sfx, kc[k]["advice"]))
        for k, v in wm.items() if k in CONCLUSIONS), key=lambda c: -c.cf)
    primary = next((c for c in conclusions if c.category == "jenis"), None)
    refer = wm.get("K13", 0) >= p["refer_to_doctor_cf"]

    trace.append(T["result"] + (", ".join(f"{c.code} {c.name} ({c.percent}%)" for c in conclusions) or T["none"]))
    if primary is None:
        trace.append(T["no_primary"])

    return ExpertResult(
        facts={k: round(v, 4) for k, v in facts.items()},
        fact_names={k: nm[k] for k in [*facts, *(c for r in log for c in r["if"]), *(r["then"] for r in log)]},
        fired_rules=fired, conclusions=conclusions, trace=trace, primary=primary, refer_to_doctor=refer)
