"""Shared data contract between the modules of the acne analyzer.

Flow:  vision.analyze(...) -> VisionResult
       expert.infer(VisionResult, Questionnaire) -> ExpertResult
       recommend.recommend(ExpertResult, Questionnaire) -> Recommendation
       web (FastAPI) returns AnalysisResponse = all three + annotated image.

Every module imports its types from here; change this file only in agreement with all modules.
"""

from typing import Literal

from pydantic import BaseModel, Field

from app import i18n

AcneType = Literal["blackhead", "whitehead", "papule", "pustule", "nodule"]
Zone = Literal["forehead", "nose", "left_cheek", "right_cheek", "chin", "other"]
SeverityLabel = Literal["ringan", "sedang", "parah", "sangat_parah"]

ACNE_TYPE_ID = {  # Indonesian display names
    "blackhead": "Komedo hitam (blackhead)",
    "whitehead": "Komedo putih (whitehead)",
    "papule": "Papula",
    "pustule": "Pustula",
    "nodule": "Nodul",
}
ZONE_ID = {"forehead": "Dahi", "nose": "Hidung", "left_cheek": "Pipi kiri", "right_cheek": "Pipi kanan",
           "chin": "Dagu", "other": "Lainnya"}
ACNE_TYPE_EN = {
    "blackhead": "Blackhead (open comedone)",
    "whitehead": "Whitehead (closed comedone)",
    "papule": "Papule",
    "pustule": "Pustule",
    "nodule": "Nodule",
}
ZONE_EN = {"forehead": "Forehead", "nose": "Nose", "left_cheek": "Left cheek", "right_cheek": "Right cheek",
           "chin": "Chin", "other": "Other"}

# Conclusion codes of the expert system. app/expert produces them, app/recommend consumes them.
# code -> (slug, Indonesian name, category)
CONCLUSIONS = {
    "K01": ("acne_comedonal", "Jerawat komedonal (non-inflamasi)", "jenis"),
    "K02": ("acne_papulopustular", "Jerawat papulopustular (inflamasi)", "jenis"),
    "K03": ("acne_nodular", "Jerawat nodular", "jenis"),
    "K04": ("fungal_acne_suspected", "Dugaan fungal acne (Malassezia folliculitis)", "jenis"),
    "K05": ("acne_hormonal_pattern", "Pola jerawat hormonal", "kondisi"),
    "K06": ("pih", "Noda pasca-inflamasi (PIH)", "kondisi"),
    "K07": ("acne_scar", "Bekas jerawat (scar)", "kondisi"),
    "K08": ("severity_mild", "Keparahan ringan", "keparahan"),
    "K09": ("severity_moderate", "Keparahan sedang", "keparahan"),
    "K10": ("severity_severe", "Keparahan parah", "keparahan"),
    "K11": ("severity_very_severe", "Keparahan sangat parah", "keparahan"),
    "K12": ("self_care", "Perawatan mandiri dengan produk bebas", "tindakan"),
    "K13": ("see_dermatologist", "Disarankan konsultasi dokter kulit", "tindakan"),
}
CONCLUSION_NAME_EN = {
    "K01": "Comedonal acne (non-inflammatory)",
    "K02": "Papulopustular acne (inflammatory)",
    "K03": "Nodular acne",
    "K04": "Suspected fungal acne (Malassezia folliculitis)",
    "K05": "Hormonal acne pattern",
    "K06": "Post-inflammatory marks (PIH)",
    "K07": "Acne scars",
    "K08": "Severity: mild",
    "K09": "Severity: moderate",
    "K10": "Severity: severe",
    "K11": "Severity: very severe",
    "K12": "Self-care with over-the-counter products",
    "K13": "Seeing a dermatologist is advised",
}


def conclusion_name(code: str) -> str:
    """Display name of a conclusion in the current language (app.i18n)."""
    return CONCLUSION_NAME_EN[code] if i18n.current() == "en" else CONCLUSIONS[code][1]


DISCLAIMER = {
    "id": "Hasil ini adalah prototipe akademik dan bukan diagnosis medis. Konsultasikan ke dokter kulit untuk penanganan.",
    "en": "This result comes from an academic prototype and is not a medical diagnosis. "
          "See a dermatologist for treatment.",
}


# ---------- input from the user ----------

class Questionnaire(BaseModel):
    skin_type: Literal["oily", "dry", "normal", "combination", "unknown"] = "unknown"
    texture: Literal["smooth", "rough", "bumpy"] = "smooth"            # halus / kasar / bergelombang-berpori
    hydration: Literal["dehydrated", "normal", "oily_shiny"] = "normal"  # terasa kencang / normal / mengilap
    sensitive: bool = False              # mudah perih, merah, atau gatal karena produk
    pain: bool = False                   # jerawat terasa nyeri saat disentuh
    itchy: bool = False                  # gatal
    uniform_small_bumps: bool = False    # bintik kecil seragam, gatal, di dahi (dugaan fungal acne)
    dark_marks: bool = False             # meninggalkan noda hitam/kecokelatan
    scars: bool = False                  # bekas bopeng
    menstrual_flare: bool = False        # memburuk menjelang haid
    duration: Literal["lt_1m", "1_6m", "gt_6m"] = "1_6m"
    pregnant_or_breastfeeding: bool = False
    avoid_fragrance: bool = False
    avoid_alcohol: bool = False


