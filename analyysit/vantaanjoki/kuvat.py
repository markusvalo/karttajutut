"""Vaihe 5: julkaisun kuvat (ei verkkoa). Aja: ``python -m analyysit.vantaanjoki.kuvat``.

Tuottaa kansioon <julkaisu>/kuvat/:
    nostokuva.png  1920×1080, vanha ja nykyinen uoma ilmakuvan päällä
    jakokuva.png   1200×630, sama linkkikorttiin
    lahti.png      1600×1925, meri 4 500 vuotta sitten ilmakuvan päällä
    sarja.webp     kuusi vaihetta: meri, joen reitti ja rantaviivat Blenderin maaston päällä
    mutka.webp     korkeus Vantaanjoen pinnasta mutkassa Blenderin maaston päällä
    profiili.png   nykyisen ja vanhan uoman pituusprofiilit
"""

from __future__ import annotations

import json
import logging
import sys

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import patheffects
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
from PIL import Image
from rasterio import features
from rasterio.transform import from_bounds
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString

from analyysit.vantaanjoki import asetukset, pinnat, polut
from analyysit.vantaanjoki.pinnat import joen_viivat, pehmenna
from karttajutut import kartta as k

logger = logging.getLogger(__name__)

TEKSTI_PT = k.pt(1600)  # olennaiset tekstit 1600 px:n kuvissa: luettavissa puhelimella
VESI = "#1e90ff"
JOKI = "#08306b"
PUTOUS = {"marker": "D", "ls": "none", "mfc": "#ffb000", "mec": "black"}  # erottuu vedestä muodolla ja värillä
LAATIKKO = {"boxstyle": "round,pad=0.3", "fc": "white", "ec": "none", "alpha": 0.88}
AINEISTO = "Maanmittauslaitos, Korkeusmalli 2 m (CC BY 4.0, ladattu {ladattu})"


def lahderivi(a: dict) -> str:
    return (
        f"Aineisto: {AINEISTO.format(ladattu=a['ladattu'])} · ajoitukset ja merenpinta: Tikkanen & Ruth 2003, "
        "Miettinen 2011, osin oma arvio\nETRS-TM35FIN (EPSG:3067), N2000 · varjostuksen korkeudet "
        f"{a['maasto']['sarja']['liioittelu']}-kertaiset · Markus Valo"
    )


def vuosi(v: int) -> str:
    return f"{k.luku(v)} vuotta sitten" if v else "Nykyään"


def tallenna(fig, polku, valokuva: bool = False) -> None:
    """Tallenna 256 värin PNG: ilmakuva veisi täysvärisenä moninkertaisen tilan repossa."""
    fig.canvas.draw()
    kuva = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert("RGB")
    paletti = kuva.quantize(256, method=Image.Quantize.MAXCOVERAGE)
    rasterointi = Image.Dither.FLOYDSTEINBERG if valokuva else Image.Dither.NONE
    kuva.quantize(palette=paletti, dither=rasterointi).save(polku, optimize=True)
    plt.close(fig)


def piirra_vesi(ax, muodot: list[tuple], rajat: tuple, koko_px: tuple[int, int], vari: str = VESI) -> None:
    """Pehmeäreunainen vesi ilmakuvan päälle. Muodot: (geometria, reunan sumennus pikseleinä, peittävyys 0–1)."""
    leveys, korkeus = koko_px
    peitto = np.zeros((korkeus, leveys))
    for muoto, sumennus, peittavyys in muodot:
        maski = features.rasterize([muoto], out_shape=peitto.shape, transform=from_bounds(*rajat, leveys, korkeus))
        peitto = np.maximum(peitto, peittavyys * gaussian_filter(maski.astype(float), sumennus, mode="nearest"))
    vesi = np.empty((korkeus, leveys, 4))
    vesi[..., :3] = to_rgb(vari)
    vesi[..., 3] = peitto
    ax.imshow(vesi, extent=[rajat[0], rajat[2], rajat[1], rajat[3]], zorder=2)


