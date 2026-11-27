"""Tiny i18n for the web pages: Indonesian (default) and English.

Strings live in app/locales/<lang>/*.json as flat {"key": "text"} maps (one file per page, merged).
Templates call t("nav.home"); JavaScript reads keys starting with "js." through window.t() (pastel.js).
The language comes from ?lang=en|id (then remembered in a cookie), else the cookie, else Indonesian.
Missing keys fall back to Indonesian, then to the key itself, so a page never breaks.
"""

import contextvars
import json
from pathlib import Path

LANGS = ("id", "en")
DEFAULT = "id"
DIR = Path(__file__).parent / "locales"
_lang: contextvars.ContextVar[str] = contextvars.ContextVar("lang", default=DEFAULT)
_cache: dict[str, tuple[float, dict]] = {}


def _table(lang: str) -> dict:
    files = sorted((DIR / lang).glob("*.json"))
    stamp = max((f.stat().st_mtime for f in files), default=0.0)
    hit = _cache.get(lang)
    if hit and hit[0] == stamp:
        return hit[1]
    table = {}
    for f in files:
        table.update(json.loads(f.read_text(encoding="utf-8")))
    _cache[lang] = (stamp, table)
    return table


def current() -> str:
    return _lang.get()


def set_lang(lang: str):
    return _lang.set(lang if lang in LANGS else DEFAULT)


def reset(token) -> None:
    _lang.reset(token)


def t(key: str, **kw) -> str:
    s = _table(current()).get(key) or _table(DEFAULT).get(key) or key
    return s.format(**kw) if kw else s


def js_strings() -> dict:
    out = {k: v for k, v in _table(DEFAULT).items() if k.startswith("js.")}
    out.update({k: v for k, v in _table(current()).items() if k.startswith("js.")})
    return out


def pick(query_lang: str | None, cookie_lang: str | None) -> str:
    for cand in (query_lang, cookie_lang):
        if cand in LANGS:
            return cand
    return DEFAULT
