"""Vaihe 2: vastapiste maapallon massakeskipisteen kautta. Aja: ``python -m analyysit.antipodit.laske``.

Piste muunnetaan ECEF-koordinaateiksi (origo massakeskipisteessä, metrit). Vastapiste on samalla suoralla origon
toisella puolella. Sen pituusaste on aina λ + 180°, ja leveysaste ratkaistaan iteroimalla, koska korkeus ellipsoidista
on eri.
"""

from __future__ import annotations

import base64
import json
import logging
import math
import re
import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np

from analyysit.antipodit import asetukset, polut

logger = logging.getLogger(__name__)

RIVIT, SARAKKEET = 721, 1440  # EGM96, 15 kaariminuutin hila: rivi 0 = 90° N, sarake 0 = 0° E


def lue_geoidi(polku: Path) -> np.ndarray:
    """Geoidin korkeus ellipsoidista metreinä. egm96-universal: base64, int16 (big-endian), senttimetrejä."""
    data = re.search(r'var data = "([A-Za-z0-9+/=]+)"', polku.read_text(encoding="utf-8"))
    if data is None:
        raise ValueError(f"{polku.name}: geoidihilaa ei löydy.")
    return np.frombuffer(base64.b64decode(data[1]), ">i2").reshape(RIVIT, SARAKKEET) / 100


def geoidikorkeus(hila: np.ndarray, lon: float, lat: float) -> float:
    """Bilineaarinen interpolointi hilasta."""
    r, s = (90 - lat) * 4, (lon % 360) * 4
    i, j = min(int(r), RIVIT - 2), int(s)
    dr, ds, k = r - i, s - j, (j + 1) % SARAKKEET
    yla = hila[i, j] * (1 - ds) + hila[i, k] * ds
    ala = hila[i + 1, j] * (1 - ds) + hila[i + 1, k] * ds
    return float(yla * (1 - dr) + ala * dr)


def ecef(lon: float, lat: float, h: float, ellipsoidi: dict) -> np.ndarray:
    """Maantieteelliset koordinaatit (asteet, korkeus ellipsoidista) → ECEF (m)."""
    f = 1 / ellipsoidi["f_kaanteinen"]
    e2 = 2 * f - f * f
    fii, lam = math.radians(lat), math.radians(lon)
    nyy = ellipsoidi["a"] / math.sqrt(1 - e2 * math.sin(fii) ** 2)
    return np.array(
        [
            (nyy + h) * math.cos(fii) * math.cos(lam),
            (nyy + h) * math.cos(fii) * math.sin(lam),
            (nyy * (1 - e2) + h) * math.sin(fii),
        ]
    )


def vastapiste(r1: np.ndarray, lon: float, lat: float, korkeus: Callable[[float], float], ellipsoidi: dict) -> float:
    """Vastapisteen leveysaste, kun korkeus(leveysaste) on pinnan korkeus ellipsoidista pituusasteella lon + 180°."""

    def geosentrinen(r: np.ndarray) -> float:
        return math.atan2(r[2], math.hypot(r[0], r[1]))

    tavoite, lat2 = -geosentrinen(r1), -lat
    for _ in range(15):
        lat2 -= math.degrees(geosentrinen(ecef(lon + 180, lat2, korkeus(lat2), ellipsoidi)) - tavoite)
    return lat2


def siirtyma_mm(lat2: float, lat: float) -> float:
    """Leveysasteen ero peilikuvaan (−lat) millimetreinä; 1° on noin 111,32 km. Negatiivinen = etelään."""
    return (lat2 + lat) * 111_320_000


def laske(a: dict, hila: np.ndarray) -> dict:
    lon, lat, ell = a["piste"]["lon"], a["piste"]["lat"], a["ellipsoidi"]
    lon2 = lon + 180
    n1 = geoidikorkeus(hila, lon, lat)
    r1 = ecef(lon, lat, n1, ell)
    lat2 = vastapiste(r1, lon, lat, lambda y: geoidikorkeus(hila, lon2, y), ell)
    n2 = geoidikorkeus(hila, lon2, lat2)
    r2 = ecef(lon2, lat2, n2, ell)

    maa = a["maanpinta_m"]
    r1_maa = ecef(lon, lat, n1 + maa["neiva"], ell)
    lat2_maa = vastapiste(r1_maa, lon, lat, lambda y: n2 + maa["palembang"], ell)

    kulma = math.degrees(math.atan2(np.linalg.norm(np.cross(r1, r2)), r1 @ r2))
    return {
        "neiva": {
            "lon": lon,
            "lat": lat,
            "geoidi_m": round(n1, 3),
            "ecef_m": np.round(r1, 3).tolist(),
            "etaisyys_keskipisteesta_m": round(float(np.linalg.norm(r1)), 3),
        },
        "palembang": {
            "lon": round(lon2, 6),
            "lat": round(lat2, 9),
            "geoidi_m": round(n2, 3),
            "ecef_m": np.round(r2, 3).tolist(),
            "etaisyys_keskipisteesta_m": round(float(np.linalg.norm(r2)), 3),
        },
        "kulma_astetta": round(kulma, 9),
        "janne_m": round(float(np.linalg.norm(r1 - r2)), 3),
        "siirtyma_geoidi_mm": round(siirtyma_mm(lat2, lat), 2),
        "siirtyma_maanpinta_mm": round(siirtyma_mm(lat2_maa, lat), 1),
        "maanpinta_m": maa,
    }


def aja() -> int:
    a = asetukset()
    p = polut(a)
    tulokset = laske(a, lue_geoidi(p["raw"] / "egm96-universal.cjs.js"))
    teksti = json.dumps(tulokset, ensure_ascii=False, indent=2) + "\n"
    (p["julkaisu"] / "tulokset.json").write_text(teksti, encoding="utf-8")
    logger.info("%s", teksti)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
