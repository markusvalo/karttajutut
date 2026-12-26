"""Vaihe 3: nosto- ja jakokuva (ei verkkoa). Aja: ``python -m analyysit.antipodit.kuvat``.

Tuottaa kansioon <julkaisu>/kuvat/:
    nostokuva.png   1920×1080, etusivun listaus
    jakokuva.png    1200×630, linkkikortti

Jutun kolme infografiikkaa (antipodit_*.png) on tehty erikseen, eikä tämä vaihe muuta niitä.
"""

from __future__ import annotations

import json
import logging
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from analyysit.antipodit import asetukset, polut
from karttajutut import kartta as k

logger = logging.getLogger(__name__)

TAUSTA, TEKSTI, HAALEA = "#070c17", "#f8fafc", "#94a3b8"
NEIVA, PALEMBANG = "#f59e0b", "#22d3ee"  # samat värit kuin infografiikoissa
LAHDE = (
    "Satelliittikuva: NASA Blue Marble (2002), public domain · Geoidi: NGA EGM96 · "
    "WGS 84, ortografinen projektio · Markus Valo"
)


def kanta(lon: float, lat: float) -> np.ndarray:
    """Katselusuunnan kantavektorit riveinä: oikea, ylös, katsojaa kohti."""
    lam, fii = math.radians(lon), math.radians(lat)
    return np.array(
        [
            [-math.sin(lam), math.cos(lam), 0],
            [-math.sin(fii) * math.cos(lam), -math.sin(fii) * math.sin(lam), math.cos(fii)],
            [math.cos(fii) * math.cos(lam), math.cos(fii) * math.sin(lam), math.sin(fii)],
        ]
    )


def projisoi(lon: float, lat: float, m: np.ndarray) -> np.ndarray:
    """Pisteen paikka ortografisessa kuvassa (x, y, syvyys), pallon säde 1."""
    lam, fii = math.radians(lon), math.radians(lat)
    return m @ [math.cos(fii) * math.cos(lam), math.cos(fii) * math.sin(lam), math.sin(fii)]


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
    varjo = (0.45 + 0.65 * z)[..., None]
    rgb = np.clip(kuva[rivi, sarake] / 255 * varjo, 0, 1)
    reuna = np.clip((1 - np.sqrt(d2)) * koko / 2, 0, 1)[..., None]
    return np.concatenate([rgb, reuna], axis=-1)


def piirra(a: dict, t: dict, kuva: np.ndarray, leveys: int, korkeus: int, kohde: Path) -> None:
    kork = korkeus / 100  # fonttikoot suhteessa kuvan korkeuteen
    fig = plt.figure(figsize=(leveys / 100, korkeus / 100), dpi=100, facecolor=TAUSTA)
    ax = fig.add_axes((0, 0, 1, 1))
    puoli = leveys / korkeus
    ax.set(xlim=(-puoli, puoli), ylim=(-1, 1))
    ax.axis("off")

    m = kanta(**a["katselu"])
    sade, cy = 0.6, -0.17
    ax.imshow(pallo(kuva, m, 1000), extent=(-sade, sade, cy - sade, cy + sade), interpolation="bilinear", zorder=2)
    # imshow muuttaa akselien rajoja.
    ax.set(xlim=(-puoli, puoli), ylim=(-1, 1))

    paat = []
    for avain, vari, nimi, maa, puolella in (
        ("neiva", NEIVA, "Neiva", "Kolumbia", -1),
        ("palembang", PALEMBANG, "Palembang", "Indonesia", 1),
    ):
        x, y, _ = projisoi(t[avain]["lon"], t[avain]["lat"], m) * sade
        paat.append((x, y + cy))
        ax.plot(x, y + cy, "o", ms=2.2 * kork, mfc="white", mec=vari, mew=0.5 * kork, zorder=5)
        tasaus = "right" if puolella < 0 else "left"
        tx = x + puolella * 0.07
        ax.text(tx, y + cy + 0.01, nimi, color=vari, fontsize=3.7 * kork, weight="bold", ha=tasaus, va="bottom")
        ax.text(tx, y + cy - 0.02, maa, color=TEKSTI, fontsize=2.3 * kork, ha=tasaus, va="top")
    ax.plot(*zip(*paat, strict=True), color="white", lw=0.35 * kork, ls=(0, (4, 3)), zorder=4)

    km = k.luku(t["janne_m"] / 1000)
    ax.text(0, 0.74, f"{km} km", color=TEKSTI, fontsize=8 * kork, weight="bold", ha="center", va="center")
    ax.text(0, 0.53, "suoraan maapallon läpi", color=TEKSTI, fontsize=3 * kork, ha="center", va="center")
    ax.text(0, -0.93, LAHDE, color=HAALEA, fontsize=1.25 * kork, ha="center", va="center")
    fig.savefig(kohde, facecolor=TAUSTA)
    plt.close(fig)
    logger.info("%s", kohde)


def aja() -> int:
    a = asetukset()
    p = polut(a)
    t = json.loads((p["julkaisu"] / "tulokset.json").read_text(encoding="utf-8"))
    kuva = np.asarray(Image.open(p["raw"] / "Land_ocean_ice_2048.jpg").convert("RGB"))
    for nimi, leveys, korkeus in (("nostokuva.png", 1920, 1080), ("jakokuva.png", 1200, 630)):
        piirra(a, t, kuva, leveys, korkeus, p["kuvat"] / nimi)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
