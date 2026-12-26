"""Juttu antipodit: geoidi, ECEF, vastapiste, pudotus, peilaus, kamera, tulokset ja juttu (ei verkkoa)."""

from __future__ import annotations

import base64
import json
import re

import geopandas as gpd
import numpy as np
import pytest
import yaml
from PIL import Image
from rasterio import Affine
from shapely.geometry import box

from analyysit.antipodit import JUURI, asetukset, etsi, hae, kuvat, laske, polut, rakennukset

MAA = {"koti": 622.0, "kirkko": 32.5}


def tasainen(korkeus: float) -> np.ndarray:
    return np.full((laske.RIVIT, laske.SARAKKEET), korkeus)


def julkaistut() -> dict:
    return json.loads((polut(asetukset())["julkaisu"] / "tulokset.json").read_text(encoding="utf-8"))


def test_lahteet_rekisterissa() -> None:
    from paikka import lahteet

    a = asetukset()
    rekisteri = lahteet.lataa_rekisteri(JUURI / "config" / "lahteet.yaml")
    tunnukset = {**a["lahteet"], **{f"etsi_{k}": v for k, v in a["etsinta"]["lahteet"].items()}}
    assert all(rekisteri[v].lisenssi and rekisteri[v].attribuutio for v in tunnukset.values())
    assert set(a["lahteet"]) == set(hae.TIEDOSTOT)
    assert rekisteri[a["lahteet"]["maa_koti"]].epsg == a["epsg_koti"]
    assert rekisteri[a["lahteet"]["pinta_kirkko"]].epsg == a["epsg_kirkko"]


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
    oma = laske.ecef(-5.175777, 36.906773, 672.1, asetukset()["ellipsoidi"])
    assert oma == pytest.approx(muunnos.transform(-5.175777, 36.906773, 672.1), abs=1e-6)


def test_samalla_korkeudella_vastapiste_on_peilikuva() -> None:
    a = asetukset() | {"kerros": {"koti": 1, "kirkko": 1}}
    t = laske.laske(a, tasainen(10), {"koti": 50, "kirkko": 50})
    assert t["kirkko"]["lat"] == -t["koti"]["lat"] and t["siirtyma_m"] == 0


def test_kerros_siirtaa_vastapistetta() -> None:
    """Luotisuora ei osoita keskipisteeseen: siirtymä ≈ kerroskorkeus × f · sin 2φ."""
    a = asetukset()
    t = laske.laske(a, tasainen(0), MAA)
    odotus = 3000 / a["ellipsoidi"]["f_kaanteinen"] * np.sin(2 * np.radians(a["piste"]["lat"]))
    assert t["siirtyma_kerrosta_kohti_mm"] == pytest.approx(odotus, rel=0.02)


def test_pudotus() -> None:
    assert laske.putoamisaika(4.905, 9.81) == pytest.approx(1)
    assert laske.painovoima(0, 0) == pytest.approx(9.7803253359)
    assert laske.painovoima(90, 0) == pytest.approx(9.8321849379)
    a = asetukset() | {"pituus_m": {"keittaja": 1.7, "faifekau": 1.7}}
    assert laske.pudotukset(a, {"koti": 0, "kirkko": 0})["ennakko_ms"] == 0


def test_peilaus_ja_leikkaus() -> None:
    koti = gpd.GeoDataFrame(geometry=[box(-5.001, 37.0, -5.0, 37.001)], crs=4326)
    kirkko = gpd.GeoDataFrame(geometry=[box(174.9995, -37.001, 175.0005, -37.0)], crs=4326)
    assert etsi.peilaa(kirkko).total_bounds == pytest.approx([-5.0005, 37.0, -4.9995, 37.001])
    i = etsi.leikkaukset(koti, kirkko, 25830)
    assert len(i) == 1
    assert i["yhteinen_m2"].sum() == pytest.approx(koti.to_crs(25830).area.sum() / 2, rel=0.01)
    with pytest.raises(ValueError, match="4326"):
        etsi.peilaa(kirkko.to_crs(2193))


def test_catastron_akselit_vaihdetaan(tmp_path) -> None:
    gml = (
        "<bu-ext2d:BuildingPart gml:id='x'>"
        "<gml:posList srsDimension='2'>36.9 -5.2 36.9 -5.1 37.0 -5.1 36.9 -5.2</gml:posList>"
        "<bu-ext2d:numberOfFloorsAboveGround>3</bu-ext2d:numberOfFloorsAboveGround></bu-ext2d:BuildingPart>"
    )
    tiedosto = tmp_path / "o.gml"
    tiedosto.write_text(gml, encoding="utf-8")
    osat = laske.catastro_osat(tiedosto)
    assert osat.total_bounds.tolist() == [-5.2, 36.9, -5.1, 37.0] and osat["kerroksia"].tolist() == [3]


