"""Vaihe 1: korkeusmallilehdet. Aja: ``python -m analyysit.vantaanjoki.hae <latauskansio>``.

Lehdet ladataan käsin Maanmittauslaitoksen tiedostopalvelusta (Korkeusmalli 2 m, GeoTIFF). Tämä vaihe kopioi ne
kansioon data/raw, tarkistaa ne ja kirjoittaa 10 metrin keskiarvo- ja minimirasterit sekä 2 metrin rajauksen mutkasta.
Kuvien taustailmakuvat haetaan Helsingin kaupungin avoimesta karttakuvapalvelusta.
"""

from __future__ import annotations

import logging
import shutil
import sys
from pathlib import Path

import numpy as np
import rasterio
from paikka import lahteet
from rasterio.merge import merge
from rasterio.transform import from_origin

from analyysit.vantaanjoki import asetukset, polut

logger = logging.getLogger(__name__)


def harvenna(z: np.ndarray, kerroin: int) -> tuple[np.ndarray, np.ndarray]:
    """Ruutujen keskiarvo ja minimi, kun ruutukoko kasvaa `kerroin`-kertaiseksi."""
    r, s = z.shape[0] // kerroin, z.shape[1] // kerroin
    lohkot = z.reshape(r, kerroin, s, kerroin)
    return lohkot.mean(axis=(1, 3)), lohkot.min(axis=(1, 3))


def kopioi(lehdet: list[str], lahdekansio: Path | None, raw: Path) -> None:
    raw.mkdir(parents=True, exist_ok=True)
    for lehti in lehdet:
        kohde = raw / f"{lehti}.tif"
        if kohde.exists():
            continue
        osumat = sorted(lahdekansio.rglob(f"{lehti}.tif")) if lahdekansio else []
        if not osumat:
            raise FileNotFoundError(f"Lehti {lehti} puuttuu. Lataa se tiedostopalvelusta ja anna latauskansio.")
        shutil.copyfile(osumat[0], kohde)


def hae_ilmakuva(a: dict, p: dict[str, Path], nimi: str) -> None:
    """Kuvan tausta WMS-palvelusta analyysin koordinaattijärjestelmässä. Nimi on asetusten avain."""
    kohde = p["raw"] / f"{nimi}.jpg"
    if kohde.exists():
        return
    lahde = lahteet.lataa_rekisteri(p["rekisteri"])[a[nimi]["lahde"]]
    leveys, korkeus = a[nimi]["koko_px"]
    # WMS 1.1.1: akselijärjestys on aina x, y.
    kysely = {"service": "WMS", "version": "1.1.1", "request": "GetMap", "layers": lahde.kokoelma, "styles": ""}
    kysely |= {"srs": f"EPSG:{a['epsg']}", "bbox": ",".join(map(str, a[nimi]["rajat"]))}
    kysely |= {"width": leveys, "height": korkeus, "format": "image/jpeg"}
    vastaus = lahteet.luo_istunto().get(lahde.url, params=kysely, timeout=120)
    vastaus.raise_for_status()
    if not vastaus.headers.get("Content-Type", "").startswith("image/"):
        raise RuntimeError(f"Ilmakuvapalvelu ei palauttanut kuvaa: {vastaus.text[:200]}")
    kohde.write_bytes(vastaus.content)


def tallenna(polku: Path, z: np.ndarray, minx: float, maxy: float, koko: float, epsg: int) -> None:
    profiili = {"driver": "GTiff", "count": 1, "dtype": "float32", "height": z.shape[0], "width": z.shape[1]}
    with rasterio.open(
        polku, "w", **profiili, crs=epsg, transform=from_origin(minx, maxy, koko, koko), compress="deflate"
    ) as r:
        r.write(z.astype("float32"), 1)


def aja(lahdekansio: Path | None = None) -> int:
    a = asetukset()
    p = polut(a)
    kopioi(a["lehdet"], lahdekansio, p["raw"])
    for nimi in ("ilmakuva", "ilmakuva_lahti"):
        hae_ilmakuva(a, p, nimi)
    minx, miny, maxx, maxy = a["rajat"]
    koko = a["ruutu_m"]
    ka = np.full(((maxy - miny) // koko, (maxx - minx) // koko), np.nan, "float32")
    mi = ka.copy()
    tiedostot = [p["raw"] / f"{lehti}.tif" for lehti in a["lehdet"]]
    for t in tiedostot:
        with rasterio.open(t) as r:
            if r.crs.to_epsg() != a["epsg"]:
                raise ValueError(f"{t.name}: koordinaattijärjestelmä {r.crs}, odotettiin EPSG:{a['epsg']}.")
            z = r.read(1)
            if (z == r.nodata).any():
                raise ValueError(f"{t.name}: lehdessä on puuttuvia arvoja.")
            rivi, sarake = round((maxy - r.bounds.top) / koko), round((r.bounds.left - minx) / koko)
            k, m = harvenna(z, round(koko / r.res[0]))
        ka[rivi : rivi + k.shape[0], sarake : sarake + k.shape[1]] = k
        mi[rivi : rivi + m.shape[0], sarake : sarake + m.shape[1]] = m
    if np.isnan(ka).any():
        raise ValueError("Lehdet eivät kata koko aluetta.")
    p["interim"].mkdir(parents=True, exist_ok=True)
    tallenna(p["interim"] / "keskiarvo_10m.tif", ka, minx, maxy, koko, a["epsg"])
    tallenna(p["interim"] / "minimi_10m.tif", mi, minx, maxy, koko, a["epsg"])
    mutka, muunnos = merge(tiedostot, bounds=tuple(a["mutka"]))
    tallenna(p["interim"] / "mutka_2m.tif", mutka[0], muunnos.c, muunnos.f, muunnos.a, a["epsg"])
    logger.info("Lehtiä %d, 10 m ruudukko %s", len(tiedostot), ka.shape)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja(Path(sys.argv[1]) if len(sys.argv) > 1 else None))
