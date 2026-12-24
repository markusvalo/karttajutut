"""Vaihe 3: julkaisun kuvat (ei verkkoa). Aja: ``python -m analyysit.vantaanjoki.kuvat``.

Tuottaa kansioon <julkaisu>/kuvat/:
    nostokuva.png  1920×1080, vanha ja nykyinen uoma ilmakuvan päällä
    jakokuva.png   1200×630, sama linkkikorttiin
    lahti.png      1600×1625, meri 4 500 vuotta sitten ilmakuvan päällä
    sarja.png      kuusi vaihetta: meri, joen reitti ja rantaviivat
    mutka.png      korkeus Vantaanjoen pinnasta mutkassa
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
import rasterio
from matplotlib import patheffects
from matplotlib.colors import LightSource, to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
from PIL import Image
from rasterio import features
from rasterio.transform import from_bounds
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from shapely.geometry import LineString

from analyysit.vantaanjoki import asetukset, polut
from karttajutut import kartta as k

logger = logging.getLogger(__name__)

VESI = "#1e90ff"
JOKI = "#08306b"
MAA = "#ebe6da"
REM_RAJAT = [-99, 0.5, 2, 4, 6, 10]
REM_VARIT = ["#253494", "#2c7fb8", "#41b6c4", "#a1dab4", "#ffffcc"]
REM_NIMET = ["alle 0,5 m", "0,5–2 m", "2–4 m", "4–6 m", "6–10 m"]
LAATIKKO = {"boxstyle": "round,pad=0.3", "fc": "white", "ec": "none", "alpha": 0.88}
AINEISTO = "Maanmittauslaitos, Korkeusmalli 2 m (CC BY 4.0, ladattu {ladattu})"


def lahderivi(a: dict) -> str:
    return (
        f"Aineisto: {AINEISTO.format(ladattu=a['ladattu'])} · ajoitukset ja merenpinta: Tikkanen & Ruth 2003, "
        "Miettinen 2011, osin oma arvio\nETRS-TM35FIN (EPSG:3067), N2000 · Markus Valo"
    )


def vuosi(v: int) -> str:
    return f"{k.luku(v)} vuotta sitten" if v else "Nykyään"


def lue(polku) -> tuple[np.ndarray, list[float]]:
    with rasterio.open(polku) as r:
        return r.read(1), [r.bounds.left, r.bounds.right, r.bounds.bottom, r.bounds.top]


def tallenna(fig, polku, valokuva: bool = False) -> None:
    """Tallenna 256 värin PNG: varjostettu maasto tai ilmakuva veisi täysvärisenä moninkertaisen tilan repossa."""
    fig.canvas.draw()
    kuva = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert("RGB")
    paletti = kuva.quantize(256, method=Image.Quantize.MAXCOVERAGE)
    rasterointi = Image.Dither.FLOYDSTEINBERG if valokuva else Image.Dither.NONE
    kuva.quantize(palette=paletti, dither=rasterointi).save(polku, optimize=True)
    plt.close(fig)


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


def varjo(z: np.ndarray, koko: float, korostus: float) -> np.ndarray:
    return LightSource(315, 45).hillshade(z, vert_exag=korostus, dx=koko, dy=koko)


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
    k.siivoa_akselit(ax)
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    reunus = [patheffects.withStroke(linewidth=6, foreground="black", alpha=0.75)]
    teksti = {"color": "white", "fontsize": 22, "fontweight": "bold", "path_effects": reunus, "zorder": 7}
    ax.text(382400, 6683930, "Kaivokselan kynnys", ha="right", **teksti)
    ax.text(383200, 6684780, "Vantaanjoki", **teksti)
    ax.text(381950, 6682500, "Kapea lahti", **teksti)
    ax.text(381350, 6679870, "Pitäjänmäki", ha="center", **teksti)
    ax.plot([385000, 386000], [6678800, 6678800], color="white", lw=5, path_effects=reunus, zorder=7)
    ax.text(385500, 6678840, "1 km", fontsize=17, color="white", ha="center", path_effects=reunus, zorder=7)
    rivi = "Ilmakuva 2021: Helsingin kaupunki · meri +18 m ja joki: Maanmittauslaitos, Korkeusmalli 2 m (CC BY 4.0)"
    fig.text(0.985, 0.012, f"{rivi} · ETRS-TM35FIN, N2000", fontsize=13, color="white", ha="right", path_effects=reunus)
    tallenna(fig, p["kuvat"] / "lahti.png", valokuva=True)


def vaihekartta(ax, tausta, ext, meret, joet, vuotta: int, a: dict) -> None:
    """Vaiheen meri ja joki samana vetenä: virtaava uoma on peittävä, kuivunut uoma ja vaihtoehtoinen meri vaaleita."""
    ax.set_facecolor(MAA)
    ax.imshow(tausta, cmap="gray", extent=ext, vmin=-0.3, vmax=1.05, alpha=0.45, interpolation="antialiased")
    m = meret[meret["vuotta_sitten"] == vuotta]
    vesi = [(r.geometry, 2, 0.65 if r.tulkinta == "ensisijainen" else 0.3) for r in m.itertuples()]
    if vuotta < 2200:
        # Kuivunut uoma nykyiseen mereen asti. Nykyään sen pohjalla virtaa Mätäjoki.
        matajoki = np.array(joet[joet["nimi"] == "Mätäjoki"].geometry.iloc[0].coords)
        kuiva = [LineString(q).buffer(80) for q in (joen_viivat(joet, 2200)[1], pehmenna(matajoki))]
        vesi.append((kuiva[0].union(kuiva[1]), 1.5, 0.4))
    vesi += [(LineString(viiva).buffer(110), 1.5, 0.95) for viiva in joen_viivat(joet, vuotta)]
    piirra_vesi(ax, vesi, (ext[0], ext[2], ext[1], ext[3]), (1020, 1020))
    ax.plot(*a["kynnys"], "o", mfc="white", mec=JOKI, mew=2, ms=9, zorder=5)
    ax.set_xlim(ext[:2])
    ax.set_ylim(ext[2:])
    k.siivoa_akselit(ax)


def sarja(tausta, ext, meret, joet, a: dict, p: dict) -> None:
    fig, axs = plt.subplots(2, 3, figsize=(16, 13.2), dpi=100, facecolor="white")
    nykymeri = meret[meret["vuotta_sitten"] == 0]
    for ax, v in zip(axs.flat, a["vaiheet"], strict=True):
        vaihekartta(ax, tausta, ext, meret, joet, v["vuotta"], a)
        if v["vuotta"]:
            nykymeri.boundary.plot(ax=ax, color=JOKI, linewidth=0.7, alpha=0.45, zorder=3)
        k.siivoa_akselit(ax)
        ax.set_title(vuosi(v["vuotta"]), loc="left", fontsize=17, fontweight="bold")
        teksti = (f"Meri noin +{v['taso']} m\n" if v["vuotta"] else "") + v["selite"]
        ax.text(0.025, 0.025, teksti, transform=ax.transAxes, fontsize=12, va="bottom", bbox=LAATIKKO, zorder=6)
    ax = axs[1, 2]
    ax.add_patch(plt.Rectangle((386100, 6672250), 5800, 1500, fc="white", alpha=0.88, zorder=7))
    k.mittakaavapalkki(ax, 386500, 6672600, 4, 220)
    selite = [
        Patch(fc=VESI, alpha=0.65, label="Meri"),
        Patch(fc=VESI, alpha=0.3, label="Meri, jos +8 m (Tikkanen & Ruth 2003)"),
        Line2D([], [], color=VESI, lw=4, label="Joki"),
        Line2D([], [], color=VESI, lw=4, alpha=0.4, label="Kuivunut uoma"),
        Line2D([], [], color=JOKI, lw=1, alpha=0.6, label="Nykyinen ranta"),
        Line2D([], [], marker="o", color="none", mfc="white", mec=JOKI, mew=2, ms=9, label="Kaivokselan kynnys"),
    ]
    fig.legend(handles=selite, loc="lower center", ncol=6, fontsize=12.5, frameon=False, bbox_to_anchor=(0.5, 0.04))
    fig.text(0.5, 0.008, lahderivi(a), fontsize=10, color=k.HUOM, ha="center", va="bottom")
    fig.subplots_adjust(left=0.012, right=0.988, bottom=0.085, top=0.965, wspace=0.03, hspace=0.08)
    tallenna(fig, p["kuvat"] / "sarja.png", valokuva=True)


def pehmeat_luokat(ero: np.ndarray, sumennus: float) -> np.ndarray:
    """Korkeusluokat RGBA-kuvana, jossa luokkien rajat häivytetään. Yli 10 metrin alue on läpinäkyvä."""
    luokka = np.digitize(ero, REM_RAJAT[1:])
    kuva = np.zeros((*ero.shape, 4))
    for i, vari in enumerate(REM_VARIT):
        osuus = gaussian_filter((luokka == i).astype("float32"), sumennus)
        kuva[..., :3] += osuus[..., None] * np.array(to_rgb(vari))
        kuva[..., 3] += osuus
    kuva[..., :3] /= np.maximum(kuva[..., 3:], 1e-6)
    kuva[..., 3] *= 0.66
    return np.clip(kuva, 0, 1)


def mutka(joet: gpd.GeoDataFrame, a: dict, p: dict) -> None:
    z, ext = lue(p["interim"] / "mutka_2m.tif")
    ero, _ = lue(p["processed"] / "mutka_rem_2m.tif")
    fig = plt.figure(figsize=(16, 19.8), dpi=100, facecolor="white")
    ax = fig.add_axes([0.01, 0.035, 0.98, 0.955])
    ax.imshow(varjo(z, 2, 3), cmap="gray", extent=ext, vmin=-0.2, vmax=1.1)
    ax.imshow(pehmeat_luokat(ero, 5), extent=ext)
    nyky, vanha = (LineString(viiva).buffer(20) for viiva in joen_viivat(joet, 2200))
    rajat = (ext[0], ext[2], ext[1], ext[3])
    piirra_vesi(ax, [(vanha, 3, 0.5), (nyky, 2, 0.95)], rajat, (1600, 1920), JOKI)
    for nimi, kohde, paikka in (
        ("Vantaankoski", (382070, 6686080), (381500, 6685700)),
        ("Pitkäkoski", (384000, 6683310), (384150, 6682750)),
        ("Kaivokselan kynnys, 21 m", a["kynnys"], (381350, 6684350)),
        ("Vanha uoma\n(Mätäjoki)", (381725, 6681735), (381050, 6681950)),
        ("Nykyinen uoma", (382960, 6684400), (382330, 6684800)),
    ):
        ax.annotate(nimi, kohde, paikka, fontsize=18, ha="center", bbox=LAATIKKO, arrowprops={"arrowstyle": "-"})
    ax.text(383520, 6684050, "Silvolan\ntekojärvi", fontsize=16, ha="center", va="center", bbox=LAATIKKO)
    ax.set_xlim(ext[:2])
    ax.set_ylim(ext[2:])
    ax.add_patch(plt.Rectangle((383020, 6680560), 2420, 330, fc="white", alpha=0.88, zorder=7))
    k.mittakaavapalkki(ax, 383130, 6680640, 2, 55, fontsize=14)
    selite = [Patch(fc=v, label=n) for v, n in zip(REM_VARIT, REM_NIMET, strict=True)]
    selite += [Patch(fc=JOKI, label="Nykyinen uoma"), Patch(fc=JOKI, alpha=0.5, label="Vanha uoma")]
    ax.legend(handles=selite, title="Korkeus Vantaanjoen pinnasta\n(harmaa: yli 10 m)", loc="upper right", fontsize=15,
              title_fontsize=15, framealpha=0.92, edgecolor="none")  # fmt: skip
    k.siivoa_akselit(ax)
    rivi = f"Aineisto: {AINEISTO.format(ladattu=a['ladattu'])} · ETRS-TM35FIN (EPSG:3067), N2000 · Markus Valo"
    fig.text(0.5, 0.01, rivi, fontsize=11, color=k.HUOM, ha="center", va="bottom")
    tallenna(fig, p["kuvat"] / "mutka.png", valokuva=True)


def profiili(t: dict, profiilit: pd.DataFrame, a: dict, p: dict) -> None:
    fig = plt.figure(figsize=(16, 8.4), dpi=100, facecolor="white")
    ax = fig.add_axes([0.06, 0.16, 0.92, 0.8])
    v, m = (profiilit[profiilit["uoma"] == n] for n in ("Vantaanjoki", "Mätäjoki"))
    alku = t["haara_km"] + 0.8  # kynnyksen kohdalla uomien väli on noin 0,8 km
    nyky, vanha = "#0b5cad", "#5aaef0"
    tyyli = {"lw": 4, "solid_capstyle": "round", "solid_joinstyle": "round"}
    # Kynnys: kolme mitattua korkeutta, välit pehmeällä käyrällä, joka ei ylitä niitä.
    kx = [t["haara_km"], t["haara_km"] + 0.3, alku]
    x = np.linspace(kx[0], kx[-1], 100)
    kz = PchipInterpolator(kx, [t["joki_mutkassa_m"], t["kynnys_m"], t["matajoki_alku_m"]])(x)
    ax.plot(x, kz, color=vanha, lw=3, ls=(0, (1, 1.6)), dash_capstyle="round")
    for q, siirto, vari in ((m, alku, vanha), (v, 0, nyky)):
        xy = pehmenna(q[["matka_m", "pinta_m"]].to_numpy(), 80)
        ax.plot(siirto + xy[:, 0] / 1000, xy[:, 1], color=vari, **tyyli)
    kynnys = f"Kaivokselan kynnys, {k.luku(t['kynnys_m'], 0)} m"
    for x, y, teksti, vari in (
        (5.2, 22.3, "Vantaankoski", k.TEKSTI),
        (8.6, 12.8, "Pitkäkoski", k.TEKSTI),
        (t["haara_km"] + 0.15, 21.5, kynnys, k.TEKSTI),
        (13.4, 16.3, "Vanha uoma (Mätäjoki)", "#2f7fc4"),
        (13.7, 6.1, "Nykyinen uoma", nyky),
        (17.6, 9.3, "Pitäjänmäen putous", k.TEKSTI),
        (18.2, 6.1, "Vanhankaupunginkoski", k.TEKSTI),
    ):
        ax.text(x, y, teksti, fontsize=17, color=vari)
    ax.set_xlabel("Etäisyys Vantaanjokea pitkin kartan pohjoisreunasta (km)", fontsize=15)
    ax.set_ylabel("Korkeus (m, N2000)", fontsize=15)
    ax.set_ylim(0, 27)
    ax.set_xlim(0, v["matka_m"].max() / 1000 + 0.3)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: k.luku(x)))
    ax.set_xticks(range(0, 23, 5))
    ax.tick_params(labelsize=14)
    ax.grid(axis="y", color="#e5e5e5")
    for reuna in ("top", "right"):
        ax.spines[reuna].set_visible(False)
    rivi = f"Aineisto: {AINEISTO.format(ladattu=a['ladattu'])} · N2000 · Markus Valo"
    fig.text(0.5, 0.015, rivi, fontsize=10.5, color=k.HUOM, ha="center")
    tallenna(fig, p["kuvat"] / "profiili.png")


def aja() -> int:
    a = asetukset()
    p = polut(a)
    p["kuvat"].mkdir(parents=True, exist_ok=True)
    t = json.loads((p["julkaisu"] / "tulokset.json").read_text(encoding="utf-8"))
    meret = gpd.read_file(p["processed"] / "vaiheet.gpkg", layer="meri")
    joet = gpd.read_file(p["processed"] / "vaiheet.gpkg", layer="joki")
    profiilit = pd.read_csv(p["processed"] / "profiilit.csv")
    z, ext = lue(p["interim"] / "keskiarvo_10m.tif")
    tausta = varjo(z, a["ruutu_m"], 4)
    kansikuva(joet, a, p, (1920, 1080), "nostokuva.png")
    kansikuva(joet, a, p, (1200, 630), "jakokuva.png")
    lahti(gpd.read_file(p["processed"] / "vaiheet.gpkg", layer="lahti"), joet, a, p)
    sarja(tausta, ext, meret, joet, a, p)
    mutka(joet, a, p)
    profiili(t, profiilit, a, p)
    logger.info("Kuvat: %s", p["kuvat"])
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