def kansikuva(joet, a: dict, p: dict, koko_px: tuple[int, int], tiedosto: str) -> None:
    """Uomat ilmakuvan päällä. Fontit ja viivat skaalautuvat kuvan korkeuden mukaan (1080 px = 1)."""
    s = koko_px[1] / 1080
    minx, miny, maxx, maxy = a["ilmakuva"]["rajat"]
    fig = plt.figure(figsize=(koko_px[0] / 100, koko_px[1] / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(Image.open(p["raw"] / "ilmakuva.jpg").convert("RGB"), extent=[minx, maxx, miny, maxy], alpha=0.92)
    ax.set_facecolor("black")
    k.siivoa_akselit(ax)
    # Rajaus kuvasuhteen mukaan: leveys säilyy, korkeus tasataan keskeltä.
    puolikas = (maxx - minx) * koko_px[1] / koko_px[0] / 2
    ax.set_xlim(minx, maxx)
    y0, y1 = (miny + maxy) / 2 - puolikas, (miny + maxy) / 2 + puolikas
    ax.set_ylim(y0, y1)
    # Nykyinen uoma on peittävä ja vanha läpikuultava, molemmat samaa vettä.
    nyky, vanha = (LineString(viiva).buffer(24) for viiva in joen_viivat(joet, 2200))
    piirra_vesi(ax, [(vanha, 3 * s, 0.55), (nyky, 2 * s, 0.95)], (minx, y0, maxx, y1), koko_px)
    reunus = [patheffects.withStroke(linewidth=7 * s, foreground="black", alpha=0.75)]
    otsikko = {"fontweight": "bold", "path_effects": reunus}
    fig.text(0.03, 0.95, "Vantaanjoki virtasi\nennen Mätäjoen\nlaaksossa", fontsize=44 * s, color="white", va="top",
             **otsikko)  # fmt: skip
    ax.text(381950, 6682380, "Vanha uoma\nkuivui noin 1 900 vuotta sitten", fontsize=27 * s, color="#d6efff",
            va="center", **otsikko)  # fmt: skip
    ax.text(384300, 6682950, "Nykyinen uoma", fontsize=27 * s, color="#a5e2ff", **otsikko)
    ax.plot([385000, 386000], [6682190, 6682190], color="white", lw=5 * s, path_effects=reunus)
    ax.text(385500, 6682225, "1 km", fontsize=17 * s, color="white", ha="center", path_effects=reunus)
    rivi = "Ilmakuva 2021: Helsingin kaupunki · uomat: Maanmittauslaitos, Korkeusmalli 2 m (CC BY 4.0) · ETRS-TM35FIN"
    fig.text(0.985, 0.018, rivi, fontsize=max(13 * s, 8.5), color="white", ha="right", path_effects=reunus)
    tallenna(fig, p["kuvat"] / tiedosto, valokuva=True)


def lahti(ranta: gpd.GeoDataFrame, joet, a: dict, p: dict) -> None:
    """Meri 4 500 vuotta sitten läpikuultavana nykyisen ilmakuvan päällä."""
    leveys, korkeus = a["ilmakuva_lahti"]["koko_px"]
    minx, miny, maxx, maxy = a["ilmakuva_lahti"]["rajat"]
    fig = plt.figure(figsize=(leveys / 100, korkeus / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(Image.open(p["raw"] / "ilmakuva_lahti.jpg").convert("RGB"), extent=[minx, maxx, miny, maxy])
    # Joki kynnyksen yli lahden perukkaan: myöhemmän vaiheen reitti ensimmäiseen meripisteeseen asti.
    viiva = joen_viivat(joet, 3000)[0]
    meressa = gpd.GeoSeries(gpd.points_from_xy(*viiva.T)).within(ranta.geometry.iloc[0]).to_numpy()
    joki = LineString(viiva[: int(meressa.argmax()) + 1]).buffer(20)
    # Meri ja joki ovat samaa vesipintaa. Ranta häivytetään ilman reunaviivaa, koska sen paikka on arvio.
    piirra_vesi(ax, [(ranta.geometry.iloc[0], 5, 0.55), (joki, 1.5, 0.55)], (minx, miny, maxx, maxy), (leveys, korkeus))
    ax.plot(*a["kynnys"], "o", mfc="white", mec=JOKI, ms=14, mew=3, zorder=6)
    ax.plot(*a["putous"], ms=14, mew=2.5, zorder=6, **PUTOUS)
    k.siivoa_akselit(ax)
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    reunus = [patheffects.withStroke(linewidth=6, foreground="black", alpha=0.75)]
    teksti = {"color": "white", "fontsize": 22, "fontweight": "bold", "path_effects": reunus, "zorder": 7}
    ax.text(382400, 6683930, "Kaivokselan kynnys", ha="right", **teksti)
    ax.text(383200, 6684780, "Vantaanjoki", **teksti)
    ax.text(381950, 6682500, "Kapea lahti", **teksti)
    ax.text(381350, 6679870, "Pitäjänmäki", ha="center", **teksti)
    ax.text(a["putous"][0] + 80, a["putous"][1], "Strömberginkoski", va="center", **teksti)
    ax.plot([385000, 386000], [6677600, 6677600], color="white", lw=5, path_effects=reunus, zorder=7)
    ax.text(385500, 6677640, "1 km", fontsize=17, color="white", ha="center", path_effects=reunus, zorder=7)
    rivi = "Ilmakuva 2021: Helsingin kaupunki · meri +18 m ja joki: Maanmittauslaitos, Korkeusmalli 2 m (CC BY 4.0)"
    fig.text(0.985, 0.012, f"{rivi} · ETRS-TM35FIN, N2000", fontsize=13, color="white", ha="right", path_effects=reunus)
    tallenna(fig, p["kuvat"] / "lahti.png", valokuva=True)


def tallenna_webp(fig, polku) -> None:
    """Täysvärinen WebP: 256 värin paletti tekisi liukuvasta varjostuksesta rakeisen, ja PNG olisi moninkertainen."""
    fig.canvas.draw()
    Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert("RGB").save(polku, quality=90, method=6)
    plt.close(fig)


def maastokuva(ax, p: dict, nimi: str, rajat: list[float]) -> None:
    """Blenderin piirtämä maasto akselin taustaksi. Rajat: minx, miny, maxx, maxy."""
    ext = [rajat[0], rajat[2], rajat[1], rajat[3]]
    ax.imshow(Image.open(p["processed"] / "maasto" / f"{nimi}.png").convert("RGB"), extent=ext)
    ax.set_xlim(ext[:2])
    ax.set_ylim(ext[2:])
    k.siivoa_akselit(ax)


def sarja(meret, a: dict, p: dict) -> None:
    """Kaksi karttaa rinnakkain, jotta ne erottuvat puhelimella. Vaiheiden selitykset ovat jutun tekstissä."""
    fig, axs = plt.subplots(3, 2, figsize=(16, 30.4), dpi=100, facecolor="white")
    nykymeri = meret[meret["vuotta_sitten"] == 0]
    for ax, v in zip(axs.flat, a["vaiheet"], strict=True):
        if v["vuotta"]:
            nykymeri.boundary.plot(ax=ax, color=pinnat.JOKI, linewidth=0.9, alpha=0.5, zorder=3)
        maastokuva(ax, p, f"sarja_{v['vuotta']}", a["rajat"])
        ax.plot(*a["kynnys"], "o", mfc="white", mec=pinnat.JOKI, mew=4, ms=20, zorder=5)
        ax.plot(*a["putous"], ms=18, mew=3, zorder=5, **PUTOUS)
        ax.set_title(vuosi(v["vuotta"]), loc="left", fontsize=TEKSTI_PT, fontweight="bold", pad=14)
        if v["vuotta"]:
            ax.text(0.03, 0.03, f"Meri +{v['taso']} m", transform=ax.transAxes, fontsize=TEKSTI_PT, va="bottom",
                    bbox=LAATIKKO, zorder=6)  # fmt: skip
    ax = axs[2, 1]
    ax.add_patch(plt.Rectangle((383600, 6672300), 8100, 2000, fc="white", alpha=0.88, zorder=7))
    ax.plot([384100, 388100], [6673300, 6673300], color=k.TEKSTI, lw=8, solid_capstyle="butt", zorder=8)
    ax.text(388400, 6673300, "4 km", fontsize=TEKSTI_PT, va="center", zorder=8)
    selite = [
        Patch(fc=pinnat.MERI, label="Meri"),
        Patch(fc=pinnat.MERI, alpha=0.4, label="Meri, jos +8 m"),
        Line2D([], [], color=pinnat.JOKI, lw=1.5, alpha=0.6, label="Nykyinen ranta"),
        Line2D([], [], ms=18, mew=3, label="Strömberginkoski", **PUTOUS),
        Line2D([], [], color=pinnat.JOKI, lw=9, label="Joki"),
        Line2D([], [], color=pinnat.MERI, alpha=0.6, lw=9, label="Kuivunut uoma"),
        Line2D(
            [], [], marker="o", color="none", mfc="white", mec=pinnat.JOKI, mew=4, ms=20, label="Kaivokselan kynnys"
        ),
    ]
    fig.legend(handles=selite, loc="lower center", ncol=2, fontsize=TEKSTI_PT, frameon=False, columnspacing=1.5,
               handletextpad=0.6, bbox_to_anchor=(0.5, 0.018))  # fmt: skip
    fig.text(0.5, 0.004, lahderivi(a), fontsize=14, color=k.HUOM, ha="center", va="bottom")
    fig.subplots_adjust(left=0.008, right=0.992, bottom=0.142, top=0.976, wspace=0.025, hspace=0.09)
    tallenna_webp(fig, p["kuvat"] / "sarja.webp")


def mutka(a: dict, p: dict) -> None:
    fig = plt.figure(figsize=(16, 19.8), dpi=100, facecolor="white")
    ax = fig.add_axes([0, 60 / 1980, 1, 1920 / 1980])
    maastokuva(ax, p, "mutka", a["mutka"])
    reunus = [patheffects.withStroke(linewidth=8, foreground="white", alpha=0.85)]
    koski = {"fontsize": TEKSTI_PT, "fontstyle": "italic", "color": pinnat.JOKI, "path_effects": reunus}
    uoma = {"fontsize": TEKSTI_PT * 1.1, "fontweight": "bold", "linespacing": 1.1, "path_effects": reunus}
    ax.text(382250, 6685930, "Vantaankoski", va="top", **koski)
    ax.text(385440, 6683020, "Pitkäkoski", ha="right", va="top", **koski)
    ax.text(383330, 6684900, "Nykyinen\nuoma", color=pinnat.JOKI, **uoma)
    ax.text(381900, 6682350, "Vanha uoma\n(Mätäjoki)", color=pinnat.VANHA, **uoma)
    ax.text(383920, 6684050, "Silvolan\ntekojärvi", va="center", **koski)
    ax.plot(*a["kynnys"], "o", ms=20, mfc="white", mec=pinnat.JOKI, mew=5)
    ax.text(382380, 6684010, "Kaivokselan\nkynnys, 21 m", fontsize=TEKSTI_PT, color=k.TEKSTI, ha="right",
            path_effects=reunus)  # fmt: skip

    # Selite ja mittakaava omana akselinaan: 1 yksikkö = 1 m kartalla.
    s = ax.inset_axes([383330, 6680560, 2110, 900], transform=ax.transData, zorder=5)
    s.set_facecolor((1, 1, 1, 0.9))
    s.imshow(np.linspace(0, 1, 256)[None], cmap=pinnat.REM, extent=[100, 1900, 480, 570], aspect="auto")
    tyyli = {"fontsize": TEKSTI_PT, "color": k.TEKSTI}
    s.text(100, 720, "Korkeus joenpinnasta", va="center", **tyyli)
    s.text(100, 445, "0", va="top", **tyyli)
    s.text(1000, 445, "5", ha="center", va="top", **tyyli)
    s.text(1900, 445, "yli 10 m", ha="right", va="top", **tyyli)
    s.plot([100, 1100], [130, 130], color=k.TEKSTI, lw=8, solid_capstyle="butt")
    s.text(1160, 130, "1 km", va="center", **tyyli)
    k.siivoa_akselit(s)
    s.set_xlim(0, 2110)
    s.set_ylim(0, 900)
    rivi = f"Aineisto: {AINEISTO.format(ladattu=a['ladattu'])} · ETRS-TM35FIN (EPSG:3067), N2000"
    liioittelu = f"varjostuksen korkeudet {a['maasto']['mutka']['liioittelu']}-kertaiset"
    fig.text(0.5, 0.012, f"{rivi} · {liioittelu} · Markus Valo", fontsize=11.5, color=k.HUOM, ha="center")
    tallenna_webp(fig, p["kuvat"] / "mutka.webp")


def profiili(t: dict, profiilit: pd.DataFrame, a: dict, p: dict) -> None:
    fig = plt.figure(figsize=(16, 14), dpi=100, facecolor="white")
    ax = fig.add_axes([0.085, 0.14, 0.9, 0.78])
    v, m = (profiilit[profiilit["uoma"] == n] for n in ("Vantaanjoki", "Mätäjoki"))
    alku = t["haara_km"] + 0.8  # kynnyksen kohdalla uomien väli on noin 0,8 km
    nyky, vanha = "#0b5cad", "#5aaef0"
    tyyli = {"lw": 8, "solid_capstyle": "round", "solid_joinstyle": "round"}
    # Kynnys: kolme mitattua korkeutta, välit pehmeällä käyrällä, joka ei ylitä niitä.
    kx = [t["haara_km"], t["haara_km"] + 0.3, alku]
    x = np.linspace(kx[0], kx[-1], 100)
    kz = PchipInterpolator(kx, [t["joki_mutkassa_m"], t["kynnys_m"], t["matajoki_alku_m"]])(x)
    ax.plot(x, kz, color=vanha, lw=6, ls=(0, (1, 1.6)), dash_capstyle="round")
    for q, siirto, vari in ((m, alku, vanha), (v, 0, nyky)):
        xy = pehmenna(q[["matka_m", "pinta_m"]].to_numpy(), 80)
        ax.plot(siirto + xy[:, 0] / 1000, xy[:, 1], color=vari, **tyyli)
    kynnys = f"Kaivokselan kynnys, {k.luku(t['kynnys_m'], 0)} m"
    lihava = {"fontweight": "bold"}
    for x, y, teksti, vari, muu in (
        (5.5, 23.4, "Vantaankoski", k.TEKSTI, {}),
        (9.9, 12.9, "Pitkäkoski", k.TEKSTI, {"ha": "right"}),
        (t["haara_km"] + 0.1, 21.5, kynnys, k.TEKSTI, {}),
        (13.6, 17.0, "Vanha uoma", "#2f7fc4", lihava),
        (12.6, 3.7, "Nykyinen uoma", nyky, lihava | {"ha": "right"}),
        (17.4, 10.4, "Strömbergin-\nkoski", k.TEKSTI, {}),
        (22.6, 6.4, "Vanhankau-\npunginkoski", k.TEKSTI, {"ha": "right"}),
    ):
        ax.text(x, y, teksti, fontsize=TEKSTI_PT, color=vari, linespacing=1.05, **muu)
    ax.set_xlabel("Matka kartan pohjoisreunasta (km)", fontsize=TEKSTI_PT)
    fig.text(0.012, 0.94, "Korkeus (m, N2000)", fontsize=TEKSTI_PT)
    ax.set_ylim(0, 26)
    ax.set_xlim(0, v["matka_m"].max() / 1000 + 0.3)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: k.luku(x)))
    ax.set_xticks(range(0, 23, 5))
    ax.set_yticks(range(5, 26, 5))
    ax.tick_params(labelsize=TEKSTI_PT)
    ax.grid(axis="y", color="#e5e5e5")
    for reuna in ("top", "right"):
        ax.spines[reuna].set_visible(False)
    rivi = f"Aineisto: {AINEISTO.format(ladattu=a['ladattu'])} · N2000 · Markus Valo"
    fig.text(0.5, 0.008, rivi, fontsize=14, color=k.HUOM, ha="center")
    tallenna(fig, p["kuvat"] / "profiili.png")


def aja() -> int:
    a = asetukset()
    p = polut(a)
    p["kuvat"].mkdir(parents=True, exist_ok=True)
    t = json.loads((p["julkaisu"] / "tulokset.json").read_text(encoding="utf-8"))
    meret = gpd.read_file(p["processed"] / "vaiheet.gpkg", layer="meri")
    joet = gpd.read_file(p["processed"] / "vaiheet.gpkg", layer="joki")
    profiilit = pd.read_csv(p["processed"] / "profiilit.csv")
    kansikuva(joet, a, p, (1920, 1080), "nostokuva.png")
    kansikuva(joet, a, p, (1200, 630), "jakokuva.png")
    lahti(gpd.read_file(p["processed"] / "vaiheet.gpkg", layer="lahti"), joet, a, p)
    sarja(meret, a, p)
    mutka(a, p)
    profiili(t, profiilit, a, p)
    logger.info("Kuvat: %s", p["kuvat"])
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
