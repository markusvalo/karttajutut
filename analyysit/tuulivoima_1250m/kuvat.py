"""Vaihe 3: julkaisun kuvat (ei verkkoa). Aja: ``python -m analyysit.tuulivoima_1250m.kuvat``.

Tuottaa kansioon <julkaisu>/kuvat/:
    nostokuva.png     1920×1080, kaksi pienoiskarttaa ja isot luvut (LinkedIn-artikkelin kansi)
    jakokuva.png      1200×630, sama linkkikorttiin (og:image, LinkedIn ja Facebook)
    kartta.png        maakunnat, luokat ja maakuntakaavojen tuulivoima-alueet
    maakunnittain.png pylväät maakunnittain, muunnelmat A ja B
    ita-uusimaa.png   Uudenmaan tuulivoima-alueet lähempää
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
import rasterio
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from paikka import crs
from rasterio.enums import Resampling
from rasterio.windows import bounds as ikkunan_rajat
from rasterio.windows import from_bounds

from analyysit.tuulivoima_1250m import asetukset, polut
from karttajutut import kartta as k

logger = logging.getLogger(__name__)

LAHDERIVI = (
    "Aineistot: Ryhti/RYTJ avoimet rakennukset ja rakennushankkeet (SYKE, CC BY 4.0, haettu {haettu}) · "
    "maakuntakaavat: Uudenmaan liitto, Lounaistieto (HAME-yhdistelmät)\n"
    "Tilastokeskus 2026 (CC BY 4.0) · ETRS-TM35FIN, {ruutu} m rasteri · Markus Valo"
)
SELITE = [
    Patch(fc=k.HARMAA, label="Alle 1 250 m asuinrakennuksesta"),
    Patch(fc=k.ORANSSI_VAALEA, label="Yli 1 250 m, pieni alue (< 1 km²)"),
    Patch(fc=k.ORANSSI, label="Yli 1 250 m, yhtenäinen alue ≥ 1 km²"),
    Patch(fc="none", ec=k.VIOLETTI, lw=1.8, label="Maakuntakaavan tuulivoima-alue"),
]
KAUPUNGIT_LONLAT = {
    "Helsinki": (24.938, 60.170),
    "Turku": (22.267, 60.451),
    "Tampere": (23.761, 61.498),
    "Hämeenlinna": (24.464, 60.996),
}
ITA_UUSIMAA_LONLAT = {
    "Porvoo": (25.665, 60.393),
    "Loviisa": (26.226, 60.457),
    "Askola": (25.600, 60.530),
    "Lapinjärvi": (26.200, 60.624),
    "Myrskylä": (25.850, 60.668),
}
ITA_UUSIMAA = (395_000, 6_683_000, 500_000, 6_738_000)
NOSTOKUVA_PX = (1920, 1080)  # LinkedInin oman artikkelin kansi
JAKOKUVA_PX = (1200, 630)  # linkkikortti (og:image), LinkedIn ja Facebook, 1,91:1


def tm35(paikat: dict[str, tuple[float, float]]) -> dict[str, tuple[float, float]]:
    """WGS84 lon/lat → TM35FIN (EPSG:3067) paikka.crs.muunna()-funktiolla. Akselijärjestys x=itä, y=pohjoinen."""
    gdf = gpd.GeoDataFrame(geometry=gpd.points_from_xy(*zip(*paikat.values(), strict=True)), crs=4326)
    pisteet = crs.muunna(gdf, 3067).geometry
    return {n: (pt.x, pt.y) for n, pt in zip(paikat, pisteet, strict=True)}


def lue(polku, kerroin: int = 1, ikkuna=None):
    with rasterio.open(polku) as r:
        if ikkuna:
            w = from_bounds(*ikkuna, transform=r.transform)
            data, b = r.read(1, window=w), ikkunan_rajat(w, r.transform)
            return data, [b[0], b[2], b[1], b[3]]
        data = r.read(1, out_shape=(r.height // kerroin, r.width // kerroin), resampling=Resampling.mode)
        return data, [r.bounds.left, r.bounds.right, r.bounds.bottom, r.bounds.top]


def taustat(ax, naapurit: gpd.GeoDataFrame, luokat, ext) -> None:
    ax.set_facecolor(k.MERI)
    naapurit.plot(ax=ax, color=k.NAAPURI, edgecolor="#bbb", linewidth=0.5, zorder=1)
    ax.imshow(
        np.ma.masked_equal(luokat, 0), cmap=k.LUOKKAVARIT, vmin=0, vmax=3, extent=ext, interpolation="nearest", zorder=2
    )


def kansikuva(t: dict, p: dict, maa: gpd.GeoDataFrame, koko_px: tuple[int, int], tiedosto: str) -> None:
    """Kaksi pienoiskarttaa ja isot luvut. Fontit skaalautuvat kuvan korkeuden mukaan (1080 px = 1)."""
    s = koko_px[1] / 1080
    fig = plt.figure(figsize=(koko_px[0] / 100, koko_px[1] / 100), dpi=100, facecolor="white")
    minx, miny, maxx, maxy = maa.total_bounds
    vari = ListedColormap([(0, 0, 0, 0), "#d3d0cb", k.ORANSSI, k.ORANSSI])
    for i, (nimi, otsake, c) in enumerate(
        (("A", "Asuinrakennukset", k.ORANSSI), ("B", "+ vapaa-ajan asunnot", k.ORANSSI_TUMMA))
    ):
        luokat, ext = lue(p["processed"] / f"luokat_{nimi}.tif", kerroin=3)
        x0 = 0.095 + i * 0.44
        ax = fig.add_axes([x0, 0.085, 0.37, 0.70])
        ax.imshow(np.ma.masked_equal(luokat, 0), cmap=vari, vmin=0, vmax=3, extent=ext, interpolation="antialiased")
        ax.set_xlim(minx - 2000, maxx + 2000)
        ax.set_ylim(miny - 2000, maxy + 2000)
        ax.set_aspect("equal")
        ax.set_axis_off()
        fig.text(
            x0 + 0.185,
            0.80,
            k.prosentti(t[nimi]["vapaa_pct"]),
            fontsize=96 * s,
            fontweight="bold",
            color=c,
            ha="center",
            va="bottom",
        )
        fig.text(x0 + 0.185, 0.055, otsake, fontsize=34 * s, color="#333", ha="center", va="center")
    fig.text(
        0.5,
        0.012,
        "Maa-ala yli 1 250 m:n päässä (alueidenkäyttölaki 68 §), Uusimaa, Varsinais-Suomi, Kanta-Häme ja "
        "Pirkanmaa. Aineistot: Ryhti/RYTJ (SYKE, CC BY 4.0), Tilastokeskus (CC BY 4.0), maakuntaliitot. ETRS-TM35FIN.",
        fontsize=max(10 * s, 7),
        color="#888",
        ha="center",
        va="bottom",
    )
    fig.savefig(p["kuvat"] / tiedosto, dpi=100, facecolor="white")
    plt.close(fig)


def yleiskartta(p: dict, maa, naapurit, tv, valitut, kaikki_mk, lahderivi: str) -> None:
    fig = plt.figure(figsize=(16, 16.8), dpi=100, facecolor="white")
    ax = fig.add_axes([0.01, 0.045, 0.98, 0.945])
    luokat, ext = lue(p["processed"] / "luokat_A.tif", kerroin=2)
    taustat(ax, naapurit, luokat, ext)
    g = maa.set_index("maakunta").geometry
    koodit = list(g.index)
    rajat = [g[a].boundary.intersection(g[b].buffer(60)) for i, a in enumerate(koodit) for b in koodit[i + 1 :]]
    gpd.GeoSeries([r for r in rajat if not r.is_empty], crs=maa.crs).plot(ax=ax, color="#444", linewidth=1.3, zorder=3)
    tv.plot(ax=ax, facecolor="none", edgecolor=k.VIOLETTI, linewidth=1.6, zorder=4)
    for n, (x, y) in tm35(KAUPUNGIT_LONLAT).items():
        ax.plot(x, y, "o", ms=7, color=k.TEKSTI, zorder=7)
        ax.annotate(
            n,
            (x, y),
            xytext=(7, 6),
            textcoords="offset points",
            fontsize=16,
            fontweight="bold",
            zorder=7,
            bbox={"boxstyle": "round,pad=0.15", "fc": "white", "ec": "none", "alpha": 0.75},
        )
    for r in maa.itertuples():
        pt = r.geometry.representative_point()
        ax.text(
            pt.x,
            pt.y,
            r.nimi.upper(),
            fontsize=14,
            color="#444",
            ha="center",
            zorder=6,
            fontweight="bold",
            bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "none", "alpha": 0.6},
        )
    minx, miny, maxx, maxy = maa.total_bounds
    ax.set_xlim(minx - 3000, maxx + 3000)
    ax.set_ylim(miny - 3000, maxy + 3000)
    k.mittakaavapalkki(ax, maxx - 60000, miny + 8000, 50, 2200)
    ax.legend(handles=SELITE, loc="lower left", fontsize=15, frameon=True, framealpha=0.92, edgecolor="none")
    k.siivoa_akselit(ax)
    ia = fig.add_axes([0.84, 0.77, 0.15, 0.21])
    kaikki_mk.plot(ax=ia, color="#d6d3cf", edgecolor="white", linewidth=0.3)
    valitut.plot(ax=ia, color=k.ORANSSI)
    ia.set_axis_off()
    fig.text(0.5, 0.008, lahderivi, fontsize=10, color=k.HUOM, ha="center", va="bottom")
    fig.savefig(p["kuvat"] / "kartta.png", dpi=100, facecolor="white")
    plt.close(fig)


def maakunnittain(t: dict, p: dict, lahderivi: str) -> None:
    mk = t["maakunnat"]
    jarjestys = list(mk)
    koko = k.pt(1600)
    fig = plt.figure(figsize=(16, 15), dpi=100, facecolor="white")
    bx = fig.add_axes([0.03, 0.06, 0.94, 0.68])
    y = np.arange(len(jarjestys))[::-1]
    va = [mk[n]["A"]["vapaa_pct"] for n in jarjestys]
    vb = [mk[n]["B"]["vapaa_pct"] for n in jarjestys]
    bx.barh(y + 0.08, va, height=0.27, color=k.ORANSSI, label="Asuinrakennukset (lakiteksti)")
    bx.barh(y - 0.2, vb, height=0.27, color="#e8a06a", label="+ vapaa-ajan asunnot")
    for yy, a_, b_, n in zip(y, va, vb, jarjestys, strict=True):
        ala = f"{k.prosentti(a_)}  ({k.luku(mk[n]['A']['vapaa_km2'])} km²)"
        bx.text(0, yy + 0.25, n, fontsize=koko, fontweight="bold")
        bx.text(a_ + 0.12, yy + 0.08, ala, va="center", fontsize=koko)
        bx.text(b_ + 0.12, yy - 0.2, k.prosentti(b_), va="center", fontsize=koko, color="#555")
    bx.set_ylim(-0.4, len(jarjestys) - 0.4)
    bx.set_xlim(0, max(va) * 1.5)
    bx.set_xticks([])
    bx.set_yticks([])
    for s in ("top", "right", "bottom"):
        bx.spines[s].set_visible(False)
    fig.legend(loc="upper left", fontsize=koko, frameon=False, bbox_to_anchor=(0.015, 0.875), borderpad=0)
    otsikko = "Osuus maa-alasta yli 1 250 metrin\npäässä asutuksesta"
    fig.text(0.03, 0.98, otsikko, fontsize=koko * 1.15, fontweight="bold", va="top")
    huomio = "Maa-ala sisältää järvet. Maakuntakaavojen tuulivoima-alueita ei ole vähennetty."
    fig.text(0.5, 0.008, f"{huomio}\n{lahderivi}", fontsize=12, color=k.HUOM, ha="center", va="bottom")
    fig.savefig(p["kuvat"] / "maakunnittain.png", dpi=100, facecolor="white")
    plt.close(fig)


def ita_uusimaa(p: dict, maa, naapurit, tv, kunnat, lahderivi: str) -> None:
    fig = plt.figure(figsize=(16, 9.4), dpi=100, facecolor="white")
    ax = fig.add_axes([0.0, 0.06, 1.0, 0.94])
    luokat, ext = lue(p["processed"] / "luokat_A.tif", ikkuna=ITA_UUSIMAA)
    taustat(ax, naapurit, luokat, ext)
    kr = gpd.clip(kunnat.boundary, maa.union_all())
    kr[kr.geom_type.str.contains("Line")].plot(ax=ax, color="white", linewidth=0.9, zorder=3)
    tvu = tv[tv["maakunta"] == "Uusimaa"]
    tvu.plot(ax=ax, facecolor="none", edgecolor=k.VIOLETTI, linewidth=2.6, hatch="///", zorder=4)
    siirrot = {"Lapinjärvi-Loviisa": (25, 40), "Övre-Rikeby": (-40, 45), "Röjsjö": (20, -45)}
    minx, miny, maxx, maxy = ITA_UUSIMAA
    for r in tvu.itertuples():
        pt = r.geometry.representative_point()
        if minx < pt.x < maxx and miny < pt.y < maxy:
            ax.annotate(
                r.nimi,
                (pt.x, pt.y),
                xytext=siirrot.get(r.nimi, (10, 10)),
                textcoords="offset points",
                fontsize=17,
                color=k.VIOLETTI,
                fontweight="bold",
                zorder=6,
                arrowprops={"arrowstyle": "-", "color": k.VIOLETTI, "lw": 1.2},
                bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": "none", "alpha": 0.9},
            )
    for n, (x, y) in tm35(ITA_UUSIMAA_LONLAT).items():
        ax.plot(x, y, "o", ms=6, color=k.TEKSTI, zorder=7)
        ax.annotate(
            n,
            (x, y),
            xytext=(-88, -6) if n == "Lapinjärvi" else (6, -16),
            textcoords="offset points",
            fontsize=14,
            zorder=7,
        )
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    k.mittakaavapalkki(ax, maxx - 22000, miny + 2500, 10, 700)
    selite = [*SELITE[:3], Patch(fc="white", ec=k.VIOLETTI, hatch="///", lw=1.8, label=SELITE[3].get_label())]
    ax.legend(handles=selite, loc="upper left", fontsize=14, frameon=True, framealpha=0.92, edgecolor="none")
    k.siivoa_akselit(ax)
    fig.text(0.5, 0.008, lahderivi, fontsize=9.5, color=k.HUOM, ha="center", va="bottom")
    fig.savefig(p["kuvat"] / "ita-uusimaa.png", dpi=100, facecolor="white")
    plt.close(fig)


def aja() -> int:
    a = asetukset()
    p = polut(a)
    p["kuvat"].mkdir(parents=True, exist_ok=True)
    t = json.loads((p["julkaisu"] / "tulokset.json").read_text(encoding="utf-8"))
    maa = gpd.read_file(p["interim"] / "maa_ala.gpkg")
    tv = gpd.read_file(p["interim"] / "tuulivoima_alueet.gpkg")
    kaikki_mk = gpd.read_parquet(p["raw"] / "tk_maakunnat" / "tk_maakunnat.parquet")
    kunnat = gpd.read_parquet(p["raw"] / "tk_kunnat" / "tk_kunnat.parquet")
    valitut = kaikki_mk[kaikki_mk["maakunta"].isin(a["maakunnat"])]
    naapurit = kaikki_mk[~kaikki_mk["maakunta"].isin(a["maakunnat"])]
    haettu = json.loads((p["raw"] / "tk_maakunnat" / "metatiedot.json").read_text(encoding="utf-8"))["haettu"][:10]
    rivi = LAHDERIVI.format(haettu=haettu, ruutu=a["ruutu_m"])
    kansikuva(t, p, maa, NOSTOKUVA_PX, "nostokuva.png")
    kansikuva(t, p, maa, JAKOKUVA_PX, "jakokuva.png")
    yleiskartta(p, maa, naapurit, tv, valitut, kaikki_mk, rivi)
    maakunnittain(t, p, rivi)
    ita_uusimaa(p, maa, naapurit, tv, kunnat, rivi)
    logger.info("Kuvat: %s", p["kuvat"])
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    sys.exit(aja())
