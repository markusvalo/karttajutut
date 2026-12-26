"""Vaihe 2: vastapiste maapallon massakeskipisteen kautta. Aja: ``python -m analyysit.antipodit.laske``.

Piste muunnetaan ECEF-koordinaateiksi (origo massakeskipisteessä, metrit). Vastapiste on samalla suoralla origon
toisella puolella. Sen pituusaste on aina λ + 180°, ja leveysaste ratkaistaan iteroimalla, koska korkeus ellipsoidista
on eri. Samalla lasketaan leipien putoamisajat ja mitat Blender-malliin (data/processed/antipodit/malli.json).
"""

from __future__ import annotations

import base64
import json
import logging
import math
import re
import sys
from collections.abc import Callable
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
import shapely
from paikka import crs
from rasterio.features import geometry_mask
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon

from analyysit.antipodit import asetukset, polut
from analyysit.antipodit.hae import TIEDOSTOT, metrinen, profiili

logger = logging.getLogger(__name__)

VALO_KM_S = 299_792.458
KUITU_TAITEKERROIN = 1.47  # valokuidun tyypillinen taitekerroin
RIVIT, SARAKKEET = 721, 1440  # EGM96, 15 kaariminuutin hila: rivi 0 = 90° N, sarake 0 = 0° E


def lue_geoidi(polku: Path) -> np.ndarray:
    """Geoidin korkeus ellipsoidista metreinä. egm96-universal: base64, int16 (big-endian), senttimetrejä."""
    data = re.search(r'var data = "([A-Za-z0-9+/=]+)"', polku.read_text(encoding="utf-8"))
    if data is None:
        raise ValueError(f"{polku.name}: geoidihilaa ei löydy.")
    return np.frombuffer(base64.b64decode(data[1]), ">i2").reshape(RIVIT, SARAKKEET) / 100


def geoidikorkeus(hila: np.ndarray, lon: float, lat: float) -> float:
    """Bilineaarinen interpolointi hilasta."""
    r, s = (90 - lat) * 4, (lon % 360) * 4
    i, j = min(int(r), RIVIT - 2), int(s)
    dr, ds, k = r - i, s - j, (j + 1) % SARAKKEET
    yla = hila[i, j] * (1 - ds) + hila[i, k] * ds
    ala = hila[i + 1, j] * (1 - ds) + hila[i + 1, k] * ds
    return float(yla * (1 - dr) + ala * dr)


def ecef(lon: float, lat: float, h: float, ellipsoidi: dict) -> np.ndarray:
    """Maantieteelliset koordinaatit (asteet, korkeus ellipsoidista) → ECEF (m)."""
    f = 1 / ellipsoidi["f_kaanteinen"]
    e2 = 2 * f - f * f
    fii, lam = math.radians(lat), math.radians(lon)
    nyy = ellipsoidi["a"] / math.sqrt(1 - e2 * math.sin(fii) ** 2)
    return np.array(
        [
            (nyy + h) * math.cos(fii) * math.cos(lam),
            (nyy + h) * math.cos(fii) * math.sin(lam),
            (nyy * (1 - e2) + h) * math.sin(fii),
        ]
    )


def vastapiste(r1: np.ndarray, lon: float, lat: float, korkeus: Callable[[float], float], ellipsoidi: dict) -> float:
    """Vastapisteen leveysaste, kun korkeus(leveysaste) on pinnan korkeus ellipsoidista pituusasteella lon + 180°."""

    def geosentrinen(r: np.ndarray) -> float:
        return math.atan2(r[2], math.hypot(r[0], r[1]))

    tavoite, lat2 = -geosentrinen(r1), -lat
    for _ in range(15):
        lat2 -= math.degrees(geosentrinen(ecef(lon + 180, lat2, korkeus(lat2), ellipsoidi)) - tavoite)
    return lat2


def siirtyma_mm(lat2: float, lat: float) -> float:
    """Leveysasteen ero peilikuvaan (−lat) millimetreinä; 1° on noin 111,32 km. Negatiivinen = etelään."""
    return (lat2 + lat) * 111_320_000


def painovoima(lat: float, h: float) -> float:
    """Normaalipainovoima (m/s²) WGS 84 -ellipsoidilla (Somigliana) ja vapaailmakorjaus korkeudella h."""
    s2 = math.sin(math.radians(lat)) ** 2
    g0 = 9.7803253359 * (1 + 0.00193185265241 * s2) / math.sqrt(1 - 0.00669437999014 * s2)
    return g0 - 3.086e-6 * h


def putoamisaika(korkeus: float, g: float) -> float:
    """Vapaa pudotus levosta ilman ilmanvastusta (s)."""
    return math.sqrt(2 * korkeus / g)


