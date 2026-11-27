"""FastAPI web app: pages + /api/analyze.

Run:  ACNE_FAKE=1 uv run uvicorn app.main:app --port 8000   (fake results, no ML model loaded)
      uv run uvicorn app.main:app --port 8000              (real pipeline, see app/service.py)

Image handling: the upload is read into memory only (never written to disk), EXIF orientation is
applied (ImageOps.exif_transpose) and the image is re-encoded to JPEG before it goes to the pipeline.
The browser runs MediaPipe on the EXIF-corrected image as well (createImageBitmap(..., {imageOrientation:
'from-image'})), so the normalized landmarks and the server-side pixels line up.
"""

import asyncio
import io
import json
import logging
import math
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Callable, Literal

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import ValidationError
from starlette.formparsers import MultiPartParser

from app import i18n, service
from app.net import client_ip
from app.consult import mcp_server
from app.consult.router import router as consult_router
from app.recommend import catalog, recommender
from app.schemas import ACNE_TYPE_EN, ACNE_TYPE_ID, ZONE_EN, ZONE_ID, AnalysisResponse, Questionnaire

log = logging.getLogger(__name__)
BASE = Path(__file__).parent

MAX_IMAGE_BYTES = 4 * 1024 * 1024                     # Vercel caps a request at 4.5 MB; the browser sends ~0.5 MB
MAX_BODY_BYTES = MAX_IMAGE_BYTES + 1024 * 1024        # multipart overhead + landmarks JSON
MIN_SIDE = 256
MAX_PIXELS = 16_000_000                               # 4000x4000; the browser sends <= 1600 px
ALLOWED_TYPES = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
N_LANDMARKS = 478
SEG_MAX_SIDE, SEG_CLASSES = 1024, 6                   # MediaPipe selfie_multiclass category mask
RATE_LIMIT, RATE_WINDOW = 10, 60.0                    # per IP; prototype limit, in-memory, single process

# Starlette spools uploads > 1 MB to a temp file. Keep them in RAM so photos never touch the disk.
MultiPartParser.spool_max_size = MAX_BODY_BYTES
Image.MAX_IMAGE_PIXELS = MAX_PIXELS                   # decompression-bomb guard (PIL errors at 2x; we reject at 1x)

app = FastAPI(title="Dermora", docs_url=None, redoc_url=None, lifespan=mcp_server.lifespan)
app.include_router(consult_router)
app.router.routes.extend(mcp_server.routes)        # MCP (streamable HTTP) at /mcp
app.add_middleware(GZipMiddleware, minimum_size=1024)  # HTML pages and JSON compress ~5x


class CachedStatic(StaticFiles):
    """Images and models change rarely: cache a day. CSS/JS are not fingerprinted, so the browser revalidates
    them each time (cheap 304 via ETag) and edits show up immediately."""

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        path = str(args[0])  # absolute file path
        long = "/static/img/" in path or "/static/models/" in path
        response.headers["Cache-Control"] = "public, max-age=86400" if long else "no-cache"
        return response


