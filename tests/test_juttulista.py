"""Juttusivun reunan lista muista jutuista: asetukset, mallipohja ja kampanjatunniste sopivat yhteen (ei verkkoa)."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

JUURI = Path(__file__).resolve().parents[1]
ASETUKSET = yaml.safe_load((JUURI / "posts" / "_metadata.yml").read_text(encoding="utf-8"))
MALLI = (JUURI / "posts" / ASETUKSET["listing"]["template"]).read_text(encoding="utf-8")


def test_lista_on_sivupalkissa() -> None:
    assert f"{{#{ASETUKSET['listing']['id']}}}" in ASETUKSET["margin-footer"]


def test_mallipohja_saa_kuukauden_ja_nimeaa_sen() -> None:
    assert ASETUKSET["listing"]["date-format"] == "YYYY-MM"
    assert len(re.findall(r'"\w+kuu"', MALLI)) == 12


def test_osoiterivilta_poistetaan_sama_tunniste_kuin_linkissa() -> None:
    tunniste = re.search(r"\?utm_campaign=(\w+)", MALLI)
    assert tunniste
    laskuri = (JUURI / "analytiikka.html").read_text(encoding="utf-8")
    assert f'get("utm_campaign") === "{tunniste[1]}"' in laskuri
