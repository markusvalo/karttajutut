"""Vaihe 3a: läpileikatut rakennukset Blenderillä (ei verkkoa). Aja: ``pixi run antipodit-rakennukset``.

Piirtää tiedostosta data/processed/<data>/malli.json läpinäkyvät kuvat koti.png ja kirkko.png. Seinälinjat, kerrosten
määrä ja kirkon katto ovat aineistoista. Kerroskorkeus, ikkunat, huoneet, kalusteet ja hahmot ovat kuviteltuja.
Moduuli ajetaan pixi-ympäristössä `blender`, joten se tuo vain numpyn, pyyaml:n ja bpy:n.
"""

from __future__ import annotations

import json
import logging
import sys
from itertools import pairwise
from math import cos, pi, radians, sin
from pathlib import Path

import numpy as np

from analyysit.antipodit import asetukset, polut

logger = logging.getLogger(__name__)

# Kohtauksen rajaus metreinä: u oikealle, v katsojasta poispäin, z ylös. Origo on leivän putoamispaikka lattialla.
NAKYMAT = {
    "koti": {"atsimuutti": 12, "korkeuskulma": 9, "leveys_m": 20.0, "keskus": (0.0, 2.0, 1.2)},
    "kirkko": {"atsimuutti": 12, "korkeuskulma": 9, "leveys_m": 20.0, "keskus": (0.0, 2.0, 2.6)},
}
LEIKKAUS_V = -1.8  # etuseinä on poistettu tähän asti
VARIT = {
    "seina": (0.93, 0.90, 0.84),
    "leikkaus": (0.16, 0.19, 0.26),
    "lattia": (0.72, 0.60, 0.46),
    "laatta": (0.80, 0.84, 0.85),
    "katto": (0.62, 0.33, 0.22),
    "pelti": (0.55, 0.62, 0.68),
    "paneeli": (0.05, 0.09, 0.20),
    "maa": (0.38, 0.29, 0.21),
    "nurmi": (0.42, 0.52, 0.30),
    "puu": (0.50, 0.33, 0.19),
    "teras": (0.70, 0.73, 0.76),
    "kangas": (0.35, 0.50, 0.62),
    "valko": (0.96, 0.96, 0.95),
    "iho": (0.62, 0.42, 0.30),
    "iho2": (0.48, 0.31, 0.21),
    "tumma": (0.09, 0.11, 0.18),
    "matto": (0.72, 0.56, 0.34),
    "hiukset": (0.07, 0.05, 0.04),
    "leipa": (0.93, 0.76, 0.48),
    "kuori": (0.48, 0.25, 0.10),
    "lasi": (0.62, 0.78, 0.88),
    "akseli": (1.0, 0.30, 0.05),
}


def kuvataso(nakyma: dict) -> np.ndarray:
    """Kameran kantavektorit riveinä: oikea, ylös, katsojaa kohti."""
    a, e = radians(nakyma["atsimuutti"]), radians(nakyma["korkeuskulma"])
    oikea = np.array([cos(a), -sin(a), 0])
    kohti = np.array([-sin(a) * cos(e), -cos(a) * cos(e), sin(e)])
    return np.array([oikea, np.cross(kohti, oikea), kohti])


def pikseli(piste: tuple[float, float, float], nakyma: dict, leveys: int, korkeus: int) -> tuple[float, float]:
    """Kohtauksen piste kuvan pikseleinä (origo vasemmassa yläkulmassa)."""
    x, y, _ = kuvataso(nakyma) @ (np.array(piste) - nakyma["keskus"])
    k = leveys / nakyma["leveys_m"]
    return leveys / 2 + k * x, korkeus / 2 - k * y


