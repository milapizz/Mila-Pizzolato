#!/usr/bin/env python3
"""Foto in bianco e nero provvisorie per le pagine delle parti del romanzo, ricavate dalle illustrazioni dei capitoli.

Non serve più: le pagine delle parti usano i disegni anime in immagini/romanzo/. Lanciarlo li sovrascrive.
Uso: python3 foto_bn.py   (scrive immagini/romanzo/parteN.jpg)
"""
import random
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(__file__).parent
# parte -> (illustrazione, centro orizzontale del ritaglio 3:2)
SCENE = {1: ("l1_cap01.jpg", .50),   # le codine e Biscotto
         2: ("l2_cap01.jpg", .55),   # con la dottoressa Greta
         3: ("l3_cap08.jpg", .45),   # mostra il cartellone
         4: ("l4_cap01.jpg", .40),   # i depliant delle scuole
         5: ("l5_cap08.jpg", .45)}   # la gara di robotica


def foto(src, cx, dst):
    im = Image.open(src).convert("RGB")
    W, H = im.size
    w = int(H * 3 / 2)
    x = max(0, min(W - w, int(cx * W - w / 2)))
    im = im.crop((x, 0, x + w, H)).resize((1500, 1000), Image.LANCZOS)
    g = ImageOps.grayscale(im)
    g = ImageOps.autocontrast(g, cutoff=1)
    g = ImageEnhance.Contrast(g).enhance(1.12)
    # grana della pellicola
    random.seed(7)
    noise = Image.effect_noise(g.size, 28).filter(ImageFilter.GaussianBlur(.6))
    g = Image.blend(g, noise, .07)
    # vignettatura leggera
    mask = Image.new("L", g.size, 0)
    m = Image.radial_gradient("L").resize(g.size)
    g = Image.composite(Image.new("L", g.size, 30), g, ImageOps.autocontrast(m).point(lambda v: max(0, v - 150) * 1.4))
    g.save(dst, quality=92, dpi=(300, 300))


if __name__ == "__main__":
    out = ROOT / "immagini" / "romanzo"
    out.mkdir(parents=True, exist_ok=True)
    for n, (f, cx) in SCENE.items():
        foto(ROOT / "immagini" / f, cx, out / f"parte{n}.jpg")
