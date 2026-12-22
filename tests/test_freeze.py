"""Julkaistun jutun jäädytetty teksti (_freeze/) vastaa lähdettä (ei verkkoa).

Julkaisu näyttää _freeze/-kansion tekstin, vaikka index.qmd olisi muuttunut. Quarto tallentaa sinne lähdetiedoston
MD5-tiivisteen, joten vanhentunut teksti huomataan vertaamalla sitä. Luonnokset ohitetaan: niiden sivu on tyhjä.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
import yaml

JUURI = Path(__file__).resolve().parents[1]
JUTUT = sorted((JUURI / "posts").glob("*/index.qmd"))


def test_juttuja_loytyy() -> None:
    assert JUTUT


@pytest.mark.parametrize("juttu", JUTUT, ids=lambda p: p.parent.name)
def test_jaadytetty_teksti_on_ajan_tasalla(juttu: Path) -> None:
    lahde = juttu.read_bytes()
    if yaml.safe_load(lahde.decode("utf-8").split("---")[1]).get("draft"):
        pytest.skip("luonnos")
    korjaus = f"Aja `pixi run renderoi {juttu.relative_to(JUURI).as_posix()}` ja commitoi myös _freeze/."
    jaadytetty = JUURI / "_freeze" / "posts" / juttu.parent.name / "index" / "execute-results" / "html.json"
    assert jaadytetty.exists(), f"_freeze/ puuttuu. {korjaus}"
    tiiviste = json.loads(jaadytetty.read_text(encoding="utf-8"))["hash"]
    assert tiiviste == hashlib.md5(lahde).hexdigest(), f"Sivusto näyttäisi vanhan tekstin. {korjaus}"