class Kohtaus:
    """Pienet apurit bpy:n päälle: laatikot, sauvat, pallot ja materiaalit."""

    def __init__(self) -> None:
        import bpy

        self.bpy = bpy
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.nakyma = bpy.context.scene
        self.aineet: dict = {}

    def aine(self, nimi: str, lapinakyvyys: float = 1.0, hehku: float = 0):
        avain = (nimi, lapinakyvyys, hehku)
        if avain not in self.aineet:
            m = self.bpy.data.materials.new(str(avain))
            m.use_nodes = True
            b = next(s for s in m.node_tree.nodes if s.type == "BSDF_PRINCIPLED")
            c = np.array(VARIT[nimi])
            rgba = (*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), 1)
            b.inputs["Base Color"].default_value = rgba
            b.inputs["Roughness"].default_value = 0.75
            b.inputs["Alpha"].default_value = lapinakyvyys
            if hehku:
                b.inputs["Emission Color"].default_value = rgba
                b.inputs["Emission Strength"].default_value = hehku
            self.aineet[avain] = m
        return self.aineet[avain]

    def verkko(self, karjet, tahkot, aine, silea: bool = False):
        me = self.bpy.data.meshes.new("m")
        me.from_pydata([tuple(map(float, k)) for k in karjet], [], tahkot)
        me.update()
        if silea:
            me.shade_smooth()
        me.materials.append(aine)
        o = self.bpy.data.objects.new("o", me)
        self.nakyma.collection.objects.link(o)
        return o

    def laatikko(self, u, v, z, vari: str, **k) -> None:
        """Suorakulmainen särmiö: u, v ja z ovat (alku, loppu)."""
        karjet = [(a, b, c) for c in z for b in v for a in u]
        tahkot = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        self.verkko(karjet, tahkot, self.aine(vari, **k))

    def leikattu(self, u, v, z, vari: str) -> None:
        """Laatikko, jonka etupinta on leikkauspinnan värinen."""
        self.laatikko(u, v, z, vari)
        self.laatikko(u, (v[0] - 0.02, v[0]), z, "leikkaus")

    def valaisin(self, u: float, v: float, z: float, teho: float, koko: tuple[float, float] = (3, 3)) -> None:
        """Huoneen kattovalo (W), joka osoittaa alas."""
        d = self.bpy.data.lights.new("valo", "AREA")
        d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", *koko, teho, (1, 0.94, 0.84)
        o = self.bpy.data.objects.new("valo", d)
        o.location = (u, v, z)
        self.nakyma.collection.objects.link(o)

    def sauva(self, p, q, r0: float, r1: float, vari: str, n: int = 20, **k) -> None:
        """Katkaistu kartio pisteestä p pisteeseen q."""
        p, q = np.array(p, float), np.array(q, float)
        w = (q - p) / np.linalg.norm(q - p)
        s = np.cross(w, (1, 0, 0) if abs(w[0]) < 0.9 else (0, 1, 0))
        s /= np.linalg.norm(s)
        t = np.cross(w, s)
        keha = [cos(2 * pi * i / n) * s + sin(2 * pi * i / n) * t for i in range(n)]
        karjet = [p + r0 * c for c in keha] + [q + r1 * c for c in keha]
        sivut = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self.verkko(karjet, [*sivut, tuple(range(n))[::-1], tuple(range(n, 2 * n))], self.aine(vari, **k))

    def pallo(self, c, r, vari: str) -> None:
        n, m = 24, 12
        r = np.broadcast_to(np.array(r, float), 3)
        karjet = [
            np.array(c)
            + r * (sin(pi * j / m) * cos(2 * pi * i / n), sin(pi * j / m) * sin(2 * pi * i / n), cos(pi * j / m))
            for j in range(m + 1)
            for i in range(n)
        ]
        tahkot = [
            (j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n)
            for j in range(m)
            for i in range(n)
        ]
        self.verkko(karjet, tahkot, self.aine(vari), silea=True)

    def leipa(self, z: float, koko: float, kallistus: float = 0, **k) -> None:
        """Leipäviipale origon kohdalla korkeudella z. Koko on viipaleen leveys (m), kallistus katsojaan päin (rad)."""
        t = np.linspace(-0.15 * pi, 1.15 * pi, 24)
        kaari = [(0.5 * cos(x), 0.22 + 0.32 * sin(x)) for x in t]
        muoto = np.array([(0.42, -0.5), *kaari, (-0.42, -0.5)]) * koko
        for skaala, paksuus, vari in ((1.0, 0.12, "kuori"), (0.9, 0.128, "leipa")):
            n = len(muoto)
            ala, yla = ([(x * skaala, y * skaala, s * paksuus * koko) for x, y in muoto] for s in (-1, 1))
            c, s = cos(kallistus), sin(kallistus)
            karjet = [(x, y * c - h * s, z + y * s + h * c) for x, y, h in [*ala, *yla]]
            sivut = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            self.verkko(karjet, [tuple(range(n))[::-1], tuple(range(n, 2 * n)), *sivut], self.aine(vari, **k))

    def hahmo(self, h: float, laji: str) -> None:
        """Pelkistetty seisova hahmo (pituus h) leivän vasemmalla puolella, kädet ojossa kyynärpään korkeudella."""
        u, v = -0.27 * h, 0.12
        iho = "iho" if laji == "keittaja" else "iho2"
        for s in (-1, 1):
            self.sauva((u, v + s * 0.05 * h, 0.03 * h), (u, v + s * 0.05 * h, 0.48 * h), 0.036 * h, 0.05 * h,
                       "tumma" if laji == "keittaja" else iho)  # fmt: skip
            self.pallo((u + 0.03 * h, v + s * 0.05 * h, 0.02 * h), (0.075 * h, 0.035 * h, 0.022 * h), "tumma")
        if laji == "keittaja":
            self.sauva((u, v, 0.45 * h), (u, v, 0.80 * h), 0.105 * h, 0.10 * h, "valko")
            self.sauva((u + 0.012 * h, v, 0.28 * h), (u + 0.012 * h, v, 0.56 * h), 0.115 * h, 0.108 * h, "kangas")
        else:
            # Tongalainen juhlapuku: tupenu (hame) ja vyötäröllä ta'ovala (punottu matto).
            self.sauva((u, v, 0.45 * h), (u, v, 0.80 * h), 0.108 * h, 0.115 * h, "valko")
            self.sauva((u, v, 0.20 * h), (u, v, 0.52 * h), 0.115 * h, 0.11 * h, "tumma")
            self.sauva((u, v, 0.33 * h), (u, v, 0.57 * h), 0.128 * h, 0.12 * h, "matto")
            self.sauva((u + 0.118 * h, v, 0.58 * h), (u + 0.108 * h, v, 0.79 * h), 0.018 * h, 0.010 * h, "tumma")
        self.pallo((u, v, 0.80 * h), (0.10 * h, 0.13 * h, 0.05 * h), "valko")
        self.sauva((u, v, 0.80 * h), (u, v, 0.88 * h), 0.032 * h, 0.032 * h, iho)
        self.pallo((u, v, 0.925 * h), (0.058 * h, 0.052 * h, 0.075 * h), iho)
        self.pallo((u - 0.012 * h, v, 0.945 * h), (0.058 * h, 0.056 * h, 0.062 * h), "hiukset")
        if laji == "keittaja":
            self.sauva((u, v, 0.965 * h), (u, v, 1.03 * h), 0.056 * h, 0.058 * h, "valko")
            self.pallo((u, v, 1.05 * h), (0.08 * h, 0.08 * h, 0.045 * h), "valko")
        for s in (-1, 1):
            olka, kasi = (u, v + s * 0.13 * h, 0.79 * h), (-0.07 * h, v * 0.5 + s * 0.06 * h, 0.64 * h)
            kyynar = (u + 0.05 * h, v + s * 0.15 * h, 0.63 * h)
            self.sauva(olka, kyynar, 0.034 * h, 0.03 * h, "valko")
            self.sauva(kyynar, kasi, 0.028 * h, 0.02 * h, "valko" if laji == "keittaja" else iho)
            self.pallo(kasi, 0.026 * h, iho)

    def pudotus(self, h: float, laji: str, suurennus: float) -> None:
        self.hahmo(h, laji)
        koko = 0.12 * suurennus
        self.leipa(0.36 * h, koko, kallistus=1.0)
        self.sauva((0, 0, 0.015), (0, 0, 0.03), 0.5, 0.5, "akseli", n=48, hehku=1.2)
        self.sauva((0, 0, 0.03), (0, 0, 0.034), 0.42, 0.42, "valko", n=48)
        self.leipa(0.07, koko, lapinakyvyys=0.45)

    def ikkunaseina(self, u, v, z, aukot, ala: float, yla: float) -> None:
        """Seinä u-suunnassa. Aukot ovat (alku, loppu) u-akselilla, korkeudet lattiasta."""
        self.laatikko(u, v, (z[0], z[0] + ala), "seina")
        self.laatikko(u, v, (z[0] + yla, z[1]), "seina")
        reunat = [u[0], *[r for a in aukot for r in a], u[1]]
        for a, b in zip(reunat[::2], reunat[1::2], strict=True):
            self.laatikko((a, b), v, (z[0] + ala, z[0] + yla), "seina")
        for a in aukot:
            self.laatikko(a, (v[0] + 0.1, v[0] + 0.13), (z[0] + ala, z[0] + yla), "lasi")

    def poyta(self, u: float, v: float, z: float, lev: float = 1.4, syv: float = 0.8, vari: str = "puu") -> None:
        self.laatikko((u, u + lev), (v, v + syv), (z + 0.70, z + 0.75), vari)
        for a in (u + 0.06, u + lev - 0.12):
            for b in (v + 0.06, v + syv - 0.12):
                self.laatikko((a, a + 0.06), (b, b + 0.06), (z, z + 0.70), vari)

    def tuoli(self, u: float, v: float, z: float, selka: int = 1) -> None:
        self.laatikko((u, u + 0.42), (v, v + 0.42), (z + 0.42, z + 0.47), "kangas")
        s = v + 0.38 if selka > 0 else v
        self.laatikko((u, u + 0.42), (s, s + 0.04), (z + 0.47, z + 0.9), "kangas")
        self.laatikko((u + 0.17, u + 0.25), (v + 0.17, v + 0.25), (z, z + 0.42), "teras")

    def kuvaa(self, nakyma: dict, a: dict, kohde: Path) -> None:
        bpy, n = self.bpy, self.nakyma

        def lisaa(data, sijainti, kierto):
            o = bpy.data.objects.new(data.name, data)
            o.location, o.rotation_euler = sijainti, kierto
            n.collection.objects.link(o)
            return o

        k = bpy.data.cameras.new("kamera")
        k.type, k.ortho_scale, k.clip_end = "ORTHO", nakyma["leveys_m"], 200
        paikka = np.array(nakyma["keskus"]) + 60 * kuvataso(nakyma)[2]
        n.camera = lisaa(k, paikka, (radians(90 - nakyma["korkeuskulma"]), 0, radians(-nakyma["atsimuutti"])))
        valo = bpy.data.lights.new("aurinko", "SUN")
        valo.energy, valo.angle, valo.color = 3.2, radians(10), (1, 0.95, 0.87)
        lisaa(valo, (0, 0, 20), (radians(52), 0, radians(-32)))
        n.world = bpy.data.worlds.new("taivas")
        n.world.use_nodes = True
        tausta = next(s for s in n.world.node_tree.nodes if s.type == "BACKGROUND")
        tausta.inputs["Color"].default_value = (0.80, 0.88, 1, 1)
        tausta.inputs["Strength"].default_value = 0.75
        n.render.engine = "CYCLES"
        n.cycles.device, n.cycles.samples, n.cycles.use_denoising, n.cycles.max_bounces = "CPU", a["naytteet"], True, 5
        n.view_settings.view_transform = "Standard"
        n.render.film_transparent = True
        n.render.resolution_x, n.render.resolution_y = a["leveys"], a["korkeus"]
        n.render.filepath = str(kohde)
        bpy.ops.render.render(write_still=True)


