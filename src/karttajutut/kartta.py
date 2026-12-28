"""Karttojen ja kaavioiden yhteinen tyyli: värit, lukujen muotoilu, mittakaava ja lähderivi.

Värit ovat värisokeille sopivia (oranssi–harmaa–violetti, ei punainen–vihreä). Tekstit suomeksi,
desimaalierotin pilkku ja tuhaterotin välilyönti (CLAUDE.md, Kartografia).
"""

from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle

MERI = "#dfe9f0"
NAAPURI = "#f1efeb"
HARMAA = "#c9c6c1"
ORANSSI_VAALEA = "#f2b880"
ORANSSI = "#c2410c"
ORANSSI_TUMMA = "#9a3412"
VIOLETTI = "#4c1d95"
TEKSTI = "#111111"
HUOM = "#777777"

# Luokat 0–3: ei dataa, lähellä, vapaa pieni, vapaa yhtenäinen (karttajutut.rasteri).
LUOKKAVARIT = ListedColormap([(0, 0, 0, 0), HARMAA, ORANSSI_VAALEA, ORANSSI])

plt.rcParams["font.family"] = "DejaVu Sans"

# Mobiili ensin (CLAUDE.md): 390 px:n näytöllä kuva on noin 340 px leveä, ja olennainen teksti on siinä vähintään 11 px.
KUVA_PUHELIMELLA_PX = 340
TEKSTI_PUHELIMELLA_PX = 11


def pt(leveys_px: int, kerroin: float = 1) -> float:
    """Pienin olennaisen tekstin fonttikoko (pt, dpi 100) kuvassa, jonka leveys on leveys_px."""
    return kerroin * TEKSTI_PUHELIMELLA_PX * leveys_px / KUVA_PUHELIMELLA_PX * 72 / 100


def luku(arvo: float, desimaalit: int = 0) -> str:
    """Suomalainen numeromuoto: 3 041,2 (tuhaterotin välilyönti, desimaalipilkku)."""
    return f"{arvo:,.{desimaalit}f}".replace(",", " ").replace(".", ",")


def prosentti(arvo: float, desimaalit: int = 1) -> str:
    return f"{luku(arvo, desimaalit)} %"


def mittakaavapalkki(ax, x: float, y: float, km: int, korkeus_m: float, fontsize: int = 11) -> None:
    """Kaksiosainen mittakaavapalkki metrisessä järjestelmässä (x, y = vasen alakulma)."""
    puoli = km * 500
    for i in range(2):
        ax.add_patch(
            Rectangle(
                (x + i * puoli, y), puoli, korkeus_m, fc="#222" if i == 0 else "white", ec="#222", lw=0.8, zorder=8
            )
        )
    for v in (0, km // 2, km):
        ax.text(x + v * 1000, y + korkeus_m * 1.7, f"{v}", ha="center", fontsize=fontsize, zorder=8)
    ax.text(x + km * 1060, y, "km", fontsize=fontsize, zorder=8)


def siivoa_akselit(ax) -> None:
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    for reuna in ax.spines.values():
        reuna.set_visible(False)
