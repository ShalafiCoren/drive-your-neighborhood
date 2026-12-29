# -*- coding: utf-8 -*-
"""Una red pequeña que mira la foto y dice dónde hay un árbol, lo ancho que es y si es pino, palmera u otra cosa. Aprende del centro, que está hecho con más cuidado.

Va con un Python que tenga torch y torchvision (requirements.txt); menos de 2 GB de tarjeta.
Uso: python -I arboles_red.py entrena [pasos] [sin=0..4]     guarda red.pt (con `sin`, deja fuera una de cada cinco teselas y dice cómo acierta en ellas)
     python -I arboles_red.py mira [corte modelo e_n …]       todos los km que haya, o solo esos: red_<e>_<n>.json = [[x, y, R, seguro, p_pino, p_palmera, p_cipres]…] en metros locales de la foto"""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import sys
import time
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
import ctypes
ctypes.windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(ctypes.windll.kernel32.GetCurrentProcess()), 0x4000)
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision.io import ImageReadMode, decode_jpeg
torch.set_num_threads(3)

BAJADO = _RAIZ + "/bajado"
SITIO = os.path.join(BAJADO, "limpio", "arboles_corona")
FOTOS = os.path.join(BAJADO, "pnoa1000")
E0, N0 = 693000, 4188000
r = .25                                    # metros por píxel de lo que mira; lo que dice, al doble
CLASES = ["otro", "pino", "palmera", "cipres"]
dev = "cuda" if torch.cuda.is_available() else "cpu"


class Red(nn.Module):
    def __init__(s, c=(24, 48, 96, 144)):
        super().__init__()
        b = lambda a, d, k=1: nn.Sequential(nn.Conv2d(a, d, 3, padding=k, dilation=k, bias=False), nn.BatchNorm2d(d), nn.SiLU(), nn.Conv2d(d, d, 3, padding=k, dilation=k, bias=False), nn.BatchNorm2d(d), nn.SiLU())
        s.e1, s.e2, s.e3, s.e4 = b(3, c[0]), b(c[0], c[1]), b(c[1], c[2]), b(c[2], c[3], 2)
        s.u3, s.d3 = nn.Conv2d(c[3], c[2], 1), b(2 * c[2], c[2])
        s.u2, s.d2 = nn.Conv2d(c[2], c[1], 1), b(2 * c[1], 64)
        s.calor, s.radio, s.clase = nn.Conv2d(64, 1, 1), nn.Conv2d(64, 1, 1), nn.Conv2d(64, len(CLASES), 1)
        s.calor.bias.data.fill_(-4.)

    def forward(s, x):
        p = nn.functional.max_pool2d
        a = s.e1(x)
        b = s.e2(p(a, 2))
        c = s.e3(p(b, 2))
        d = s.e4(p(c, 2))
        up = lambda q: F.interpolate(q, scale_factor=2, mode="bilinear", align_corners=False)
        c = s.d3(torch.cat([s.u3(up(d)), c], 1))
        b = s.d2(torch.cat([s.u2(up(c)), b], 1))
        return s.calor(b)[:, 0], s.radio(b)[:, 0], s.clase(b)


def km(e, n):
    """Un km a 0,25 m por píxel, fila 0 = norte -> uint8 [3, 4000, 4000] en la tarjeta (48 MB), o None."""
    f = os.path.join(FOTOS, "%d_%d.jpg" % (e, n))
    if not os.path.exists(f):
        return None
    b = torch.from_numpy(np.fromfile(f, np.uint8))
    try:
        q = decode_jpeg(b, mode=ImageReadMode.RGB, device=dev)
    except (RuntimeError, ValueError):                                                      # si la tarjeta no sabe con esta foto
        q = decode_jpeg(b, mode=ImageReadMode.RGB).to(dev)
    s = torch.empty((3, 4000, 4000), dtype=torch.uint8, device=dev)
    for z in range(3):                                                                    # canal a canal, que entera a decimales son 600 MB
        s[z] = F.interpolate(q[z][None, None].half() if dev == "cuda" else q[z][None, None].float(), size=(4000, 4000), mode="bilinear", align_corners=False).round().clamp(0, 255).byte()[0, 0]
    return s


def norma(x):
    return (x.float() / 255 - .45) / .2