def osm_pohja(polku: Path) -> Polygon:
    """OSM-rajapinnan vastaus (way ja sen solmut) monikulmioksi, EPSG:4326."""
    e = json.loads(polku.read_text(encoding="utf-8"))["elements"]
    solmut = {n["id"]: (n["lon"], n["lat"]) for n in e if n["type"] == "node"}
    return Polygon([solmut[n] for n in next(w for w in e if w["type"] == "way")["nodes"]])


def catastro_osat(polku: Path) -> gpd.GeoDataFrame:
    """Rakennuksen osat ja kerrosluvut. GML:n akselijärjestys on leveys, pituus, joten akselit vaihdetaan."""
    osat, kerrokset = [], []
    for m in re.findall(r"<bu-ext2d:BuildingPart .*?</bu-ext2d:BuildingPart>", polku.read_text("utf-8"), re.S):
        luvut = np.array(re.search(r"<gml:posList[^>]*>([^<]+)<", m)[1].split(), float).reshape(-1, 2)
        osat.append(Polygon(luvut[:, ::-1]))
        kerrokset.append(int(re.search(r"numberOfFloorsAboveGround>(\d+)<", m)[1]))
    return gpd.GeoDataFrame({"kerroksia": kerrokset}, geometry=osat, crs=4326)


def paikallinen(g: gpd.GeoDataFrame, epsg: int, x: float, y: float) -> gpd.GeoDataFrame:
    """Metriset koordinaatit, origo pisteessä (x, y). CRS poistuu, koska akselit ovat paikalliset."""
    m = crs.muunna(g, profiili(epsg))
    return gpd.GeoDataFrame(m.drop(columns="geometry"), geometry=[affinity.translate(q, -x, -y) for q in m.geometry])


def seinien_etaisyydet(pohja: Polygon, kulma: float = 0, alku: tuple[float, float] = (0, 0)) -> dict[str, float]:
    """Etäisyys pisteestä ulkoseinään neljään suuntaan. Kulma (°) on u-akselin suunta idästä vastapäivään."""
    tulos = {}
    for nimi, k in (("+u", 0), ("+v", 90), ("-u", 180), ("-v", 270)):
        r = math.radians(kulma + k)
        sade = LineString([alku, (alku[0] + 200 * math.cos(r), alku[1] + 200 * math.sin(r))])
        tulos[nimi] = round(Point(alku).distance(sade.intersection(pohja.exterior)), 2)
    return tulos


def lue_ikkuna(polku: Path, x: float, y: float) -> tuple[np.ndarray, rasterio.Affine]:
    """Korkeusmalli ja muunnos, jonka origo on pisteessä (x, y)."""
    with rasterio.open(polku) as f:
        return f.read(1).astype(float), rasterio.Affine.translation(-x, -y) * f.transform


def korkeus(hila: np.ndarray, muunnos: rasterio.Affine) -> float:
    """Korkeus origossa: lähin ruutu."""
    s, r = ~muunnos * (0, 0)
    return float(hila[int(r), int(s)])


def kattoprofiili(ndsm: np.ndarray, muunnos: rasterio.Affine, pohja: Polygon) -> list[list[float]]:
    """Katon korkeus maasta itä–länsi-suunnassa: sarakkeittainen mediaani pohjan sisällä."""
    ulkona = geometry_mask([pohja.buffer(-0.7)], ndsm.shape, muunnos)
    sisalla = np.where(ulkona, np.nan, ndsm)
    sarakkeet = np.flatnonzero((~ulkona).sum(axis=0) >= 5)
    return [
        [round(muunnos.c + (s + 0.5) * muunnos.a, 2), round(float(np.nanmedian(sisalla[:, s])), 2)] for s in sarakkeet
    ]


def pudotukset(a: dict, korkeudet: dict[str, float]) -> dict:
    """Leipien putoamisajat kerroksen lattialle. Korkeudet ovat lattian korkeuksia ellipsoidista."""
    tulos = {}
    for nimi, paikka in (("keittaja", "koti"), ("faifekau", "kirkko")):
        h = a["kyynarpaa"] * a["pituus_m"][nimi]
        g = painovoima(a["piste"]["lat"], korkeudet[paikka])
        tulos[nimi] = {
            "pituus_m": a["pituus_m"][nimi],
            "pudotuskorkeus_m": round(h, 3),
            "g": round(g, 4),
            "aika_ms": round(1000 * putoamisaika(h, g), 1),
        }
    tulos["ennakko_ms"] = round(tulos["faifekau"]["aika_ms"] - tulos["keittaja"]["aika_ms"], 1)
    g1, g2 = tulos["keittaja"]["g"], tulos["faifekau"]["g"]
    h = a["kyynarpaa"] * a["pituus_m"]["keittaja"]
    tulos["painovoiman_osuus_ms"] = round(1000 * (putoamisaika(h, g1) - putoamisaika(h, g2)), 3)
    return tulos