app.mount("/static", CachedStatic(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")
templates.env.globals.update(t=i18n.t, current_lang=i18n.current, js_strings=i18n.js_strings, LANGS=i18n.LANGS)

# ponytail: one GPU -> one analysis at a time; other users queue. Use a job queue/workers if it must scale.
_gpu = asyncio.Semaphore(1)
_hits: dict[str, deque] = defaultdict(deque)


# English versions of the user-facing error messages (the Indonesian text is the key and the default).
ERR_EN = {
    "Header Content-Length wajib ada.": "The Content-Length header is required.",
    "Ukuran file terlalu besar (maksimal 4 MB).": "The file is too large (4 MB at most).",
    f"Terlalu banyak permintaan. Maksimal {RATE_LIMIT} analisis per menit, coba lagi sebentar.": f"Too many requests. At most {RATE_LIMIT} analyses a minute; try again shortly.",
    "Data yang dikirim tidak lengkap atau formatnya salah.": "The data sent is incomplete or badly formatted.",
    "Tidak ditemukan.": "Not found.",
    "Terjadi kesalahan di server. Silakan coba lagi.": "Something went wrong on the server. Please try again.",
    "Bahan aktif tidak dikenal.": "Unknown active ingredient.",
    "Kategori tidak dikenal.": "Unknown category.",
    "Kuesioner wajib diisi.": "Please fill in the questionnaire.",
    "Jawaban kuesioner tidak valid. Periksa kembali isian Anda.": "Invalid questionnaire answers. Please check them again.",
    "Data landmark wajah tidak valid (bukan JSON).": "Invalid face landmark data (not JSON).",
    f"Data landmark wajah tidak valid (harus {N_LANDMARKS} titik [x, y] ternormalisasi).": f"Invalid face landmark data (must be {N_LANDMARKS} normalized [x, y] points).",
    "Data segmentasi wajah tidak valid.": "Invalid face segmentation data.",
    "Format file tidak didukung. Gunakan JPG, PNG, atau WEBP.": "Unsupported file format. Use JPG, PNG or WEBP.",
    "File gambar kosong.": "The image file is empty.",
    "Resolusi gambar terlalu besar.": "The image resolution is too large.",
    "File tidak dapat dibaca sebagai gambar. Pastikan file tidak rusak.": "The file can't be read as an image. Make sure it isn't damaged.",
    f"Resolusi gambar terlalu kecil (sisi terpendek minimal {MIN_SIDE} px).": f"The image resolution is too small (the short side must be at least {MIN_SIDE} px).",
    "Foto wajah wajib dikirim.": "Please send a face photo.",
}


def msg_(text: str) -> str:
    return ERR_EN.get(text, text) if i18n.current() == "en" else text


def error(status: int, msg: str) -> HTTPException:
    return HTTPException(status_code=status, detail=msg_(msg))


# ---------------------------------------------------------------- hardening

# Starlette runs the LAST registered middleware first: security_headers -> language -> limit_body -> routes.

def _https(request: Request) -> bool:
    return request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").split(",")[0].strip() == "https"




def rate_limited(request: Request) -> bool:
    """Sliding window of RATE_LIMIT analyses per RATE_WINDOW seconds per client IP."""
    now = time.monotonic()
    if len(_hits) > 10_000:  # ponytail: O(n) sweep of idle IPs when the table grows; in-memory, per instance
        for k in [k for k, v in _hits.items() if not v or now - v[-1] > RATE_WINDOW]:
            del _hits[k]
    q = _hits[client_ip(request)]
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        return True
    q.append(now)
    return False


@app.middleware("http")
async def limit_body(request: Request, call_next):
    """Rate limit and size check for /api/analyze before the multipart body is read."""
    if request.method == "POST" and request.url.path == "/api/analyze":
        if rate_limited(request):
            return JSONResponse({"detail": msg_(f"Terlalu banyak permintaan. Maksimal {RATE_LIMIT} analisis per menit, coba lagi sebentar.")}, status_code=429)
        size = request.headers.get("content-length")
        if size is None:
            return JSONResponse({"detail": msg_("Header Content-Length wajib ada.")}, status_code=411)
        if not size.isdigit():
            return JSONResponse({"detail": msg_("Data yang dikirim tidak lengkap atau formatnya salah.")}, status_code=400)
        if int(size) > MAX_BODY_BYTES:
            return JSONResponse({"detail": msg_("Ukuran file terlalu besar (maksimal 4 MB).")}, status_code=413)
    return await call_next(request)


@app.middleware("http")
async def language(request: Request, call_next):
    """Pick the page language (?lang= then cookie); remember an explicit choice for a year."""
    q = request.query_params.get("lang")
    token = i18n.set_lang(i18n.pick(q, request.cookies.get("lang")))
    try:
        response = await call_next(request)
    finally:
        i18n.reset(token)
    if q in i18n.LANGS:
        response.set_cookie("lang", q, max_age=365 * 24 * 3600, samesite="lax", httponly=True, secure=_https(request))
    return response


# sha256 of each inline onerror="..." handler in the templates (CSP 'unsafe-hashes'). A new or edited handler
# needs its hash here; tests/test_security.py renders every page and fails with the missing hash.
HANDLER_HASHES = (
    "sha256-R3Wbxdtak37dNZgxWtijv3BQ0N4zWNFdCZ8OMKOGpyo=",  # this.onerror=null;this.src='/static/img/konsep/duo.webp'
    "sha256-+OAJ7JmW2Ig8iJM44y2ZaZMJLqCeRZulzCNDG20weuE=",  # ... langkah-2.webp
    "sha256-5Tk/S04ahxd+YTiqXxkJd2CI/VBJbE44kNmul1rsaQg=",  # ... maskot-cewe.webp
    "sha256-bBMNQcW6KURbnQTrtoSN1UBW3/4YL/To4LpTBaTRvlQ=",  # ... maskot-cowo.webp
    "sha256-9f8ZK5epjuMsYtXFjPqrgJI0L4QOAUYmJdHtT+RSH/c=",  # this.remove()
    "sha256-oHjI+TpJdEdtrSxGQqHv8miQMyS0RygkZ4kLhGVA3Rw=",  # this.replaceWith('!')
    "sha256-CSMM3QwOYsLqe373y7DsCByREQMOA8knOAz1V079OYk=",  # this.src='/static/img/konsep/error.webp'
    "sha256-pwQduWxX3Cm7lLbQmAos7n73RLP4QrsCDFejmsBdZ78=",  # this.style.display='none'
)
# MediaPipe (app/static/js/face.js): JS + WASM from jsDelivr, model fallback from storage.googleapis.com.
CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' https://cdn.jsdelivr.net 'wasm-unsafe-eval' 'unsafe-hashes' " + " ".join(f"'{h}'" for h in HANDLER_HASHES),
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' data: blob: https:",
    "connect-src 'self' https://cdn.jsdelivr.net https://storage.googleapis.com",
    "worker-src 'self' blob:",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "object-src 'none'",
])
SECURITY_HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(self), microphone=(), geolocation=()",
}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    if _https(request):
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.exception_handler(RequestValidationError)
async def on_validation(request: Request, exc: RequestValidationError):
    return JSONResponse({"detail": msg_("Data yang dikirim tidak lengkap atau formatnya salah.")}, status_code=422)