def ejemplos():
    """Todo lo que hay para aprender: el centro y lo mirado en la corona (red_mirado.json: mismas claves)."""
    d = json.load(open(os.path.join(SITIO, "red_etiquetas.json"), encoding="utf-8"))
    L = [d]
    f = os.path.join(SITIO, "red_mirado.json")
    if os.path.exists(f):
        L.append(json.load(open(f, encoding="utf-8")))
    return L


def entrena(pasos, sin):
    D = ejemplos()
    K = {}

    def foto(e, n):
        if (e, n) not in K:
            while len(K) >= 6:
                K.pop(next(iter(K)))
            K[e, n] = km(e, n)
        return K[e, n]
    cajas = [(tuple(z), k) for k, d in enumerate(D) for z in d["cajas"]]
    prueba = [z for q, z in enumerate(cajas) if sin >= 0 and z[1] == 0 and q % 5 == sin]
    cajas = [z for z in cajas if z not in prueba]
    cajas.sort(key=lambda z: (z[0][0] // 1000, z[0][1] // 1000))
    A = [np.array([[a[0], a[1], a[2], CLASES.index(a[4])] for a in d["arboles"]] or np.zeros((0, 4))) for d in D]
    NO = [np.array(d["no"] or np.zeros((0, 2)), float).reshape(-1, 2) for d in D]
    DU = [np.array(d["duda"] or np.zeros((0, 3)), float).reshape(-1, 3) for d in D]
    rng = np.random.default_rng(3)
    # cada caja con 40 m de margen, ya en la tarjeta: la foto a 0,25 m, lo que cuenta cada sitio a 0,5 m, y sus árboles
    M, C = 40, []
    for z, k in cajas:
        n, m = int((z[3] - z[1] + 2 * M) / r), int((z[2] - z[0] + 2 * M) / r)
        im = trozo(foto, z[0] - M, z[3] + M, n, m).to(dev)
        X = z[0] - M + (np.arange(m // 2) + .5) * 2 * r
        Y = z[3] + M - (np.arange(n // 2) + .5) * 2 * r
        W = np.zeros((n // 2, m // 2), np.float32)
        for z2, k2 in cajas:
            if k2 == k:
                W[np.ix_((Y >= z2[1]) & (Y < z2[3]), (X >= z2[0]) & (X < z2[2]))] = 1.
        for P, peso in ((DU[k], .6), (NO[k], 2.5)):
            for x, y in P[:, :2]:
                i, j = int((z[3] + M - y) / (2 * r)), int((x - z[0] + M) / (2 * r))
                if 3 <= i < W.shape[0] - 3 and 3 <= j < W.shape[1] - 3:
                    q = W[i - 2:i + 3, j - 2:j + 3]
                    q[q > 0] = peso
        a = A[k]
        d = (a[:, 0] > z[0] - M) & (a[:, 0] < z[2] + M) & (a[:, 1] > z[1] - M) & (a[:, 1] < z[3] + M)
        a = a[d]
        no = NO[k]
        no = no[(no[:, 0] > z[0]) & (no[:, 0] < z[2]) & (no[:, 1] > z[1]) & (no[:, 1] < z[3])]
        C.append(dict(im=im, W=torch.from_numpy(W).to(dev), a=torch.from_numpy(a.astype(np.float32)).to(dev), z=z, no=no,
                      raras=a[(a[:, 3] >= 2) & (a[:, 0] > z[0]) & (a[:, 0] < z[2]) & (a[:, 1] > z[1]) & (a[:, 1] < z[3])][:, :2]))
    K.clear()
    raras = [(i, *p) for i, q in enumerate(C) for p in q["raras"]]
    noes = [(i, *p) for i, q in enumerate(C) for p in q["no"]]
    print(len(C), "cajas,", len(raras), "palmeras y cipreses,", len(noes), "noes", flush=True)
    lado = 256
    u = (torch.arange(lado, device=dev) + .5 - lado / 2) * r
    U, V_ = torch.meshgrid(u, -u, indexing="xy")
    yy, xx = torch.meshgrid(torch.arange(lado // 2, device=dev), torch.arange(lado // 2, device=dev), indexing="ij")

    def muestra():
        """Un recorte de 64 m, girado un poco, a otra escala y a veces en espejo, con su mapa de árboles."""
        q = rng.random()
        L = raras if q < .2 and raras else noes if q < .3 and noes else None
        if L:
            i, x, y = L[rng.integers(len(L))]
            x, y = x + rng.uniform(-24, 24), y + rng.uniform(-24, 24)
        else:
            i = int(rng.integers(len(C)))
            z = C[i]["z"]
            x, y = rng.uniform(z[0], z[2]), rng.uniform(z[1], z[3])
        q = C[i]
        z0 = q["z"]
        g, z = math.radians(rng.uniform(-25, 25)), math.exp(rng.uniform(-.16, .16))
        esp = -1. if rng.random() < .35 else 1.
        co, se = math.cos(g), math.sin(g)
        X, Y = x + z * (co * U * esp - se * V_), y + z * (se * U * esp + co * V_)
        n, m = q["im"].shape[1:]
        G = torch.stack([(X - (z0[0] - M)) / (m * r) * 2 - 1, ((z0[3] + M) - Y) / (n * r) * 2 - 1], -1)[None]
        # solo el trozo que hace falta, que pasar la caja entera a decimales cada vez es lento
        im = F.grid_sample(q["im"][None].half() if dev == "cuda" else q["im"][None].float(), G.to(torch.float16) if False else G.half() if dev == "cuda" else G, mode="bilinear", padding_mode="zeros", align_corners=False)[0].float()
        W = F.grid_sample(q["W"][None, None], G[:, ::2, ::2], mode="nearest", padding_mode="zeros", align_corners=False)[0, 0]
        a = q["a"]
        dx, dy = a[:, 0] - x, a[:, 1] - y
        px = ((co * dx + se * dy) / z * esp / r + lado / 2) / 2 - .5
        py = (-(-se * dx + co * dy) / z / r + lado / 2) / 2 - .5
        d = (px > -8) & (px < lado // 2 + 8) & (py > -8) & (py < lado // 2 + 8)
        px, py, a = px[d], py[d], a[d]
        H = torch.zeros_like(W)
        Rm, Cm = torch.zeros_like(W), torch.full_like(W, -1, dtype=torch.long)
        if len(a):
            R = a[:, 2] / z / (2 * r)
            s = (.28 * R).clamp_min(1.)
            H = torch.exp(-((yy[None] - py[:, None, None]) ** 2 + (xx[None] - px[:, None, None]) ** 2) / (2 * s[:, None, None] ** 2)).amax(0)
            i_, j_ = py.round().long(), px.round().long()
            for di in (-1, 1, 0):
                for dj in (-1, 1, 0):
                    a_, b_ = i_ + di, j_ + dj
                    d = (a_ >= 0) & (b_ >= 0) & (a_ < lado // 2) & (b_ < lado // 2)
                    d[d.clone()] &= W[a_[d], b_[d]] > 0
                    Rm[a_[d], b_[d]] = torch.log((R[d] * 2 * r).clamp_min(.5))
                    Cm[a_[d], b_[d]] = a[d, 3].long()
                    if di == 0 and dj == 0:
                        H[a_[d], b_[d]] = 1.
        return im, H, Rm, Cm, W

    red = Red().to(dev)
    op = torch.optim.AdamW(red.parameters(), 3e-3, weight_decay=1e-3)
    sch = torch.optim.lr_scheduler.OneCycleLR(op, 3e-3, total_steps=pasos, pct_start=.12)
    pesos = torch.tensor([1., 1., 2.5, 2.], device=dev)
    t0, med = time.time(), []
    for p in range(pasos):
        B = [muestra() for _ in range(12)]
        x, H, Rm, Cm, W = [torch.stack([b[k] for b in B]) for k in range(5)]
        x = x / 255
        g = torch.exp(torch.randn(len(B), 1, 1, 1, device=dev) * .12) * torch.exp(torch.randn(len(B), 3, 1, 1, device=dev) * .035)          # luz y color un poco distintos
        x = (x.clamp_min(1e-3) ** torch.exp(torch.randn(len(B), 1, 1, 1, device=dev) * .12) * g).clamp(0, 1)
        if p % 3 == 0:
            x = (x + torch.randn_like(x) * .012).clamp(0, 1)
        with torch.autocast(dev, torch.bfloat16):
            h, ra, cl = red((x - .45) / .2)
        h, ra, cl = h.float(), ra.float(), cl.float()
        q = torch.sigmoid(h).clamp(1e-5, 1 - 1e-5)
        pos = H >= .9999
        foco = -(pos * (1 - q) ** 2 * torch.log(q)) - (~pos) * (1 - H) ** 4 * q ** 2 * torch.log(1 - q)
        n = max(1, int((pos & (W > 0)).sum()))
        L1 = (foco * torch.where(pos, (W > 0).float(), W)).sum() / n
        m = Cm >= 0
        L2 = F.smooth_l1_loss(ra[m], Rm[m], beta=.1) if m.any() else torch.zeros((), device=dev)
        L3 = F.cross_entropy(cl.permute(0, 2, 3, 1)[m], Cm[m], weight=pesos) if m.any() else torch.zeros((), device=dev)
        op.zero_grad()
        (L1 + L2 + .4 * L3).backward()
        nn.utils.clip_grad_norm_(red.parameters(), 5.)
        op.step()
        sch.step()
        med.append([L1.item(), L2.item(), L3.item()])
        if (p + 1) % 200 == 0:
            print("%d/%d  %.0f s  sitio %.3f  radio %.3f  clase %.3f" % (p + 1, pasos, time.time() - t0, *np.mean(med[-200:], 0)), flush=True)
    red.eval()
    f = os.path.join(SITIO, "red.pt" if sin < 0 else "red_sin%d.pt" % sin)
    torch.save(red.state_dict(), f)
    print("guardada", f, "%.0f s" % (time.time() - t0), flush=True)
    if prueba:
        comprueba(red, prueba, A[0], NO[0], foto)


def mapas(red, im):
    """im: uint8 [3, n, m] -> calor, radio, clases a 0,5 m por píxel."""
    with torch.no_grad(), torch.autocast(dev, torch.bfloat16):
        h, ra, cl = red(norma(im[None].to(dev)))
    return torch.sigmoid(h.float())[0], torch.exp(ra.float())[0].clamp(.6, 9), torch.softmax(cl.float(), 1)[0]


def picos(h, ra, cl, corte):
    """Los máximos, y de dos que se pisan, el más seguro. -> [(i, j, R, p, clases)]"""
    s = F.avg_pool2d(h[None, None], 3, 1, 1)[0, 0] * .5 + h * .5
    m = (F.max_pool2d(s[None, None], 3, 1, 1)[0, 0] == s) & (h > corte)
    i, j = torch.nonzero(m, as_tuple=True)
    p, R, C = h[i, j], ra[i, j], cl[:, i, j].T
    o = torch.argsort(-p)
    i, j, p, R, C = [q[o].cpu().numpy() for q in (i, j, p, R, C)]
    if not len(i):
        return []
    from scipy.spatial import cKDTree
    P = np.stack([i, j], 1) * 2 * r
    T = cKDTree(P)
    fuera = np.zeros(len(i), bool)
    for k in range(len(i)):
        if fuera[k]:
            continue
        for q in T.query_ball_point(P[k], .62 * R[k]):
            if q > k and np.hypot(*(P[q] - P[k])) < .62 * max(R[k], R[q]):
                fuera[q] = True
    return [(int(i[k]), int(j[k]), float(R[k]), float(p[k]), C[k]) for k in range(len(i)) if not fuera[k]]


def trozo(foto, x0, y1, n, m):
    """n x m píxeles de la foto desde la esquina noroeste (x0, y1), juntando los km que haga falta."""
    im = torch.zeros((3, n, m), dtype=torch.uint8, device=dev)
    for e in range(int((x0 + E0) // 1000) * 1000, int(x0 + E0 + m * r) + 1000, 1000):
        for k in range(int((y1 + N0 - n * r) // 1000) * 1000, int(y1 + N0) + 1000, 1000):
            j0, i0 = int(round((e - E0 - x0) / r)), int(round((y1 - (k + 1000 - N0)) / r))
            a0, a1, b0, b1 = max(0, i0), min(n, i0 + 4000), max(0, j0), min(m, j0 + 4000)
            if a1 > a0 and b1 > b0:
                f = foto(e, k)
                if f is not None:
                    im[:, a0:a1, b0:b1] = f[:, a0 - i0:a1 - i0, b0 - j0:b1 - j0]
    return im


def comprueba(red, cajas, A, NO, foto):
    from scipy.spatial import cKDTree
    for corte in (.2, .3, .4, .5):
        tp = fp = fn = nope = 0
        cla = np.zeros((4, 4), int)
        dR = []
        for (x0, y0, x1, y1), _ in cajas:
            im = trozo(foto, x0 - 16, y1 + 16, 1128, 1128)
            Q = picos(*mapas(red, im), corte)
            P = np.array([(x0 - 16 + (j + .5) * 2 * r, y1 + 16 - (i + .5) * 2 * r) for i, j, *_ in Q]).reshape(-1, 2)
            d = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
            P, Q = P[d], [q for q, z in zip(Q, d) if z]
            a = A[(A[:, 0] >= x0) & (A[:, 0] < x1) & (A[:, 1] >= y0) & (A[:, 1] < y1)]
            no = NO[(NO[:, 0] >= x0) & (NO[:, 0] < x1) & (NO[:, 1] >= y0) & (NO[:, 1] < y1)]
            libre = np.ones(len(a), bool)
            for k in np.argsort([-q[3] for q in Q]):
                if len(a):
                    z = np.hypot(*(a[:, :2] - P[k]).T)
                    z[~libre] = 99
                    b = int(z.argmin())
                    if z[b] < max(1.5, .7 * a[b, 2]):
                        libre[b] = False
                        tp += 1
                        cla[int(a[b, 3]), int(np.argmax(Q[k][4]))] += 1
                        dR.append(Q[k][2] / a[b, 2])
                        continue
                fp += 1
                if len(no) and np.hypot(*(no - P[k]).T).min() < 1.5:
                    nope += 1
            fn += int(libre.sum())
        if not dR:
            continue
        print("corte %.1f: encuentra %.0f %% de los árboles y de lo que dice acierta %.0f %% (dice %d que se miraron y no lo eran) | radio x%.2f ±%.2f" % (corte, 100 * tp / max(1, tp + fn), 100 * tp / max(1, tp + fp), nope, np.median(dR), np.std(np.log(dR))))
        print("   clase (fila: la de verdad; columna: lo que dice)", CLASES, cla.tolist(), flush=True)


def mira(corte=.18, solo=None, modelo="red.pt"):
    red = Red().to(dev)
    red.load_state_dict(torch.load(os.path.join(SITIO, modelo), map_location=dev, weights_only=True))
    red.eval()
    K = {}

    def foto(e, n):
        if (e, n) not in K:
            while len(K) >= 9:
                K.pop(next(iter(K)))
            K[e, n] = km(e, n)
        return K[e, n]
    t0 = time.time()
    for e in range(689000, 698000, 1000):
        for n in range(4183000, 4192000, 1000):
            if solo and "%d_%d" % (e // 1000, n // 1000) not in solo:
                continue
            if not os.path.exists(os.path.join(FOTOS, "%d_%d.jpg" % (e, n))):
                print("sin foto", e, n)
                continue
            sale = []
            for a in range(4):                                                            # cuatro por cuatro trozos de 250 m, con 16 m de margen
                for b in range(4):
                    x0, y1 = e - E0 + a * 250, n - N0 + 250 + b * 250
                    im = trozo(foto, x0 - 16, y1 + 16, 1128, 1128)
                    if im.max() < 4:
                        continue
                    for i, j, R, p, C in picos(*mapas(red, im), corte):
                        x, y = x0 - 16 + (j + .5) * 2 * r, y1 + 16 - (i + .5) * 2 * r
                        if x0 <= x < x0 + 250 and y1 - 250 <= y < y1:
                            sale.append([round(x, 2), round(y, 2), round(R, 2), round(p, 3)] + [round(float(q), 3) for q in C[1:]])
            f = os.path.join(SITIO, "red_%d_%d.json" % (e, n))
            with open(f + ".parte", "w", encoding="utf-8") as g:
                json.dump(sale, g, separators=(",", ":"))
            os.replace(f + ".parte", f)
            print(e, n, len(sale), "%.0f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "entrena":
        entrena(int(sys.argv[2]) if len(sys.argv) > 2 else 2400, int(sys.argv[3].split("=")[1]) if len(sys.argv) > 3 else -1)
    else:
        mira(float(sys.argv[2]) if len(sys.argv) > 2 else .18, sys.argv[4:], sys.argv[3] if len(sys.argv) > 3 else "red.pt")
    if dev == "cuda":
        print("tarjeta, en el peor momento: %d MiB" % (torch.cuda.max_memory_reserved() / 2 ** 20))
