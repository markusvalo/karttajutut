"""Vaihe 3: maastokuvien korkeudet ja värit Blenderille (ei verkkoa). Aja: ``python -m analyysit.vantaanjoki.pinnat``.

Tuottaa kansioon data/processed/<data>/maasto/ tiedoston <nimi>.npz jokaista maastokuvaa varten: mutka ja karttasarjan
vaiheet. Blender (analyysit.vantaanjoki.maasto) piirtää niistä varjostetut kuvat, joiden päälle kuvat.py lisää tekstit.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Iterable

import geopandas as gpd
import numpy as np
import rasterio
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from rasterio import features
from rasterio.transform import from_bounds
from scipy.ndimage import gaussian_filter, gaussian_filter1d, label
from shapely.geometry import LineString

from analyysit.vantaanjoki import asetukset, polut

logger = logging.getLogger(__name__)

MAA = "#d8d0c1"
MERI = "#5b9ccb"
JOKI = "#0b3a6b"
VANHA = "#1d5f9c"
JARVI = "#5b8fb0"
# Korkeus Vantaanjoen pinnasta, 0–10 m. Sininen–vihreä–hiekka erottuu myös värisokealle vaaleuden perusteella.
REM_MAX_M = 10
REM = LinearSegmentedColormap.from_list(
    "rem", [(0, "#2b6f9e"), (0.12, "#5aa7b8"), (0.3, "#9fcbb2"), (0.5, "#d6dfb4"), (0.75, "#e9dcb8"), (1, MAA)]
)
Rajat = tuple[float, float, float, float]


def lue(polku) -> tuple[np.ndarray, Rajat]:
    with rasterio.open(polku) as r:
        return r.read(1), tuple(r.bounds)


def pehmenna(xy: np.ndarray, sigma_m: float = 40) -> np.ndarray:
    """Pehmennä 10 metrin ruudukon porrastus viivasta. Vain piirtoon: siirtymä on keskimäärin noin 4 m."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    s, i = np.unique(s, return_index=True)
    u = np.linspace(0, s[-1], max(int(s[-1] / 5), 2))
    tasavali = np.c_[np.interp(u, s, xy[i, 0]), np.interp(u, s, xy[i, 1])]
    silea = gaussian_filter1d(tasavali, sigma_m / 5, axis=0, mode="nearest")
    silea[0], silea[-1] = tasavali[0], tasavali[-1]
    return silea


def joen_viivat(joet: gpd.GeoDataFrame, vuotta: int) -> list[np.ndarray]:
    """Vaiheen joen reitit pehmennettyinä. Ensimmäinen on pääuoma pohjoisesta, toinen siitä erkaneva vanha uoma."""
    osat = {r.nimi: np.array(r.geometry.coords) for r in joet[joet["vuotta_sitten"] == vuotta].itertuples()}
    jatko = "Itäinen uoma" if "Itäinen uoma" in osat else "Vanha uoma"
    paauoma = pehmenna(np.vstack([osat["Vantaanjoki"], osat[jatko]]))
    if jatko == "Vanha uoma" or "Vanha uoma" not in osat:
        return [paauoma]
    haara = pehmenna(osat["Vanha uoma"])
    lahin = np.hypot(*(paauoma - haara[0]).T).argmin()
    return [paauoma, np.vstack([paauoma[lahin], haara[12:]])]


def maski(muodot: Iterable, muoto: tuple[int, int], rajat: Rajat) -> np.ndarray:
    muunnos = from_bounds(*rajat, muoto[1], muoto[0])
    return features.rasterize(list(muodot), out_shape=muoto, transform=muunnos).astype(bool)


def varita(vari: np.ndarray, alue: np.ndarray, savy: str, peitto: float, sumennus: float) -> np.ndarray:
    """Alueen väri kuvan päälle. Reuna häivytetään sumennuksella (ruutua)."""
    m = (gaussian_filter(alue.astype("float32"), sumennus) * peitto)[..., None]
    return vari * (1 - m) + np.array(to_rgb(savy), "float32") * m