@app.exception_handler(404)
async def not_found_page(request: Request, exc):
    """A friendly page for browsers; JSON for the API and static files."""
    if request.url.path.startswith(("/api/", "/static/")):
        return JSONResponse({"detail": msg_("Tidak ditemukan.")}, status_code=404)
    return templates.TemplateResponse(request, "404.html", {"fake": service.fake_mode()}, status_code=404)


@app.exception_handler(Exception)
async def on_error(request: Request, exc: Exception):
    log.exception("Unhandled error on %s", request.url.path)
    return JSONResponse({"detail": msg_("Terjadi kesalahan di server. Silakan coba lagi.")}, status_code=500)


# ---------------------------------------------------------------- pages

@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {"fake": service.fake_mode()})


@app.get("/analisis")
def analisis(request: Request):
    en = i18n.current() == "en"
    return templates.TemplateResponse(request, "analisis.html", {
        "fake": service.fake_mode(), "acne_types": ACNE_TYPE_EN if en else ACNE_TYPE_ID, "zones": ZONE_EN if en else ZONE_ID,
    })


def _page(name: str, request: Request, **ctx):
    return templates.TemplateResponse(request, name, {"fake": service.fake_mode(), **ctx})


@app.get("/skincare")
def skincare(request: Request):
    lang = i18n.current()
    return _page("skincare.html", request, actives=[(i, catalog.short_name(i, lang)) for i in catalog.ACTIVES])


