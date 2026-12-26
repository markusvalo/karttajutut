"""Juttu antipodit: geoidin interpolointi, ECEF, vastapiste, tulokset ja juttu (ei verkkoa)."""

from __future__ import annotations

import base64
import json
import re

import numpy as np
import pytest
import yaml
from PIL import Image

from analyysit.antipodit import JUURI, asetukset, hae, kuvat, laske, polut

INFOGRAFIIKAT = ["antipodit_neiva_palembang.png", "antipodit_taulukko.png", "antipodit_geodeettinen_tarkistus.png"]


def tasainen(korkeus: float) -> np.ndarray:
    return np.full((laske.RIVIT, laske.SARAKKEET), korkeus)


def test_lahteet_rekisterissa() -> None:
    from paikka import lahteet

    a = asetukset()
    rekisteri = lahteet.lataa_rekisteri(JUURI / "config" / "lahteet.yaml")
    assert rekisteri[a["geoidi"]].epsg == rekisteri[a["satelliittikuva"]].epsg == a["epsg"] == 4326
    assert "ODbL" in rekisteri["osm_karttatiilet"].lisenssi


def test_lue_geoidi(tmp_path) -> None:
    arvot = np.arange(laske.RIVIT * laske.SARAKKEET) % 1000 - 500
    tiedosto = tmp_path / "g.js"
    tiedosto.write_text(f'var data = "{base64.b64encode(arvot.astype(">i2").tobytes()).decode()}";', encoding="utf-8")
    assert laske.lue_geoidi(tiedosto)[0, :2].tolist() == [-5.0, -4.99]


def test_geoidikorkeus_interpoloi_ja_jatkuu_nollameridiaanin_yli() -> None:
    hila = tasainen(0)
    hila[360, 0] = 8  # 0° N, 0° E
    assert laske.geoidikorkeus(hila, 0, 0) == 8
    assert laske.geoidikorkeus(hila, -0.125, 0) == laske.geoidikorkeus(hila, 0.125, 0) == 4
    assert laske.geoidikorkeus(hila, 0, -90) == 0


def test_ecef_vastaa_pyprojia() -> None:
    from pyproj import Transformer

    muunnos = Transformer.from_crs(4979, 4978, always_xy=True)
    oma = laske.ecef(-75.289361, 2.923335, 18.519, asetukset()["ellipsoidi"])
    assert oma == pytest.approx(muunnos.transform(-75.289361, 2.923335, 18.519), abs=1e-6)


def test_symmetrinen_pinta_antaa_peilikuvan() -> None:
    t = laske.laske(asetukset(), tasainen(10))
    assert t["palembang"]["lat"] == -t["neiva"]["lat"] and t["siirtyma_geoidi_mm"] == 0


def test_tulokset_vastaavat_infografiikoita() -> None:
    t = json.loads((polut(asetukset())["julkaisu"] / "tulokset.json").read_text(encoding="utf-8"))
    n, p = t["neiva"], t["palembang"]
    assert (n["geoidi_m"], p["geoidi_m"]) == (18.519, 14.195)
    assert (p["lat"], p["lon"]) == (-2.923335013, 104.710639)
    assert n["ecef_m"] == [1617559.550, -6161109.136, 323109.179]
    assert p["ecef_m"] == [-1617558.454, 6161104.959, -323108.960]
    assert (n["etaisyys_keskipisteesta_m"], p["etaisyys_keskipisteesta_m"]) == (6378100.362, 6378096.037)
    assert (t["janne_m"], t["kulma_astetta"]) == (12756196.4, 180)
    assert (t["siirtyma_geoidi_mm"], t["siirtyma_maanpinta_mm"]) == (-1.48, -150.1)


def test_katselusuunta_on_kohtisuorassa_akselia_vastaan() -> None:
    a = asetukset()
    m = kuvat.kanta(**a["katselu"])
    assert m @ m.T == pytest.approx(np.eye(3))
    x, _, z = kuvat.projisoi(a["piste"]["lon"], a["piste"]["lat"], m)
    assert x < 0 and z == pytest.approx(0, abs=0.01)  # Neiva pallon vasemmassa reunassa


def test_juttu_ja_somekortti() -> None:
    p = polut(asetukset())
    teksti = (p["julkaisu"] / "index.qmd").read_text(encoding="utf-8")
    for osio in ("## Mitä tämä ei kerro", "## Miten laskin", "## Lähteet"):
        assert osio in teksti
    assert re.findall(r"\]\(kuvat/([\w-]+\.png)\)", teksti) == INFOGRAFIIKAT
    assert teksti.count("fig-alt=") == 3
    for vaadittu in ("© OpenStreetMap-tekijät", "NASA Blue Marble", "NGA EGM96", "SRTM 30 m", "3 500-kertaiseksi"):
        assert vaadittu in teksti
    assert "tekoälyllä" in teksti and "kuvitteellisia" in teksti
    meta = yaml.safe_load(teksti.split("---")[1])
    assert len(meta["open-graph"]["title"]) <= 70 and len(meta["description"]) <= 160
    assert Image.open(p["julkaisu"] / meta["open-graph"]["image"]).size == (1200, 630)
    assert Image.open(p["julkaisu"] / meta["image"]).size == (1920, 1080)


@pytest.mark.parametrize("vaihe", [hae, laske, kuvat])
def test_vaiheilla_on_aja(vaihe) -> None:
    assert callable(vaihe.aja)