def test_seinat_ja_kattoprofiili() -> None:
    pohja = box(-5, -10, 15, 10)
    assert laske.seinien_etaisyydet(pohja) == {"+u": 15, "+v": 10, "-u": 5, "-v": 10}
    assert laske.seinien_etaisyydet(pohja, 90)["+u"] == 10
    ndsm = np.tile(np.arange(40.0), (40, 1))  # korkeus kasvaa itään
    profiili = laske.kattoprofiili(ndsm, Affine(1, 0, -20, 0, -1, 20), pohja)
    assert profiili[0] == [-3.5, 16] and profiili[-1] == [13.5, 33]


def test_kamera_ja_pallo() -> None:
    n = rakennukset.NAKYMAT["koti"]
    m = rakennukset.kuvataso(n)
    assert m @ m.T == pytest.approx(np.eye(3)) and np.linalg.det(m) == pytest.approx(1)
    ala, yla = (rakennukset.pikseli((0, 0, z), n, 1920, 1340) for z in (0, 3))
    assert ala[0] == pytest.approx(yla[0]) and yla[1] < ala[1]  # pystysuora pysyy pystysuorana
    a = asetukset()["piste"]
    for suunta, odotus in (("ylos", [0, 1, 0]), ("vasen", [-1, 0, 0])):
        m = kuvat.kanta(a["lon"], a["lat"], suunta)
        assert np.linalg.det(m) == pytest.approx(1)  # ei peilikuvaa
        assert m @ kuvat.yksikko(a["lon"], a["lat"]) == pytest.approx(odotus, abs=1e-9)


def test_tulokset() -> None:
    a, t = asetukset(), julkaistut()
    assert (t["koti"]["lon"], t["koti"]["lat"]) == (a["piste"]["lon"], a["piste"]["lat"])
    assert t["rakennukset"]["kodin_kerroksia"] >= a["kerros"]["koti"]
    # Siirtymä mahtuu rakennukseen, ja pudottaja mahtuu katon alle.
    assert min(t["rakennukset"]["varaa_kotona_m"], t["rakennukset"]["varaa_kirkossa_m"]) > abs(t["siirtyma_m"])
    assert t["rakennukset"]["kirkon_katto_m"] > a["pituus_m"]["faifekau"] + 0.5
    v = t["vertailu"]
    assert v["navat_km"] < v["geoidilta_geoidille_km"] < v["neiva_palembang_km"] < v["paivantasaaja_km"]


def test_jutun_luvut_vastaavat_tuloksia() -> None:
    t = julkaistut()
    teksti = (polut(asetukset())["julkaisu"] / "index.qmd").read_text(encoding="utf-8")

    def f(v: float, d: int = 0) -> str:
        return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")

    for luku in (
        f"{f(t['janne_km'])} kilometriä",
        f"{f(t['janne_km'], 1)} kilometriä",
        f"**{f(t['parit']['pareja'])}**",
        f"**{f(-t['siirtyma_m'], 1)} metriä**",
        f"vain {f(-100 * t['siirtyma_geoidi_m'])} senttiä",
        f"{f(t['siirtyma_kerrosta_kohti_mm'], 1)} millimetriä",
        f"**{f(t['pudotus']['ennakko_ms'])} millisekuntia**",
        f"noin {f(t['viestin_viive_ms']['valokuitu_pintaa_pitkin'])} millisekunnissa",
        f"{f(t['viestin_viive_ms']['suoraan_lapi'], 1)} millisekuntia",
        f"{f(t['vertailu']['neiva_palembang_km'], 1)} km",
        f"{f(t['rakennukset']['yhteinen_ala_m2'])} neliömetriä",
        f"noin {f(t['rakennukset']['kirkon_katto_m'], 1)} metrin",
    ):
        assert luku in teksti, luku


def test_juttu_ja_somekortti() -> None:
    p = polut(asetukset())
    teksti = (p["julkaisu"] / "index.qmd").read_text(encoding="utf-8")
    for osio in ("## Mitä tämä ei kerro", "## Miten laskin", "## Lähteet", "Knoppi:"):
        assert osio in teksti
    kuvatiedostot = re.findall(r"\]\(kuvat/([\w-]+\.png)\)", teksti)
    assert kuvatiedostot == ["paakuva.png", "pohjat.png", "knoppi.png"] and teksti.count("fig-alt=") == 3
    for vaadittu in (
        "© OpenStreetMap-tekijät",
        "ODbL",
        "Dirección General del Catastro",
        "LINZ",
        "NGA EGM96",
        "kuvitteellisia",
    ):
        assert vaadittu in teksti
    meta = yaml.safe_load(teksti.split("---")[1])
    assert len(meta["open-graph"]["title"]) <= 70 and len(meta["description"]) <= 160
    assert Image.open(p["julkaisu"] / meta["open-graph"]["image"]).size == (1200, 630)
    assert Image.open(p["julkaisu"] / meta["image"]).size == (1920, 1080)
    assert Image.open(p["kuvat"] / "paakuva.png").width == Image.open(p["kuvat"] / "pohjat.png").width == 1600


@pytest.mark.parametrize("vaihe", [hae, etsi, laske, rakennukset, kuvat])
def test_vaiheilla_on_aja(vaihe) -> None:
    assert callable(vaihe.aja)
