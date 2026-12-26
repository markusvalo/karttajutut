"""Antipodit: Neiva (Kolumbia) ja Palembang (Indonesia) maapallon vastakkaisilla puolilla.

Vaiheet (repon juuresta):
    pixi run antipodit-hae     # EGM96-geoidihila ja Blue Marble -satelliittikuva → data/raw
    pixi run antipodit-laske   # vastapiste geoidilla ja maanpinnalla → tulokset.json
    pixi run antipodit-kuvat   # nosto- ja jakokuva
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
        "julkaisu": JUURI / a["julkaisu"],
        "kuvat": JUURI / a["julkaisu"] / "kuvat",
        "rekisteri": JUURI / "config" / "lahteet.yaml",
    }