def laske(a: dict, hila: np.ndarray, maa: dict[str, float]) -> dict:
    """maa: maanpinnan korkeus merenpinnasta (m) avaimilla koti ja kirkko."""
    lon, lat, ell = a["piste"]["lon"], a["piste"]["lat"], a["ellipsoidi"]
    lon2 = lon + 180
    n1 = geoidikorkeus(hila, lon, lat)
    lattia = {k: maa[k] + (a["kerros"][k] - 1) * a["kerroskorkeus_m"] for k in ("koti", "kirkko")}

    # Geoidin pinnalta geoidin pinnalle ja lattialta lattialle.
    lat_geoidi = vastapiste(ecef(lon, lat, n1, ell), lon, lat, lambda y: geoidikorkeus(hila, lon2, y), ell)
    n2 = geoidikorkeus(hila, lon2, lat_geoidi)
    r1 = ecef(lon, lat, n1 + lattia["koti"], ell)
    lat2 = vastapiste(r1, lon, lat, lambda y: geoidikorkeus(hila, lon2, y) + lattia["kirkko"], ell)
    r2 = ecef(lon2, lat2, n2 + lattia["kirkko"], ell)
    janne = float(np.linalg.norm(r1 - r2))
    ylempi = ecef(lon, lat, n1 + lattia["koti"] + a["kerroskorkeus_m"], ell)
    lat_ylempi = vastapiste(ylempi, lon, lat, lambda y: geoidikorkeus(hila, lon2, y) + lattia["kirkko"], ell)

    # Vertailupari geoidin pinnalla.
    vx, vy = a["vertailu"]["lon"], a["vertailu"]["lat"]
    rv = ecef(vx, vy, geoidikorkeus(hila, vx, vy), ell)
    vy2 = vastapiste(rv, vx, vy, lambda y: geoidikorkeus(hila, vx + 180, y), ell)
    rv2 = ecef(vx + 180, vy2, geoidikorkeus(hila, vx + 180, vy2), ell)
    rg = ecef(lon, lat, n1, ell) - ecef(lon2, lat_geoidi, n2, ell)

    def piste(x: float, y: float, n: float, k: str, r: np.ndarray) -> dict:
        return {
            "lon": round(x, 6),
            "lat": round(y, 6),
            "maanpinta_m": round(maa[k], 1),
            "geoidi_m": round(n, 2),
            "kerros": a["kerros"][k],
            "lattia_m": round(lattia[k], 1),
            "etaisyys_keskipisteesta_km": round(float(np.linalg.norm(r)) / 1000, 3),
        }

    napa = math.pi * (ell["a"] * (1 - 1 / ell["f_kaanteinen"]) + ell["a"]) / 2 / 1000
    return {
        "koti": piste(lon, lat, n1, "koti", r1),
        "kirkko": piste(lon2, lat2, n2, "kirkko", r2),
        "janne_km": round(janne / 1000, 3),
        "siirtyma_geoidi_m": round(siirtyma_mm(lat_geoidi, lat) / 1000, 3),
        "siirtyma_m": round(siirtyma_mm(lat2, lat) / 1000, 3),
        "siirtyma_kerrosta_kohti_mm": round(abs((lat_ylempi - lat2) * 111_320_000), 1),
        "pudotus": pudotukset(a, {"koti": n1 + lattia["koti"], "kirkko": n2 + lattia["kirkko"]}),
        "viestin_viive_ms": {
            "suoraan_lapi": round(1000 * janne / 1000 / VALO_KM_S, 1),
            "valokuitu_pintaa_pitkin": round(1000 * napa / (VALO_KM_S / KUITU_TAITEKERROIN), 1),
        },
        "vertailu": {
            "geoidilta_geoidille_km": round(float(np.linalg.norm(rg)) / 1000, 1),
            "neiva_palembang_km": round(float(np.linalg.norm(rv - rv2)) / 1000, 1),
            "paivantasaaja_km": round(2 * ell["a"] / 1000, 1),
            "navat_km": round(2 * ell["a"] * (1 - 1 / ell["f_kaanteinen"]) / 1000, 1),
        },
    }


