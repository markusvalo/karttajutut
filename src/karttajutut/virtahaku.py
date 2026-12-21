"""OGC API Features -lähteen virtahaku pistetaulukoksi.

`paikka.lahteet.hae()` kokoaa kaikki kohteet muistiin GeoDataFrameksi. Satojentuhansien pisteiden lähteissä
(esim. Ryhdin rakennukset) se on raskas, joten tämä moduuli sivuttaa haun rinnakkaisina kaistoina ja kirjoittaa
vain valitut kentät ja koordinaatit Parquet-tiedostoon. Lähteen URL, kokoelma ja EPSG luetaan lähderekisteristä.

Ehdokas paikka-kirjastoon (virtahaku suurille pistelähteille).
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from paikka.lahteet import Lahde, luo_istunto

logger = logging.getLogger(__name__)

SIVUKOKO = 10_000
YRITYKSET = 6
AIKAKATKAISU_S = 180
Rajaus = tuple[float, float, float, float]


def kaistat(rajaus: Rajaus, n: int) -> list[Rajaus]:
    """Jaa lon/lat-rajaus n pystykaistaan rinnakkaista hakua varten."""
    minx, miny, maxx, maxy = rajaus
    leveys = (maxx - minx) / n
    return [(minx + i * leveys, miny, minx + (i + 1) * leveys, maxy) for i in range(n)]


def _hae_json(istunto: Any, url: str, parametrit: dict[str, Any] | None) -> dict:
    for yritys in range(YRITYKSET):
        try:
            vastaus = istunto.get(url, params=parametrit, timeout=AIKAKATKAISU_S)
            vastaus.raise_for_status()
            return vastaus.json()
        except (requests.RequestException, ValueError) as e:
            if yritys == YRITYKSET - 1:
                raise RuntimeError(f"Haku epäonnistui {YRITYKSET} kertaa: {url}") from e
            logger.warning("Uusi yritys %d: %s", yritys + 1, e)
            time.sleep(5 * (yritys + 1))
    raise AssertionError("ei saavuteta")


def hae_kaista(
    lahde: Lahde,
    rajaus_lonlat: Rajaus,
    kentat: Sequence[str],
    cql: str | None = None,
    istunto: Any | None = None,
) -> pd.DataFrame:
    """Hae yhden kaistan pisteet. Palauttaa kentät sekä sarakkeet x ja y lähteen järjestelmässä."""
    istunto = istunto or luo_istunto()
    url: str | None = f"{lahde.url.rstrip('/')}/collections/{lahde.kokoelma}/items"
    parametrit: dict[str, Any] | None = {
        "f": "json",
        "limit": SIVUKOKO,
        "bbox": ",".join(f"{v:.6f}" for v in rajaus_lonlat),
        "crs": f"http://www.opengis.net/def/crs/EPSG/0/{lahde.epsg}",
    }
    if cql:
        parametrit |= {"filter-lang": "cql-text", "filter": cql}
    rivit: list[list[Any]] = []
    while url:
        sisalto = _hae_json(istunto, url, parametrit)
        for kohde in sisalto.get("features", []):
            geometria = kohde.get("geometry")
            if not geometria:
                continue
            ominaisuudet = kohde.get("properties") or {}
            x, y = geometria["coordinates"][:2]
            rivit.append([ominaisuudet.get(k) for k in kentat] + [x, y])
        url = next((ln["href"] for ln in sisalto.get("links", []) if ln.get("rel") == "next"), None)
        parametrit = None  # next-linkki sisältää parametrit
    return pd.DataFrame(rivit, columns=[*kentat, "x", "y"])


def hae_pisteet(
    lahde: Lahde,
    rajaus_lonlat: Rajaus,
    kentat: Sequence[str],
    avain: str,
    polku: Path,
    cql: str | None = None,
    rinnakkain: int = 6,
    istunto_tehdas: Callable[[], Any] = luo_istunto,
) -> pd.DataFrame:
    """Hae rajauksen pisteet rinnakkaisina kaistoina, poista kaistarajojen kaksoiskappaleet avaimella ja tallenna.

    Args:
        lahde: Lähderekisterin OGC API Features -lähde, jonka koordinaatit palautetaan pisteinä.
        rajaus_lonlat: (minx, miny, maxx, maxy) WGS84-asteina (OGC API:n bbox-parametri).
        kentat: Tallennettavat ominaisuuskentät; `avain` on oltava mukana.
        avain: Yksilöivä kenttä, jolla kaistojen rajalle osuneet kaksoiskappaleet poistetaan.
        polku: Parquet-tiedosto, johon tulos kirjoitetaan.
        cql: Valinnainen CQL-text-suodatin.
        rinnakkain: Kaistojen määrä.
        istunto_tehdas: HTTP-istunnon luova funktio (testeissä korvattavissa).
    """
    if lahde.tyyppi != "ogc_api_features":
        raise ValueError(f"Lähde {lahde.id} ei ole OGC API Features -lähde.")
    if avain not in kentat:
        raise ValueError(f"Avainkenttä {avain} puuttuu kentistä.")
    with ThreadPoolExecutor(rinnakkain) as ex:
        osat = list(
            ex.map(lambda r: hae_kaista(lahde, r, kentat, cql, istunto_tehdas()), kaistat(rajaus_lonlat, rinnakkain))
        )
    df = pd.concat(osat, ignore_index=True).drop_duplicates(avain)
    polku.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(polku, index=False)
    logger.info("%s: %d pistettä → %s", lahde.id, len(df), polku)
    return df