# ---------- vision ----------

class Lesion(BaseModel):
    id: int
    box: tuple[float, float, float, float]     # normalized x1, y1, x2, y2 (0..1, relative to the input image)
    det_conf: float                            # detector confidence
    type: AcneType
    type_conf: float                           # classifier probability of `type`
    type_probs: dict[str, float]
    zone: Zone


class VisionResult(BaseModel):
    image_width: int
    image_height: int
    face_detected: bool                        # landmarks were provided by the browser
    quality_warnings: list[str] = Field(default_factory=list)  # e.g. "gambar buram", "terlalu gelap"
    lesions: list[Lesion] = Field(default_factory=list)
    total: int = 0
    counts_by_type: dict[str, int] = Field(default_factory=dict)   # AcneType -> n
    counts_by_zone: dict[str, int] = Field(default_factory=dict)   # Zone -> n
    severity_grade: int = 0                    # Hayashi 0-3 from `total`
    severity_label: SeverityLabel = "ringan"
    model_info: dict[str, str] = Field(default_factory=dict)


# ---------- expert system ----------

class FiredRule(BaseModel):
    id: str                                    # e.g. "R07"
    description: str                           # human readable IF ... THEN ...
    premises: list[str]                        # fact codes used
    premise_cf: float                          # min(CF of premises) (AND)
    rule_cf: float                             # expert certainty of the rule
    conclusion: str                            # conclusion code
    result_cf: float                           # premise_cf * rule_cf
    source: str                                # citation key


class Conclusion(BaseModel):
    code: str                                  # e.g. "K03"
    name: str
    category: Literal["jenis", "keparahan", "kondisi", "tindakan"]
    cf: float                                  # combined CF, 0..1
    percent: float                             # cf * 100
    description: str
    advice: str = ""


class ExpertResult(BaseModel):
    facts: dict[str, float]                    # fact code -> CF of the fact (from vision + questionnaire)
    fact_names: dict[str, str]                 # fact code -> readable name
    fired_rules: list[FiredRule]
    conclusions: list[Conclusion]              # sorted by cf desc
    trace: list[str]                           # step-by-step forward chaining log (Indonesian)
    primary: Conclusion | None = None          # most certain conclusion of category "jenis"
    refer_to_doctor: bool = False
    disclaimer: str = Field(default_factory=lambda: DISCLAIMER.get(i18n.current(), DISCLAIMER["id"]))


# ---------- recommendation ----------

class IngredientAdvice(BaseModel):
    name: str                                  # e.g. "Salicylic Acid (BHA)"
    match_terms: list[str]                     # lowercase INCI substrings used to find it in products
    reason: str
    source: str
    priority: int                              # 1 = most important
    caution: str = ""


def product_id(brand: str, name: str) -> str:
    """Stable product key used by the catalog CSVs, the link files and the database."""
    import hashlib
    return hashlib.sha1(f"{brand.strip().lower()}|{name.strip().lower()}".encode()).hexdigest()[:16]


class ProductLink(BaseModel):
    marketplace: Literal["shopee", "tokopedia", "blibli", "sociolla", "beautyhaul", "official", "other"]
    store_name: str
    store_badge: str = ""                      # e.g. "Shopee Mall", "Official Store", "Mall"
    url: str
    price_idr: int | None = None               # price seen at checked_at (changes often)
    checked_at: str | None = None              # ISO date the link was verified
    verified: bool = False                     # page loaded, product + seller badge confirmed


class ProductMatch(BaseModel):
    product_id: str = ""
    links: list[ProductLink] = Field(default_factory=list)  # marketplace links, trusted stores first
    brand: str
    name: str
    category: str                              # Cleanser / Treatment / Moisturizer / Suncare
    url: str
    image_url: str = ""
    matched_ingredients: list[str]
    flags: list[str] = Field(default_factory=list)   # e.g. "fragrance-free"
    score: float
    reason: str


class Recommendation(BaseModel):
    ingredients: list[IngredientAdvice]
    avoid: list[IngredientAdvice]
    products: dict[str, list[ProductMatch]]    # category -> top products
    routine: dict[str, list[str]]              # "pagi" / "malam" -> steps
    notes: list[str] = Field(default_factory=list)


# ---------- web ----------

class AnalysisResponse(BaseModel):
    vision: VisionResult
    expert: ExpertResult
    recommendation: Recommendation
    annotated_image: str                       # data:image/jpeg;base64,... with boxes + labels
