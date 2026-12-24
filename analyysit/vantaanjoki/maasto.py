"""Vaihe 4: varjostetut maastokuvat Blenderillä (ei verkkoa). Aja: ``pixi run vantaanjoki-maasto``.

Piirtää jokaisesta data/processed/<data>/maasto/<nimi>.npz-tiedostosta samannimisen PNG-kuvan suoraan ylhäältä, joten
mittakaava säilyy. Blenderin Python-moduuli (bpy) vaatii oman Python-version, joten vaihe ajetaan pixi-ympäristössä
`blender`, eikä moduuli saa tuoda muita kuin siellä olevia kirjastoja (bpy, numpy, pyyaml).
"""

from __future__ import annotations

import logging
import sys
from math import radians
from pathlib import Path

import numpy as np

from analyysit.vantaanjoki import asetukset, polut

logger = logging.getLogger(__name__)


def lineaarinen(vari: np.ndarray) -> np.ndarray:
    """sRGB-väri (0–1) lineaariseksi: Blender laskee valon lineaarisilla väreillä."""
    return np.where(vari <= 0.04045, vari / 12.92, ((vari + 0.055) / 1.055) ** 2.4).astype("float32")


def verkko(korkeus: np.ndarray, ruutu_m: float, liioittelu: float) -> tuple[np.ndarray, np.ndarray]:
    """Kärjet (x=itä, y=pohjoinen, z) ja nelikulmiot vastapäivään. Kartan leveys on 1 ja keskipiste origossa."""
    h, w = korkeus.shape
    x, y = np.meshgrid((np.arange(w) + 0.5) / w - 0.5, (h / 2 - np.arange(h) - 0.5) / w)
    z = (korkeus - korkeus.min()) * liioittelu / (ruutu_m * w)
    i = np.arange(h * w, dtype="int32").reshape(h, w)
    nelikulmiot = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4)
    return np.stack([x, y, z], -1).astype("float32").reshape(-1, 3), nelikulmiot


def solmu(puu, tyyppi: str):
    return next(s for s in puu.nodes if s.type == tyyppi)


def piirra(tiedosto: Path, m: dict, ruutu_m: float, liioittelu: float, leveys_px: int) -> None:
    import bpy

    d = np.load(tiedosto)
    h, w = d["korkeus"].shape
    karjet, nelikulmiot = verkko(d["korkeus"], ruutu_m, liioittelu)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    nakyma = bpy.context.scene

    def lisaa(nimi: str, data, sijainti=(0, 0, 0), kierto=(0, 0, 0)):
        olio = bpy.data.objects.new(nimi, data)
        olio.location, olio.rotation_euler = sijainti, kierto
        nakyma.collection.objects.link(olio)
        return olio

    pinta = bpy.data.meshes.new("maasto")
    pinta.vertices.add(len(karjet))
    pinta.vertices.foreach_set("co", karjet.ravel())
    pinta.loops.add(nelikulmiot.size)
    pinta.loops.foreach_set("vertex_index", nelikulmiot.ravel())
    pinta.polygons.add(len(nelikulmiot))
    pinta.polygons.foreach_set("loop_start", np.arange(0, nelikulmiot.size, 4, dtype="int32"))
    pinta.update(calc_edges=True)
    pinta.shade_smooth()
    rgba = np.dstack([lineaarinen(d["vari"]), np.ones((h, w), "float32")])
    pinta.color_attributes.new("vari", "FLOAT_COLOR", "POINT").data.foreach_set("color", rgba.ravel())

    aine = bpy.data.materials.new("maasto")
    aine.use_nodes = True
    kuori = solmu(aine.node_tree, "BSDF_PRINCIPLED")
    kuori.inputs["Roughness"].default_value = 0.9
    kuori.inputs["Specular IOR Level"].default_value = 0.1
    vari = aine.node_tree.nodes.new("ShaderNodeAttribute")
    vari.attribute_name = "vari"
    aine.node_tree.links.new(vari.outputs["Color"], kuori.inputs["Base Color"])
    pinta.materials.append(aine)
    lisaa("maasto", pinta)

    kamera = bpy.data.cameras.new("kamera")
    kamera.type = "ORTHO"
    kamera.ortho_scale = max(1, h / w)
    nakyma.camera = lisaa("kamera", kamera, (0, 0, 5))
    # Aurinko luoteesta (kartografinen käytäntö). Kulmaläpimitta pehmentää varjojen reunat.
    aurinko = bpy.data.lights.new("aurinko", "SUN")
    aurinko.energy, aurinko.angle, aurinko.color = m["aurinko"], radians(12), (1, 0.96, 0.9)
    lisaa("aurinko", aurinko, kierto=(radians(90 - m["korkeuskulma"]), 0, radians(225)))
    nakyma.world = bpy.data.worlds.new("taivas")
    nakyma.world.use_nodes = True
    taivas = solmu(nakyma.world.node_tree, "BACKGROUND")
    taivas.inputs["Color"].default_value = (0.78, 0.87, 1, 1)
    taivas.inputs["Strength"].default_value = m["taivas"]

    nakyma.render.engine = "CYCLES"
    nakyma.cycles.device = "CPU"
    nakyma.cycles.samples = m["naytteet"]
    nakyma.cycles.use_denoising = True
    nakyma.cycles.max_bounces = 3
    nakyma.view_settings.view_transform = "Standard"
    nakyma.render.resolution_x, nakyma.render.resolution_y = leveys_px, round(leveys_px * h / w)
    nakyma.render.filepath = str(tiedosto.with_suffix(".png"))
    bpy.ops.render.render(write_still=True)


def aja(nimet: list[str] | None = None) -> int:
    a = asetukset()
    m = a["maasto"]
    kansio = polut(a)["processed"] / "maasto"
    tiedostot = [kansio / f"{n}.npz" for n in nimet] if nimet else sorted(kansio.glob("*.npz"))
    if not tiedostot:
        raise FileNotFoundError(f"Ei pintoja kansiossa {kansio}. Aja ensin analyysit.vantaanjoki.pinnat.")
    for t in tiedostot:
        piirra(t, m, **m["mutka" if t.stem == "mutka" else "sarja"])
        logger.info("Maasto: %s", t.with_suffix(".png"))
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja(sys.argv[1:]))
