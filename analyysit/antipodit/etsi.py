"""Valinnainen vaihe: kaikki päällekkäin osuvat rakennukset. Aja: ``python -m analyysit.antipodit.etsi``.

Aucklandin seudun rakennukset peilataan Andalusiaan (lon − 180°, −lat) ja leikataan sikäläisten rakennusten kanssa.
Lataa OpenStreetMap-otteet (noin 600 Mt), jos ne eivät ole kansiossa data/raw/antipodit.
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

import geopandas as gpd
import numpy as np
import shapely
from paikka import crs, lahteet

from analyysit.antipodit import asetukset, polut
from analyysit.antipodit.hae import profiili

logger = logging.getLogger(__name__)


def peilaa(g: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Itäisen pallonpuoliskon kohteet vastapisteisiinsä ellipsoidilla (EPSG:4326)."""
    if g.crs is None or g.crs.to_epsg() != 4326:
        raise ValueError("Peilaus vaatii EPSG:4326-koordinaatit.")
    peili = shapely.transform(g.geometry.to_numpy(), lambda c: np.column_stack([c[:, 0] - 180, -c[:, 1]]))
    return g.set_geometry(gpd.GeoSeries(peili, index=g.index, crs=4326))


def leikkaukset(koti: gpd.GeoDataFrame, kirkko: gpd.GeoDataFrame, epsg: int) -> gpd.GeoDataFrame:
    """Rakennusparit, joiden pohjat osuvat päällekkäin, ja yhteinen ala (m²)."""
    a, b = (crs.muunna(g, profiili(epsg)) for g in (koti, peilaa(kirkko)))
    for g in (a, b):
        g["geometry"] = g.geometry.make_valid()
    i = gpd.overlay(a, b, how="intersection", keep_geom_type=True)
    i["yhteinen_m2"] = i.area
    return i


def rakennukset(pbf: Path, rajaus: list[float], kohde: Path) -> gpd.GeoDataFrame:
    if not kohde.exists():
        komento = ["ogr2ogr", "-f", "GPKG", str(kohde), str(pbf), "multipolygons", "-where", "building IS NOT NULL"]
        subprocess.run([*komento, "-spat", *map(str, rajaus)], check=True)
    return gpd.read_file(kohde, columns=["osm_id", "osm_way_id", "name"])


def aja() -> int:
    a = asetukset()
    p = polut(a)
    rekisteri = lahteet.lataa_rekisteri(p["rekisteri"])
    lansi, etela, ita, pohjoinen = a["etsinta"]["rajaus"]
    rajat = {
        "koti": [lansi, etela, ita, pohjoinen],
        "kirkko": [lansi + 180, -pohjoinen, ita + 180, -etela],
    }
    p["processed"].mkdir(parents=True, exist_ok=True)
    g = {}
    for k, tunnus in a["etsinta"]["lahteet"].items():
        pbf = p["raw"] / Path(urlsplit(rekisteri[tunnus].url).path).name
        if not pbf.exists():
            lahteet.lataa_tiedosto(rekisteri[tunnus], p["raw"])
        g[k] = rakennukset(pbf, rajat[k], p["processed"] / f"rakennukset_{k}.gpkg")
    i = leikkaukset(g["koti"], g["kirkko"], a["epsg_koti"])
    parit = {
        "rakennuksia_andalusia": len(g["koti"]),
        "rakennuksia_auckland": len(g["kirkko"]),
        "pareja": len(i),
        "pareja_yli_100_m2": int((i["yhteinen_m2"] > 100).sum()),
    }
    i.to_file(p["processed"] / "osumat.gpkg")
    (p["processed"] / "parit.json").write_text(json.dumps(parit, indent=2), encoding="utf-8")
    logger.info("%s", parit)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
