# -*- coding: utf-8 -*-
"""Gemeinsames Layout der Szene. Muss zum Animatic (konzept/animatic_v1.blend) passen."""
import math
from mathutils import Vector, noise

VC = (1.0, 0.5)            # Dorfmitte
FLAK = (-9.5, -8.3)
POND = (-3.5, -9.5)
SQ_TREE = (-1.5, -1.8)
TOW_PARK = (12.3, -9.6)
LAMPS = ((1.8, -2.6), (-5.2, -0.6), (2.4, 1.6), (-0.5, 5.6))

# Stubenhaus (Schnitt): x, y, Breite, Tiefe, Wandhöhe, Dachhöhe, Drehung
STUBE = (6.5, -4.5, 7.0, 5.0, 3.0, 2.6, 0.0)
HOUSES = [
    (-3.0, 3.5, 5.0, 4.0, 3.0, 2.4, 8, "falu"),
    (3.5, 5.8, 4.5, 4.0, 2.8, 2.2, -12, "ocker"),
    (-8.5, 1.5, 4.2, 3.6, 2.6, 2.1, 22, "putz"),
    (11.0, 3.0, 5.0, 4.0, 3.0, 2.4, -25, "dunkelholz"),
    (-5.5, 8.5, 4.0, 3.5, 2.6, 2.0, 5, "blau"),
    (14.2, -3.2, 4.0, 3.4, 2.6, 2.0, -55, "ocker"),
    (8.5, 9.5, 4.5, 3.8, 2.8, 2.2, -10, "putz"),
    (-13.0, 6.5, 4.0, 3.4, 2.6, 2.0, 35, "falu"),
]

# Vitrine / Kulisse
PLINTH_X, PLINTH_Y = 22.0, 16.0       # halbe Außenmaße
TER_X, TER_Y = 20.0, 14.0             # halbe Geländemaße
R_BD, CY_BD, H_BD = 21.0, -6.0, 21.0
PHI0, PHI1 = math.radians(-105), math.radians(105)   # Hufeisen-Kulisse
H_HOOD = 22.4                         # Oberkante der Glashaube

# Mond (Abgabenacht 03.12.2026, 04:00 MEZ, Mitte Deutschlands)
MOON_ILLUM = 0.307
MOON_LIMB_FROM_ZENITH = 144.3
MOON_NORTH_TILT = 32.5        # Mond-Nordpol gegen Zenit, gegen den Uhrzeigersinn (Parallaktischer Winkel)
MOON_PHI, MOON_Z, MOON_R = 35.0, 11.5, 1.0


def moon_pos():
    r = R_BD - 1.7
    return Vector((r * math.sin(math.radians(MOON_PHI)), CY_BD + r * math.cos(math.radians(MOON_PHI)), MOON_Z))


def sm(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def H(x, y):
    n = (0.32 * noise.noise(Vector((x * 0.11 + 3.1, y * 0.11 + 1.3, 0.37)))
         + 0.14 * noise.noise(Vector((x * 0.33 + 7.7, y * 0.33 + 2.2, 1.71)))
         + 0.05 * noise.noise(Vector((x * 1.05, y * 1.05, 4.2))))
    h = 0.6 + n
    h += max(0.0, y - 2.5) ** 1.35 * 0.115
    h += max(0.0, abs(x) - 12.5) ** 1.25 * 0.16
    h += 2.1 * (1.0 - sm(2.9, 5.6, math.hypot(x - FLAK[0], y - FLAK[1])))   # Stellungsplateau
    dv = math.hypot(x - VC[0], (y - VC[1]) * 1.1)
    w = sm(6.0, 12.0, dv)
    h = 0.62 * (1 - w) + h * w
    dp = math.hypot(x - POND[0], (y - POND[1]) * 1.4)
    h = h * sm(1.6, 2.6, dp) + 0.42 * (1 - sm(1.6, 2.6, dp))
    # Rand zur Sockelkante hin weich auf Schneeplattenhöhe
    edge = min(TER_X - abs(x), TER_Y - abs(y))
    h = 0.45 + (h - 0.45) * sm(0.0, 1.2, edge)
    return h


def ground_min(x, y, w, d, rot_deg):
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    pts = [(x + c * sx * w / 2 - s * sy * d / 2, y + s * sx * w / 2 + c * sy * d / 2) for sx in (-1, 0, 1) for sy in (-1, 0, 1)]
    return min(H(px, py) for px, py in pts)
