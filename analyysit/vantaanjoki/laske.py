"""Vaihe 2: uomat, kynnys ja rantaviivat (ei verkkoa). Aja: ``python -m analyysit.vantaanjoki.laske``.

Tuottaa tulokset.json-tiedoston julkaisuun sekä data/processed-kansioon vaiheet.gpkg (tasot meri, joki ja lahti),
profiilit.csv ja mutka_rem_2m.tif (korkeus Vantaanjoen pinnasta).
"""

from __future__ import annotations

import heapq
import itertools
import json
import logging
import sys
from collections.abc import Callable

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio import features
from rasterio.enums import Resampling
from rasterio.merge import merge
from rasterio.transform import from_origin
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import LineString, shape

from analyysit.vantaanjoki import asetukset, polut
from analyysit.vantaanjoki.hae import tallenna

logger = logging.getLogger(__name__)
NAAPURUUS = np.ones((3, 3))
Solu = tuple[int, int]


class Maasto:
    """10 metrin korkeusruudukko ja sen koordinaatit (x=itä, y=pohjoinen)."""

    def __init__(self, ka: np.ndarray, mi: np.ndarray, minx: float, maxy: float, koko: float) -> None:
        self.ka, self.mi, self.minx, self.maxy, self.koko = ka, mi, minx, maxy, koko
        # Reitin hinta: korkeus lähiympäristön (310 m) matalimmasta kohdasta. Uomassa hinta on lähes nolla.
        self.hinta = 0.02 + mi - ndimage.minimum_filter(mi, 31)

    def solu(self, x: float, y: float) -> Solu:
        return int((self.maxy - y) / self.koko), int((x - self.minx) / self.koko)

    def piste(self, s: Solu) -> tuple[float, float]:
        return self.minx + self.koko * (s[1] + 0.5), self.maxy - self.koko * (s[0] + 0.5)

    def matalin(self, x: float, y: float, sade: int = 15) -> Solu:
        """Matalin ruutu pisteen ympäristössä: siirtää likimääräisen reittipisteen uomaan."""
        r, s = self.solu(x, y)
        r0, s0 = max(r - sade, 0), max(s - sade, 0)
        ikkuna = self.mi[r0 : r + sade + 1, s0 : s + sade + 1]
        dr, ds = np.unravel_index(np.argmin(ikkuna), ikkuna.shape)
        return r0 + int(dr), s0 + int(ds)

    def reitti(self, alku: Solu, perilla: Callable[[Solu], bool]) -> list[Solu]:
        """Halvin reitti (Dijkstra, 8 naapuria) alusta ensimmäiseen ruutuun, joka täyttää ehdon."""
        matka, edellinen, jono, valmiit = {alku: 0.0}, {}, [(0.0, alku)], set()
        while jono:
            d, u = heapq.heappop(jono)
            if u in valmiit:
                continue
            valmiit.add(u)
            if perilla(u):
                break
            for dr in (-1, 0, 1):
                for ds in (-1, 0, 1):
                    v = (u[0] + dr, u[1] + ds)
                    if (dr or ds) and 0 <= v[0] < self.mi.shape[0] and 0 <= v[1] < self.mi.shape[1]:
                        e = d + float(np.hypot(dr, ds)) * float(self.hinta[v])
                        if e < matka.get(v, np.inf):
                            matka[v], edellinen[v] = e, u
                            heapq.heappush(jono, (e, v))
        else:
            raise ValueError("Reittiä ei löytynyt.")
        reitti = [u]
        while reitti[-1] != alku:
            reitti.append(edellinen[reitti[-1]])
        return reitti[::-1]

    def uoma(self, pisteet: list, meri_max: float) -> np.ndarray:
        """Uoma reittipisteiden kautta mereen, taulukko (x, y)."""
        solut = [self.matalin(*q) for q in pisteet]
        reitti = solut[:1]
        for alku, loppu in itertools.pairwise(solut):
            reitti += self.reitti(alku, lambda u, m=loppu: u == m)[1:]
        reitti += self.reitti(solut[-1], lambda u: self.ka[u] <= meri_max)[1:]
        return np.array([self.piste(u) for u in reitti])

    def korkeudet(self, xy: np.ndarray) -> np.ndarray:
        return np.array([self.mi[self.solu(*q)] for q in xy])


def matkat(xy: np.ndarray) -> np.ndarray:
    return np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]


