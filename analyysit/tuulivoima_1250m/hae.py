"""Vaihe 1: hae lähteet (verkko). Aja repon juuresta: ``python -m analyysit.tuulivoima_1250m.hae``.

Tuottaa:
    data/raw/<data>/<lähde>/<lähde>.parquet   rajat ja kaavat (paikka.lahteet.tallenna_raaka)
    data/raw/<data>/rakennukset.parquet       Ryhdin asuin- ja vapaa-ajan rakennukset, pisteet x, y (EPSG:3067)
    data/raw/<data>/hankkeet.parquet          rakentamisluvan saaneet uudet asuinrakennukset
    data/interim/<data>/maa_ala.gpkg          maakunnittain koottu maa-ala (postinumeroalueista)
    data/interim/<data>/tuulivoima_alueet.gpkg maakuntakaavojen tuulivoima-alueet
"""

from __future__ import annotations

import logging
import sys

import geopandas as gpd
import pandas as pd
from paikka import crs, lahteet, tarkistus

from analyysit.tuulivoima_1250m import asetukset, polut
from karttajutut import virtahaku

logger = logging.getLogger(__name__)

RAKENNUSKENTAT = ["rakennusavain", "paaasiallinen_kayttotarkoitus", "elinkaaren_tila", "kunta"]
HANKEKENTAT = ["rakennusavain", "paaasiallinen_kayttotarkoitus", "toimenpiteen_tila", "paatospaivamaara"]


def cql_lista(kentta: str, arvot: list[str]) -> str:
    """CQL-text: kentta IN ('a','b'); heittomerkit kahdennetaan."""
    return f"{kentta} IN ({','.join(repr_cql(a) for a in arvot)})"


def repr_cql(arvo: str) -> str:
    return "'" + arvo.replace("'", "''") + "'"


def tuulivoima_alueet(gdf: gpd.GeoDataFrame, maakunta: str) -> gpd.GeoDataFrame:
    """Poimi maakuntakaavasta tuulivoima-alueet (merkintä tv) ilman selvitysalueita.

    Kenttänimet vaihtelevat liitoittain (kohteenNimi/Kohde, kaavanNimi/Kaava).
    """
    sarakkeet = {c.lower(): c for c in gdf.columns}
    merkinta = gdf[sarakkeet["kaavamerkl"]].astype(str).str.strip().str.lower()
    kuvaus = gdf[sarakkeet["kuvaus"]].astype(str) if "kuvaus" in sarakkeet else pd.Series("", index=gdf.index)
    valinta = merkinta.str.fullmatch(r"tv(-?\d+)?") & ~kuvaus.str.contains("selvitysalue", case=False)
    nimi = next(sarakkeet[k] for k in ("kohteennimi", "kohde") if k in sarakkeet)
    kaava = next(sarakkeet[k] for k in ("kaavannimi", "kaava") if k in sarakkeet)
    tulos = gdf.loc[valinta, [nimi, kaava, "geometry"]].rename(columns={nimi: "nimi", kaava: "kaava"})
    tulos["maakunta"] = maakunta
    return gpd.GeoDataFrame(tulos, geometry="geometry", crs=gdf.crs)


def aja() -> int:
    a = asetukset()
    p = polut(a)
    rekisteri = lahteet.lataa_rekisteri(p["rekisteri"])
    for k in ("raw", "interim"):
        p[k].mkdir(parents=True, exist_ok=True)

    # Rajat ja maa-ala (TM35FIN).
    maakunnat = crs.muunna(lahteet.hae(rekisteri[a["maa_ala"]["maakunnat"]]), a["epsg"])
    kunnat = crs.muunna(lahteet.hae(rekisteri[a["maa_ala"]["kunnat"]]), a["epsg"])
    pno = crs.muunna(lahteet.hae(rekisteri[a["maa_ala"]["lahde"]]), a["epsg"])
    for gdf, tunniste in ((maakunnat, "maakunnat"), (kunnat, "kunnat"), (pno, "lahde")):
        lahteet.tallenna_raaka(gdf, rekisteri[a["maa_ala"][tunniste]], p["raw"])

    valitut = maakunnat[maakunnat["maakunta"].isin(a["maakunnat"])]
    kp = kunnat.copy()
    kp["geometry"] = kunnat.representative_point()
    kp = gpd.sjoin(kp, valitut[["maakunta", "geometry"]], predicate="within")
    kunta_maakunta = dict(zip(kp["kunta"].astype(str).str.zfill(3), kp["maakunta"], strict=True))
    pno["maakunta"] = pno["kuntanro"].astype(str).str.zfill(3).map(kunta_maakunta)
    maa = pno[pno["maakunta"].notna()].dissolve(by="maakunta").reset_index()[["maakunta", "geometry"]]
    maa["nimi"] = maa["maakunta"].map(a["maakunnat"])
    tarkistus.varmista(tarkistus.tarkista(maa, pakolliset=["maakunta", "nimi"]))
    maa.to_file(p["interim"] / "maa_ala.gpkg", driver="GPKG")
    logger.info("Maa-ala: %s", {r.nimi: round(r.geometry.area / 1e6) for r in maa.itertuples()})

    # Maakuntakaavojen tuulivoima-alueet.
    osat = []
    for tunniste, maakunta in a["tuulivoima_alueet"].items():
        kaava = crs.muunna(lahteet.hae(rekisteri[tunniste]), a["epsg"])
        lahteet.tallenna_raaka(kaava, rekisteri[tunniste], p["raw"])
        tv = tuulivoima_alueet(kaava, maakunta)
        logger.info("%s: %d tuulivoima-aluetta", maakunta, len(tv))
        osat.append(tv)
    tv = gpd.GeoDataFrame(pd.concat(osat, ignore_index=True), crs=a["epsg"])
    tarkistus.varmista(tarkistus.tarkista(tv, pakolliset=["nimi", "maakunta"]))
    tv.to_file(p["interim"] / "tuulivoima_alueet.gpkg", driver="GPKG")

    # Rakennukset ja hankkeet: rajaus etäisyyden verran maa-alaa laajempana, WGS84-asteina (OGC API bbox).
    reunus = gpd.GeoDataFrame(geometry=[maa.union_all().buffer(a["etaisyys_m"] + 500).envelope], crs=a["epsg"])
    bbox = tuple(float(v) for v in crs.muunna(reunus, 4326).total_bounds)
    r = a["rakennukset"]
    virtahaku.hae_pisteet(
        rekisteri[r["lahde"]],
        bbox,
        RAKENNUSKENTAT,
        "rakennusavain",
        p["raw"] / "rakennukset.parquet",
        cql=cql_lista("paaasiallinen_kayttotarkoitus", r["asuin"] + r["vapaa_ajan"]),
    )
    h = a["hankkeet"]
    virtahaku.hae_pisteet(
        rekisteri[h["lahde"]],
        bbox,
        HANKEKENTAT,
        "rakennusavain",
        p["raw"] / "hankkeet.parquet",
        cql=(
            f"toimenpiteen_laji = {repr_cql(h['toimenpide'])} AND {cql_lista('toimenpiteen_tila', h['tilat'])}"
            f" AND {cql_lista('paaasiallinen_kayttotarkoitus', r['asuin'] + r['vapaa_ajan'])}"
        ),
        rinnakkain=3,
    )
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        sys.exit(aja())
    except tarkistus.TarkistusVirhe as e:
        logger.error("Aineisto ei läpäissyt tarkistusta:\n%s", e)
        sys.exit(1)
