"""Vaihe 3b: jutun kuvat (ei verkkoa). Aja: ``pixi run antipodit-kuvat`` (piirtää ensin rakennukset Blenderillä).

Tuottaa kansioon <julkaisu>/kuvat/:
    nostokuva.png   1920×1080, etusivun listaus
    jakokuva.png    1200×630, linkkikortti
    paakuva.png     vanhainkoti, maapallo ja kirkko samalla akselilla
    pohjat.png      rakennusten pohjat päällekkäin
    knoppi.png      maapallon paksuus kahden parin kohdalla (kaavakuva)
"""

from __future__ import annotations

import json
import logging
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Ellipse, Rectangle
from PIL import Image

from analyysit.antipodit import asetukset, polut
from analyysit.antipodit.etsi import peilaa
from analyysit.antipodit.hae import TIEDOSTOT, metrinen
from analyysit.antipodit.laske import osm_pohja, paikallinen
from analyysit.antipodit.rakennukset import NAKYMAT, pikseli
from karttajutut import kartta as k

logger = logging.getLogger(__name__)

TAUSTA, TEKSTI, HAALEA = "#eaf0f5", "#141a26", "#5b6675"
AKSELI, KOTI, KIRKKO = "#ff5a1f", "#b45309", "#1d4ed8"
LAHDE = (
    "Rakennukset: Dirección General del Catastro (kerrosluku ja muoto, muokattu), "
    "© OpenStreetMap-tekijät (ODbL, 12/2026), laserkeilaus 2024 Toitū Te Whenua",
    "LINZ ja Auckland Council (CC BY 4.0). Maanpinta: MDT05, IGN (CC BY 4.0). Satelliittikuva: NASA Blue Marble 2002. "
    "Geoidi: NGA EGM96. WGS 84.",
    "Kerroskorkeus 3 m, huoneet, kalusteet ja hahmot ovat kuviteltuja. Leivät 4× suurennettuja. Markus Valo",
)


def yksikko(lon: float, lat: float) -> np.ndarray:
    lam, fii = math.radians(lon), math.radians(lat)
    return np.array([math.cos(fii) * math.cos(lam), math.cos(fii) * math.sin(lam), math.sin(fii)])


def kanta(lon: float, lat: float, suunta: str) -> np.ndarray:
    """Pallon kantavektorit riveinä (oikea, ylös, katsojaa kohti), kun piste on kuvan reunassa: "ylos" tai "vasen".

    Katselusuunta on päiväntasaajan tasossa kohtisuorassa pisteen läpi kulkevaa akselia vastaan.
    """
    akseli, kohti = yksikko(lon, lat), yksikko(lon + 90, 0)
    if suunta == "ylos":
        return np.array([np.cross(akseli, kohti), akseli, kohti])
    return np.array([-akseli, np.cross(kohti, -akseli), kohti])


def pallo(kuva: np.ndarray, m: np.ndarray, koko: int) -> np.ndarray:
    """Tasavälisen maailmankuvan ortografinen projektio, RGBA."""
    x, y = np.meshgrid(np.linspace(-1, 1, koko), np.linspace(1, -1, koko))
    d2 = x**2 + y**2
    z = np.sqrt(np.clip(1 - d2, 0, 1))
    suunta = np.stack([x, y, z], axis=-1) @ m
    lon = np.degrees(np.arctan2(suunta[..., 1], suunta[..., 0]))
    lat = np.degrees(np.arcsin(np.clip(suunta[..., 2], -1, 1)))
    rivi = np.clip((90 - lat) / 180 * kuva.shape[0], 0, kuva.shape[0] - 1).astype(int)
    sarake = ((lon + 180) / 360 * kuva.shape[1]).astype(int) % kuva.shape[1]
    varjo = (0.65 + 0.55 * z)[..., None]
    rgb = np.clip(kuva[rivi, sarake] / 255 * varjo + 0.04, 0, 1)
    reuna = np.clip((1 - np.sqrt(d2)) * koko / 2, 0, 1)[..., None]
    return np.concatenate([rgb, reuna], axis=-1)


def pohja(leveys: int, korkeus: int) -> tuple[plt.Figure, plt.Axes]:
    """Kuva-ala pikseleinä: origo vasemmassa yläkulmassa."""
    fig = plt.figure(figsize=(leveys / 100, korkeus / 100), dpi=100, facecolor=TAUSTA)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.axis("off")
    ax.set(xlim=(0, leveys), ylim=(korkeus, 0))
    return fig, ax


