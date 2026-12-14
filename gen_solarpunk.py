#!/usr/bin/env python3
"""Génère la série de fonds d'écran solarpunk (SVG) pour meteo-wallpaper.

Usage : python3 gen_solarpunk.py [dossier_sortie] [--largeur 1920 --hauteur 1080]

Produit 6 météos x jour/nuit + defaut.svg. Le décor (village, potager,
lac, montagnes) est identique dans toutes les variantes.
Aucune dépendance : GNOME affiche les SVG directement.
"""
import argparse
import math
import random
import re
from contextlib import contextmanager
from pathlib import Path

METEOS = ["soleil", "nuageux", "pluie", "orage", "neige", "brouillard"]

W, H = 1920, 1080
VB = (130, 216, 1536, 864)  # partie visible du dessin

out = []
a = out.append
# Hasard du décor, réamorcé par generer(). Les effets météo ont leur propre
# Random : un tirage de plus ici déplacerait tout le reste du décor.
R = random.Random(42)

# Dégradé du ciel (haut, milieu, bas)
CIELS = {
    ("soleil", False): ("#3f9fdc", "#8fcbec", "#d9f0f4"),
    ("nuageux", False): ("#7fb0cf", "#b4d0de", "#dfeaee"),
    ("pluie", False): ("#6d8296", "#9aabb8", "#c3ced5"),
    ("orage", False): ("#3d4258", "#6b7089", "#9a9db0"),
    ("neige", False): ("#a9bdd0", "#d0dde8", "#eef3f7"),
    ("brouillard", False): ("#c3ccd0", "#d6dddf", "#e6eaea"),
    ("soleil", True): ("#0a1238", "#24356e", "#4a5c94"),
    ("nuageux", True): ("#111a3a", "#2a3760", "#48567f"),
    ("pluie", True): ("#0e1526", "#222c44", "#38445c"),
    ("orage", True): ("#0b0c1c", "#1f1e38", "#37345a"),
    ("neige", True): ("#1c2745", "#3b4a70", "#66759a"),
    ("brouillard", True): ("#262d40", "#3b4357", "#50586c"),
}

# Nuages (fond, ombre), de jour puis de nuit
NUAGES = {
    "nuageux": (("#f1f5f8", "#c6d3dc"), ("#4b5678", "#353f5f")),
    "pluie": (("#a3afba", "#83909d"), ("#333d52", "#252d40")),
    "orage": (("#5b5f75", "#454960"), ("#2a2a44", "#1b1b30")),
    "neige": (("#e3ebf2", "#c2cfdb"), ("#55617f", "#414c69")),
}

# Lumière ambiante : facteur (r, v, b) appliqué aux couleurs du décor
AMBIANCE = {
    "soleil": (1, 1, 1),
    "nuageux": (0.93, 0.95, 0.97),
    "pluie": (0.74, 0.79, 0.84),
    "orage": (0.56, 0.59, 0.70),
    "neige": (0.94, 0.97, 1),
    "brouillard": (0.88, 0.90, 0.92),
}
NUIT = (0.33, 0.38, 0.60)

# Couleurs du décor qui restent allumées la nuit
LUMIERES = {
    "#8fc9d4": "#ffd678",  # fenêtres des maisons
    "#9fcfd6": "#ffe2a0",  # fenêtres de la centrale
    "#3fd17a": "#3fd17a",  # voyants des drones
    "#58e0ff": "#58e0ff",  # yeux des robots
}

# Ce qui se couvre de neige sans être vert (le vert est blanchi d'office)
NEIGE = {
    "#c9774b": "#f4f8fc", "#b0623b": "#dde7f0", "#c4683f": "#eef4fa",  # toits
    "#a77b52": "#eef4fa",  # cabanon et balcons de la tour
    "#e9cf6a": "#f2f6fa", "#9b8fc7": "#e6ecf4", "#d9a85a": "#ebf1f6", "#f0dd8a": "#f6f9fc",  # champs
    "#e3d27a": "#eff4f8", "#a8c9c6": "#d9e4ef",  # cultures de l'agroforesterie, collines lointaines
    "#e8d3a8": "#e9edf0", "#d8bd8a": "#d9dfe4", "#c9a874": "#bfc9d2",  # chemin
}
ABEILLES = "#3a2a10"

DEFS = '''<linearGradient id="lake" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#9fd8e6"/><stop offset="1" stop-color="#5fb0c4"/>
</linearGradient>
<linearGradient id="mtn" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#9bb9d0"/><stop offset="1" stop-color="#bcd6e0"/>
</linearGradient>
<linearGradient id="panel" x1="0" y1="0" x2="1" y2="1">
 <stop offset="0" stop-color="#3a6fa8"/><stop offset="0.5" stop-color="#24497a"/><stop offset="1" stop-color="#4f86bf"/>
</linearGradient>
<linearGradient id="glass" x1="0" y1="0" x2="1" y2="1">
 <stop offset="0" stop-color="#f2fbfa" stop-opacity="0.95"/><stop offset="1" stop-color="#b6e0da" stop-opacity="0.9"/>
</linearGradient>
<linearGradient id="soil" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#8a5f3c"/><stop offset="1" stop-color="#6b4429"/>
</linearGradient>
<linearGradient id="path" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#e8d3a8"/><stop offset="1" stop-color="#d8bd8a"/>
</linearGradient>
<linearGradient id="fg" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#6fb85f"/><stop offset="1" stop-color="#3f8a45"/>
</linearGradient>'''

SKINS = ['#f1c9a5', '#d9a07a', '#a86b45', '#7a4a2e', '#f5d7bd']
HAIRS = ['#3a2a1c', '#6b4226', '#d8b26a', '#1c1c1c', '#b0b0b0', '#a5452f']
SHIRTS = ['#e86f5a', '#3f7fa0', '#f2c94c', '#7cbf7a', '#b58fe0', '#f2a65a', '#ffffff', '#5fa8e8']


# ---------------------------------------------------------------- outils

def rnd(a_, b_):
    return R.uniform(a_, b_)


@contextmanager
def seulement_si(condition):
    """Exécute toujours le bloc (R avance pareil partout) mais ne garde le dessin que si condition."""
    n = len(out)
    yield

    if not condition:
        del out[n:]


def teinter(svg, meteo, nuit):
    """Adapte les couleurs "#rrggbb" du décor à la météo et à l'heure.

    Les effets écrits en rgb(...) ne sont pas touchés."""
    facteurs = AMBIANCE[meteo]

    if nuit:
        facteurs = [f * n for f, n in zip(facteurs, NUIT)]

    def remplacer(m):
        c = m[1]

        if nuit and c in LUMIERES:
            return f'"{LUMIERES[c]}"'

        if c == ABEILLES and (nuit or meteo not in ("soleil", "nuageux")):
            return '"none"'
        blanchir = meteo == "neige" and c not in NEIGE

        if meteo == "neige":
            c = NEIGE.get(c, c)

        if len(c) == 4:
            c = "#" + "".join(2 * x for x in c[1:])
        r, v, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))

        if blanchir and v > max(r, b) + 5:  # vert franc : végétation, pas les murs blancs
            clarte = min(1, 0.58 + 0.55 * (0.3 * r + 0.59 * v + 0.11 * b) / 255)
            r, v, b = (x * clarte for x in (240, 246, 252))
        return '"#{:02x}{:02x}{:02x}"'.format(*(round(x * f) for x, f in zip((r, v, b), facteurs)))

    return re.sub(r'"(#[0-9a-f]{6}|#[0-9a-f]{3})"', remplacer, svg)


# ---------------------------------------------------------------- ciel et météo

def cloud(cx, cy, s, op=0.95, fond="#ffffff", ombre="#cfe3ef"):
    blobs = [(0, 0, 50), (55, -25, 62), (120, -5, 52), (170, 10, 38), (-45, 12, 36), (60, 18, 48), (115, 22, 40)]
    a(f'<g opacity="{op}">')
    for dx, dy, r in blobs:
        a(f'<circle cx="{cx+dx*s:.1f}" cy="{cy+dy*s+6*s:.1f}" r="{r*s:.1f}" fill="{ombre}"/>')
    for dx, dy, r in blobs:
        a(f'<circle cx="{cx+dx*s:.1f}" cy="{cy+dy*s:.1f}" r="{r*s:.1f}" fill="{fond}"/>')
    a('</g>')


def etoiles(n):
    rng = random.Random("etoiles")
    for _ in range(n):
        a(f'<circle cx="{rng.uniform(130, 1666):.0f}" cy="{rng.uniform(216, 460):.0f}" r="{rng.uniform(0.6, 1.8):.1f}" '
          f'fill="#fffbe6" opacity="{rng.uniform(0.5, 1):.2f}"/>')


