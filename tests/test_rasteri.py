"""karttajutut.rasteri: etäisyysvyöhyke, kaistat ja luokittelu synteettisellä ruudukolla (ei verkkoa)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from karttajutut import rasteri


def test_ruudukko_kattaa_rajauksen_ja_reunuksen() -> None:
    r = rasteri.Ruudukko.rajauksesta((1003.0, 2007.0, 1990.0, 2990.0), koko_m=25, reunus_m=100)
    assert r.minx == 900 and r.maxy == 3100
    assert r.leveys * 25 >= 1990 + 100 - 900
    assert r.korkeus * 25 >= 3100 - (2007 - 100)


def test_pisteet_osuvat_oikeaan_ruutuun_ja_ulkopuoliset_ohitetaan() -> None:
    r = rasteri.Ruudukko(minx=0, maxy=100, koko_m=10, leveys=10, korkeus=10)
    m = rasteri.pisteet_rasteriksi(r, np.array([5.0, 95.0, -5.0]), np.array([95.0, 5.0, 50.0]))
    assert m[0, 0] and m[9, 9]
    assert m.sum() == 2


def test_lahialueen_pinta_ala_vastaa_ympyraa() -> None:
    koko, etaisyys = 25.0, 1250.0
    lahteet = np.zeros((201, 201), bool)
    lahteet[100, 100] = True
    ala = rasteri.lahialue(lahteet, etaisyys, koko).sum() * koko * koko
    assert ala == pytest.approx(math.pi * etaisyys**2, rel=0.01)


@pytest.mark.parametrize("kaista", [7, 50, 1000])
def test_kaistoittain_sama_kuin_kerralla(kaista: int) -> None:
    rng = np.random.default_rng(1)
    lahteet = rng.random((180, 140)) > 0.995
    kerralla = rasteri.lahialue(lahteet, 250.0, 25.0, kaista=10_000)
    assert np.array_equal(rasteri.lahialue(lahteet, 250.0, 25.0, kaista=kaista), kerralla)


def test_ilman_lahteita_mikaan_ei_ole_lahella() -> None:
    assert not rasteri.lahialue(np.zeros((50, 50), bool), 1250.0, 25.0).any()


def test_luokittelu_erottaa_pienet_ja_yhtenaiset_alueet() -> None:
    maa = np.ones((100, 100), bool)
    lahella = np.ones((100, 100), bool)
    lahella[10:60, 10:60] = False  # 50×50 ruutua × (25 m)² = 1,5625 km²
    lahella[80:82, 80:82] = False  # pieni
    luokat, alat = rasteri.luokittele(maa, lahella, 25.0, min_km2=1.0)
    assert sorted(alat.round(4)) == [0.0025, 1.5625]
    assert luokat[30, 30] == rasteri.VAPAA_YHTENAINEN
    assert luokat[81, 81] == rasteri.VAPAA_PIENI
    assert luokat[0, 0] == rasteri.LAHELLA


def test_meri_ei_kuulu_mihinkaan_luokkaan() -> None:
    maa = np.zeros((10, 10), bool)
    maa[:5] = True
    luokat, _ = rasteri.luokittele(maa, np.zeros((10, 10), bool), 25.0)
    assert (luokat[5:] == rasteri.EI_DATAA).all()