def aseta(
    ax: plt.Axes, kuva: Image.Image | np.ndarray, x: float, y: float, lev: float, kork: float, z: int = 2
) -> None:
    rajat = ax.get_xlim(), ax.get_ylim()
    ax.imshow(kuva, extent=(x, x + lev, y + kork, y), interpolation="lanczos", zorder=z)
    ax.set(xlim=rajat[0], ylim=rajat[1])  # imshow muuttaa akselien rajoja


def rakennus(
    ax: plt.Axes, kuva: Image.Image, nimi: str, kohta: tuple[float, float], skaala: float, kierto: int
) -> None:
    """Rakennus niin, että leivän putoamispaikka osuu kohtaan. Kierto vastapäivään: 0, 90, 180 tai 270."""
    w, h = kuva.size
    px, py = pikseli((0, 0, 0), NAKYMAT[nimi], w, h)
    for _ in range(kierto // 90):
        px, py, w, h = py, w - px, h, w
    aseta(ax, kuva.rotate(kierto, expand=True), kohta[0] - px * skaala, kohta[1] - py * skaala, w * skaala, h * skaala)


def pt(px: float) -> float:
    """Tekstin koko pikseleinä → pisteinä (100 dpi)."""
    return px * 0.72


def paakuva(t: dict, kuvat: dict[str, Image.Image], bm: np.ndarray, kohde: Path) -> None:
    lev, kork = 1600, 2670
    fig, ax = pohja(lev, kork)
    x, s = 760, 96.5 * NAKYMAT["koti"]["leveys_m"] / kuvat["koti"].width  # 96,5 px/m
    y1, y2, cy, r = 740, 2040, 1465, 215
    rakennus(ax, kuvat["koti"], "koti", (x, y1), s, 0)
    rakennus(ax, kuvat["kirkko"], "kirkko", (x, y2), s, 180)
    m = kanta(t["koti"]["lon"], t["koti"]["lat"], "ylos")
    aseta(ax, pallo(bm, m, 900), x - r, cy - r, 2 * r, 2 * r, z=4)
    ax.plot([x, x], [1010, cy - r], color=AKSELI, lw=3.2, ls=(0, (2, 1.5)), zorder=5)
    ax.plot([x, x], [cy + r, y2 - 55], color=AKSELI, lw=3.2, ls=(0, (2, 1.5)), zorder=5)
    ax.plot([x, x], [cy - r, cy + r], color=AKSELI, lw=3.2, zorder=5)
    for y in (cy - r, cy + r):
        ax.plot(x, y, "o", ms=11, mfc="white", mec=AKSELI, mew=3, zorder=6)

    def teksti(tx, ty, sisalto, koko, vari=TEKSTI, **kw):
        ax.text(tx, ty, sisalto, fontsize=pt(koko), color=vari, va="center", zorder=7, **kw)

    teksti(x + r + 50, cy - 45, f"{k.luku(t['janne_km'], 1)} km", 64, weight="bold")
    teksti(x + r + 52, cy + 20, "täytettä leipien välissä", 32)
    teksti(x + r + 52, cy + 66, "Mittakaava vaihtuu maapallon kohdalla.", 23, HAALEA)
    pud = t["pudotus"]
    a, b = t["koti"], t["kirkko"]
    for ty, vari, nimi, rivi1, rivi2 in (
        (cy - 150, KOTI, "Alcalá del Valle, Espanja", "Vanhainkoti La Pasionaria, 2. kerros",
         f"Lattia {k.luku(a['lattia_m'])} m merenpinnasta. Pudotus {k.luku(pud['keittaja']['aika_ms'])} ms."),
        (cy + 60, KIRKKO, "Auckland, Uusi-Seelanti", "Tongalainen adventtikirkko, 1. kerros",
         f"Lattia {k.luku(b['lattia_m'])} m merenpinnasta. Pudotus {k.luku(pud['faifekau']['aika_ms'])} ms."),
    ):  # fmt: skip
        teksti(40, ty, nimi, 32, vari, weight="bold")
        teksti(40, ty + 40, rivi1, 23)
        teksti(40, ty + 74, rivi2, 19.5, HAALEA)
    ax.add_patch(Rectangle((0, kork - 100), lev, 100, fc="white", zorder=6))
    for i, rivi in enumerate(LAHDE):
        teksti(30, kork - 78 + 28 * i, rivi, 17.5, HAALEA)
    fig.savefig(kohde, facecolor=TAUSTA)
    plt.close(fig)


def nosto(t: dict, kuvat: dict[str, Image.Image], bm: np.ndarray, lev: int, kork: int, kohde: Path) -> None:
    """Sama asetelma vaakasuunnassa: alas on kuvan keskelle päin."""
    fig, ax = pohja(lev, kork)
    f = kork / 1080
    cx, cy, r = lev / 2, 0.56 * kork, 235 * f
    s = 62 * f * NAKYMAT["koti"]["leveys_m"] / kuvat["koti"].width
    reuna = lev / 2 - 690 * f
    rakennus(ax, kuvat["koti"], "koti", (reuna, cy), s, 90)
    rakennus(ax, kuvat["kirkko"], "kirkko", (lev - reuna - 40 * f, cy), s, 270)
    aseta(ax, pallo(bm, kanta(t["koti"]["lon"], t["koti"]["lat"], "vasen"), 900), cx - r, cy - r, 2 * r, 2 * r, z=4)
    ax.plot([reuna + 205 * f, lev - reuna - 65 * f], [cy, cy], color=AKSELI, lw=3.6 * f, zorder=5)
    for x in (cx - r, cx + r):
        ax.plot(x, cy, "o", ms=13 * f, mfc="white", mec=AKSELI, mew=3.4 * f, zorder=6)
    for ty, sisalto, koko, paino in (
        (0.115, f"{k.luku(t['janne_km'])} km", 104, "bold"),
        (0.215, "täytettä kahden leivän välissä", 40, "normal"),
        (0.835, "Yksi putoaa Espanjassa,", 34, "normal"),
        (0.88, "toinen Uudessa-Seelannissa.", 34, "normal"),
    ):
        ax.text(
            cx,
            ty * kork,
            sisalto,
            fontsize=pt(koko * f),
            weight=paino,
            color=TEKSTI,
            ha="center",
            va="center",
            zorder=7,
        )
    lahteet = (
        "© OpenStreetMap-tekijät (ODbL) · Dirección General del Catastro",
        "LINZ ja IGN (CC BY 4.0) · NASA Blue Marble 2002 · WGS 84",
        "Sisätilat ja hahmot kuviteltuja · Markus Valo",
    )
    for i, rivi in enumerate(lahteet):
        ax.text(
            cx, kork * (0.944 + 0.019 * i), rivi, fontsize=pt(15 * f), color=HAALEA, ha="center", va="center", zorder=7
        )
    fig.savefig(kohde, facecolor=TAUSTA)
    plt.close(fig)


def pohjat(a: dict, t: dict, raw: Path, kohde: Path) -> None:
    """Rakennusten pohjat päällekkäin: kirkko peilattuna Andalusiaan."""
    x, y = metrinen(a["piste"]["lon"], a["piste"]["lat"], a["epsg_koti"])
    g = {n: gpd.GeoDataFrame(geometry=[osm_pohja(raw / TIEDOSTOT[f"osm_{n}"])], crs=4326) for n in ("koti", "kirkko")}
    koti, kirkko = (paikallinen(q, a["epsg_koti"], x, y) for q in (g["koti"], peilaa(g["kirkko"])))
    fig, ax = plt.subplots(figsize=(16, 12), dpi=100, facecolor="white")
    fig.subplots_adjust(0, 0.07, 1, 1)
    koti.plot(ax=ax, fc=KOTI, alpha=0.30, ec="none")
    kirkko.plot(ax=ax, fc=KIRKKO, alpha=0.18, ec="none")
    koti.boundary.plot(ax=ax, color=KOTI, lw=3.5)
    kirkko.boundary.plot(ax=ax, color=KIRKKO, lw=3.5, ls=(0, (5, 2)))
    gpd.overlay(koti, kirkko, how="intersection").plot(ax=ax, fc="none", ec=TEKSTI, lw=1, hatch="//", alpha=0.45)
    ax.plot(0, 0, "o", ms=17, mfc="white", mec=AKSELI, mew=5, zorder=6)
    k.siivoa_akselit(ax)
    ax.set(xlim=(-42, 52), ylim=(-21, 47))
    ax.annotate("Leivät", (0.6, 0.8), (7, 9.5), fontsize=21, weight="bold", color=TEKSTI, zorder=7,
                arrowprops={"arrowstyle": "-", "color": TEKSTI, "lw": 1.5})  # fmt: skip
    ax.text(-40, 43, "Vanhainkoti La Pasionaria", fontsize=22, weight="bold", color=KOTI)
    ax.text(-40, 40.4, "Alcalá del Valle, Espanja", fontsize=18, color=KOTI)
    ax.text(50, 43, "Tongan Seventh-Day Adventist Church", fontsize=22, weight="bold", color=KIRKKO, ha="right")
    ax.text(50, 40.4, "Auckland, Uusi-Seelanti (peilattu)", fontsize=18, color=KIRKKO, ha="right")
    ax.text(-40, -11, f"Yhteinen ala {t['rakennukset']['yhteinen_ala_m2']} m²", fontsize=21, color=TEKSTI)
    # Peilatussa kirkossa etelä on ylhäällä.
    for xx, vari, ilmansuunta in ((-38, KOTI, "P"), (-33, KIRKKO, "E")):
        ax.annotate(
            "", (xx, 36), (xx, 28), arrowprops={"arrowstyle": "-|>", "color": vari, "lw": 3, "mutation_scale": 25}
        )
        ax.text(xx, 36.4, ilmansuunta, fontsize=20, weight="bold", color=vari, ha="center")
    for i in range(2):
        ax.add_patch(Rectangle((-40 + 5 * i, -17), 5, 0.7, fc="#222" if i == 0 else "white", ec="#222"))
    for m in (0, 5, 10):
        ax.text(-40 + m, -15.8, f"{m} m" if m == 10 else str(m), ha="center", fontsize=15)
    lahde = (
        "Rakennusten pohjat: © OpenStreetMap-tekijät (ODbL), 26.12.2026. Kirkko peilattu vastapisteisiinsä "
        "WGS 84 -ellipsoidilla. Kartta ETRS89 / UTM 30N (EPSG:25830). Markus Valo"
    )
    fig.text(0.02, 0.028, lahde, fontsize=12.5, color=HAALEA)
    fig.savefig(kohde, facecolor="white")
    plt.close(fig)


def knoppi(a: dict, t: dict, kohde: Path) -> None:
    """Litistynyt maapallo sivulta. Litistys on liioiteltu 40-kertaiseksi, luvut ovat oikeita."""
    fig, ax = pohja(900, 620)
    ax.set_facecolor(TAUSTA)
    cx, cy, ra = 450, 300, 250
    rb = ra * (1 - 40 / a["ellipsoidi"]["f_kaanteinen"])
    ax.add_patch(Ellipse((cx, cy), 2 * ra, 2 * rb, fc="#bcd3e6", ec="#48637c", lw=2))
    ax.plot([cx - ra, cx + ra], [cy, cy], color="#48637c", lw=1, ls=":")
    v = t["vertailu"]
    for lat, vari, km, nimi, puoli in (
        (a["piste"]["lat"], KOTI, v["geoidilta_geoidille_km"], "Alcalá del Valle – Auckland", -1),
        (a["vertailu"]["lat"], KIRKKO, v["neiva_palembang_km"], "Neiva – Palembang", 1),
    ):
        f = math.radians(lat)
        d = 1 / math.hypot(math.cos(f) / ra, math.sin(f) / rb)
        dx, dy = d * math.cos(f), d * math.sin(f)
        ax.plot([cx - dx, cx + dx], [cy - dy, cy + dy], color=vari, lw=5, solid_capstyle="round")
        ax.text(
            cx + puoli * 425, 45, nimi, fontsize=pt(27), color=vari, weight="bold", ha="right" if puoli > 0 else "left"
        )
        ax.text(
            cx + puoli * 425,
            85,
            f"{k.luku(km, 1)} km",
            fontsize=pt(34),
            color=vari,
            ha="right" if puoli > 0 else "left",
        )
    ax.add_patch(Circle((cx, cy), 6, fc=TEKSTI, zorder=5))
    selite = "Kaavakuva: litistys liioiteltu 40-kertaiseksi. Etäisyydet geoidin pinnalta pinnalle."
    ax.text(cx, 565, selite, fontsize=pt(19), color=HAALEA, ha="center")
    ax.text(cx, 595, "WGS 84, NGA EGM96. Markus Valo", fontsize=pt(19), color=HAALEA, ha="center")
    fig.savefig(kohde, facecolor=TAUSTA)
    plt.close(fig)


def aja() -> int:
    a = asetukset()
    p = polut(a)
    t = json.loads((p["julkaisu"] / "tulokset.json").read_text(encoding="utf-8"))
    bm = np.asarray(Image.open(p["raw"] / TIEDOSTOT["satelliittikuva"]).convert("RGB"))
    kuvat = {n: Image.open(p["processed"] / f"{n}.png") for n in ("koti", "kirkko")}
    p["kuvat"].mkdir(parents=True, exist_ok=True)
    nosto(t, kuvat, bm, 1920, 1080, p["kuvat"] / "nostokuva.png")
    nosto(t, kuvat, bm, 1200, 630, p["kuvat"] / "jakokuva.png")
    paakuva(t, kuvat, bm, p["kuvat"] / "paakuva.png")
    pohjat(a, t, p["raw"], p["kuvat"] / "pohjat.png")
    knoppi(a, t, p["kuvat"] / "knoppi.png")
    for f in sorted(p["kuvat"].glob("*.png")):
        logger.info("%s", f)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