def _localized(node, lang: str):
    """In English, every `<field>_en` value in the knowledge base replaces `<field>` (a dict, e.g. sources_en, is
    merged over it), so Indonesian stays the fallback for anything not translated."""
    if isinstance(node, list):
        return [_localized(x, lang) for x in node]
    if not isinstance(node, dict):
        return node
    out = {k: _localized(v, lang) for k, v in node.items() if not k.endswith("_en")}
    if lang == "en":
        for k, v in node.items():
            if k.endswith("_en") and v:
                base = out.get(k[:-3])
                out[k[:-3]] = {**base, **v} if isinstance(base, dict) and isinstance(v, dict) else _localized(v, lang)
    return out


@app.get("/bahan-aktif")
def bahan_aktif(request: Request):
    kb = json.loads((BASE / "recommend" / "ingredient_rules.json").read_text(encoding="utf-8"))
    return _page("bahan.html", request, kb=_localized(kb, i18n.current()), conclusions=service.CONCLUSIONS)


@app.get("/konsultasi")
def konsultasi(request: Request):
    return _page("konsultasi.html", request)


@app.get("/tentang")
def tentang(request: Request):
    return _page("tentang.html", request)


@app.get("/api/health")
def health():
    return {"status": "ok", "fake": service.fake_mode()}


# ---------------------------------------------------------------- API

PRODUCTS_CACHE = "public, s-maxage=300, stale-while-revalidate=600"  # catalogue changes rarely; CDN caches per URL


def _cache_products(request: Request, response: Response) -> None:
    """The language can come from a cookie, which a CDN keying on the URL would not see: share a cached copy only
    when ?lang= is in the URL (the catalogue JS always sends it); a cookie-only request is not shared."""
    response.headers["Vary"] = "Cookie"
    response.headers["Cache-Control"] = PRODUCTS_CACHE if request.query_params.get("lang") in i18n.LANGS else "private, no-cache"


@app.get("/api/products")
def api_products(request: Request, response: Response, q: str = Query("", max_length=100), category: str = "", ingredient: str = "",
                 no_fragrance: bool = False, no_alcohol: bool = False, official_only: bool = False,
                 page: int = Query(1, ge=1, le=10_000), per_page: int = Query(24, ge=1, le=48),
                 sort: Literal["relevance", "az"] = "relevance"):
    """Skincare catalogue: search + filters + paging over the buyable products (see app/recommend/catalog.py).
    Ingredient labels follow the request language (?lang= or cookie); product data stays as-is."""
    if ingredient and ingredient not in recommender.load_rules()["ingredients"]:
        raise error(422, "Bahan aktif tidak dikenal.")
    if category and category not in recommender.CATEGORIES:
        raise error(422, "Kategori tidak dikenal.")
    _cache_products(request, response)
    return catalog.search(q.strip(), category, ingredient, no_fragrance, no_alcohol, official_only, page, per_page,
                          sort, i18n.current())


@app.get("/api/products/{product_id}")
def api_product(product_id: str, request: Request, response: Response):
    """One product for the detail dialog: INCI list, matched actives + cautions from the rules, BPOM/halal marks."""
    d = catalog.detail(product_id, i18n.current())
    if d is None:
        raise error(404, "Tidak ditemukan.")
    _cache_products(request, response)
    return d


def get_analyzer() -> Callable[..., AnalysisResponse]:
    return service.analyze


def parse_questionnaire(raw: str | None) -> Questionnaire:
    if not raw:
        raise error(422, "Kuesioner wajib diisi.")
    try:
        return Questionnaire.model_validate_json(raw)
    except ValidationError:
        raise error(422, "Jawaban kuesioner tidak valid. Periksa kembali isian Anda.")


def parse_landmarks(raw: str | None) -> list[list[float]] | None:
    if not raw:
        return None
    try:
        pts = json.loads(raw)
    except ValueError:
        raise error(422, "Data landmark wajah tidak valid (bukan JSON).")
    ok = (isinstance(pts, list) and len(pts) == N_LANDMARKS and all(
        isinstance(p, list) and len(p) >= 2
        and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and -0.5 <= v <= 1.5
                for v in p[:2])
        for p in pts))
    if not ok:
        raise error(422, f"Data landmark wajah tidak valid (harus {N_LANDMARKS} titik [x, y] ternormalisasi).")
    return [[float(p[0]), float(p[1])] for p in pts]


