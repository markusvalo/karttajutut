"""Tuulivoiman 1 250 metrin etäisyyssääntö kasvukolmion maakunnissa.

Vaiheet (repon juuresta):
    pixi run tuulivoima-hae     # verkkohaut → data/raw, data/interim (noin 15–30 min)
    pixi run tuulivoima-laske   # rasterianalyysi → tulokset.json ja luokkarasterit
    pixi run tuulivoima-kuvat   # julkaisun kuvat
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
