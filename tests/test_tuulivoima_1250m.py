"""Juttu tuulivoima_1250m: asetukset, kaavamerkintöjen poiminta, CQL ja moduulikäynnistys (ei verkkoa)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import box

from analyysit.tuulivoima_1250m import JUURI, asetukset, hae, polut


def test_asetukset_ja_lahteet_rekisterissa() -> None:
    from paikka import lahteet

    a = asetukset()
    rekisteri = lahteet.lataa_rekisteri(JUURI / "config" / "lahteet.yaml")
    viitatut = [a["rakennukset"]["lahde"], a["hankkeet"]["lahde"], *a["maa_ala"].values(), *a["tuulivoima_alueet"]]
    assert set(viitatut) <= set(rekisteri)
    assert a["epsg"] == 3067 and a["etaisyys_m"] == 1250
    assert polut(a)["julkaisu"].joinpath("index.qmd").exists()


@pytest.mark.parametrize(
    ("sarakkeet", "nimi"),
    [
        (
            {"kaavaMerkL": "kaavaMerkL", "kohteenNimi": "kohteenNimi", "kaavanNimi": "kaavanNimi", "kuvaus": "kuvaus"},
            "kohteenNimi",
        ),
        ({"kaavaMerkL": "kaavaMerkL", "kohteenNimi": "Kohde", "kaavanNimi": "Kaava", "kuvaus": "Kuvaus"}, "Kohde"),
    ],
)
def test_tuulivoima_alueet_eri_liittojen_kentilla(sarakkeet: dict, nimi: str) -> None:
    gdf = gpd.GeoDataFrame(
        {
            sarakkeet["kaavaMerkL"]: ["tv", "TV", "tv-1", "ma", "tv"],
            sarakkeet["kohteenNimi"]: ["A", "B", "C", "D", "E"],
            sarakkeet["kaavanNimi"]: ["k"] * 5,
            sarakkeet["kuvaus"]: ["", "", "", "", "Selvitysalue sijaitsee ..."],
        },
        geometry=[box(0, 0, 1, 1)] * 5,
        crs=3067,
    )
    tv = hae.tuulivoima_alueet(gdf, "Testimaa")
    assert tv["nimi"].tolist() == ["A", "B", "C"]
    assert (tv["maakunta"] == "Testimaa").all() and tv.crs.to_epsg() == 3067


def test_cql_kahdentaa_heittomerkit() -> None:
    assert hae.cql_lista("k", ["a", "b'c"]) == "k IN ('a','b''c')"


def test_tulokset_ja_kuvat_julkaisussa() -> None:
    p = polut(asetukset())
    t = json.loads((p["julkaisu"] / "tulokset.json").read_text(encoding="utf-8"))
    assert 0 < t["B"]["vapaa_pct"] < t["A"]["vapaa_pct"] < 100
    for kuva in ("nostokuva", "kartta", "maakunnittain", "ita-uusimaa"):
        assert (p["kuvat"] / f"{kuva}.png").exists()


@pytest.mark.parametrize("vaihe", ["hae", "laske", "kuvat"])
def test_vaiheet_tuotavissa_moduuleina(vaihe: str) -> None:
    ymparisto = {**os.environ, "PYTHONPATH": os.pathsep.join([str(JUURI / "src"), str(JUURI)])}
    tulos = subprocess.run(
        [sys.executable, "-c", f"import analyysit.tuulivoima_1250m.{vaihe} as m; assert callable(m.aja)"],
        cwd=JUURI,
        env=ymparisto,
        capture_output=True,
        text=True,
        check=False,
    )
    assert tulos.returncode == 0, tulos.stderr


def test_jutulla_on_pakolliset_osiot() -> None:
    teksti = (polut(asetukset())["julkaisu"] / "index.qmd").read_text(encoding="utf-8")
    for osio in ("## Mitä tämä ei kerro", "## Miten laskin", "## Lähteet"):
        assert osio in teksti
    assert teksti.count("fig-alt=") >= 4


def test_yhteinen_juuri() -> None:
    assert (JUURI / "_quarto.yml").exists() and isinstance(JUURI, Path)


def test_somekortti() -> None:
    import yaml
    from PIL import Image

    p = polut(asetukset())
    teksti = (p["julkaisu"] / "index.qmd").read_text(encoding="utf-8")
    meta = yaml.safe_load(teksti.split("---")[1])
    assert len(meta["open-graph"]["title"]) <= 70
    assert len(meta["description"]) <= 160
    assert meta["open-graph"]["image"] == meta["twitter-card"]["image"] == "kuvat/jakokuva.png"
    assert Image.open(p["julkaisu"] / meta["open-graph"]["image"]).size == (1200, 630)
    assert Image.open(p["julkaisu"] / meta["image"]).size == (1920, 1080)
