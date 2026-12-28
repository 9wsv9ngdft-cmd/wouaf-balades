#!/usr/bin/env python3
"""Peint les dessins de base (dessiner.js) : coups de pinceau façon Monet, ou aquarelle au trait.
   python3 peindre.py <dossier des dessins> <dossier de sortie>   (pip install opencv-python-headless numpy)"""
import sys, os, glob
import cv2, numpy as np


def pinceaux(n=8, L=64, l=20, rng=None):
    """Empreintes de pinceau : bord irrégulier, poils visibles (alpha) et relief (épaisseur)."""
    out = []
    for _ in range(n):
        y, x = np.mgrid[0:l, 0:L].astype(np.float32)
        u, v = x / (L - 1) * 2 - 1, y / (l - 1) * 2 - 1
        poils = cv2.GaussianBlur(rng.random((l, 1)).astype(np.float32).repeat(L, 1), (1, 3), 0)
        poils += .35 * cv2.GaussianBlur(rng.random((l, L)).astype(np.float32), (15, 1), 0)
        bout = np.abs(u) ** 3 + np.abs(v) ** 2.4 + (rng.random((l, 1)) * .35).astype(np.float32) * (np.abs(u) > .55)
        a = np.clip((1.02 - bout) * 4, 0, 1) * np.clip(.55 + poils * .8, 0, 1)
        out.append((a, poils - poils.mean()))
    return out


def peindre(img, graine=1):
    rng = np.random.default_rng(graine)
    H, W = img.shape[:2]
    src = img.astype(np.float32)
    g = cv2.cvtColor(cv2.GaussianBlur(img, (0, 0), 3), cv2.COLOR_BGR2GRAY).astype(np.float32)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=5), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=5)
    # sens du pinceau : le long des contours (tenseur de structure lissé), sinon presque à plat
    jxx, jyy, jxy = (cv2.GaussianBlur(m, (0, 0), 7) for m in (gx * gx, gy * gy, gx * gy))
    ang = .5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2
    force = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2)
    dt = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    detail = cv2.GaussianBlur(np.abs(cv2.Laplacian(dt, cv2.CV_32F, ksize=3)), (0, 0), 5)
    detail = np.clip(detail / 26, 0, 1)
    toile = cv2.GaussianBlur(src, (0, 0), 9)
    relief = np.zeros((H, W), np.float32)
    br = pinceaux(rng=rng)
    # (longueur, largeur, pas, flou de lecture, seuil de détail minimum)
    for L, l, pas, flou, dmin, jit in ((70, 20, 15, 6, 0, 13), (40, 11, 9, 3, 0, 12), (22, 6, 5.5, 1.4, .10, 9), (12, 3.6, 3.4, .7, .28, 5)):
        ref = cv2.GaussianBlur(src, (0, 0), flou)
        pts = [(x + rng.uniform(-pas, pas) * .6, y + rng.uniform(-pas, pas) * .6) for y in np.arange(0, H, pas) for x in np.arange(0, W, pas)]
        rng.shuffle(pts)
        for x, y in pts:
            xi, yi = int(np.clip(x, 0, W - 1)), int(np.clip(y, 0, H - 1))
            d = detail[yi, xi]
            if d < dmin or (L > 60 and d > .5) or (L == 40 and d > .8): continue
            a = ang[yi, xi] if force[yi, xi] > 260 else .06
            a += rng.normal(0, .22 if L > 20 else .1)
            c = ref[yi, xi].copy()
            lumi = .35 + .65 * min(1, c.mean() / 120)                              # la nuit, des écarts plus discrets
            dedans = .5 if 318 < xi * 800 / W < 772 and 90 < yi * 480 / H < 408 else 1
            j = jit * (1 - .55 * d) * lumi * dedans
            c += rng.normal(0, j) + rng.normal(0, j * .75, 3)                      # touches de couleurs voisines
            if rng.random() < .10 * (1 - d) * dedans: c += lumi * np.array([26, 6, 14]) * rng.choice([-1, 1])   # une pointe de bleu / d'or
            alpha, ep = br[rng.integers(len(br))]
            k = rng.uniform(.75, 1.25)
            sx, sy = L * k / 64, l * rng.uniform(.8, 1.2) / 20
            R = int(np.hypot(L * k, l) / 2 + 3)
            x0, y0 = xi - R, yi - R
            co, si = np.cos(a), np.sin(a)
            M = np.array([[co * sx, -si * sy, R - co * sx * 32 + si * sy * 10], [si * sx, co * sy, R - si * sx * 32 - co * sy * 10]], np.float32)
            A = cv2.warpAffine(alpha, M, (2 * R, 2 * R), flags=cv2.INTER_LINEAR)
            E = cv2.warpAffine(ep, M, (2 * R, 2 * R), flags=cv2.INTER_LINEAR)
            X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + 2 * R), min(H, y0 + 2 * R)
            if X1 <= X0 or Y1 <= Y0: continue
            A = A[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * .88; E = E[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
            toile[Y0:Y1, X0:X1] = toile[Y0:Y1, X0:X1] * (1 - A[..., None]) + c * A[..., None]
            relief[Y0:Y1, X0:X1] = relief[Y0:Y1, X0:X1] * (1 - A) + (E * 2.2 + .5) * A * min(1, l / 9)
    # les petits objets restent lisibles
    m = np.clip(detail * 1.5 - .25, 0, .5)[..., None]
    toile = toile * (1 - m) + src * m
    rl = cv2.GaussianBlur(relief, (0, 0), .8)
    lum = (np.roll(rl, 1, 0) - np.roll(rl, -1, 0)) * .7 + (np.roll(rl, 1, 1) - np.roll(rl, -1, 1)) * .4
    toile += np.clip(-lum * 26, -20, 20)[..., None]
    return np.clip(toile, 0, 255).astype(np.uint8)


def aquarelle(img, graine=1):
    """Livre illustré : aplats doux qui débordent un peu, grain du papier, trait gardé."""
    rng = np.random.default_rng(graine)
    H, W = img.shape[:2]
    dep = lambda s, k: cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), s) * s * k
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    im = cv2.remap(img, xx + dep(9, 1.6), yy + dep(9, 1.6), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    lis = cv2.bilateralFilter(im, 7, 34, 5).astype(np.float32)
    lav = dep(26, 5) + dep(60, 6)
    lis = lis * (1 + np.clip(lav, -14, 14)[..., None] / 170)
    bord = cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.cvtColor(lis.clip(0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY), cv2.CV_32F, ksize=3)), (0, 0), 1.2)
    lis -= np.clip(bord * .35, 0, 16)[..., None]
    papier = dep(1.1, 3.2) + dep(2.4, 1.2)
    lis += np.clip(papier, -7, 7)[..., None]
    crm = np.array([214, 234, 246], np.float32)
    return np.clip(lis * .93 + crm * .07 * (lis.mean() / 128), 0, 255).astype(np.uint8)


if __name__ == "__main__":
    os.makedirs(sys.argv[2], exist_ok=True)
    for f in sorted(glob.glob(sys.argv[1] + "/*.png")):
        n = os.path.basename(f)[:-4]
        im = cv2.imread(f)
        im = peindre(im, 3) if n.startswith("monet") else aquarelle(im, 3)
        cv2.imwrite(f"{sys.argv[2]}/{n}.png", cv2.resize(im, (800, 480), interpolation=cv2.INTER_AREA))
        print(n, flush=True)
