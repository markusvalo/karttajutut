"""Kävijälaskuri (ADR 0002): mukana sivustolla, versio kiinnitetty ja rajattu julkaistuun sivustoon (ei verkkoa)."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

import yaml

JUURI = Path(__file__).resolve().parents[1]


def test_laskuri_on_kaikilla_sivuilla_ja_vain_julkaistulla_sivustolla() -> None:
    quarto = yaml.safe_load((JUURI / "_quarto.yml").read_text(encoding="utf-8"))
    assert quarto["format"]["html"]["include-in-header"] == "analytiikka.html"
    laskuri = (JUURI / "analytiikka.html").read_text(encoding="utf-8")
    isanta = urlparse(quarto["website"]["site-url"]).hostname
    assert f'location.hostname === "{isanta}"' in laskuri


def test_laskurin_versio_on_kiinnitetty_tiivisteella() -> None:
    laskuri = (JUURI / "analytiikka.html").read_text(encoding="utf-8")
    assert re.search(r"/count\.v\d+\.js", laskuri)
    assert re.search(r'integrity = "sha384-[A-Za-z0-9+/]{64}"', laskuri)
