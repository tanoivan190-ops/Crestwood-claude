#!/usr/bin/env python3
"""Sac de livreur rouge : on part de la vraie texture du sac n°1 (sac a dos du jeu), on la passe en rouge
et on pose le logo scooter + LIVREUR (photo) sur le grand panneau.   Usage : python3 tools/sac_livreur.py"""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import add_clothes as ac

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'tools/clothes_src/sac_livreur.jpg'
BASE = ROOT / 'app/src/main/assets/clothes/south/7/backpack/1/1.png'
RED = np.array([205, 22, 28], float)


def texture(_im=None, _dff=None, _mat=None, size=256):
    b = Image.open(BASE).convert('RGBA'); a = np.asarray(b).astype(float)
    rgb = a[..., :3]; lum = rgb.mean(axis=2, keepdims=True) / 255
    orange = (rgb[..., 0] > 200) & (rgb[..., 1] > 90) & (rgb[..., 1] < 200) & (rgb[..., 2] < 80)
    light = (lum[..., 0] > 0.45) | orange
    out = rgb.copy()
    out[light] = (RED[None, :] * (0.55 + 0.45 * np.clip(lum[light] * 1.1, 0, 1)))
    out[orange] = RED
    res = Image.fromarray(np.dstack([out, a[..., 3]]).astype(np.uint8), 'RGBA')
    ph = Image.open(SRC).convert('RGB'); w, h = ph.size
    lg = ph.crop((int(.10 * w), int(.46 * h), int(.58 * w), int(.88 * h)))          # scooter + LIVREUR
    g = np.asarray(lg).astype(float)
    alpha = np.clip((g[..., 1] - 90) / 90, 0, 1)                                      # blanc = motif, rouge = fond
    lgi = Image.fromarray(np.dstack([np.full(g.shape[:2], 245.0), np.full(g.shape[:2], 245.0), np.full(g.shape[:2], 245.0), alpha * 255]).astype(np.uint8), 'RGBA')
    tw = int(0.34 * size); th = int(tw * lgi.size[1] / lgi.size[0])
    lgi = lgi.resize((tw, th), Image.LANCZOS)
    res.alpha_composite(lgi, (int(0.49 * size), int(0.04 * size)))
    return res


if __name__ == '__main__':
    ac.make_texture = texture
    sys.argv = ['add_clothes', '--cat', 'sacs', '--corps', 'homme', '--modele', 'backpack_22', str(SRC)] + sys.argv[1:]
    ac.main()