def malli(a: dict, t: dict, raw: Path) -> tuple[dict, dict]:
    """Mitat Blender-malliin ja julkaistavat tunnusluvut. Kummankin mallin origo on leivän putoamispaikka."""
    # Vanhainkoti: u pitkän sivun suunta, v poikittain.
    x, y = metrinen(t["koti"]["lon"], t["koti"]["lat"], a["epsg_koti"])
    osat = paikallinen(catastro_osat(raw / TIEDOSTOT["kerrokset"]), a["epsg_koti"], x, y)
    osa = osat[osat.contains(Point(0, 0))].iloc[0]
    (x0, y0), (x1, y1), (x2, y2) = list(osa.geometry.minimum_rotated_rectangle.exterior.coords)[:3]
    if math.dist((x0, y0), (x1, y1)) < math.dist((x1, y1), (x2, y2)):
        x0, y0, x1, y1 = x1, y1, x2, y2
    kulma = math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180 - 180  # u kohti kaakkoa
    koti = {"kulma": kulma, "kerroksia": int(osa.kerroksia), "seinat": seinien_etaisyydet(osa.geometry, kulma)}

    # Kirkko: u itään, v pohjoiseen. Malli on karttajärjestelmän akseleilla.
    x, y = metrinen(t["kirkko"]["lon"], t["kirkko"]["lat"], a["epsg_kirkko"])
    pohja = gpd.GeoDataFrame(geometry=[osm_pohja(raw / TIEDOSTOT["osm_kirkko"])], crs=4326)
    kirkko_p = paikallinen(pohja, a["epsg_kirkko"], x, y).geometry.iloc[0]
    maa, m = lue_ikkuna(raw / TIEDOSTOT["maa_kirkko"], x, y)
    ndsm = lue_ikkuna(raw / TIEDOSTOT["pinta_kirkko"], x, y)[0] - maa
    seinat = seinien_etaisyydet(kirkko_p)
    # Pohjoispään korkeampi osa on pohjan pohjoisin ulkonema.
    pohjoisin = kirkko_p.bounds[3]
    itaseina = seinien_etaisyydet(kirkko_p, alku=(0, pohjoisin - 4))["+u"]
    askel = seinien_etaisyydet(kirkko_p, alku=(itaseina + 2, 0))["+v"]
    korkea = shapely.box(-seinat["-u"], askel, itaseina, pohjoisin).intersection(kirkko_p)
    ulkona = geometry_mask([korkea.buffer(-1)], ndsm.shape, m)
    matala = kirkko_p.intersection(shapely.box(-50, -50, 50, askel))
    kirkko = {
        "seinat": seinat,
        "katto": kattoprofiili(ndsm, m, matala),
        "korkea_osa": {"ita": itaseina, "etela": askel, "pohjoinen": round(pohjoisin, 2)},
        "korkea_osa_m": round(float(np.median(ndsm[~ulkona])), 2),
    }

    # Pohjien leikkaus: kirkko peilataan Andalusiaan.
    from analyysit.antipodit.etsi import leikkaukset

    k = gpd.GeoDataFrame(geometry=[osm_pohja(raw / TIEDOSTOT["osm_koti"])], crs=4326)
    yhteinen = leikkaukset(k, pohja, a["epsg_koti"])
    luvut = {
        "kodin_kerroksia": koti["kerroksia"],
        "yhteinen_ala_m2": round(float(yhteinen["yhteinen_m2"].sum())),
        "varaa_kotona_m": round(float(osa.geometry.exterior.distance(Point(0, 0))), 1),
        "varaa_kirkossa_m": round(float(kirkko_p.exterior.distance(Point(0, 0))), 1),
        "kirkon_katto_m": round(float(np.interp(0, *np.array(kirkko["katto"]).T)), 1),
        "kirkon_harja_m": max(h for _, h in kirkko["katto"]),
    }
    return {"koti": koti, "kirkko": kirkko}, luvut


def aja() -> int:
    a = asetukset()
    p = polut(a)
    raw = p["raw"]
    lon, lat = a["piste"]["lon"], a["piste"]["lat"]
    maa = {}
    for k, x, y in (("koti", lon, lat), ("kirkko", lon + 180, -lat)):
        maa[k] = korkeus(*lue_ikkuna(raw / TIEDOSTOT[f"maa_{k}"], *metrinen(x, y, a[f"epsg_{k}"])))
    kohde = p["julkaisu"] / "tulokset.json"
    tulokset = laske(a, lue_geoidi(raw / TIEDOSTOT["geoidi"]), maa)
    mitat, tulokset["rakennukset"] = malli(a, tulokset, raw)

    # Etsintä (antipodit-etsi) on valinnainen: ilman sitä säilytetään edellisen ajon luvut.
    parit = p["processed"] / "parit.json"
    if parit.exists():
        tulokset["parit"] = json.loads(parit.read_text(encoding="utf-8"))
    elif kohde.exists():
        tulokset["parit"] = json.loads(kohde.read_text(encoding="utf-8")).get("parit")

    p["processed"].mkdir(parents=True, exist_ok=True)
    (p["processed"] / "malli.json").write_text(json.dumps(mitat, indent=2), encoding="utf-8")
    teksti = json.dumps(tulokset, ensure_ascii=False, indent=2) + "\n"
    kohde.write_text(teksti, encoding="utf-8")
    logger.info("%s", teksti)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
