"""Juttu vantaanjoki: ruutujen harvennus, reitti, meren yhteys, muinaispinta, tulokset ja juttu (ei verkkoa)."""

from __future__ import annotations

import json
import re

import geopandas as gpd
import numpy as np
import pytest
import yaml
from matplotlib.colors import to_rgb
from PIL import Image
from shapely.geometry import LineString, box

from analyysit.vantaanjoki import JUURI, asetukset, hae, kuvat, laske, maasto, pinnat, polut


def test_asetukset_ja_lahde_rekisterissa() -> None:
    from paikka import lahteet

    a = asetukset()
    rekisteri = lahteet.lataa_rekisteri(JUURI / "config" / "lahteet.yaml")
    lahde = rekisteri[a["lahde"]]
    assert rekisteri[a["ilmakuva"]["lahde"]].lisenssi == "CC BY 4.0"
    assert lahde.epsg == a["epsg"] == 3067 and lahde.lisenssi == "CC BY 4.0"
    minx, miny, maxx, maxy = a["rajat"]
    assert len(a["lehdet"]) * 6000**2 == (maxx - minx) * (maxy - miny)
    assert [v["vuotta"] for v in a["vaiheet"]] == sorted((v["vuotta"] for v in a["vaiheet"]), reverse=True)


def test_harvenna() -> None:
    ka, mi = hae.harvenna(np.arange(16, dtype=float).reshape(4, 4), 2)
    assert ka.tolist() == [[2.5, 4.5], [10.5, 12.5]] and mi.tolist() == [[0, 2], [8, 10]]


def test_puuttuva_lehti(tmp_path) -> None:
    with pytest.raises(FileNotFoundError, match="L4133D"):
        hae.kopioi(["L4133D"], tmp_path, tmp_path / "raw")


def test_reitti_seuraa_uomaa() -> None:
    z = np.full((40, 40), 10.0)
    z[5, 5:31] = z[5:36, 30] = 1.0  # kulmikas uoma
    m = laske.Maasto(z, z, 0, 400, 10)
    reitti = m.reitti((5, 5), lambda u: u == (35, 30))
    assert reitti[0] == (5, 5) and reitti[-1] == (35, 30)
    assert np.mean([z[u] == 1.0 for u in reitti]) > 0.95
    assert m.solu(*m.piste((7, 9))) == (7, 9)


def test_vedenpinta_laskee_alavirtaan() -> None:
    z = np.linspace(20, 5, 200) + np.random.default_rng(1).normal(0, 0.3, 200)
    assert (np.diff(laske.vedenpinta(z)) <= 0).all()


def test_pinta_kynnyksella() -> None:
    assert laske.pinta_kynnyksella(21, 0, 60) == 21
    assert 21.2 < laske.pinta_kynnyksella(21, 12, 60) < 21.3


def test_pehmennys_sailyttaa_paat_ja_sijainnin() -> None:
    porras = np.repeat(np.arange(0, 1000, 10.0), 2)
    xy = np.c_[porras[1:], porras[:-1]]
    silea = pinnat.pehmenna(xy)
    assert silea[0].tolist() == xy[0].tolist() and silea[-1].tolist() == xy[-1].tolist()
    assert np.abs(silea[:, 0] - silea[:, 1])[20:-20].max() < 10


def test_tarkka_ranta_poistaa_penkereen_ja_lammikon() -> None:
    z = np.full((200, 200), 30.0)
    z[:, 20:120] = 10
    z[100:110, 20:120] = 25  # 40 m leveä penger meren poikki
    z[20:25, 150:155] = 10  # irrallinen lammikko
    sarja = z < 18
    m = laske.tarkka_ranta(z, 18, sarja, 4, 80, 60)
    assert m[105, 70] and not m[22, 152] and not m[50, 180]


def test_meri_vaatii_yhteyden() -> None:
    pinta = np.array([[0, 9, 0], [0, 9, 0], [0, 9, 0]])
    siemen = np.zeros((3, 3), bool)
    siemen[0, 0] = True
    assert laske.meri(pinta, 5, siemen).tolist() == [[True, False, False]] * 3
    assert laske.meri(pinta, 9, siemen).all()


def test_muinaispinta_poistaa_penkereen_ja_tayttaa_uoman() -> None:
    z = np.full((60, 60), 10.0)
    z[:, 20] = 15.0  # penger
    z[:, 40] = 2.0  # myöhemmin uurtunut uoma
    m = laske.Maasto(z, z, 0, 600, 10)
    pinta = laske.muinaispinta(m, np.array([m.piste((0, 0))]), 50, 90)
    assert pinta[30, 20] == 10 and pinta[30, 40] == 10


