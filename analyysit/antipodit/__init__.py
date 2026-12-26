"""Antipodit: vanhainkoti Alcalá del Vallessa (Espanja) ja kirkko Aucklandissa maapallon vastakkaisilla puolilla.

Vaiheet (repon juuresta):
    pixi run antipodit-hae     # geoidi, satelliittikuva, rakennukset ja korkeusmallit → data/raw
    pixi run antipodit-etsi    # valinnainen (noin 600 Mt): kaikki päällekkäin osuvat rakennukset → data/processed
    pixi run antipodit-laske   # vastapiste, pudotus ja 3D-mallin mitat → tulokset.json, data/processed
    pixi run antipodit-kuvat   # Blender-kuvat ja jutun kuvat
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
        "processed": JUURI / "data" / "processed" / a["data"],
        "julkaisu": JUURI / a["julkaisu"],
        "kuvat": JUURI / a["julkaisu"] / "kuvat",
        "rekisteri": JUURI / "config" / "lahteet.yaml",
    }
