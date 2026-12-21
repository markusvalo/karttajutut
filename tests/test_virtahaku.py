"""karttajutut.virtahaku: sivutus, kaistojen kaksoiskappaleet ja parametrit valeistunnolla (ei verkkoa)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from paikka.lahteet import Lahde

from karttajutut import virtahaku

LAHDE = Lahde(
    id="testi",
    nimi="Testi",
    tyyppi="ogc_api_features",
    url="https://esim.fi/ogc",
    lisenssi="CC BY 4.0",
    attribuutio="Testi",
    epsg=3067,
    kokoelma="rakennukset",
)


class Vastaus:
    def __init__(self, sisalto: dict) -> None:
        self._sisalto = sisalto

    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict:
        return self._sisalto


class ValeIstunto:
    """Palauttaa kaksi sivua: ensimmäisellä next-linkki. Sama kohde (a) jokaisessa kaistassa."""

    def __init__(self) -> None:
        self.kutsut: list[tuple[str, dict | None]] = []

    def get(self, url: str, params: dict | None = None, timeout: float = 0) -> Vastaus:
        self.kutsut.append((url, params))
        if params is not None:
            return Vastaus(
                {"features": [_kohde("a", 1, 2)], "links": [{"rel": "next", "href": "https://esim.fi/sivu2"}]}
            )
        return Vastaus({"features": [_kohde("b", 3, 4), {"geometry": None, "properties": {"rakennusavain": "c"}}]})


def _kohde(avain: str, x: float, y: float) -> dict:
    return {
        "geometry": {"type": "Point", "coordinates": [x, y]},
        "properties": {"rakennusavain": avain, "kayttotarkoitus": "Pientalo"},
    }


def test_kaistat_kattavat_rajauksen() -> None:
    k = virtahaku.kaistat((20.0, 60.0, 26.0, 62.0), 3)
    assert k[0][0] == 20.0 and k[-1][2] == pytest.approx(26.0) and len(k) == 3


def test_kaista_sivuttaa_ja_ohittaa_geometriattomat() -> None:
    istunto = ValeIstunto()
    df = virtahaku.hae_kaista(LAHDE, (20, 60, 21, 61), ["rakennusavain"], cql="a = 'b'", istunto=istunto)
    assert df["rakennusavain"].tolist() == ["a", "b"]
    assert df[["x", "y"]].values.tolist() == [[1, 2], [3, 4]]
    url, parametrit = istunto.kutsut[0]
    assert url == "https://esim.fi/ogc/collections/rakennukset/items"
    assert parametrit["filter"] == "a = 'b'" and parametrit["crs"].endswith("/3067")
    assert istunto.kutsut[1] == ("https://esim.fi/sivu2", None)


def test_hae_pisteet_poistaa_kaistojen_kaksoiskappaleet(tmp_path: Path) -> None:
    polku = tmp_path / "pisteet.parquet"
    df = virtahaku.hae_pisteet(
        LAHDE, (20, 60, 22, 61), ["rakennusavain"], "rakennusavain", polku, rinnakkain=3, istunto_tehdas=ValeIstunto
    )
    assert sorted(df["rakennusavain"]) == ["a", "b"]
    assert pd.read_parquet(polku).shape == (2, 3)


def test_avain_on_pakollinen(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Avainkenttä"):
        virtahaku.hae_pisteet(LAHDE, (20, 60, 21, 61), ["x"], "rakennusavain", tmp_path / "p.parquet")
