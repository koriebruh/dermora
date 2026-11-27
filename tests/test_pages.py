import os

os.environ["ACNE_FAKE"] = "1"  # never load ML models in web tests

from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def page(path: str, lang: str = "id") -> str:
    client.cookies.clear()          # ?lang= sets a cookie; never let one test's language leak into the next
    r = client.get(path, params={"lang": lang})
    assert r.status_code == 200
    return r.text


def test_bahan_aktif_renders_every_ingredient_from_the_rules():
    html = page("/bahan-aktif")
    for text in ["Masalahmu apa?", "Jangan dicampur", "Bahan yang sering perlu dihindari", "Niacinamide",
                 "Salicylic Acid (BHA)", "/skincare?ingredient=benzoyl_peroxide", "Zaenglein AL"]:
        assert text in html, text
    assert html.count('class="pg-ing"') == 22
    # derived from the rules: K01 recommends salicylic acid, RQ05 removes tea tree for sensitive skin
    assert "Jerawat komedonal (non-inflamasi)" in html
    assert 'data-concern="RQ05"' in html


def test_tentang_renders_real_numbers():
    html = page("/tentang")
    for text in ["Universitas Pamulang", "Cara kerja", "YOLO11s", "EfficientNet-B0", "0,339", "0,648", "79,1",
                 "Academic use only", "AI generatif yang dipakai", "bukan diagnosis medis", "tidak disimpan",
                 "2.801", "ChatGPT", "DeepSeek", "Claude Code"]:
        assert text in html, text
    assert ">0.339<" not in html                     # Indonesian decimal comma in the visible text


def test_tentang_in_english_keeps_the_numbers():
    html = page("/tentang", "en")
    for text in ["How it works", "The numbers", "Generative AI we used", "not a medical diagnosis", "never stored",
                 "0.339", "0.648", "79.1", "2,801", "Academic use only", "ChatGPT", "DeepSeek", "Claude Code", '<html lang="en">']:
        assert text in html, text
    for text in ["Cara kerja", "Angka-angkanya", "Keterbatasan", ">0,339<", "Langkah 1"]:
        assert text not in html, text


def test_bahan_aktif_in_english():
    html = page("/bahan-aktif", "en")
    for text in ["bothering you?", "mix these!", "Ingredients often worth avoiding", "Good for",
                 "Comedonal acne (non-inflammatory)", "Find products with this ingredient", "Zaenglein AL"]:
        assert text in html, text
    assert html.count('class="pg-ing"') == 22
    for text in ["Masalahmu apa?", "Jangan dicampur", "Cocok untuk", "Jerawat komedonal", "Cari produk dengan bahan ini"]:
        assert text not in html, text


def test_skincare_page_both_languages():
    html = page("/skincare")
    for text in ["Rak skincare yang", "Bahan aktif", "Bebas pewangi", "Toko resmi saja", "Tabir surya", 'data-cat="Suncare"',
                 'value="niacinamide"', "Filter UV", 'id="sc-sheet"']:
        assert text in html, text
    html = page("/skincare", "en")
    for text in ["A skincare shelf that", "Active ingredient", "Fragrance-free", "Official stores only", "Sunscreens", "UV filters"]:
        assert text in html, text
    for text in ["Rak skincare", "Bebas pewangi", "Tabir surya", "Filter UV", "Semua bahan"]:
        assert text not in html, text

