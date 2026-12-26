"""Vaihe 1: geoidihila ja satelliittikuva. Aja: ``python -m analyysit.antipodit.hae``."""

from __future__ import annotations

import logging
import sys

from paikka import lahteet

from analyysit.antipodit import asetukset, polut

logger = logging.getLogger(__name__)


def aja() -> int:
    a = asetukset()
    p = polut(a)
    rekisteri = lahteet.lataa_rekisteri(p["rekisteri"])
    for avain in ("geoidi", "satelliittikuva"):
        polku = lahteet.lataa_tiedosto(rekisteri[a[avain]], p["raw"])
        logger.info("%s", polku)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja())