def parse_segmentation(data: bytes | None, image_size: tuple[int, int]):
    """Optional PNG category mask (pixel = class 0..5) of the same photo -> numpy uint8 array."""
    import numpy as np
    if not data:
        return None
    bad = error(422, "Data segmentasi wajah tidak valid.")
    try:
        m = Image.open(io.BytesIO(data))
        if m.format != "PNG" or max(m.size) > SEG_MAX_SIDE:
            raise bad
        a = np.asarray(m.convert("L"))
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise bad
    W, H = image_size
    if a.max() >= SEG_CLASSES or abs(a.shape[1] / a.shape[0] - W / H) > 0.03 * W / H:
        raise bad
    return a


def prepare_image(data: bytes, content_type: str | None) -> bytes:
    """Validate the upload and return EXIF-corrected RGB JPEG bytes."""
    if content_type not in ALLOWED_TYPES:
        raise error(415, "Format file tidak didukung. Gunakan JPG, PNG, atau WEBP.")
    if len(data) > MAX_IMAGE_BYTES:
        raise error(413, "Ukuran file terlalu besar (maksimal 4 MB).")
    if not data:
        raise error(400, "File gambar kosong.")
    try:
        img = Image.open(io.BytesIO(data))
        fmt = img.format
        if img.width * img.height > MAX_PIXELS:  # header only so far: reject before decoding the pixels
            raise error(400, "Resolusi gambar terlalu besar.")
        if fmt in ("JPEG", "MPO"):
            img.draft("RGB", (2048, 2048))      # decode JPEGs at 1/2, 1/4... scale when they are much larger
        img = ImageOps.exif_transpose(img)
        img.load()
    except Image.DecompressionBombError:
        raise error(400, "Resolusi gambar terlalu besar.")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise error(400, "File tidak dapat dibaca sebagai gambar. Pastikan file tidak rusak.")
    if fmt not in {*ALLOWED_TYPES.values(), "MPO"}:  # MPO = multi-picture JPEG from some cameras
        raise error(415, "Format file tidak didukung. Gunakan JPG, PNG, atau WEBP.")
    if min(img.size) < MIN_SIDE:
        raise error(400, f"Resolusi gambar terlalu kecil (sisi terpendek minimal {MIN_SIDE} px).")
    out = io.BytesIO()
    img.convert("RGB").save(out, "JPEG", quality=92)
    return out.getvalue()


@app.post("/api/analyze", response_model=AnalysisResponse)  # rate limit + size: limit_body middleware
async def api_analyze(
    image: UploadFile | None = File(None),
    questionnaire: str | None = Form(None),
    landmarks: str | None = Form(None),
    segmentation: UploadFile | None = File(None),
    lang: str = Form(i18n.DEFAULT),
    analyzer: Callable[..., AnalysisResponse] = Depends(get_analyzer),
):
    if image is None:
        raise error(400, "Foto wajah wajib dikirim.")
    q = parse_questionnaire(questionnaire)
    pts = parse_landmarks(landmarks)
    # Pillow decoding is CPU work: off the event loop.
    jpeg = await run_in_threadpool(prepare_image, await image.read(MAX_IMAGE_BYTES + 1), image.content_type)
    seg = await run_in_threadpool(parse_segmentation, await segmentation.read(MAX_IMAGE_BYTES) if segmentation else None,
                                  Image.open(io.BytesIO(jpeg)).size)
    def run() -> AnalysisResponse:
        # Output language of the AI modules (they read i18n.current()); set inside the worker thread.
        token = i18n.set_lang(lang)
        try:
            return analyzer(jpeg, pts, q, seg)
        finally:
            i18n.reset(token)

    async with _gpu:
        return await run_in_threadpool(run)
