import hashlib
from pathlib import Path
from tw import site

ROOT = Path(__file__).resolve().parent.parent
SHARED_PATH = ROOT / "shared" / "watch-privacy-shared-section.html"
EXPECTED_SHARED_SHA256 = "53ed3da8555d18ea0f6153fb1f8546fcf74399561517f2995045c2c502a0896b"


def test_shared_privacy_section_sha256():
    assert hashlib.sha256(SHARED_PATH.read_bytes()).hexdigest() == EXPECTED_SHARED_SHA256


def test_privacy_page_and_counter():
    shared_text = SHARED_PATH.read_text(encoding="utf-8")
    privacy = site.render_privacy(etenders_retrieved="2026-10-19")
    assert privacy.count(shared_text) == 1
    assert '<section id="about-this-site">' in privacy
    assert privacy.index(shared_text) < privacy.index('<section id="about-this-site">')
    assert "[legal wording unverified]" not in privacy
    for html, gc_path in (
        (privacy, "/tenderwatch/privacy/"),
        (site.render_registration_numbers(etenders_retrieved="2026-10-19"), "/tenderwatch/method/registration-numbers/"),
        (site.render_404(etenders_retrieved="2026-10-19"), "/tenderwatch/404/"),
    ):
        assert f'src="https://grokforum.goatcounter.com/count?p={gc_path}"' in html
        assert "goatcounter.com/counter" not in html