def test_maastoverkko_sailyttaa_ilmansuunnat_ja_mittasuhteet() -> None:
    korkeus = np.array([[0.0, 0, 4], [0, 0, 0]])  # koillisnurkka koholla, 3 × 2 ruutua
    karjet, nelikulmiot = maasto.verkko(korkeus, 2, 3)
    huippu = karjet[karjet[:, 2].argmax()]
    assert huippu[0] == karjet[:, 0].max() and huippu[1] == karjet[:, 1].max()
    assert huippu[2] == pytest.approx(4 * 3 / 6)  # leveys 6 m = 1, liioittelu 3
    a, b, c = karjet[nelikulmiot[0][:3]]
    assert np.cross(b - a, c - b)[2] > 0  # pinta ylöspäin


def test_lineaarinen_vari() -> None:
    assert maasto.lineaarinen(np.array([0, 0.5, 1])) == pytest.approx([0, 0.2140, 1], abs=1e-3)


def test_vaihe_tasoittaa_meren_ja_varittaa_joen() -> None:
    rajat = (0, 0, 6000, 6000)
    meret = gpd.GeoDataFrame(
        {"vuotta_sitten": [3000], "taso_m": [9], "tulkinta": ["ensisijainen"]}, geometry=[box(0, 0, 6000, 2000)]
    )
    nimet = ["Vantaanjoki", "Vanha uoma"]
    viivat = [LineString([(3000, 6000), (3000, 4000)]), LineString([(3000, 4000), (3000, 2000)])]
    joet = gpd.GeoDataFrame({"vuotta_sitten": [3000, 3000], "nimi": nimet}, geometry=viivat)
    korkeus, vari = pinnat.vaihe(np.full((300, 300), 5.0), rajat, meret, joet, 3000)
    assert korkeus[250, 50] == 9 and korkeus[50, 50] == 5
    for solu, savy in (((250, 50), pinnat.MERI), ((50, 150), pinnat.JOKI), ((50, 25), pinnat.MAA)):
        assert vari[solu] == pytest.approx(to_rgb(savy), abs=0.05)


def test_tulokset() -> None:
    t = json.loads((polut(asetukset())["julkaisu"] / "tulokset.json").read_text(encoding="utf-8"))
    assert t["joki_mutkassa_m"] < t["matajoki_alku_m"] < t["kynnys_m"] < t["vanha_joenpinta_m"] < t["ajorata_m"]
    assert 2.5 < t["ajorata_joenpinnasta_m"] < 3  # jutussa: vajaat kolme metriä
    alat = [v["meri_km2"] for v in t["vaiheet"]]
    assert alat == sorted(alat, reverse=True) and alat[0] < t["ala_km2"]


def test_stromberginkoski_nakyy_kartoissa() -> None:
    a = asetukset()
    x, y = a["putous"]
    for minx, miny, maxx, maxy in (a["rajat"], a["ilmakuva_lahti"]["rajat"]):
        assert minx < x < maxx and miny < y < maxy
    minx, miny, maxx, maxy = a["ilmakuva_lahti"]["rajat"]
    leveys, korkeus = a["ilmakuva_lahti"]["koko_px"]
    assert (maxx - minx) / leveys == (maxy - miny) / korkeus  # ilmakuva ei veny


def test_juttu_ja_somekortti() -> None:
    p = polut(asetukset())
    teksti = (p["julkaisu"] / "index.qmd").read_text(encoding="utf-8")
    for osio in ("## Mitä tämä ei kerro", "## Miten laskin", "## Lähteet"):
        assert osio in teksti
    kuvaviitteet = re.findall(r"\]\((kuvat/[\w-]+\.(?:png|webp))\)", teksti)
    assert teksti.count("fig-alt=") == len(kuvaviitteet) == 6
    for kuva in kuvaviitteet[1:]:
        assert Image.open(p["julkaisu"] / kuva).width == 1600
    meta = yaml.safe_load(teksti.split("---")[1])
    assert len(meta["open-graph"]["title"]) <= 70 and len(meta["description"]) <= 160
    assert Image.open(p["julkaisu"] / meta["open-graph"]["image"]).size == (1200, 630)
    assert Image.open(p["julkaisu"] / meta["image"]).size == (1920, 1080)


@pytest.mark.parametrize("vaihe", [hae, laske, pinnat, maasto, kuvat])
def test_vaiheilla_on_aja(vaihe) -> None:
    assert callable(vaihe.aja)
