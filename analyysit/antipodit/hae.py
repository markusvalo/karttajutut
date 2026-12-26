"""Vaihe 1: lähtöaineistot. Aja: ``python -m analyysit.antipodit.hae``.

Korkeusmalleista haetaan vain pieni ikkuna pisteen ympäriltä.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import geopandas as gpd
import rasterio
from paikka import crs, lahteet
from rasterio.windows import from_bounds
from shapely.geometry import Point

from analyysit.antipodit import asetukset, polut

logger = logging.getLogger(__name__)

TIEDOSTOT = {
    "geoidi": "egm96-universal.cjs.js",
    "satelliittikuva": "Land_ocean_ice_2048.jpg",
    "osm_koti": "osm_koti.json",
    "osm_kirkko": "osm_kirkko.json",
    "kerrokset": "catastro_osat.gml",
    "maa_koti": "mdt05_koti.tif",
    "maa_kirkko": "dem_kirkko.tif",
    "pinta_kirkko": "dsm_kirkko.tif",
}


def profiili(epsg: int) -> crs.CrsProfiili:
    """Aineiston oma metrinen järjestelmä paikka.crs.muunna-funktiolle (ei kirjaston vakioprofiileissa)."""
    return crs.CrsProfiili(f"epsg{epsg}", epsg, "aineiston oma järjestelmä", metrinen=True)


def metrinen(lon: float, lat: float, epsg: int) -> tuple[float, float]:
    """Pisteen koordinaatit (itä, pohjoinen) aineiston järjestelmässä."""
    p = crs.muunna(gpd.GeoDataFrame(geometry=[Point(lon, lat)], crs=4326), profiili(epsg)).geometry.iloc[0]
    return p.x, p.y


def tallenna(url: str, kohde: Path, parametrit: dict | None = None) -> None:
    v = lahteet.luo_istunto().get(url, params=parametrit, timeout=60)
    v.raise_for_status()
    kohde.write_bytes(v.content)


def ikkuna(url: str, kohde: Path, x: float, y: float, puoli: float) -> None:
    """Pilvioptimoidusta GeoTIFF:stä pelkkä ikkuna."""
    with rasterio.open(f"/vsicurl/{url}") as f:
        w = from_bounds(x - puoli, y - puoli, x + puoli, y + puoli, f.transform).round_offsets().round_lengths()
        profiili_ = {"driver": "GTiff", "dtype": f.dtypes[0], "count": 1, "crs": f.crs, "nodata": f.nodata}
        with rasterio.open(
            kohde, "w", width=w.width, height=w.height, transform=f.window_transform(w), **profiili_
        ) as g:
            g.write(f.read(1, window=w), 1)


def aja() -> int:
    a = asetukset()
    p = polut(a)
    p["raw"].mkdir(parents=True, exist_ok=True)
    rekisteri = lahteet.lataa_rekisteri(p["rekisteri"])
    lahde = {k: rekisteri[v] for k, v in a["lahteet"].items()}
    kohde = {k: p["raw"] / v for k, v in TIEDOSTOT.items()}
    lon, lat = a["piste"]["lon"], a["piste"]["lat"]

    for k in ("geoidi", "satelliittikuva"):
        lahteet.lataa_tiedosto(lahde[k], p["raw"])
    for k in ("osm_koti", "osm_kirkko", "kerrokset"):
        tallenna(lahde[k].url, kohde[k], lahde[k].lisaparametrit)
    x, y = metrinen(lon, lat, a["epsg_koti"])
    r = a["ikkuna_m"]
    # Kaksi samannimistä subset-parametria ei mahdu sanakirjaan.
    osat = f"&subset=x({x - r:.0f},{x + r:.0f})&subset=y({y - r:.0f},{y + r:.0f})"
    tallenna(lahde["maa_koti"].url + osat, kohde["maa_koti"])
    x, y = metrinen(lon + 180, -lat, a["epsg_kirkko"])
    for k in ("maa_kirkko", "pinta_kirkko"):
        ikkuna(lahde[k].url, kohde[k], x, y, r)
    for t in kohde.values():
        logger.info("%s (%d tavua)", t, t.stat().st_size)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