def vedenpinta(z: np.ndarray) -> np.ndarray:
    """Alavirtaan laskeva pinta: kohina pois mediaanilla, sen jälkeen kumulatiivinen minimi."""
    return np.minimum.accumulate(ndimage.median_filter(z, min(21, len(z)), mode="nearest"))


def pinta_kynnyksella(kynnys_m: float, virtaama_m3s: float, leveys_m: float) -> float:
    """Vedenpinta leveän kynnyksen yläpuolella: energiakorkeus on 1,5 × kriittinen syvyys."""
    return kynnys_m + 1.5 * ((virtaama_m3s / leveys_m) ** 2 / 9.81) ** (1 / 3)


def muinaispinta(maasto: Maasto, matajoki: np.ndarray, penger_m: float, uoma_m: float) -> np.ndarray:
    """Nykyinen maanpinta ilman kapeita penkereitä ja myöhemmin uurtuneita uomia.

    Mätäjoen laaksossa käytetään todellista pohjaa: suodatus ja nykyiset penkereet tukkisivat sen kapeikot.
    """
    k = maasto.koko
    pinta = ndimage.grey_closing(ndimage.grey_opening(maasto.ka, round(penger_m / k)), round(uoma_m / k))
    ei_uomaa = np.ones(pinta.shape, bool)
    for q in matajoki:
        ei_uomaa[maasto.solu(*q)] = False
    etaisyys = ndimage.distance_transform_edt(ei_uomaa) * k
    pinta = np.where(etaisyys <= 100, np.minimum(pinta, maasto.ka), pinta)
    return np.where(etaisyys <= 25, np.minimum(pinta, ndimage.minimum_filter(maasto.mi, 5)), pinta)


def meri(pinta: np.ndarray, taso: float, siemen: np.ndarray) -> np.ndarray:
    """Tasoa alemmat ruudut, joista on yhteys mereen (siemenruutuihin) 8-naapuruudella."""
    alla = pinta <= taso
    tunnus, _ = ndimage.label(alla, NAAPURUUS)
    return alla & np.isin(tunnus, np.setdiff1d(tunnus[alla & siemen], [0]))


def tarkka_ranta(
    z: np.ndarray, taso: float, sarja: np.ndarray, ruutu: float, penger: float, max_m: float
) -> np.ndarray:
    """Tason alapuolinen alue ilman kapeita penkereitä, enintään max_m sarjan merialueen ulkopuolella.

    Etäisyysraja jättää pois uomat, jotka ovat uurtuneet vasta myöhemmin (Vantaanjoen nykyinen itäinen uoma).
    """
    r = penger / 2 / ruutu
    n = int(np.ceil(r)) + 1
    # Sulkeminen etäisyysmuunnoksilla; reunustus estää reunavaikutuksen.
    alla = np.pad(z <= taso, n, mode="edge")
    laaja = ndimage.distance_transform_edt(~alla) <= r
    suljettu = (ndimage.distance_transform_edt(np.pad(laaja, n, mode="edge"))[n:-n, n:-n] > r)[n:-n, n:-n]
    lahella = ndimage.distance_transform_edt(~sarja) * ruutu <= max_m
    pehmea = ndimage.gaussian_filter((suljettu & lahella).astype(float), 8 / ruutu, mode="nearest") > 0.5
    # Alle 5 hehtaarin irralliset lammikot pois.
    tunnus, _ = ndimage.label(pehmea, NAAPURUUS)
    koot = np.bincount(tunnus.ravel()) * ruutu**2
    koot[0] = 0
    return meri(np.where(koot[tunnus] >= 5e4, 0.0, 1.0), 0.5, sarja)


def lahden_ranta(p: dict, a: dict, meret: list[dict]) -> gpd.GeoDataFrame:
    """Lahti ilmakuvan alueelta 2 metrin korkeusmallista."""
    v = a["lahti"]
    sarja = next(m for m in meret if m["vuotta_sitten"] == v["vuotta"])
    lehdet = [p["raw"] / f"{lehti}.tif" for lehti in a["lehdet"]]
    rajat = a["ilmakuva_lahti"]["rajat"]
    z, muunnos = merge(lehdet, bounds=rajat, res=v["ruutu_m"], resampling=Resampling.average)
    s = features.rasterize([sarja["geometry"]], out_shape=z[0].shape, transform=muunnos).astype(bool)
    m = tarkka_ranta(z[0], sarja["taso_m"], s, v["ruutu_m"], v["penger_max_m"], v["sarjasta_max_m"])
    logger.info("Lahti: %.2f km², sarjassa %.2f km²", *(q.sum() * v["ruutu_m"] ** 2 / 1e6 for q in (m, s)))
    tieto = {"vuotta_sitten": v["vuotta"], "taso_m": sarja["taso_m"], "geometry": polygoni(m, muunnos)}
    return gpd.GeoDataFrame([tieto], crs=a["epsg"])