def yhtenainen(alue: np.ndarray, solu: tuple[int, int] | None = None) -> np.ndarray:
    """Alueen osa, johon annettu ruutu kuuluu, tai suurin osa."""
    tunnus, _ = label(alue)
    return tunnus == (tunnus[solu] if solu else np.bincount(tunnus.ravel())[1:].argmax() + 1)


def mutka(joet: gpd.GeoDataFrame, a: dict, p: dict) -> tuple[np.ndarray, np.ndarray]:
    """Korkeus ja värit mutkassa: korkeus joenpinnasta, tekojärvi, vanha uoma ja joen todellinen vesipinta."""
    z, rajat = lue(p["interim"] / "mutka_2m.tif")
    ero, _ = lue(p["processed"] / "mutka_rem_2m.tif")
    nyky, vanha = (LineString(viiva) for viiva in joen_viivat(joet, 2200))
    vesi = maski([nyky.buffer(45)], z.shape, rajat) & (ero < 0.45)
    vesi = yhtenainen(vesi | maski([nyky.buffer(9)], z.shape, rajat))
    x, y = a["tekojarvi"]
    solu = int((rajat[3] - y) / 2), int((x - rajat[0]) / 2)
    vari = REM(np.clip(gaussian_filter(ero, 2) / REM_MAX_M, 0, 1))[..., :3].astype("float32")
    vari = varita(vari, yhtenainen(np.abs(z - z[solu]) < 0.6, solu), JARVI, 1, 2)
    vari = varita(vari, maski([vanha.buffer(20)], z.shape, rajat), VANHA, 0.62, 2.5)
    vari = varita(vari, vesi, JOKI, 1, 1.2)
    return gaussian_filter(z, 0.7), vari


def vaihe(z: np.ndarray, rajat: Rajat, meret, joet, vuotta: int) -> tuple[np.ndarray, np.ndarray]:
    """Karttasarjan vaihe: meri tasaisena pintana, joki peittävänä, hylätty uoma ja vaihtoehtoinen meri vaaleina."""
    vari = np.broadcast_to(np.array(to_rgb(MAA), "float32"), (*z.shape, 3))
    m = meret[meret["vuotta_sitten"] == vuotta]
    for r in m.sort_values("tulkinta", ascending=False).itertuples():
        meri = maski([r.geometry], z.shape, rajat)
        ensisijainen = r.tulkinta == "ensisijainen"
        vari = varita(vari, meri, MERI, 1 if ensisijainen else 0.4, 0.7)
        if ensisijainen:
            z = np.where(meri, r.taso_m, z)
    if vuotta < 2200:
        # Hylätty uoma nykyiseen mereen asti. Nykyään sen pohjalla virtaa Mätäjoki.
        matajoki = np.array(joet[joet["nimi"] == "Mätäjoki"].geometry.iloc[0].coords)
        viivat = [LineString(q).buffer(80) for q in (joen_viivat(joet, 2200)[1], pehmenna(matajoki))]
        meri = maski(m[m["tulkinta"] == "ensisijainen"].geometry, z.shape, rajat)
        vari = varita(vari, maski(viivat, z.shape, rajat) & ~meri, MERI, 0.6, 0.7)
    joki = maski([LineString(q).buffer(90) for q in joen_viivat(joet, vuotta)], z.shape, rajat)
    return z, varita(vari, joki, JOKI, 1, 0.7)


def aja() -> int:
    a = asetukset()
    p = polut(a)
    kansio = p["processed"] / "maasto"
    kansio.mkdir(parents=True, exist_ok=True)
    meret = gpd.read_file(p["processed"] / "vaiheet.gpkg", layer="meri")
    joet = gpd.read_file(p["processed"] / "vaiheet.gpkg", layer="joki")
    pinnat = {"mutka": mutka(joet, a, p)}
    z, rajat = lue(p["interim"] / "keskiarvo_10m.tif")
    for v in a["vaiheet"]:
        pinnat[f"sarja_{v['vuotta']}"] = vaihe(z, rajat, meret, joet, v["vuotta"])
    for nimi, (korkeus, vari) in pinnat.items():
        np.savez(kansio / f"{nimi}.npz", korkeus=korkeus.astype("float32"), vari=vari.astype("float32"))
    logger.info("Pintoja %d: %s", len(pinnat), kansio)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