def koti(k: Kohtaus, m: dict, a: dict) -> None:
    """Vanhainkodin kaakkoispää: kolme kerrosta, joista leipä putoaa keskimmäisen lattialle (z = 0)."""
    kh, w = a["kerroskorkeus_m"], 0.28
    u0, u1, v0, v1 = -12.4, m["seinat"]["+u"], LEIKKAUS_V, m["seinat"]["+v"]
    alin = -(a["kerros"]["koti"] - 1) * kh
    k.laatikko((u0 - 0.6, u1 + 8), (v0, v1 + 6), (alin - 1.5, alin - 0.28), "maa")
    k.laatikko((u1, u1 + 8), (v0, v1 + 6), (alin - 0.28, alin - 0.18), "nurmi")
    ikkunat = [(-11.4, -10.0), (-8.0, -6.6), (-5.0, -3.6), (-2.0, -0.6), (1.6, 3.0), (4.6, 6.0)]
    for i in range(m["kerroksia"]):
        z = alin + i * kh
        k.leikattu((u0, u1), (v0, v1), (z - 0.28, z), "laatta" if i == 1 else "lattia")
        k.ikkunaseina((u0, u1), (v1 - w, v1), (z, z + kh - 0.28), ikkunat, 0.9, 2.2)
        k.leikattu((u1 - w, u1), (v0, v1), (z, z + kh - 0.28), "seina")
        for u in (-10.2, -6.6, -1.5, 3.8):
            k.valaisin(u, 2.6, z + kh - 0.32, 130, (3.5, 5))
        # Kevyt väliseinä, joka jättää leivän huoneen auki.
        k.leikattu((-4.6, -4.48), (v0 + 0.8, v1 - w), (z, z + kh - 0.28), "seina")
    ylin = alin + m["kerroksia"] * kh
    k.leikattu((u0 - 0.15, u1 + 0.25), (v0, v1 + 0.25), (ylin - 0.28, ylin), "katto")
    for u in np.arange(u0 + 0.8, u1 - 1.6, 1.75):
        for v in (1.2, 4.6):
            karjet = [
                (u, v, ylin + 0.1),
                (u + 1.6, v, ylin + 0.1),
                (u + 1.6, v + 2, ylin + 0.7),
                (u, v + 2, ylin + 0.7),
            ]
            k.verkko(karjet, [(0, 1, 2, 3)], k.aine("paneeli"))
    # Toinen kerros: keittiö.
    for u in np.arange(-4.2, 6.2, 1.0):
        k.laatikko((u, u + 0.96), (v1 - 1.0, v1 - w), (0, 0.86), "teras" if 0 <= u < 2.5 else "valko")
    k.laatikko((-4.3, 6.8), (v1 - 1.05, v1 - w), (0.86, 0.92), "teras")
    k.laatikko((0.1, 1.3), (v1 - 0.95, v1 - w), (1.75, 2.72), "teras")
    k.poyta(2.4, 1.6, 0, 2.6, 1.1, "teras")
    for i, u in enumerate((2.7, 3.4, 4.1)):
        k.sauva((u, 2.1, 0.75), (u, 2.1, 0.95 + 0.05 * i), 0.17, 0.17, "teras")
    k.laatikko((5.9, 6.7), (0.5, 1.4), (0, 1.9), "valko")
    for u in (-10.4, -8.4, -6.6):
        k.poyta(u, 2.0, 0)
        k.tuoli(u + 0.4, 1.3, 0, -1)
        k.tuoli(u + 0.4, 3.0, 0)
    # Ensimmäinen kerros: ruokasali.
    for u in (-11.4, -8.2, -3.6, -0.9, 1.8, 4.5):
        for v in (0.6, 4.2):
            k.poyta(u, v, alin)
            k.tuoli(u + 0.1, v - 0.55, alin, -1)
            k.tuoli(u + 0.8, v - 0.55, alin, -1)
            k.tuoli(u + 0.1, v + 0.95, alin)
            k.tuoli(u + 0.8, v + 0.95, alin)
    # Kolmas kerros: huoneita.
    for u in (-11.8, -8.3, -3.6, 0.6, 4.2):
        k.laatikko((u, u + 1.0), (v1 - 2.6, v1 - 0.5), (kh, kh + 0.45), "puu")
        k.laatikko((u, u + 1.0), (v1 - 2.6, v1 - 0.5), (kh + 0.45, kh + 0.62), "kangas")
        k.laatikko((u + 0.15, u + 0.85), (v1 - 1.0, v1 - 0.55), (kh + 0.62, kh + 0.74), "valko")
    for u in (0.0, 3.6):
        k.leikattu((u, u + 0.12), (v0 + 0.8, v1 - w), (kh, 2 * kh - 0.28), "seina")
    # Akseli alakerran läpi maahan.
    k.sauva((0, 0, alin), (0, 0, -0.29), 0.035, 0.035, "akseli", hehku=1.5)
    k.sauva((0, 0, alin + 0.01), (0, 0, alin + 0.02), 0.16, 0.16, "akseli", n=40, hehku=1.2)
    k.pudotus(a["pituus_m"]["keittaja"], "keittaja", a["kuva3d"]["leivan_suurennus"])


