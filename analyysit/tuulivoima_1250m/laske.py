"""Vaihe 2: rasterianalyysi (ei verkkoa). Aja: ``python -m analyysit.tuulivoima_1250m.laske``.

Laskee kahdessa muunnelmassa (A: asuinrakennukset lakitekstin mukaan, B: lisäksi vapaa-ajan asunnot), mikä osa
maa-alasta on yli etäisyyden päässä, ja tallentaa:
    <julkaisu>/tulokset.json                        luvut julkaisuun (pieni, Gitissä)
    data/processed/<data>/luokat_{A,B}.tif          luokkarasteri (karttajutut.rasteri-luokat), EPSG:3067
"""

from __future__ import annotations

import json
import logging
import sys

import geopandas as gpd
import pandas as pd
import rasterio

from analyysit.tuulivoima_1250m import asetukset, polut
from karttajutut import rasteri

logger = logging.getLogger(__name__)


def pisteet(a: dict, p: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Asuin- ja vapaa-ajan rakennusten pisteet (olemassa olevat ja rakentamisluvan saaneet hankkeet)."""
    r = a["rakennukset"]
    rak = pd.read_parquet(p["raw"] / "rakennukset.parquet")
    rak = rak[~rak["elinkaaren_tila"].isin(r["poistuneet"])]
    hank = pd.read_parquet(p["raw"] / "hankkeet.parquet")
    kaikki = pd.concat([rak, hank], ignore_index=True).drop_duplicates("rakennusavain")
    tyyppi = kaikki["paaasiallinen_kayttotarkoitus"]
    return kaikki[tyyppi.isin(r["asuin"])], kaikki[tyyppi.isin(r["vapaa_ajan"])]


def laske(a: dict, p: dict) -> dict:
    maa = gpd.read_file(p["interim"] / "maa_ala.gpkg")
    tv = gpd.read_file(p["interim"] / "tuulivoima_alueet.gpkg")
    koodit = {m: i + 1 for i, m in enumerate(a["maakunnat"])}
    ruudukko = rasteri.Ruudukko.rajauksesta(maa.total_bounds, a["ruutu_m"], reunus_m=a["etaisyys_m"] + 500)
    mk = rasteri.alueet_rasteriksi(
        ruudukko, ((g, koodit[m]) for m, g in zip(maa["maakunta"], maa.geometry, strict=True))
    )
    maa_r = mk > 0
    tv_r = rasteri.alueet_rasteriksi(ruudukko, ((g, 1) for g in tv.geometry)).astype(bool)
    asuin, vapaa = pisteet(a, p)
    m_asuin = rasteri.pisteet_rasteriksi(ruudukko, asuin["x"].to_numpy(), asuin["y"].to_numpy())
    m_vapaa = rasteri.pisteet_rasteriksi(ruudukko, vapaa["x"].to_numpy(), vapaa["y"].to_numpy())
    km2 = ruudukko.ruutu_km2

    tulos: dict = {
        "parametrit": {k: a[k] for k in ("epsg", "etaisyys_m", "ruutu_m", "min_yhtenainen_km2")},
        "pisteet": {"asuin": len(asuin), "vapaa_ajan": len(vapaa)},
        "maa_km2": float(maa_r.sum() * km2),
        "tv_alueet": {
            "lkm": {k: int(v) for k, v in tv["maakunta"].value_counts().items()},
            "maalla_km2": float((tv_r & maa_r).sum() * km2),
        },
        "maakunnat": {},
    }
    profiili = {
        "driver": "GTiff",
        "height": ruudukko.korkeus,
        "width": ruudukko.leveys,
        "count": 1,
        "dtype": "uint8",
        "crs": f"EPSG:{a['epsg']}",
        "transform": ruudukko.muunnos,
        "compress": "deflate",
        "nodata": 0,
    }
    p["processed"].mkdir(parents=True, exist_ok=True)
    for nimi, lahteet_r in {"A": m_asuin, "B": m_asuin | m_vapaa}.items():
        lahella = rasteri.lahialue(lahteet_r, a["etaisyys_m"], a["ruutu_m"])
        luokat, alat = rasteri.luokittele(maa_r, lahella, a["ruutu_m"], a["min_yhtenainen_km2"])
        del lahella
        vapaa_r = luokat >= rasteri.VAPAA_PIENI
        tulos[nimi] = {
            "vapaa_km2": float(vapaa_r.sum() * km2),
            "vapaa_pct": float(100 * vapaa_r.sum() / maa_r.sum()),
            "yhtenaisia_alueita": int((alat >= a["min_yhtenainen_km2"]).sum()),
            "suurin_km2": float(alat.max()) if alat.size else 0.0,
        }
        for m, i in koodit.items():
            r = mk == i
            d = tulos["maakunnat"].setdefault(
                a["maakunnat"][m], {"maa_km2": float(r.sum() * km2), "tv_maalla_km2": float((tv_r & r).sum() * km2)}
            )
            d[nimi] = {
                "vapaa_km2": float((vapaa_r & r).sum() * km2),
                "vapaa_pct": float(100 * (vapaa_r & r).sum() / r.sum()),
            }
        with rasterio.open(p["processed"] / f"luokat_{nimi}.tif", "w", **profiili) as dst:
            dst.write(luokat, 1)
        logger.info("%s: vapaa %.1f %% (%.0f km²)", nimi, tulos[nimi]["vapaa_pct"], tulos[nimi]["vapaa_km2"])
    return tulos


def aja() -> int:
    a = asetukset()
    p = polut(a)
    tulos = laske(a, p)
    p["julkaisu"].mkdir(parents=True, exist_ok=True)
    (p["julkaisu"] / "tulokset.json").write_text(json.dumps(tulos, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    sys.exit(aja())
