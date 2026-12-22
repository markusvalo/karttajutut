"""Työohje (ohje.qmd): sivustolla mutta ei valikossa, ja komennot vastaavat pixi-tehtäviä (ei verkkoa)."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import yaml

JUURI = Path(__file__).resolve().parents[1]
OHJE = (JUURI / "ohje.qmd").read_text(encoding="utf-8")


def test_ohje_on_sivustolla_mutta_ei_valikossa_eika_hakukoneissa() -> None:
    quarto = yaml.safe_load((JUURI / "_quarto.yml").read_text(encoding="utf-8"))
    assert "ohje.qmd" in quarto["project"]["render"]
    assert "ohje" not in str(quarto["website"]["navbar"])
    meta = yaml.safe_load(OHJE.split("---")[1])
    assert meta["search"] is False
    assert "noindex" in str(meta["include-in-header"])


def test_ohjeen_pixi_tehtavat_ovat_olemassa() -> None:
    tehtavat = tomllib.loads((JUURI / "pixi.toml").read_text(encoding="utf-8"))["tasks"]
    kaytetyt = set(re.findall(r"pixi run ([\w-]+)", OHJE)) - {"python"}
    assert kaytetyt
    assert kaytetyt <= set(tehtavat)


def test_rivilla_on_kaikki_sarakkeet() -> None:
    rivit = re.findall(r"<tr>\n(<td class=\"nro\">.*?)</tr>", OHJE, flags=re.S)
    assert rivit
    for rivi in rivit:
        assert len(re.findall(r"<t[dh][ >]", rivi)) == 7
