"""Vantaanjoen vanha uoma Mätäjoen laaksossa: muinaiset rantaviivat ja joen reitti.

Vaiheet (repon juuresta):
    pixi run vantaanjoki-hae <kansio>   # käsin ladatut korkeusmallilehdet → data/raw, 10 m rasterit → data/interim
    pixi run vantaanjoki-laske          # uomat, kynnys ja rantaviivat → tulokset.json ja vaiheet.gpkg
    pixi run vantaanjoki-kuvat          # maastokuvat Blenderillä (pinnat, maasto) ja julkaisun kuvat
"""

from __future__ import annotations

from pathlib import Path

import yaml

JUURI = Path(__file__).resolve().parents[2]
ASETUKSET = Path(__file__).with_name("asetukset.yaml")


def asetukset() -> dict:
    return yaml.safe_load(ASETUKSET.read_text(encoding="utf-8"))


def polut(a: dict) -> dict[str, Path]:
    return {
        "raw": JUURI / "data" / "raw" / a["data"],
        "interim": JUURI / "data" / "interim" / a["data"],
        "processed": JUURI / "data" / "processed" / a["data"],
        "julkaisu": JUURI / a["julkaisu"],
        "kuvat": JUURI / a["julkaisu"] / "kuvat",
        "rekisteri": JUURI / "config" / "lahteet.yaml",
    }