def maaosuus(xy: np.ndarray, m: np.ndarray, maasto: Maasto) -> np.ndarray:
    """Reitti alusta ensimmäiseen meriruutuun."""
    osumat = [i for i, q in enumerate(xy) if m[maasto.solu(*q)]]
    return xy[: osumat[0] + 1] if osumat else xy


def polygoni(m: np.ndarray, muunnos):
    alueet = features.shapes(m.astype("uint8"), mask=m, connectivity=8, transform=muunnos)
    return gpd.GeoSeries([shape(g) for g, _ in alueet]).make_valid().union_all()


def rem(p: dict, a: dict, xy: np.ndarray, pinta: np.ndarray) -> None:
    """Korkeus Vantaanjoen pinnasta mutkan alueella: joenpinta interpoloidaan 20 m hilassa (IDW, 30 pistettä)."""
    with rasterio.open(p["interim"] / "mutka_2m.tif") as r:
        z, b, koko = r.read(1), r.bounds, r.res[0]
    n = 10
    x = b.left + n * koko * (np.arange(z.shape[1] // n) + 0.5)
    y = b.top - n * koko * (np.arange(z.shape[0] // n) + 0.5)
    gx, gy = np.meshgrid(x, y)
    d, i = cKDTree(xy).query(np.c_[gx.ravel(), gy.ravel()], k=30)
    w = 1 / (d + 10) ** 2
    joki = ((w * pinta[i]).sum(1) / w.sum(1)).reshape(gx.shape)
    joki = ndimage.zoom(joki, n, order=1, grid_mode=True, mode="nearest")
    tallenna(p["processed"] / "mutka_rem_2m.tif", z - joki, b.left, b.top, koko, a["epsg"])


def aja() -> int:
    a = asetukset()
    p = polut(a)
    p["processed"].mkdir(parents=True, exist_ok=True)
    with rasterio.open(p["interim"] / "keskiarvo_10m.tif") as r:
        ka, minx, maxy = r.read(1).astype(float), r.bounds.left, r.bounds.top
    with rasterio.open(p["interim"] / "minimi_10m.tif") as r:
        mi = r.read(1).astype(float)
    koko = a["ruutu_m"]
    maasto = Maasto(ka, mi, minx, maxy, koko)
    muunnos = from_origin(minx, maxy, koko, koko)

    vantaa = maasto.uoma(a["vantaanjoki"], a["nykymeri_max_m"])
    mata = maasto.uoma(a["matajoki"], a["nykymeri_max_m"])
    zv, zm = vedenpinta(maasto.korkeudet(vantaa)), vedenpinta(maasto.korkeudet(mata))
    sv, sm = matkat(vantaa), matkat(mata)
    haara = int(np.hypot(*(vantaa - a["haara"]).T).argmin())
    kynnys = maasto.solu(*a["kynnys"])
    aukko = maasto.reitti(maasto.solu(*vantaa[haara]), lambda u: u == kynnys)
    aukko += maasto.reitti(kynnys, lambda u: u == maasto.solu(*mata[0]))[1:]
    vanha = np.r_[np.array([maasto.piste(u) for u in aukko]), mata]
    rem(p, a, vantaa, zv)

    pinta = muinaispinta(maasto, mata, a["penger_max_m"], a["uoma_max_m"])
    nykymeri = ka <= a["nykymeri_max_m"]
    # Aineiston etelä- ja itäreunalla meri jatkuu kartan ulkopuolelle.
    reuna = np.zeros(ka.shape, bool)
    reuna[-1], reuna[:, -1] = True, True
    y1, y0 = a["pitkajarvi"]["pohjoinen"]
    pitkajarvi = np.zeros(ka.shape, bool)
    pitkajarvi[maasto.solu(minx, y0)[0] : maasto.solu(minx, y1)[0], 0] = True

    def meri_tasolla(taso: float) -> np.ndarray:
        if taso == 0:
            siemen = nykymeri & (ka <= 0.3)
            return meri(ka, a["nykymeri_max_m"], siemen)
        siemen = nykymeri | reuna
        return meri(pinta, taso, siemen | pitkajarvi if taso > a["pitkajarvi"]["pinta_m"] else siemen)

    meret, joet, vaiheet = [], [], []
    for v in a["vaiheet"]:
        m = meri_tasolla(v["taso"])
        km2 = float(m.sum() * koko**2 / 1e6)
        meret.append({"vuotta_sitten": v["vuotta"], "taso_m": v["taso"], "tulkinta": "ensisijainen"})
        meret[-1]["geometry"] = polygoni(m, muunnos)
        if "vaihtoehto" in v:
            meret.append({"vuotta_sitten": v["vuotta"], "taso_m": v["vaihtoehto"], "tulkinta": "Tikkanen & Ruth 2003"})
            meret[-1]["geometry"] = polygoni(meri_tasolla(v["vaihtoehto"]), muunnos)
        osat = [("Vantaanjoki", vantaa[: haara + 1])]
        osat += [("Itäinen uoma", vantaa[haara:])] * v["itainen"] + [("Vanha uoma", vanha)] * v["vanha"]
        osat += [("Mätäjoki", mata)] * (v["vuotta"] == 0)
        for nimi, xy in osat:
            maalla = maaosuus(xy, m, maasto)
            if len(maalla) > 1:
                joet.append({"vuotta_sitten": v["vuotta"], "nimi": nimi, "geometry": LineString(maalla)})
        vaiheet.append(
            {"vuotta": v["vuotta"], "taso_m": v["taso"], "peruste": v["peruste"], "meri_km2": round(km2, 1)}
            | ({"vaihtoehto_m": v["vaihtoehto"]} if "vaihtoehto" in v else {})
        )
        logger.info("%5d v sitten: meri %+d m, %.1f km²", v["vuotta"], v["taso"], km2)
    kohde = p["processed"] / "vaiheet.gpkg"
    kohde.unlink(missing_ok=True)
    gpd.GeoDataFrame(meret, crs=a["epsg"]).to_file(kohde, layer="meri")
    gpd.GeoDataFrame(joet, crs=a["epsg"]).to_file(kohde, layer="joki")
    lahden_ranta(p, a, meret).to_file(kohde, layer="lahti")
    osat = (("Vantaanjoki", vantaa, sv, zv), ("Mätäjoki", mata, sm, zm))
    pd.concat(
        pd.DataFrame({"uoma": n, "matka_m": s.round(1), "pinta_m": z.round(2), "x": q[:, 0], "y": q[:, 1]})
        for n, q, s, z in osat
    ).to_csv(p["processed"] / "profiilit.csv", index=False)

    with rasterio.open(p["interim"] / "mutka_2m.tif") as r:
        kynnys_m = float(next(r.sample([a["kynnys"]]))[0])
        ajorata_m = float(np.mean([q[0] for q in r.sample(a["ajorata"])]))
    vanha_pinta_m = pinta_kynnyksella(kynnys_m, *a["kynnysvirtaus"].values())
    joki_m = float(zv[haara])
    tulokset = {
        "aineisto": {"lahde": a["lahde"], "ladattu": a["ladattu"], "lehdet": a["lehdet"]},
        "ala_km2": round(ka.size * koko**2 / 1e6, 1),
        "joki_mutkassa_m": round(joki_m, 1),
        "kynnys_m": round(kynnys_m, 1),
        "kynnys_joesta_m": round(kynnys_m - joki_m, 1),
        "vanha_joenpinta_m": round(vanha_pinta_m, 1),
        "ajorata_m": round(ajorata_m, 1),
        "ajorata_joenpinnasta_m": round(ajorata_m - vanha_pinta_m, 1),
        "matajoki_alku_m": round(float(zm[0]), 1),
        "haara_km": round(float(sv[haara] / 1000), 2),
        "kosket_pudotus_m": {
            n: round(float(np.interp(k0 * 1000, sv, zv) - np.interp(k1 * 1000, sv, zv)), 1)
            for n, (k0, k1) in a["kosket"].items()
        },
        "pituus_km": {"Vantaanjoki": round(sv[-1] / 1000, 1), "Mätäjoki": round(sm[-1] / 1000, 1)},
        "vaiheet": vaiheet,
    }
    teksti = json.dumps(tulokset, ensure_ascii=False, indent=2) + "\n"
    (p["julkaisu"] / "tulokset.json").write_text(teksti, encoding="utf-8")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
