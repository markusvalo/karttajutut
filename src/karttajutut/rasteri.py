"""Etäisyysvyöhykkeet ja pinta-alat metrisessä rasterissa.

Satojentuhansien pisteiden puskurien vektoriyhdiste on hidas. Rasterissa sama tehdään etäisyysmuunnoksella
(scipy.ndimage.distance_transform_edt) kaistoina, jolloin muistinkäyttö pysyy kohtuullisena myös
usean maakunnan alueella 25 metrin ruudulla. Ruudukko on aina metrisessä järjestelmässä (TM35FIN).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
from affine import Affine
from rasterio import features
from rasterio.transform import from_origin
from scipy import ndimage

# Luokat kartoille ja GeoTIFF-tuotteille.
EI_DATAA, LAHELLA, VAPAA_PIENI, VAPAA_YHTENAINEN = 0, 1, 2, 3


@dataclass(frozen=True)
class Ruudukko:
    """Metrinen ruudukko: vasen ylänurkka, ruutukoko ja koko."""

    minx: float
    maxy: float
    koko_m: float
    leveys: int
    korkeus: int

    @classmethod
    def rajauksesta(cls, rajat: Iterable[float], koko_m: float, reunus_m: float = 0.0) -> Ruudukko:
        """Ruudukko, joka kattaa rajauksen (minx, miny, maxx, maxy) ja reunuksen, ruudun kerrannaisiin pyöristettynä."""
        minx, miny, maxx, maxy = rajat
        minx = np.floor((minx - reunus_m) / koko_m) * koko_m
        miny = np.floor((miny - reunus_m) / koko_m) * koko_m
        maxx = np.ceil((maxx + reunus_m) / koko_m) * koko_m
        maxy = np.ceil((maxy + reunus_m) / koko_m) * koko_m
        return cls(float(minx), float(maxy), koko_m, round((maxx - minx) / koko_m), round((maxy - miny) / koko_m))

    @property
    def muunnos(self) -> Affine:
        return from_origin(self.minx, self.maxy, self.koko_m, self.koko_m)

    @property
    def muoto(self) -> tuple[int, int]:
        return (self.korkeus, self.leveys)

    @property
    def ruutu_km2(self) -> float:
        return self.koko_m * self.koko_m / 1e6


def pisteet_rasteriksi(ruudukko: Ruudukko, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Totuusarvorasteri, jossa ruutu on tosi, jos siinä on vähintään yksi piste. Ruudukon ulkopuoliset ohitetaan."""
    sarake = np.floor((np.asarray(x) - ruudukko.minx) / ruudukko.koko_m).astype(np.int64)
    rivi = np.floor((ruudukko.maxy - np.asarray(y)) / ruudukko.koko_m).astype(np.int64)
    ok = (sarake >= 0) & (sarake < ruudukko.leveys) & (rivi >= 0) & (rivi < ruudukko.korkeus)
    maski = np.zeros(ruudukko.muoto, bool)
    maski[rivi[ok], sarake[ok]] = True
    return maski


def alueet_rasteriksi(ruudukko: Ruudukko, geometriat_arvot: Iterable[tuple], dtype: str = "uint8") -> np.ndarray:
    """Polygonit rasteriksi (ruudun keskipiste-sääntö). `geometriat_arvot`: (geometria, arvo)-pareja."""
    return features.rasterize(list(geometriat_arvot), out_shape=ruudukko.muoto, transform=ruudukko.muunnos, dtype=dtype)


def lahialue(lahteet: np.ndarray, etaisyys_m: float, koko_m: float, kaista: int = 1500) -> np.ndarray:
    """Ruudut, joiden keskipiste on enintään `etaisyys_m` päässä jonkin lähderuudun keskipisteestä.

    Etäisyysmuunnos lasketaan päällekkäisinä rivikaistoina, joten muistinkäyttö on luokkaa kaista × leveys.
    Kaistojen reunus on etäisyys ruutuina, joten tulos on sama kuin koko rasterin muunnoksella.
    """
    reunus = int(np.ceil(etaisyys_m / koko_m)) + 2
    raja2 = (etaisyys_m / koko_m) ** 2
    tulos = np.zeros(lahteet.shape, bool)
    for r0 in range(0, lahteet.shape[0], kaista):
        r1 = min(r0 + kaista, lahteet.shape[0])
        a, b = max(0, r0 - reunus), min(lahteet.shape[0], r1 + reunus)
        if not lahteet[a:b].any():
            continue
        d2 = ndimage.distance_transform_edt(~lahteet[a:b]) ** 2
        tulos[r0:r1] = d2[r0 - a : r0 - a + (r1 - r0)] <= raja2
    return tulos


def luokittele(
    maa: np.ndarray, lahella: np.ndarray, koko_m: float, min_km2: float = 1.0
) -> tuple[np.ndarray, np.ndarray]:
    """Luokat (LAHELLA, VAPAA_PIENI, VAPAA_YHTENAINEN) ja vapaiden yhtenäisten alueiden pinta-alat (km²).

    Yhtenäisyys 8-naapuruudella. Palauttaa (luokkarasteri, alueiden pinta-alat km²).
    """
    vapaa = maa & ~lahella
    tunnus, n = ndimage.label(vapaa, structure=np.ones((3, 3)), output=np.int32)
    alat = np.bincount(tunnus.ravel(), minlength=n + 1)[1:] * (koko_m * koko_m / 1e6)
    iso = np.zeros(n + 1, bool)
    iso[1:] = alat >= min_km2
    luokat = np.zeros(maa.shape, "uint8")
    luokat[maa & lahella] = LAHELLA
    luokat[vapaa] = VAPAA_PIENI
    luokat[iso[tunnus]] = VAPAA_YHTENAINEN
    return luokat, alat