def kirkko(k: Kohtaus, m: dict, a: dict) -> None:
    """Kirkon länsisiipi ja salin reuna. Katto on laserkeilauksen itä–länsi-profiili."""
    w = 0.22
    s = m["seinat"]
    u0, u1, v0, v1 = -s["-u"], 13.5, LEIKKAUS_V, m["korkea_osa"]["etela"]
    k.laatikko((u0 - 8, u1 + 0.4), (v0, v1 + 9.5), (-1.7, -0.2), "maa")
    k.laatikko((u0 - 8, u0), (v0, v1 + 9.5), (-0.2, -0.1), "nurmi")
    k.leikattu((u0, u1), (v0, v1), (-0.2, 0), "lattia")
    p = np.array(m["katto"])
    p = p[p[:, 0] < u1 - 0.2]
    porras = int(np.argmax(np.diff(p[:, 1]))) + 1
    raja = (p[porras - 1, 0] + p[porras, 0]) / 2
    palat = [
        [(u0 - 0.2, p[0, 1]), *map(tuple, p[:porras]), (raja, p[porras - 1, 1])],
        [(raja, p[porras, 1]), *map(tuple, p[porras:]), (u1, float(np.interp(u1, *np.array(m["katto"]).T)))],
    ]
    for pala in palat:
        for (a0, h0), (a1, h1) in pairwise(pala):
            karjet = [(u, v, h - d) for v in (v0, v1) for u, h in ((a0, h0), (a1, h1)) for d in (0.22, 0)]
            tahkot = [(0, 2, 3, 1), (4, 5, 7, 6), (1, 3, 7, 5), (0, 4, 6, 2)]
            k.verkko(karjet, tahkot, k.aine("pelti"))
            etu = [(u, v0 - 0.02, z) for u, _, z in karjet[:4]]
            k.verkko(etu, [(0, 2, 3, 1)], k.aine("leikkaus"))
            # Takaseinä katon alle.
            taka = [(a0, v1 - w, 0), (a1, v1 - w, 0), (a1, v1 - w, h1 - 0.2), (a0, v1 - w, h0 - 0.2)]
            k.verkko(taka, [(0, 1, 2, 3)], k.aine("seina"))
    # Katon porras: matalan osan yläpuolinen seinä.
    k.leikattu((raja - 0.1, raja + 0.1), (v0, v1), (p[porras - 1, 1] - 0.22, p[porras, 1] - 0.05), "seina")
    k.leikattu((u0, u0 + w), (v0, v1), (0, p[0, 1] - 0.2), "seina")
    korkea = m["korkea_osa"]
    k.laatikko((u0, korkea["ita"]), (v1, korkea["pohjoinen"]), (0, m["korkea_osa_m"]), "seina")
    k.laatikko((u0 - 0.15, korkea["ita"] + 0.15), (v1 - 0.1, korkea["pohjoinen"] + 0.1),
               (m["korkea_osa_m"], m["korkea_osa_m"] + 0.15), "pelti")  # fmt: skip
    k.valaisin(-3.2, 2.8, 2.8, 150, (5, 6))
    k.valaisin(1.2, 2.8, 2.8, 110, (3, 6))
    k.valaisin(7.4, 2.8, 4.2, 220, (4, 6))
    # Matala siipi: kahvitustila. Sali: penkkirivit ja puhujanpönttö.
    k.laatikko((u0 + 0.5, 1.6), (v1 - 0.95, v1 - w), (0, 0.9), "valko")
    k.laatikko((u0 + 0.45, 1.65), (v1 - 1.0, v1 - w), (0.9, 0.95), "puu")
    k.sauva((-1.2, v1 - 0.6, 0.95), (-1.2, v1 - 0.6, 1.35), 0.16, 0.16, "teras")
    k.poyta(-5.6, 1.4, 0, 2.2, 0.9)
    for u in (-5.4, -4.7, -4.0):
        k.tuoli(u, 0.8, 0, -1)
        k.tuoli(u, 2.45, 0)
    for v in np.arange(-1.0, 5.6, 1.15):
        k.laatikko((5.4, u1 - 0.3), (v, v + 0.42), (0.40, 0.46), "puu")
        k.laatikko((5.4, u1 - 0.3), (v - 0.05, v), (0.40, 0.92), "puu")
        for u in (5.5, 7.8, u1 - 0.5):
            k.laatikko((u, u + 0.07), (v, v + 0.4), (0, 0.40), "puu")
    k.laatikko((7.6, 8.3), (v1 - 1.1, v1 - 0.6), (0, 1.15), "puu")
    k.pudotus(a["pituus_m"]["faifekau"], "faifekau", a["kuva3d"]["leivan_suurennus"])


def aja(nimet: list[str] | None = None) -> int:
    a = asetukset()
    kansio = polut(a)["processed"]
    mitat = json.loads((kansio / "malli.json").read_text(encoding="utf-8"))
    for nimi, rakenna in (("koti", koti), ("kirkko", kirkko)):
        if nimet and nimi not in nimet:
            continue
        k = Kohtaus()
        rakenna(k, mitat[nimi], a)
        k.kuvaa(NAKYMAT[nimi], a["kuva3d"], kansio / f"{nimi}.png")
        logger.info("%s", kansio / f"{nimi}.png")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(aja(sys.argv[1:]))