def ciel(meteo, nuit):
    haut, milieu, bas = CIELS[(meteo, nuit)]
    a(f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
      f'<stop offset="0" stop-color="{haut}"/><stop offset="0.45" stop-color="{milieu}"/>'
      f'<stop offset="1" stop-color="{bas}"/></linearGradient></defs>')
    a(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')

    # Astre, caché par la pluie, l'orage, la neige et le brouillard de nuit
    if nuit and meteo in ("soleil", "nuageux"):
        etoiles(170 if meteo == "soleil" else 50)
        a('<circle cx="1490" cy="285" r="150" fill="url(#sun)" opacity="0.3"/>')
        a('<path d="M1504 242 A46 46 0 1 0 1534 300 A38 38 0 1 1 1504 242 Z" fill="#fff8dc"/>')
    elif not nuit and meteo in ("soleil", "nuageux"):
        a('<circle cx="1490" cy="285" r="220" fill="url(#sun)"/><circle cx="1490" cy="285" r="46" fill="#fffef4"/>')
    elif not nuit and meteo == "brouillard":
        a('<circle cx="1490" cy="285" r="46" fill="#fffef4" opacity="0.6" filter="url(#soft)"/>')

    # Nuages
    if meteo == "soleil":
        couleurs = ("#3d4a78", "#2c3760") if nuit else ("#ffffff", "#cfe3ef")
        for x, y, s, op in [(260, 262, 0.7, 0.95), (760, 244, 0.55, 0.95), (1130, 270, 0.42, 0.9), (520, 290, 0.32, 0.85)]:
            cloud(x, y, s, op, *couleurs)
    elif meteo == "nuageux":
        for x, y, s in [(170, 250, 0.9), (430, 290, 0.6), (620, 245, 1.0), (900, 285, 0.7), (1090, 240, 0.9),
                        (1330, 300, 0.75), (1560, 255, 0.8)]:
            cloud(x, y, s, 0.95, *NUAGES[meteo][nuit])
    elif meteo in NUAGES:  # plafond bas et continu
        fond, ombre = NUAGES[meteo][nuit]
        for i, x in enumerate(range(90, 1700, 150)):
            cloud(x, 238 + 22 * (i % 2), 1.0 + 0.15 * (i % 3), 1, *((ombre, fond) if i % 2 else (fond, ombre)))


def eclair(x, y, e):
    pts = [(0, 0), (22, 0), (10, 42), (30, 40), (2, 105), (9, 58), (-10, 60)]
    trace = " ".join(f"{x+dx*e:.0f},{y+dy*e:.0f}" for dx, dy in pts)
    a(f'<polygon points="{trace}" fill="rgb(255,240,150)" opacity="0.8" filter="url(#soft)"/>')
    a(f'<polygon points="{trace}" fill="rgb(255,250,205)"/>')


def pluie(n, pente, nuit):
    rng = random.Random("pluie")
    coul = "rgb(150,175,215)" if nuit else "rgb(225,238,248)"
    for larg, long, op in [(1.2, 18, 0.45), (2, 32, 0.6)]:  # gouttes lointaines puis proches
        trace = " ".join(f"M{rng.uniform(130, 1800):.0f} {rng.uniform(190, 1080):.0f}l{-long*pente:.0f} {long}"
                         for _ in range(n))
        a(f'<path d="{trace}" stroke="{coul}" stroke-width="{larg}" opacity="{op}" stroke-linecap="round" fill="none"/>')


def flocons(n):
    rng = random.Random("flocons")
    for _ in range(n):
        a(f'<circle cx="{rng.uniform(130, 1666):.0f}" cy="{rng.uniform(216, 1080):.0f}" r="{rng.uniform(1.2, 4.2):.1f}" '
          f'fill="rgb(255,255,255)" opacity="{rng.uniform(0.6, 0.95):.2f}"/>')


def voile(opacite, nuit):
    """Couche de brume : posée entre deux plans du décor, elle éloigne ce qui est derrière."""
    a(f'<rect x="-200" y="-200" width="2400" height="1600" fill="{"rgb(62,70,90)" if nuit else "rgb(222,228,230)"}" '
      f'opacity="{opacite}"/>')


def bancs_de_brume(nuit):
    rng = random.Random("brume")
    coul = "rgb(95,104,128)" if nuit else "rgb(240,243,243)"
    for _ in range(16):
        a(f'<ellipse cx="{rng.uniform(130, 1666):.0f}" cy="{rng.uniform(480, 1000):.0f}" rx="{rng.uniform(220, 420):.0f}" '
          f'ry="{rng.uniform(14, 34):.0f}" fill="{coul}" opacity="0.5" filter="url(#brume)"/>')


def bonhomme_neige(x, y):
    a(f'<ellipse cx="{x}" cy="{y}" rx="30" ry="5" fill="#8fa3b8" opacity="0.5"/>')
    for dy, r in [(20, 24), (54, 17), (79, 12)]:
        a(f'<circle cx="{x}" cy="{y-dy}" r="{r}" fill="#ffffff" stroke="#c2cfdb" stroke-width="1.2"/>')
    a(f'<path d="M{x-16} {y-58} L{x-36} {y-72} M{x+16} {y-58} L{x+36} {y-74}" stroke="#7a5233" stroke-width="2.5"/>')
    a(f'<circle cx="{x-4}" cy="{y-82}" r="1.6" fill="#2f2f2f"/><circle cx="{x+4}" cy="{y-82}" r="1.6" fill="#2f2f2f"/>')
    a(f'<polygon points="{x},{y-79} {x+13},{y-76} {x},{y-75}" fill="#f08a2c"/>')
    a(f'<path d="M{x-11} {y-67} h22" stroke="#e86f5a" stroke-width="5" stroke-linecap="round"/>')
    a(f'<ellipse cx="{x}" cy="{y-89}" rx="19" ry="4" fill="#e8c871"/><path d="M{x-10} {y-89} a10 10 0 0 1 20 0 Z" fill="#e8c871"/>')


# ---------------------------------------------------------------- éléments du décor

def person(x, y, h, shirt=None, pants='#4a5a7a', skin=None, hair=None, hat=False, basket=False, dress=False):
    shirt = shirt or R.choice(SHIRTS); skin = skin or R.choice(SKINS); hair = hair or R.choice(HAIRS)
    hr = h * 0.11; sw = max(1.2, h * 0.07)
    a(f'<line x1="{x-h*0.06:.1f}" y1="{y-h*0.45:.1f}" x2="{x-h*0.08:.1f}" y2="{y:.1f}" stroke="{pants}" stroke-width="{sw:.1f}" stroke-linecap="round"/>')
    a(f'<line x1="{x+h*0.06:.1f}" y1="{y-h*0.45:.1f}" x2="{x+h*0.09:.1f}" y2="{y:.1f}" stroke="{pants}" stroke-width="{sw:.1f}" stroke-linecap="round"/>')
    if dress:
        a(f'<path d="M{x-h*0.1:.1f} {y-h*0.76:.1f} L{x+h*0.1:.1f} {y-h*0.76:.1f} L{x+h*0.18:.1f} {y-h*0.36:.1f} L{x-h*0.18:.1f} {y-h*0.36:.1f} Z" fill="{shirt}"/>')
    else:
        a(f'<rect x="{x-h*0.13:.1f}" y="{y-h*0.78:.1f}" width="{h*0.26:.1f}" height="{h*0.38:.1f}" rx="{h*0.08:.1f}" fill="{shirt}"/>')
    a(f'<line x1="{x-h*0.12:.1f}" y1="{y-h*0.72:.1f}" x2="{x-h*0.2:.1f}" y2="{y-h*0.45:.1f}" stroke="{shirt}" stroke-width="{sw*0.9:.1f}" stroke-linecap="round"/>')
    a(f'<line x1="{x+h*0.12:.1f}" y1="{y-h*0.72:.1f}" x2="{x+h*0.2:.1f}" y2="{y-h*0.45:.1f}" stroke="{shirt}" stroke-width="{sw*0.9:.1f}" stroke-linecap="round"/>')
    a(f'<circle cx="{x:.1f}" cy="{y-h*0.88:.1f}" r="{hr:.1f}" fill="{skin}"/>')
    a(f'<path d="M{x-hr:.1f} {y-h*0.88:.1f} A{hr:.1f} {hr:.1f} 0 0 1 {x+hr:.1f} {y-h*0.88:.1f} Z" fill="{hair}"/>')
    if hat:
        a(f'<ellipse cx="{x:.1f}" cy="{y-h*0.93:.1f}" rx="{hr*1.9:.1f}" ry="{hr*0.4:.1f}" fill="#e8c871"/><path d="M{x-hr*0.9:.1f} {y-h*0.93:.1f} A{hr*0.9:.1f} {hr*0.8:.1f} 0 0 1 {x+hr*0.9:.1f} {y-h*0.93:.1f} Z" fill="#e8c871"/>')
    if basket:
        bx = x + h * 0.22; by = y - h * 0.45
        a(f'<path d="M{bx-h*0.1:.1f} {by:.1f} h{h*0.2:.1f} l-{h*0.03:.1f} {h*0.12:.1f} h-{h*0.14:.1f} Z" fill="#c4904f"/>')
        for k in range(3):
            a(f'<circle cx="{bx-h*0.06+k*h*0.06:.1f}" cy="{by-1:.1f}" r="{h*0.03:.1f}" fill="{R.choice(["#e0412f","#f08a2c","#7cbf7a"])}"/>')


def bike(x, y, s, shirt=None, rider=True, frame='#e0412f'):
    r = 9 * s
    for wx in (x - 15 * s, x + 15 * s):
        a(f'<circle cx="{wx:.1f}" cy="{y-r:.1f}" r="{r:.1f}" fill="none" stroke="#2f2f2f" stroke-width="{max(1,1.8*s):.1f}"/>')
    a(f'<path d="M{x-15*s:.1f} {y-r:.1f} L{x-3*s:.1f} {y-r:.1f} L{x-7*s:.1f} {y-r-12*s:.1f} Z M{x-3*s:.1f} {y-r:.1f} L{x+9*s:.1f} {y-r-12*s:.1f} L{x+15*s:.1f} {y-r:.1f} M{x-7*s:.1f} {y-r-12*s:.1f} L{x+9*s:.1f} {y-r-12*s:.1f}" stroke="{frame}" stroke-width="{max(1,2*s):.1f}" fill="none"/>')
    a(f'<rect x="{x-11*s:.1f}" y="{y-r-15*s:.1f}" width="{8*s:.1f}" height="{2.5*s:.1f}" fill="#333"/>')
    a(f'<rect x="{x-21*s:.1f}" y="{y-r-6*s:.1f}" width="{10*s:.1f}" height="{6*s:.1f}" fill="#c4904f"/>')
    if rider:
        shirt = shirt or R.choice(SHIRTS); skin = R.choice(SKINS)
        a(f'<path d="M{x-6*s:.1f} {y-r-15*s:.1f} L{x+1*s:.1f} {y-r-6*s:.1f} L{x-2*s:.1f} {y-r+2*s:.1f}" stroke="#4a5a7a" stroke-width="{3*s:.1f}" fill="none" stroke-linecap="round"/>')
        a(f'<path d="M{x-7*s:.1f} {y-r-15*s:.1f} L{x+1*s:.1f} {y-r-34*s:.1f}" stroke="{shirt}" stroke-width="{7*s:.1f}" stroke-linecap="round"/>')
        a(f'<path d="M{x+1*s:.1f} {y-r-31*s:.1f} L{x+9*s:.1f} {y-r-14*s:.1f}" stroke="{shirt}" stroke-width="{2.6*s:.1f}" stroke-linecap="round"/>')
        a(f'<circle cx="{x+3*s:.1f}" cy="{y-r-40*s:.1f}" r="{5*s:.1f}" fill="{skin}"/>')
        a(f'<path d="M{x-2.5*s:.1f} {y-r-41*s:.1f} A{5.5*s:.1f} {5.5*s:.1f} 0 0 1 {x+8.5*s:.1f} {y-r-41*s:.1f} Z" fill="{R.choice(["#f2c94c","#3f7fa0","#e86f5a"])}"/>')


def sheep(x, y, s, flip=False):
    d = -1 if flip else 1
    for lx in (-7, -3, 4, 8):
        a(f'<line x1="{x+lx*s:.1f}" y1="{y-6*s:.1f}" x2="{x+lx*s:.1f}" y2="{y:.1f}" stroke="#3a3a3a" stroke-width="{max(1,1.8*s):.1f}"/>')
    for dx, dy, r in [(-6, -10, 6), (0, -12, 7), (6, -10, 6), (-2, -7, 6), (4, -7, 6)]:
        a(f'<circle cx="{x+dx*s:.1f}" cy="{y+dy*s:.1f}" r="{r*s:.1f}" fill="#f7f5ef"/>')
    a(f'<ellipse cx="{x+d*12*s:.1f}" cy="{y-11*s:.1f}" rx="{3.6*s:.1f}" ry="{4.6*s:.1f}" fill="#3a3a3a"/>')


def cow(x, y, s, flip=False):
    d = -1 if flip else 1
    for lx in (-11, -6, 7, 11):
        a(f'<line x1="{x+lx*s:.1f}" y1="{y-8*s:.1f}" x2="{x+lx*s:.1f}" y2="{y:.1f}" stroke="#5a4a3a" stroke-width="{max(1,2.6*s):.1f}"/>')
    a(f'<ellipse cx="{x:.1f}" cy="{y-14*s:.1f}" rx="{16*s:.1f}" ry="{8*s:.1f}" fill="#fbf8f2"/>')
    a(f'<ellipse cx="{x-5*s:.1f}" cy="{y-16*s:.1f}" rx="{5*s:.1f}" ry="{4*s:.1f}" fill="#8a5a36"/><ellipse cx="{x+7*s:.1f}" cy="{y-12*s:.1f}" rx="{4*s:.1f}" ry="{3*s:.1f}" fill="#8a5a36"/>')
    a(f'<ellipse cx="{x+d*19*s:.1f}" cy="{y-17*s:.1f}" rx="{5*s:.1f}" ry="{4.5*s:.1f}" fill="#fbf8f2"/><ellipse cx="{x+d*22*s:.1f}" cy="{y-15*s:.1f}" rx="{3*s:.1f}" ry="{2.4*s:.1f}" fill="#e9a8a0"/>')
    a(f'<line x1="{x+d*16*s:.1f}" y1="{y-21*s:.1f}" x2="{x+d*14*s:.1f}" y2="{y-25*s:.1f}" stroke="#d9c7a3" stroke-width="{max(1,1.5*s):.1f}"/>')


def chicken(x, y, s, col='#c9743a'):
    a(f'<line x1="{x}" y1="{y-3*s:.1f}" x2="{x}" y2="{y}" stroke="#e0a030" stroke-width="{1.4*s:.1f}"/>')
    a(f'<ellipse cx="{x:.1f}" cy="{y-8*s:.1f}" rx="{7*s:.1f}" ry="{5.5*s:.1f}" fill="{col}"/>')
    a(f'<circle cx="{x+6*s:.1f}" cy="{y-13*s:.1f}" r="{3.2*s:.1f}" fill="{col}"/><path d="M{x+5*s:.1f} {y-16*s:.1f} l1.5 -3 l1.5 3 Z" fill="#e0412f"/>')
    a(f'<path d="M{x+9*s:.1f} {y-13*s:.1f} l{3*s:.1f} {1*s:.1f} l-{3*s:.1f} {1*s:.1f} Z" fill="#e0a030"/>')
    a(f'<path d="M{x-7*s:.1f} {y-9*s:.1f} l-{4*s:.1f} -{6*s:.1f} l{2*s:.1f} {7*s:.1f} Z" fill="#3a3a3a"/>')


def duck(x, y, s):
    a(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{8*s:.1f}" ry="{4*s:.1f}" fill="#f7f5ef"/><circle cx="{x+6*s:.1f}" cy="{y-5*s:.1f}" r="{3.2*s:.1f}" fill="#3f8a50"/><path d="M{x+9*s:.1f} {y-5*s:.1f} l{4*s:.1f} {1*s:.1f} l-{4*s:.1f} {1.2*s:.1f} Z" fill="#f2a33a"/>')


def dog(x, y, s, col='#b07a45'):
    for lx in (-6, -3, 5, 8):
        a(f'<line x1="{x+lx*s:.1f}" y1="{y-6*s:.1f}" x2="{x+lx*s:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="{2.2*s:.1f}" stroke-linecap="round"/>')
    a(f'<ellipse cx="{x+1*s:.1f}" cy="{y-9*s:.1f}" rx="{10*s:.1f}" ry="{4.5*s:.1f}" fill="{col}"/><circle cx="{x+11*s:.1f}" cy="{y-14*s:.1f}" r="{4*s:.1f}" fill="{col}"/>')
    a(f'<ellipse cx="{x+9*s:.1f}" cy="{y-15*s:.1f}" rx="{1.8*s:.1f}" ry="{3.5*s:.1f}" fill="#7a4a2a"/><path d="M{x-9*s:.1f} {y-10*s:.1f} q-5 -4 -4 -9" stroke="{col}" stroke-width="{2*s:.1f}" fill="none"/>')


def drone(x, y, s, spray=False, crate=False):
    if spray:
        a(f'<polygon points="{x-14*s:.1f},{y+4*s:.1f} {x+14*s:.1f},{y+4*s:.1f} {x+26*s:.1f},{y+46*s:.1f} {x-26*s:.1f},{y+46*s:.1f}" fill="#d8f3ff" opacity="0.45"/>')
    if crate:
        a(f'<line x1="{x}" y1="{y+3*s:.1f}" x2="{x}" y2="{y+14*s:.1f}" stroke="#555" stroke-width="1"/><rect x="{x-7*s:.1f}" y="{y+14*s:.1f}" width="{14*s:.1f}" height="{10*s:.1f}" fill="#c4904f" stroke="#8a6a44"/>')
    a(f'<line x1="{x-18*s:.1f}" y1="{y-4*s:.1f}" x2="{x+18*s:.1f}" y2="{y-4*s:.1f}" stroke="#4a4f55" stroke-width="{2.4*s:.1f}"/>')
    for rx_ in (-18, -9, 9, 18):
        a(f'<ellipse cx="{x+rx_*s:.1f}" cy="{y-7*s:.1f}" rx="{8*s:.1f}" ry="{1.6*s:.1f}" fill="#b8c4cc" opacity="0.8"/>')
        a(f'<line x1="{x+rx_*s:.1f}" y1="{y-4*s:.1f}" x2="{x+rx_*s:.1f}" y2="{y-7*s:.1f}" stroke="#4a4f55" stroke-width="{1.4*s:.1f}"/>')
    a(f'<rect x="{x-8*s:.1f}" y="{y-6*s:.1f}" width="{16*s:.1f}" height="{9*s:.1f}" rx="{3*s:.1f}" fill="#f4f6f4" stroke="#7d868c" stroke-width="1"/>')
    a(f'<circle cx="{x+4*s:.1f}" cy="{y-1.5*s:.1f}" r="{1.8*s:.1f}" fill="#3fd17a"/>')


def robot(x, y, s, kind='arm'):
    # wheeled garden robot with solar top
    a(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{24*s:.1f}" ry="{4*s:.1f}" fill="#2f6a35" opacity="0.3"/>')
    for wx in (-14, 14):
        a(f'<circle cx="{x+wx*s:.1f}" cy="{y-6*s:.1f}" r="{6.5*s:.1f}" fill="#3a3a3a"/><circle cx="{x+wx*s:.1f}" cy="{y-6*s:.1f}" r="{2.5*s:.1f}" fill="#bbb"/>')
    a(f'<rect x="{x-20*s:.1f}" y="{y-26*s:.1f}" width="{40*s:.1f}" height="{18*s:.1f}" rx="{6*s:.1f}" fill="#f4f1e8" stroke="#a9a493" stroke-width="1.2"/>')
    a(f'<rect x="{x-22*s:.1f}" y="{y-31*s:.1f}" width="{44*s:.1f}" height="{5*s:.1f}" fill="url(#panel)" stroke="#d5e2ee" stroke-width="0.8"/>')
    a(f'<rect x="{x-14*s:.1f}" y="{y-21*s:.1f}" width="{12*s:.1f}" height="{6*s:.1f}" rx="{3*s:.1f}" fill="#2c3e50"/><circle cx="{x-11*s:.1f}" cy="{y-18*s:.1f}" r="{1.6*s:.1f}" fill="#58e0ff"/><circle cx="{x-5*s:.1f}" cy="{y-18*s:.1f}" r="{1.6*s:.1f}" fill="#58e0ff"/>')
    a(f'<rect x="{x+4*s:.1f}" y="{y-21*s:.1f}" width="{12*s:.1f}" height="{3*s:.1f}" fill="#7cbf7a"/>')
    if kind == 'arm':
        a(f'<path d="M{x+14*s:.1f} {y-31*s:.1f} L{x+24*s:.1f} {y-46*s:.1f} L{x+36*s:.1f} {y-28*s:.1f}" stroke="#e8a23a" stroke-width="{3.5*s:.1f}" fill="none" stroke-linejoin="round"/>')
        a(f'<circle cx="{x+24*s:.1f}" cy="{y-46*s:.1f}" r="{3*s:.1f}" fill="#7d868c"/>')
        a(f'<path d="M{x+33*s:.1f} {y-28*s:.1f} l-{2*s:.1f} {6*s:.1f} M{x+38*s:.1f} {y-28*s:.1f} l{2*s:.1f} {6*s:.1f}" stroke="#7d868c" stroke-width="{2*s:.1f}"/>')
    elif kind == 'mower':
        a(f'<path d="M{x-24*s:.1f} {y-2*s:.1f} q-10 -4 -16 0" stroke="#9fd27a" stroke-width="{2*s:.1f}" fill="none"/>')


def sailboat(x, y, s):
    a(f'<path d="M{x-34*s:.1f} {y:.1f} L{x+34*s:.1f} {y:.1f} L{x+24*s:.1f} {y+10*s:.1f} L{x-26*s:.1f} {y+10*s:.1f} Z" fill="#a0603a"/>')
    a(f'<rect x="{x-34*s:.1f}" y="{y:.1f}" width="{68*s:.1f}" height="{3*s:.1f}" fill="#f4efe2"/>')
    a(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x:.1f}" y2="{y-70*s:.1f}" stroke="#6b4a2a" stroke-width="{2*s:.1f}"/>')
    a(f'<path d="M{x+2*s:.1f} {y-68*s:.1f} Q{x+34*s:.1f} {y-34*s:.1f} {x+30*s:.1f} {y-6*s:.1f} L{x+2*s:.1f} {y-6*s:.1f} Z" fill="#fbf7ec" stroke="#d9cfb8" stroke-width="1"/>')
    a(f'<path d="M{x-2*s:.1f} {y-60*s:.1f} Q{x-22*s:.1f} {y-30*s:.1f} {x-26*s:.1f} {y-6*s:.1f} L{x-2*s:.1f} {y-6*s:.1f} Z" fill="#f2a65a"/>')
    a(f'<line x1="{x:.1f}" y1="{y-70*s:.1f}" x2="{x+8*s:.1f}" y2="{y-76*s:.1f}" stroke="#3f8a50" stroke-width="{2*s:.1f}"/>')
    person(x - 14 * s, y + 1, 22 * s, hair='#3a2a1c')
    person(x + 14 * s, y + 1, 20 * s)
    for k in range(4):
        a(f'<path d="M{x-40*s+k*24*s:.1f} {y+13*s:.1f} q6 -3 12 0" stroke="#e6f7fa" stroke-width="1.4" fill="none"/>')


def solar_ferry(x, y, s):
    a(f'<path d="M{x-40*s:.1f} {y:.1f} L{x+44*s:.1f} {y:.1f} L{x+34*s:.1f} {y+10*s:.1f} L{x-36*s:.1f} {y+10*s:.1f} Z" fill="#f4efe2" stroke="#c9bfa8"/>')
    a(f'<rect x="{x-40*s:.1f}" y="{y+3*s:.1f}" width="{82*s:.1f}" height="{2.5*s:.1f}" fill="#3f7fa0"/>')
    for k in range(5):
        person(x - 26 * s + k * 13 * s, y + 1, 16 * s)
    for px in (-34, 36):
        a(f'<line x1="{x+px*s:.1f}" y1="{y:.1f}" x2="{x+px*s:.1f}" y2="{y-24*s:.1f}" stroke="#8a8f8a" stroke-width="{1.5*s:.1f}"/>')
    a(f'<polygon points="{x-40*s:.1f},{y-24*s:.1f} {x+42*s:.1f},{y-24*s:.1f} {x+38*s:.1f},{y-29*s:.1f} {x-36*s:.1f},{y-29*s:.1f}" fill="url(#panel)" stroke="#d5e2ee" stroke-width="0.8"/>')


def agroforestry(x0, x1, ytop, rows):
    """Bandes d'arbres alternées avec des cultures; quelques ombrières solaires éparses au-dessus des cultures."""
    rr = random.Random(77)
    crop_cols = ['#c8dd7a', '#a7d36f', '#e3d27a', '#9fd08a']
    for j in range(rows):
        y = ytop + j * 22
        xa = x0 - j * 10; xb = x1 + j * 10
        a(f'<polygon points="{xa},{y+4} {xb},{y+4} {xb+6},{y+16} {xa-6},{y+16}" fill="{crop_cols[j%4]}"/>')
        for k in range(int((xb - xa) / 14)):
            a(f'<line x1="{xa+k*14}" y1="{y+10}" x2="{xa+k*14+8}" y2="{y+10}" stroke="#5f9a4a" stroke-width="2" opacity="0.6"/>')
    for j in range(rows):
        y = ytop + j * 22
        xa = x0 - j * 10; xb = x1 + j * 10
        s = 0.75 + j * 0.08
        # tree line (hedgerow of fruit/nut trees)
        x = xa + rr.uniform(0, 20)
        pergolas = set(rr.sample(range(1, 5), 2))
        idx = 0
        while x < xb:
            if idx in pergolas:
                # elevated solar canopy over crops, with its shade
                pw = 46 * s
                a(f'<ellipse cx="{x+pw/2+4:.1f}" cy="{y+12:.1f}" rx="{pw*0.55:.1f}" ry="{4*s:.1f}" fill="#4f8a40" opacity="0.45"/>')
                for px in (x + 4, x + pw - 4):
                    a(f'<line x1="{px:.1f}" y1="{y+12:.1f}" x2="{px:.1f}" y2="{y-14*s:.1f}" stroke="#7a6a55" stroke-width="{1.6*s:.1f}"/>')
                a(f'<polygon points="{x:.1f},{y-12*s:.1f} {x+pw:.1f},{y-12*s:.1f} {x+pw+4*s:.1f},{y-19*s:.1f} {x+4*s:.1f},{y-19*s:.1f}" fill="url(#panel)" stroke="#d5e2ee" stroke-width="0.8"/>')
                if rr.random() < 0.7:
                    sheep(x + pw * 0.35, y + 13, 0.45 * s)
                    sheep(x + pw * 0.7, y + 14, 0.42 * s, flip=True)
                x += pw + 14
            else:
                r_ = rr.uniform(9, 13) * s
                a(f'<rect x="{x-1.5:.1f}" y="{y-2:.1f}" width="3" height="{12:.1f}" fill="#7a5233"/>')
                for m in range(3):
                    a(f'<circle cx="{x+rr.uniform(-5,5)*s:.1f}" cy="{y-4-rr.uniform(0,10)*s:.1f}" r="{r_:.1f}" fill="{rr.choice(["#4f9a5a","#5ea866","#3f8a50","#6fbb6c"])}"/>')
                if rr.random() < 0.4:
                    for m in range(3):
                        a(f'<circle cx="{x+rr.uniform(-7,7)*s:.1f}" cy="{y-6-rr.uniform(0,10)*s:.1f}" r="1.8" fill="#e0412f"/>')
                x += rr.uniform(34, 46) * s
            idx += 1


def ridge(base, peaks, color, snow=None):
    pts = [f'0,{H}']
    for x, y in peaks: pts.append(f'{x},{y}')
    pts.append(f'{W},{H}')
    a(f'<polygon points="{" ".join(pts)}" fill="{color}"/>')
    if snow:
        for i in range(1, len(peaks) - 1):
            x, y = peaks[i]
            if y < snow:
                px, py = peaks[i-1]; nx, ny = peaks[i+1]
                d = snow - y
                lx = x - (x - px) * d / (py - y) if py > y else x
                rx_ = x + (nx - x) * d / (ny - y) if ny > y else x
                jag = f'{lx:.0f},{snow} {(lx+x)/2:.0f},{snow-8} {x-6:.0f},{snow+6} {x+8:.0f},{snow-4} {(rx_+x)/2:.0f},{snow+4} {rx_:.0f},{snow}'
                a(f'<polygon points="{x},{y} {jag}" fill="#f5fafc"/>')


def hillpts(y0, amps, seed):
    rr = random.Random(seed)
    ph = [rr.random() * 6 for _ in amps]
    pts = []
    for x in range(0, W + 1, 16):
        y = y0 + sum(am * math.sin(x / per + p) for (am, per), p in zip(amps, ph))
        pts.append((x, y))
    return pts


def hill(pts, color):
    s = " ".join(f'{x},{y:.1f}' for x, y in pts)
    a(f'<polygon points="0,{H} {s} {W},{H}" fill="{color}"/>')


def y_at(pts, x):
    for i in range(len(pts) - 1):
        if pts[i][0] <= x <= pts[i+1][0]:
            t = (x - pts[i][0]) / (pts[i+1][0] - pts[i][0])
            return pts[i][1] * (1 - t) + pts[i+1][1] * t
    return pts[-1][1]


def turbine(x, y, h, ang, col='#f7faf8', sw=1.0):
    a(f'<polygon points="{x-2.2*sw},{y} {x+2.2*sw},{y} {x+1*sw},{y-h} {x-1*sw},{y-h}" fill="{col}"/>')
    for k in range(3):
        t = math.radians(ang + k * 120)
        L = h * 0.48
        ex, ey = x + math.cos(t) * L, y - h + math.sin(t) * L
        nx, ny = -math.sin(t) * 2.2 * sw, math.cos(t) * 2.2 * sw
        a(f'<polygon points="{x},{y-h} {x+nx:.1f},{y-h+ny:.1f} {ex:.1f},{ey:.1f}" fill="{col}"/>')
    a(f'<ellipse cx="{x+1.5*sw}" cy="{y-h}" rx="{4*sw}" ry="{2.6*sw}" fill="{col}"/>')


def smr(x, y):
    # plume
    for i, (dx, dy, r, op) in enumerate([(0,-8,18,.7),(-4,-20,20,.65),(-10,-34,22,.6),(-20,-48,24,.5),(-32,-62,27,.42),(-48,-76,30,.34),(-66,-90,33,.26),(-88,-102,36,.18),(-114,-112,40,.12)]):
        a(f'<circle cx="{x+250+dx}" cy="{y-92+dy}" r="{r}" fill="#ffffff" opacity="{op}" filter="url(#soft)"/>')
    # hybrid cooling tower (short, hyperbolic)
    cx = x + 250; bt = y; tp = y - 92
    a(f'<path d="M{cx-42} {bt} C {cx-30} {bt-40}, {cx-24} {tp+30}, {cx-28} {tp} L {cx+28} {tp} C {cx+24} {tp+30}, {cx+30} {bt-40}, {cx+42} {bt} Z" fill="#eef1ef" stroke="#c9d3d0" stroke-width="1.5"/>')
    a(f'<path d="M{cx+10} {bt} C {cx+16} {bt-40}, {cx+14} {tp+30}, {cx+16} {tp} L {cx+28} {tp} C {cx+24} {tp+30}, {cx+30} {bt-40}, {cx+42} {bt} Z" fill="#d6dedb"/>')
    a(f'<rect x="{cx-30}" y="{tp+14}" width="60" height="5" fill="#7fb37a" opacity="0.9"/>')
    # turbine hall
    a(f'<rect x="{x+60}" y="{y-46}" width="150" height="46" fill="#f1ede4" stroke="#cfc6b4" stroke-width="1.5"/>')
    a(f'<path d="M{x+56} {y-46} Q{x+135} {y-66} {x+214} {y-46} Z" fill="#6fae6a"/>')
    for k in range(9):
        a(f'<rect x="{x+70+k*15}" y="{y-34}" width="8" height="14" rx="3" fill="#9fcfd6"/>')
    # reactor building + containment dome
    a(f'<rect x="{x}" y="{y-58}" width="70" height="58" fill="#f6f3ec" stroke="#cfc6b4" stroke-width="1.5"/>')
    a(f'<path d="M{x-2} {y-58} A37 34 0 0 1 {x+72} {y-58} Z" fill="#e4eaec" stroke="#c4cfd3" stroke-width="1.5"/>')
    a(f'<path d="M{x+40} {y-90} A37 34 0 0 1 {x+72} {y-58} L {x+52} {y-58} Z" fill="#d1dade"/>')
    a(f'<rect x="{x+6}" y="{y-40}" width="58" height="6" fill="#f2b45a"/>')
    # vines on walls
    for k in range(6):
        vx = x + 6 + k * 11
        a(f'<path d="M{vx} {y} q-4 -10 0 -20 q4 -8 0 -16" stroke="#4f9a57" stroke-width="2.5" fill="none"/>')
    # switchyard & line
    for k in range(3):
        px = x - 60 - k * 140; py = y + 6 + k * 6
        a(f'<line x1="{px}" y1="{py}" x2="{px}" y2="{py-40}" stroke="#8a8f8a" stroke-width="2"/><line x1="{px-8}" y1="{py-36}" x2="{px+8}" y2="{py-36}" stroke="#8a8f8a" stroke-width="2"/>')
    a(f'<path d="M{x} {y-30} Q{x-30} {y-20} {x-60} {y-30} Q{x-130} {y-18} {x-200} {y-24} Q{x-270} {y-12} {x-340} {y-18}" stroke="#7d827d" stroke-width="0.8" fill="none"/>')
    # trees around site
    for k in range(10):
        tx = x - 20 + k * 34 + rnd(-6, 6)
        a(f'<circle cx="{tx:.0f}" cy="{y+4:.0f}" r="{rnd(8,13):.0f}" fill="{R.choice(["#4f9a5a","#5ea866","#3f8a50"])}"/>')


def house(x, y, w, h, wall, roof):
    a(f'<rect x="{x}" y="{y-h}" width="{w}" height="{h}" fill="{wall}" stroke="#b99a74" stroke-width="1.2"/>')
    if roof == 'green':
        a(f'<path d="M{x-6} {y-h} Q{x+w/2} {y-h-w*0.38} {x+w+6} {y-h} Z" fill="#5ea95c"/>')
        for k in range(int(w / 9)):
            a(f'<circle cx="{x+4+k*9}" cy="{y-h-w*0.12*math.sin(math.pi*(k*9+4)/w)-2:.1f}" r="4.5" fill="{R.choice(["#78c26a","#4f9a52","#f2c94c","#e57a8a"])}"/>')
    elif roof == 'solar':
        a(f'<polygon points="{x-6},{y-h} {x+w/2},{y-h-w*0.45} {x+w+6},{y-h}" fill="#c4683f"/>')
        a(f'<polygon points="{x+w/2+3},{y-h-w*0.4} {x+w+2},{y-h-3} {x+w*0.55},{y-h-3}" fill="url(#panel)" stroke="#d5e2ee" stroke-width="0.8"/>')
    else:
        a(f'<polygon points="{x-6},{y-h} {x+w/2},{y-h-w*0.45} {x+w+6},{y-h}" fill="#c9774b"/>')
        a(f'<polygon points="{x+w/2},{y-h-w*0.45} {x+w+6},{y-h} {x+w/2},{y-h}" fill="#b0623b"/>')
    # windows
    nwin = max(1, int(w / 22))
    for k in range(nwin):
        wx = x + (k + 0.5) * w / nwin - 5
        a(f'<path d="M{wx} {y-h*0.35} v-{h*0.25:.1f} a5 5 0 0 1 10 0 v{h*0.25:.1f} Z" fill="#8fc9d4" stroke="#7a5a3a" stroke-width="1"/>')
    # door
    a(f'<rect x="{x+w*0.42}" y="{y-h*0.38:.1f}" width="{w*0.16:.1f}" height="{h*0.38:.1f}" rx="3" fill="#7a5a3a"/>')
    # climbing plant
    a(f'<path d="M{x+2} {y} q-6 -{h*0.3:.0f} 2 -{h*0.6:.0f} q6 -{h*0.2:.0f} 0 -{h*0.35:.0f}" stroke="#4e9a55" stroke-width="4" fill="none"/>')
    for k in range(5):
        a(f'<circle cx="{x+rnd(-3,6):.0f}" cy="{y-rnd(5,h*0.9):.0f}" r="3.5" fill="#5aa85a"/>')


def greenhouse(x, y, bays, bw=34, bh=34):
    for k in range(bays):
        bx = x + k * bw
        a(f'<path d="M{bx} {y} v-{bh*0.5} a{bw/2} {bh/2} 0 0 1 {bw} 0 v{bh*0.5} Z" fill="url(#glass)" stroke="#9cc3bd" stroke-width="1.2"/>')
        for m in range(3):
            a(f'<circle cx="{bx+8+m*9}" cy="{y-6}" r="5" fill="#5fae5c" opacity="0.8"/>')
        a(f'<line x1="{bx+bw/2}" y1="{y}" x2="{bx+bw/2}" y2="{y-bh}" stroke="#9cc3bd" stroke-width="1"/>')


def tower(x, y, w, h):
    a(f'<path d="M{x} {y} L{x+4} {y-h} L{x+w-4} {y-h} L{x+w} {y} Z" fill="#f3e6cc" stroke="#b99a74" stroke-width="1.2"/>')
    for fy in range(int(y - h + 14), int(y - 6), 22):
        a(f'<rect x="{x-6}" y="{fy}" width="{w+12}" height="5" rx="2" fill="#a77b52"/>')
        for k in range(int((w + 8) / 10)):
            a(f'<circle cx="{x-3+k*10}" cy="{fy-3}" r="5" fill="{R.choice(["#5aa85a","#78c26a","#3f8a4a","#e58f5a"])}"/>')
        a(f'<path d="M{x+rnd(2,w-2):.0f} {fy+5} q3 8 0 16" stroke="#4e9a55" stroke-width="2.5" fill="none"/>')
    # vertical axis turbine on top
    tx = x + w / 2; ty = y - h
    a(f'<line x1="{tx}" y1="{ty}" x2="{tx}" y2="{ty-44}" stroke="#d9d4c8" stroke-width="3"/>')
    a(f'<path d="M{tx-12} {ty-6} C {tx-20} {ty-20}, {tx-4} {ty-30}, {tx-12} {ty-44} M{tx+12} {ty-6} C {tx+4} {ty-20}, {tx+20} {ty-30}, {tx+12} {ty-44}" stroke="#f7f4ec" stroke-width="3.5" fill="none"/>')


def bed(x, y, w, d, crop):
    # raised wooden bed in mild perspective
    a(f'<polygon points="{x},{y} {x+w},{y} {x+w+d*0.25},{y+d} {x-d*0.25},{y+d}" fill="url(#soil)"/>')
    a(f'<polygon points="{x-d*0.25},{y+d} {x+w+d*0.25},{y+d} {x+w+d*0.25},{y+d+14} {x-d*0.25},{y+d+14}" fill="#a9743f"/>')
    a(f'<line x1="{x-d*0.25}" y1="{y+d+7}" x2="{x+w+d*0.25}" y2="{y+d+7}" stroke="#8a5a2f" stroke-width="1"/>')
    a(f'<polygon points="{x},{y} {x+w},{y} {x+w},{y-5} {x},{y-5}" fill="#b98250"/>')
    rows = 3
    for r_ in range(rows):
        ry = y + (r_ + 0.6) * d / rows
        inset = (r_ + 0.6) / rows * d * 0.25
        n = int(w / (16 + r_ * 2))
        for k in range(n):
            px = x - inset + 8 + k * (w + 2 * inset - 16) / max(1, n - 1)
            sc = 0.8 + r_ * 0.15
            plant(px, ry, crop, sc)


def plant(x, y, crop, s):
    if crop == 'cabbage':
        a(f'<circle cx="{x}" cy="{y}" r="{9*s:.1f}" fill="#7cbf7a"/><circle cx="{x}" cy="{y-1}" r="{6*s:.1f}" fill="#a9d99a"/><circle cx="{x}" cy="{y-2}" r="{3*s:.1f}" fill="#cbe9b8"/>')
    elif crop == 'lettuce':
        for k in range(6):
            t = k * 60
            a(f'<ellipse cx="{x}" cy="{y-4*s:.1f}" rx="{4*s:.1f}" ry="{9*s:.1f}" fill="{"#8fd46f" if k%2 else "#6fbf55"}" transform="rotate({t-150 if t>150 else t-30} {x} {y})"/>')
    elif crop == 'carrot':
        for k in range(5):
            a(f'<path d="M{x} {y} q{(k-2)*3*s:.1f} -{10*s:.1f} {(k-2)*5*s:.1f} -{16*s:.1f}" stroke="#5fae4a" stroke-width="{2*s:.1f}" fill="none"/>')
        a(f'<path d="M{x-3*s:.1f} {y} l{3*s:.1f} {4*s:.1f} l{3*s:.1f} -{4*s:.1f} Z" fill="#f08a2c"/>')
    elif crop == 'beet':
        for k in range(4):
            a(f'<ellipse cx="{x+(k-1.5)*3*s:.1f}" cy="{y-8*s:.1f}" rx="{3*s:.1f}" ry="{8*s:.1f}" fill="#4f9a52" stroke="#b0304f" stroke-width="1" transform="rotate({(k-1.5)*18} {x} {y})"/>')
    elif crop == 'tomato':
        a(f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y-38*s:.1f}" stroke="#b08955" stroke-width="2"/>')
        for k in range(5):
            a(f'<circle cx="{x+rnd(-7,7)*s:.1f}" cy="{y-rnd(4,34)*s:.1f}" r="{rnd(5,8)*s:.1f}" fill="{R.choice(["#4f9a52","#5fae5c"])}"/>')
        for k in range(3):
            a(f'<circle cx="{x+rnd(-7,7)*s:.1f}" cy="{y-rnd(6,30)*s:.1f}" r="{3.4*s:.1f}" fill="{R.choice(["#e0412f","#f0583a","#f29a3a"])}"/>')
    elif crop == 'pumpkin':
        a(f'<path d="M{x-14*s:.1f} {y-8*s:.1f} q10 -10 26 -2" stroke="#4f9a52" stroke-width="2" fill="none"/>')
        a(f'<ellipse cx="{x}" cy="{y-4*s:.1f}" rx="{9*s:.1f}" ry="{7*s:.1f}" fill="#f08a2c"/><ellipse cx="{x}" cy="{y-4*s:.1f}" rx="{4*s:.1f}" ry="{7*s:.1f}" fill="#f6a24a"/>')
        a(f'<ellipse cx="{x+12*s:.1f}" cy="{y-8*s:.1f}" rx="{7*s:.1f}" ry="{4*s:.1f}" fill="#5fae5c"/>')


def teepee(x, y, h):
    for dx in (-18, 0, 18):
        a(f'<line x1="{x+dx}" y1="{y}" x2="{x}" y2="{y-h}" stroke="#a7834f" stroke-width="2.5"/>')
    for k in range(18):
        t = rnd(0.1, 0.95); dx = R.choice((-18, 0, 18))
        px = x + dx * (1 - t); py = y - h * t
        a(f'<circle cx="{px+rnd(-3,3):.1f}" cy="{py:.1f}" r="{rnd(4,6):.1f}" fill="{R.choice(["#4f9a52","#66b35e","#3f8a4a"])}"/>')
    for k in range(4):
        a(f'<circle cx="{x+rnd(-12,12):.1f}" cy="{y-rnd(10,h*0.8):.1f}" r="2.6" fill="#f2f2f2"/>')


def sunflower(x, y, h, s=1.0):
    a(f'<path d="M{x} {y} q-4 -{h/2} 0 -{h}" stroke="#4f8f3a" stroke-width="{3*s}" fill="none"/>')
    a(f'<ellipse cx="{x-10*s}" cy="{y-h*0.45}" rx="{10*s}" ry="{5*s}" fill="#5fa84a" transform="rotate(-25 {x-10*s} {y-h*0.45})"/>')
    a(f'<ellipse cx="{x+10*s}" cy="{y-h*0.6}" rx="{10*s}" ry="{5*s}" fill="#5fa84a" transform="rotate(25 {x+10*s} {y-h*0.6})"/>')
    cy = y - h
    for k in range(14):
        t = math.radians(k * 360 / 14)
        a(f'<ellipse cx="{x+math.cos(t)*11*s:.1f}" cy="{cy+math.sin(t)*11*s:.1f}" rx="{7*s:.1f}" ry="{3*s:.1f}" fill="#f7c531" transform="rotate({k*360/14:.0f} {x+math.cos(t)*11*s:.1f} {cy+math.sin(t)*11*s:.1f})"/>')
    a(f'<circle cx="{x}" cy="{cy}" r="{8*s}" fill="#6b4226"/><circle cx="{x-2*s}" cy="{cy-2*s}" r="{3*s}" fill="#8a5a36"/>')


def beehive(x, y):
    a(f'<rect x="{x-2}" y="{y-6}" width="40" height="6" fill="#7a5a3a"/>')
    for k, col in enumerate(['#f2c94c', '#f6dc85', '#f2c94c']):
        a(f'<rect x="{x}" y="{y-6-(k+1)*14}" width="36" height="14" fill="{col}" stroke="#b9913d" stroke-width="1"/>')
    a(f'<polygon points="{x-4},{y-48} {x+18},{y-60} {x+40},{y-48}" fill="#c9774b"/>')
    for k in range(4):
        a(f'<circle cx="{x+rnd(-20,60):.0f}" cy="{y-rnd(40,90):.0f}" r="1.8" fill="#3a2a10"/>')


def tree(x, y, h, r, pal, fruit=None):
    a(f'<path d="M{x-r*0.12} {y} Q{x-r*0.05} {y-h*0.5} {x-r*0.04} {y-h} L{x+r*0.04} {y-h} Q{x+r*0.05} {y-h*0.5} {x+r*0.12} {y} Z" fill="#7a5233"/>')
    a(f'<ellipse cx="{x+4}" cy="{y+2}" rx="{r*0.9}" ry="{r*0.16}" fill="#2f6a35" opacity="0.35"/>')
    cy = y - h - r * 0.2
    blobs = [(rnd(-r*0.75, r*0.75), rnd(-r*0.6, r*0.45), rnd(r*0.35, r*0.6)) for _ in range(9)]
    for dx, dy, rr in blobs:
        a(f'<circle cx="{x+dx:.1f}" cy="{cy+dy+rr*0.15:.1f}" r="{rr:.1f}" fill="{pal[0]}"/>')
    for dx, dy, rr in blobs:
        a(f'<circle cx="{x+dx:.1f}" cy="{cy+dy:.1f}" r="{rr*0.92:.1f}" fill="{pal[1]}"/>')
    for dx, dy, rr in blobs:
        a(f'<circle cx="{x+dx+rr*0.25:.1f}" cy="{cy+dy-rr*0.3:.1f}" r="{rr*0.5:.1f}" fill="{pal[2]}"/>')
    if fruit:
        for k in range(int(r / 3)):
            a(f'<circle cx="{x+rnd(-r*0.8, r*0.8):.1f}" cy="{cy+rnd(-r*0.6, r*0.5):.1f}" r="{max(2.5, r*0.06):.1f}" fill="{fruit}"/>')


def pergola(xb0, xb1, yb, xf0, xf1, yf, hgt, strips=5):
    # shade stripes on the beds
    for i in range(strips):
        t = (i + 0.5) / strips
        y = yb + (yf - yb) * t
        x0 = xb0 + (xf0 - xb0) * t; x1 = xb1 + (xf1 - xb1) * t
        a(f'<polygon points="{x0+30:.0f},{y-4:.0f} {x1+30:.0f},{y-4:.0f} {x1+40:.0f},{y+6:.0f} {x0+40:.0f},{y+6:.0f}" fill="#1e3a20" opacity="0.16"/>')
    # back posts and beam
    nposts = 4
    for k in range(nposts):
        u = k / (nposts - 1)
        px = xb0 + (xb1 - xb0) * u
        a(f'<rect x="{px-4:.0f}" y="{yb-hgt:.0f}" width="8" height="{hgt:.0f}" fill="#9a6b3f"/><rect x="{px-4:.0f}" y="{yb-hgt:.0f}" width="3" height="{hgt:.0f}" fill="#b98250"/>')
    a(f'<rect x="{xb0-10:.0f}" y="{yb-hgt-6:.0f}" width="{xb1-xb0+20:.0f}" height="8" fill="#8a5a2f"/>')
    # side rails linking back and front
    for (bx, fx) in ((xb0, xf0), (xb1, xf1)):
        a(f'<line x1="{bx:.0f}" y1="{yb-hgt-2:.0f}" x2="{fx:.0f}" y2="{yf-hgt*1.1-2:.0f}" stroke="#8a5a2f" stroke-width="7"/>')
    # solar louvres: spaced strips so light passes between them
    for i in range(strips):
        t = (i + 0.5) / strips
        y = (yb - hgt) + ((yf - hgt * 1.1) - (yb - hgt)) * t
        x0 = xb0 + (xf0 - xb0) * t; x1 = xb1 + (xf1 - xb1) * t
        d = 6 + 5 * t      # visible depth of the panel grows toward the viewer
        a(f'<polygon points="{x0:.0f},{y+d:.1f} {x1:.0f},{y+d:.1f} {x1:.0f},{y+d+3:.1f} {x0:.0f},{y+d+3:.1f}" fill="#c9ced2"/>')
        a(f'<polygon points="{x0+6:.0f},{y:.1f} {x1+6:.0f},{y:.1f} {x1:.0f},{y+d:.1f} {x0:.0f},{y+d:.1f}" fill="url(#panel)" stroke="#dfe8f0" stroke-width="0.8"/>')
        nmod = int((x1 - x0) / 46)
        for m in range(1, nmod):
            mx = x0 + (x1 - x0) * m / nmod
            a(f'<line x1="{mx+6:.0f}" y1="{y:.1f}" x2="{mx:.0f}" y2="{y+d:.1f}" stroke="#dfe8f0" stroke-width="1"/>')
        a(f'<line x1="{x0+6+(x1-x0)*0.1:.0f}" y1="{y+d*0.3:.1f}" x2="{x0+6+(x1-x0)*0.35:.0f}" y2="{y+d*0.3:.1f}" stroke="#ffffff" stroke-width="1.4" opacity="0.35"/>')
    # front posts and beam (closest to viewer, drawn last)
    a(f'<rect x="{xf0-12:.0f}" y="{yf-hgt*1.1-8:.0f}" width="{xf1-xf0+24:.0f}" height="11" fill="#8a5a2f"/>')
    for k in range(nposts):
        u = k / (nposts - 1)
        px = xf0 + (xf1 - xf0) * u
        a(f'<rect x="{px-6:.0f}" y="{yf-hgt*1.1:.0f}" width="12" height="{hgt*1.1:.0f}" fill="#9a6b3f"/><rect x="{px-6:.0f}" y="{yf-hgt*1.1:.0f}" width="4" height="{hgt*1.1:.0f}" fill="#b98250"/>')
        # climbing vine on the post
        a(f'<path d="M{px:.0f} {yf:.0f} q-10 -{hgt*0.3:.0f} 0 -{hgt*0.55:.0f} q10 -{hgt*0.25:.0f} 0 -{hgt*0.5:.0f}" stroke="#3f8a45" stroke-width="3" fill="none"/>')
        for m in range(7):
            a(f'<circle cx="{px+rnd(-8,8):.0f}" cy="{yf-rnd(10, hgt*1.05):.0f}" r="{rnd(4,6.5):.1f}" fill="{R.choice(["#4f9d52","#66b35e","#e86f7a","#3f8a45"])}"/>')


def leaf(x, y, L, ang, col):
    a(f'<path d="M{x} {y} q{L*0.3:.0f} -{L*0.25:.0f} {L:.0f} 0 q-{L*0.7:.0f} {L*0.25:.0f} -{L:.0f} 0 Z" fill="{col}" transform="rotate({ang} {x} {y})"/>')
    a(f'<line x1="{x}" y1="{y}" x2="{x+L}" y2="{y}" stroke="#2a6a35" stroke-width="1.2" transform="rotate({ang} {x} {y})"/>')


def decor(meteo, nuit):
    beau = meteo in ('soleil', 'nuageux')
    neige = meteo == 'neige'
    brume = meteo == 'brouillard'
    # ---------- background group (mountains -> village) ----------
    BG_K, BG_AX, BG_AY = 1.15, 1000, 453
    a(f'<g transform="translate({BG_AX} {BG_AY}) scale({BG_K}) translate({-BG_AX} {-BG_AY})">')
    # ---------- mountains ----------
    ridge(0, [(0, 470), (150, 400), (260, 440), (420, 330), (560, 420), (700, 380), (850, 450), (1000, 360), (1130, 300), (1280, 410), (1420, 370), (1600, 440), (1750, 350), (1920, 420)], 'url(#mtn)', snow=390)
    ridge(0, [(0, 500), (200, 470), (380, 495), (600, 455), (820, 490), (1050, 460), (1300, 480), (1550, 455), (1750, 485), (1920, 470)], '#a8c9c6')
    if meteo == 'orage':
        eclair(470, 285, 1.7)
        eclair(1235, 290, 1.5)

    if brume:
        voile(0.5, nuit)
    # ---------- far hills with turbines ----------
    h1 = hillpts(530, [(18, 210), (8, 70)], 3)
    hill(h1, '#9fcda0')
    for x, ang in [(120, 15), (230, 70), (340, 40), (700, 95), (820, 20), (1660, 60), (1770, 5), (1870, 80)]:
        yy = y_at(h1, x)
        turbine(x, yy + 4, 95, ang, '#f3f7f5', 0.9)
    # far forest band
    for i in range(260):
        x = rnd(0, W); yy = y_at(h1, x)
        r = rnd(6, 11)
        a(f'<circle cx="{x:.0f}" cy="{yy+rnd(4,30):.0f}" r="{r:.1f}" fill="{R.choice(["#7fb486","#76ad80","#8cbf8f"])}"/>')
    if brume:
        voile(0.4, nuit)
    # ---------- mid hills ----------
    h2 = hillpts(590, [(22, 260), (10, 90)], 5)
    hill(h2, '#8cc488')
    # lake (right side)
    a('<path d="M820 640 C 900 600, 1100 596, 1300 602 S 1700 598, 1920 612 L 1920 700 C 1700 690, 1400 700, 1200 690 S 900 676, 820 640 Z" fill="url(#lake)"/>')
    for i in range(70):
        x = rnd(880, 1900); y = rnd(612, 690)
        a(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x+rnd(15,45):.0f}" y2="{y:.0f}" stroke="#e6f7fa" stroke-width="1.6" opacity="0.7"/>')
    # sun glint
    with seulement_si(beau):
        a('<ellipse cx="1490" cy="640" rx="90" ry="10" fill="#ffffff" opacity="0.5" filter="url(#haze)"/>')
    with seulement_si(not neige):
        sailboat(1090, 650, 0.85)
        solar_ferry(1720, 668, 0.8)
        for dx, dy in [(0, 0), (22, 6), (40, 2), (58, 9)]:
            duck(960 + dx, 668 + dy, 0.8)
    # ---------- SMR on far shore ----------
    smr(1270, 604)
    agroforestry(170, 420, 592, 4)
    # far trees on mid hill
    for i in range(140):
        x = rnd(0, W)
        yy = y_at(h2, x)
        if 840 < x: yy = min(yy, 600)
        if 140 < x < 470: continue
        a(f'<circle cx="{x:.0f}" cy="{yy+rnd(2,14):.0f}" r="{rnd(8,15):.1f}" fill="{R.choice(["#5e9f62","#6aac6a","#4f8f58","#7bb873"])}"/>')
    if brume:
        voile(0.35, nuit)
    # ---------- village ground ----------
    h3 = hillpts(690, [(14, 300), (6, 110)], 9)
    pts3 = []
    for x, y in h3:
        if x > 860: y = max(y, 690 + (x - 860) * 0.02)
        pts3.append((x, y))
    hill(pts3, '#7dbb72')
    # fields patchwork band
    field_cols = ['#e9cf6a', '#b7d66c', '#9b8fc7', '#d9a85a', '#8fca6e', '#f0dd8a', '#a1cf7a']
    xs = 0
    for i in range(14):
        w_ = rnd(110, 190)
        col = R.choice(field_cols)
        y0 = y_at(pts3, xs) + 32
        a(f'<polygon points="{xs:.0f},{y0+4:.0f} {xs+w_:.0f},{y0:.0f} {xs+w_+30:.0f},{y0+52:.0f} {xs-20:.0f},{y0+56:.0f}" fill="{col}"/>')
        for k in range(5):
            yy = y0 + 8 + k * 10
            a(f'<line x1="{xs-4*k/5:.0f}" y1="{yy:.0f}" x2="{xs+w_+6*k:.0f}" y2="{yy-3:.0f}" stroke="#000" stroke-opacity="0.07" stroke-width="2"/>')
        xs += w_ + 8
    # hedges between
    for x in range(0, W, 9):
        yy = y_at(pts3, x) + 30
        a(f'<circle cx="{x}" cy="{yy:.0f}" r="{rnd(5,8):.1f}" fill="#4d9150"/>')
    # fields: cows grazing, agricultural drones
    for x, y, sc, fl in [(1300, 752, 0.75, False), (1350, 760, 0.7, True), (1395, 750, 0.65, False), (360, 742, 0.75, True), (305, 752, 0.7, False)]:
        cow(x, y, sc, fl)
    drone(1180, 700, 0.8, spray=True)
    drone(1560, 690, 0.7, spray=True)
    drone(560, 640, 0.55)
    # ---------- village ----------
    # hamlet on far shore and scattered hillside houses
    for x, w, h, roof in [(905, 26, 20, 'green'), (960, 30, 22, 'solar'), (1010, 24, 18, 'terra'), (1160, 28, 20, 'solar')]:
        house(x, 606, w, h, R.choice(['#f6ead2', '#efd9b6', '#f9f2e3']), roof)
    for x, w, h, roof in [(560, 26, 18, 'terra'), (610, 24, 17, 'green'), (800, 28, 19, 'solar')]:
        house(x, y_at(h2, x) + 18, w, h, R.choice(['#f6ead2', '#efd9b6', '#f9f2e3']), roof)
    walls = ['#f6ead2', '#efd9b6', '#f9f2e3', '#e8c9a2', '#f3e1c6']
    # second back row (further, smaller)
    for x, w, h, roof in [(430, 38, 28, 'terra'), (590, 40, 30, 'green'), (760, 36, 28, 'terra'), (985, 44, 32, 'solar'), (1150, 46, 34, 'solar'), (1210, 40, 30, 'green')]:
        house(x, y_at(pts3, x + w / 2) - 4, w, h, R.choice(walls), roof)
    # back row
    vb = [(470, 52, 40, 'green'), (530, 46, 36, 'solar'), (640, 60, 46, 'terra'), (790, 50, 38, 'solar'), (930, 44, 34, 'green')]
    for x, w, h, roof in vb:
        yb = y_at(pts3, x + w / 2) + 6
        house(x, yb, w, h, R.choice(walls), roof)
    tower(712, y_at(pts3, 730) + 6, 40, 150)
    greenhouse(860, y_at(pts3, 900) + 22, 4)
    # village trees
    for i in range(26):
        x = rnd(440, 1000); yy = y_at(pts3, x) + rnd(10, 26)
        if 700 < x < 760: continue
        a(f'<rect x="{x-2:.0f}" y="{yy-6:.0f}" width="4" height="16" fill="#7a5a3a"/>')
        for k in range(3):
            a(f'<circle cx="{x+rnd(-8,8):.0f}" cy="{yy-rnd(6,22):.0f}" r="{rnd(9,14):.0f}" fill="{R.choice(["#4f9a5a","#5ea866","#6fbb6c","#3f8a50"])}"/>')
    # front row of village
    for x, w, h, roof in [(420, 54, 40, 'terra'), (500, 64, 46, 'solar'), (600, 56, 42, 'green'), (680, 52, 40, 'solar'), (770, 48, 38, 'terra'), (1010, 58, 44, 'terra'), (1090, 50, 40, 'green'), (1160, 60, 44, 'solar')]:
        yb = y_at(pts3, x + w / 2) + 30
        house(x, yb, w, h, R.choice(walls), roof)
    # village street life
    for x in [480, 575, 660, 745, 840, 960, 1070, 1145, 1230]:
        yy = y_at(pts3, x) + 34
        person(x, yy, 15)
    for x in [530, 905, 1120]:
        yy = y_at(pts3, x) + 35
        bike(x, yy, 0.32)
    drone(880, 560, 0.7, crate=True)
    a('</g>')

    if brume:
        voile(0.3, nuit)
    # ---------- foreground meadow ----------
    fg = hillpts(830, [(26, 380), (10, 140)], 13)
    hill(fg, 'url(#fg)')
    # path
    a('<path d="M860 1080 C 900 980, 980 920, 1020 880 S 1100 840, 1130 818 L 1160 818 C 1150 850, 1100 900, 1080 940 S 1040 1030, 1060 1080 Z" fill="url(#path)"/>')
    for i in range(40):
        x = rnd(900, 1120); y = rnd(840, 1075)
        a(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{rnd(2,5):.1f}" ry="{rnd(1,3):.1f}" fill="#c9a874" opacity="0.7"/>')
    # ---------- vegetable garden (left of path) ----------
    beds = [(140, 870, 230, 46, 'cabbage'), (430, 860, 220, 46, 'carrot'), (690, 856, 170, 44, 'lettuce'),
            (90, 960, 270, 56, 'tomato'), (420, 950, 250, 56, 'beet'), (700, 944, 170, 54, 'pumpkin')]
    for b in beds: bed(*b)
    # bean teepees
    teepee(395, 950, 90); teepee(895, 945, 80)
    # sunflowers row along the garden back
    with seulement_si(not neige):
        for i, x in enumerate(range(150, 860, 52)):
            sunflower(x + rnd(-8, 8), 862 + rnd(-4, 4), rnd(70, 95), 0.9)
    # ---------- right side of path: orchard, beehives, rain barrel, cart ----------
    beehive(1240, 900); beehive(1300, 906)
    # rain barrel + small shed with solar roof and green walls
    a('<rect x="1400" y="808" width="120" height="86" fill="#e9d3ad" stroke="#a77b52" stroke-width="2"/>')
    a('<polygon points="1390,808 1460,770 1530,808" fill="#a77b52"/><polygon points="1462,774 1526,806 1462,806" fill="url(#panel)" stroke="#d5e2ee"/>')
    a('<rect x="1440" y="840" width="34" height="54" rx="4" fill="#7a5a3a"/><circle cx="1418" cy="830" r="9" fill="#8fc9d4" stroke="#7a5a3a"/>')
    for k in range(10):
        a(f'<circle cx="{1400+rnd(0,120):.0f}" cy="{808+rnd(0,40):.0f}" r="{rnd(5,8):.0f}" fill="{R.choice(["#4f9a52","#66b35e","#e57a8a"])}"/>')
    a('<rect x="1530" y="850" width="34" height="46" rx="6" fill="#6aa0b8" stroke="#4d7f96" stroke-width="2"/><line x1="1530" y1="864" x2="1564" y2="864" stroke="#4d7f96" stroke-width="2"/>')
    # wheelbarrow with harvest
    a('<path d="M1210 1000 L1330 1000 L1310 1030 L1225 1030 Z" fill="#3f7fa0"/><circle cx="1225" cy="1040" r="12" fill="#3a3a3a"/><circle cx="1225" cy="1040" r="5" fill="#bbb"/>')
    a('<line x1="1330" y1="1002" x2="1380" y2="985" stroke="#8a6a44" stroke-width="5"/><line x1="1300" y1="1030" x2="1305" y2="1052" stroke="#8a6a44" stroke-width="4"/>')
    for k in range(9):
        a(f'<circle cx="{1225+k*11+rnd(-3,3):.0f}" cy="{995-rnd(0,10):.0f}" r="{rnd(7,10):.0f}" fill="{R.choice(["#f08a2c","#e0412f","#7cbf7a","#b0304f","#f2c94c"])}"/>')
    # small orchard trees
    PAL = [('#2f7a3f', '#4f9d52', '#7cc46a'), ('#3a7d46', '#5aa85a', '#8ed27a'), ('#2a6e48', '#3f8f5b', '#6bb87a')]
    tree(1650, 860, 60, 55, PAL[1], '#e0412f')
    tree(1780, 875, 70, 60, PAL[0], '#f2a33a')
    tree(1350, 820, 40, 38, PAL[2], '#e0412f')
    # ---------- foreground life ----------
    # chickens around the shed
    for x, y in [(1385, 925), (1415, 938), (1450, 930), (1580, 920), (1360, 948)]:
        chicken(x, y, 1.1, R.choice(['#c9743a', '#f4efe2', '#8a4a2a']))
    # garden maintenance robot between beds, mowing robot in meadow
    robot(560, 942, 1.0, 'arm')
    robot(1560, 985, 0.9, 'mower')
    # drone surveying the garden
    drone(300, 800, 1.0)
    # gardener with straw hat and basket, child next to the teepee
    person(770, 1050, 112, shirt='#3f7fa0', pants='#6b5a45', hat=True, basket=True)
    person(690, 1055, 66, shirt='#f2c94c', dress=True)
    # people on the path: walker with dog, cyclists
    person(1105, 905, 62, shirt='#e86f5a')
    dog(1140, 905, 1.0)
    bike(1110, 846, 0.7, frame='#3f7fa0')
    bike(985, 1060, 1.35, frame='#e0412f')
    # cargo bike parked by the shed
    bike(1610, 905, 0.9, rider=False, frame='#7cbf7a')

    if neige:
        bonhomme_neige(1195, 985)
    # cat on the shed roof ridge
    a('<ellipse cx="1430" cy="790" rx="9" ry="6" fill="#3a3a3a"/><circle cx="1420" cy="784" r="5" fill="#3a3a3a"/><path d="M1417 780 l1 -5 l3 4 Z M1422 780 l2 -5 l2 5 Z" fill="#3a3a3a"/><path d="M1439 790 q8 -2 6 -12" stroke="#3a3a3a" stroke-width="2.5" fill="none"/>')
    # ---------- solar pergola over the garden (front row of beds) ----------
    pergola(110, 880, 946, 70, 900, 1040, 120, strips=4)
    # ---------- big framing trees ----------
    tree(1880, 1070, 310, 190, PAL[2])
    tree(1830, 1080, 200, 120, PAL[1], '#f2a33a')
    # ---------- foreground lush flora ----------
    for i in range(500):
        x = rnd(0, W); y = rnd(1010, 1080)
        if 870 < x < 1070 and y > 1000: continue
        h = rnd(10, 28)
        a(f'<path d="M{x:.0f} {y:.0f} q{rnd(-6,6):.0f} -{h/2:.0f} {rnd(-8,8):.0f} -{h:.0f}" stroke="{R.choice(["#3f8a45","#4f9d52","#66b35e","#2f7a3f"])}" stroke-width="2.4" fill="none"/>')
    with seulement_si(not neige):
        for i in range(140):
            x = rnd(0, W); y = rnd(990, 1075)
            if 880 < x < 1070: continue
            col = R.choice(["#f2a65a", "#f7d154", "#e86f7a", "#ffffff", "#b58fe0", "#5fa8e8"])
            r = rnd(3, 6)
            for k in range(5):
                t = math.radians(k * 72)
                a(f'<circle cx="{x+math.cos(t)*r:.1f}" cy="{y+math.sin(t)*r:.1f}" r="{r*0.7:.1f}" fill="{col}"/>')
            a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*0.5:.1f}" fill="#f7c531"/>')
    # ferns / big leaves in corners
    for k in range(14):
        leaf(rnd(0, 120), rnd(1000, 1080), rnd(80, 140), rnd(-80, -20), R.choice(["#3f8a45", "#4f9d52", "#2f7a3f"]))
        leaf(rnd(1800, 1920), rnd(1000, 1080), rnd(80, 140), rnd(-160, -100), R.choice(["#3f8a45", "#4f9d52", "#2f7a3f"]))
    # butterflies & birds
    with seulement_si(beau and not nuit):
        for bx, by, col in [(760, 800, '#f2a65a'), (1180, 860, '#5fa8e8'), (330, 780, '#f7d154')]:
            a(f'<ellipse cx="{bx-5}" cy="{by}" rx="6" ry="4" fill="{col}" transform="rotate(-30 {bx-5} {by})"/><ellipse cx="{bx+5}" cy="{by}" rx="6" ry="4" fill="{col}" transform="rotate(30 {bx+5} {by})"/><line x1="{bx}" y1="{by-4}" x2="{bx}" y2="{by+4}" stroke="#333" stroke-width="1.5"/>')
    with seulement_si(beau and not nuit):
        for bx, by in [(980, 300), (1010, 315), (1045, 292), (640, 280)]:
            a(f'<path d="M{bx} {by} q9 -9 18 0 q9 -9 18 0" stroke="#3d4d55" stroke-width="2.2" fill="none"/>')


# ---------------------------------------------------------------- composition

def generer(meteo, nuit, largeur=W, hauteur=H):
    out.clear()
    R.seed(42)
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{largeur}" height="{hauteur}" '
      f'viewBox="{" ".join(map(str, VB))}" preserveAspectRatio="xMidYMid slice">')
    a(f'''<defs>
{teinter(DEFS, meteo, nuit)}
<radialGradient id="sun" cx="0.5" cy="0.5" r="0.5">
 <stop offset="0" stop-color="#fffdf0"/><stop offset="0.25" stop-color="#fff6c8" stop-opacity="0.8"/><stop offset="1" stop-color="#fff2b0" stop-opacity="0"/>
</radialGradient>
<filter id="soft"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="haze"><feGaussianBlur stdDeviation="1.2"/></filter>
<filter id="brume" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="18"/></filter>
</defs>''')
    ciel(meteo, nuit)
    n = len(out)
    decor(meteo, nuit)
    out[n:] = [teinter(ligne, meteo, nuit) for ligne in out[n:]]

    if meteo == "pluie":
        pluie(420, 0.2, nuit)
    elif meteo == "orage":
        pluie(750, 0.45, nuit)
    elif meteo == "neige":
        flocons(520)
    elif meteo == "brouillard":
        voile(0.18, nuit)
        bancs_de_brume(nuit)
    a('</svg>')
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("sortie", nargs="?", default=str(Path.home() / "Images/solarpunk-weather"))
    p.add_argument("--largeur", type=int, default=W)
    p.add_argument("--hauteur", type=int, default=H)
    args = p.parse_args()
    sortie = Path(args.sortie).expanduser()
    sortie.mkdir(parents=True, exist_ok=True)

    for meteo in METEOS:
        for nuit in (False, True):
            svg = generer(meteo, nuit, args.largeur, args.hauteur)
            nom = f"{meteo}-{'nuit' if nuit else 'jour'}.svg"
            (sortie / nom).write_text(svg, encoding="utf-8")

            if meteo == "soleil" and not nuit:
                (sortie / "defaut.svg").write_text(svg, encoding="utf-8")
            print(sortie / nom)


if __name__ == "__main__":
    main()
