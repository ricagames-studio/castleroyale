"""As quatro ilustrações do Atlas do reino, com os castelos, as árvores e as cores do Mundo (castelo.py e mapa.py).

uso: blender -b --python-exit-code 1 -P atlas.py -- ALVO ... --saida PASTA [--super 2] [--amostras 32] [--cpu]
     python3 atlas.py fechar PASTA DESTINO
ALVO: world-overview, region-detail, marker-atlas-cutout, terrain-atlas-cutout ou tudo.

Cada ilustração é uma cena só, com a câmera e a luz dos prédios: um terreno contínuo em que serra, colina, rio, mar
e estrada são campos sobre o mesmo relevo, e a mata nasce onde o campo dela manda. O desenho de cada lugar está em
MUNDO, REGIAO, CASTELOS e TERRENOS, em unidades de mapa.py (x para a direita, y para o fundo).
fechar reduz, grava o JPEG ou o PNG de 256 cores e escreve o .prompt.md.
"""
import argparse, datetime, hashlib, json, math, os, random, subprocess, sys, time
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(AQUI))
try:
    import bpy
    import castelo
    from castelo import COS_ELEV, PRADO, SEN_ELEV, Malha, Nos, capim, esc
except ImportError:
    bpy = None

NIVEL = -.35             # altura da água; o chão fica em volta de 0

# ------------------------------------------------------------------ os lugares
# rio e estrada: pontos por onde a curva passa e largura no começo e no fim. serra: pontos da crista, altura e base.
# mata e colina: elipses (x, y, raio x, raio y). lombo: colina em dorsos compridos, com este tamanho; alto: quanto da altura fica. clareira: raio sem árvore em volta do castelo, em unidades dele. castelo: (tipo, x, y). ponte: (x, y, ângulo da estrada).
MUNDO = dict(
    descricao="O reino inteiro: a serra ao norte, os rios até o mar, as matas e as estradas entre os castelos.",
    px=(1200, 800), larg=150., semente=11, passo=.27, mancha=1.7, talude=1.8, lombo=1.4, ilha=(66., 72.), predio=1.85, clareira=4.8, arvore=.62, copa=1.35, estrada=.62, neve=7.6,
    # cumeada com vãos e contrafortes que descem para o sul: em fila única a serra vira paredão
    serras=[([(-48, 27), (-39, 38), (-30, 44)], 17., 10., 4), ([(-14, 47), (-6, 48), (3, 46)], 22., 11.5, 3), ([(15, 44), (24, 40), (33, 32)], 19., 10.5, 4), ([(37, 22), (41, 12)], 11., 7., 2),
            ([(-31, 41), (-33, 32), (-38, 24)], 11., 6.5, 3), ([(-9, 45), (-10, 37), (-13, 31)], 11., 6.5, 3), ([(23, 39), (24, 31), (27, 25)], 11.5, 6.5, 3), ([(-24, 49), (-19, 52)], 9., 7., 2), ([(8, 49), (12, 50)], 8., 7., 2),
            ([(-52, -25), (-43, -33)], 8.5, 6., 3)],
    colinas=[(-30, 27, 15, 9), (8, 33, 22, 7), (50, 16, 10, 16), (-43, -33, 12, 9), (38, -44, 15, 9)],
    matas=[(-56, 4, 6, 10), (-50, -7, 6, 5), (-3, 17, 9, 9), (-11, 10, 7, 6), (9, 10, 5, 7), (46, 42, 10, 9), (40, 31, 5, 5), (54, -10, 7, 8), (58, -21, 5, 6), (47, -23, 4, 4), (-18, -31, 9, 8), (-9, -40, 9, 8), (-20, -44, 5, 5), (18, -58, 9, 6), (29, -53, 6, 5), (-36, 58, 10, 6), (-20, 62, 9, 5), (24, 21, 5, 6), (-44, -5, 3, 3), (-24, 24, 3, 4)],
    rios=[([(-20, 40), (-23, 30), (-18, 20), (-24, 8), (-31, -2), (-28, -13), (-36, -20), (-52, -14), (-80, -18)], .5, 2.6),
          ([(17, 36), (13, 25), (17, 14), (12, 2), (15, -10), (6, -22), (9, -38), (2, -52), (6, -90)], .5, 3.4),
          ([(37, 17), (32, 10), (23, 9), (13.6, 5)], .4, 1.2)],
    estradas=[[(-40, 7.5), (-31, 11.5), (-20.2, 14), (-10, 4), (0, -3)], [(0, -3), (13.4, -5), (24, -9), (33, -6)], [(33, -6), (37, -20), (31, -32)],
              [(0, -3), (-6, -14), (-26, -20), (-29, -36), (-31, -45)], [(0, -3), (3, 12), (0, 27), (3, 33)], [(31, -32), (20, -36), (8.6, -34), (-3, -39), (-12, -48), (-31, -47)],
              [(33, -6), (40, 6), (51, 27)]],
    castelos=[("player", 0, -3), ("ally", -40, 7.5), ("ally", 33, -6), ("other", 31, -33), ("other", -31, -46), ("other", 52, 27), ("other", 3, 31)],
    soltas=420, pedras=60, tufos=0)

REGIAO = dict(
    descricao="Uma região de perto: o rio desce da serra e passa sob a estrada que liga os três castelos.",
    px=(1200, 1200), larg=74., semente=5, passo=.24, predio=1.72, arvore=1., copa=2., estrada=1.25, neve=8.8,
    serras=[([(-46, 20), (-37, 29), (-25, 35), (-14, 40)], 21., 13., 5), ([(6, 43), (17, 38), (29, 36), (44, 29)], 17., 12.5, 6)],
    colinas=[(-17, 20, 10, 6), (35, 17, 7, 8), (34, -55, 13, 10)],
    matas=[(-33, 2, 10, 10), (30, -6, 11, 8), (-24, -50, 19, 15), (4, 28, 5, 5), (37, -20, 6, 7)],
    rios=[([(-8, 66), (-4, 52), (-6, 40), (-1, 30), (-5, 18), (2, 7), (2, -6), (-4, -18), (2, -31), (13, -42), (11, -56), (18, -90)], .5, 3.5)],
    estradas=[[(-22, -17), (-12, -11.5), (1.8, -9), (11, -10), (16, -16), (17, -28), (16.5, -34)], [(11, -10), (10, -2), (12, 6), (15, 11)], [(-60, -24), (-36, -25), (-27, -21), (-22, -17)],
              [(16.5, -34), (24, -38), (60, -36)]],
    castelos=[("player", -19, -11), ("ally", 19, 15), ("other", 20, -30)],
    soltas=120, pedras=40, tufos=900)

CASTELOS = dict(
    descricao="Os três castelos do mapa num mesmo campo: o seu, de telhado azul; o de aliado, com duas torres altas de telhado verde; o de outro governador, vermelho, com uma torre quadrada.",
    px=(1200, 560), larg=54., centro=1.7, semente=8, passo=.2, predio=1.72, arvore=1., copa=2., estrada=1.15, neve=99,
    borda=[(0, 1.5, 25.5, 18.)], estradas=[[(-19.8, -2.7), (-19, -6), (-14.5, -10), (-6, -12.6), (4, -12.6), (10.5, -9.8), (12.6, -6), (12, -2.7)], [(-6, -12.6), (-4, -10.5), (-3.4, -7)]],
    castelos=[("ally", -16, .8), ("player", 0, -1.5), ("other", 16, .8)],
    matas=[(-7.5, 14, 6, 4), (9, 14.5, 7, 3.5)], soltas=14, pedras=12, tufos=420)

_X, _Y = 19., 27.
TERRENOS = dict(
    descricao="Os seis terrenos do Mundo: planície, mata e colinas; montanhas, rio e estrada.",
    px=(1200, 760), lascas=160, talude=1.9, alto=.8, larg=57., centro=1.1, semente=21, passo=.16, predio=1.7, arvore=.95, copa=1.75, estrada=1.5, neve=6.2,
    borda=[(x, y, 8.6, 10.6) for y in (_Y / 2, -_Y / 2) for x in (-_X, 0, _X)],
    matas=[(0, _Y / 2, 9.5, 11.5)], colinas=[(_X, _Y / 2, 8.2, 9.6)],
    serras=[([(-_X - 3.4, -_Y / 2 - .5), (-_X, -_Y / 2 + 3), (-_X + 3.2, -_Y / 2 + .5)], 11.5, 6.4, 5)],
    rios=[([(6, -_Y / 2 + 14), (3.2, -_Y / 2 + 6), (.4, -_Y / 2), (-.6, -_Y / 2 - 6), (-4.5, -_Y / 2 - 14)], 1.7, 2.6)],
    estradas=[[(_X - 5, -_Y / 2 + 14), (_X - 3.4, -_Y / 2 + 7), (_X + .6, -_Y / 2), (_X + 1.2, -_Y / 2 - 6), (_X + 5, -_Y / 2 - 14)]],
    castelos=[], soltas=76, pedras=70, tufos=700)

CENAS = {"world-overview": MUNDO, "region-detail": REGIAO, "marker-atlas-cutout": CASTELOS, "terrain-atlas-cutout": TERRENOS}


# ------------------------------------------------------------------ campos
def suave(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ruido(x, y, semente):
    """Ruído de gradiente, perto de -0,7 a 0,7."""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - xi, y - yi
    u, v = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)

    def canto(i, j):
        h = ((xi + i) * 374761393 ^ (yi + j) * 668265263 ^ semente * 1274126177) & 0xffffffff
        h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff
        a = (h ^ (h >> 16)) * (2 * math.pi / 4294967296)
        return np.cos(a) * (fx - i) + np.sin(a) * (fy - j)
    return (canto(0, 0) * (1 - u) + canto(1, 0) * u) * (1 - v) + (canto(0, 1) * (1 - u) + canto(1, 1) * u) * v


def fractal(x, y, semente, oitavas=5, ganho=.5):
    return sum(ganho ** i * ruido(x * 2. ** i, y * 2. ** i, semente + i) for i in range(oitavas))


def arestas(x, y, semente, oitavas=6):
    """Ruído de cristas, de 0 a 1."""
    s, peso, total = 0, 1., 0
    for i in range(oitavas):
        n = (1 - np.abs(ruido(x * 2.1 ** i, y * 2.1 ** i, semente + i)) * 1.9).clip(0, 1) ** 2
        s, total = s + n * peso * .5 ** i, total + .5 ** i
        peso = (n * 1.5).clip(0, 1)
    return s / total


def curva(pontos, passo=.4):
    """Catmull-Rom pelos pontos, em passos iguais."""
    P = np.array([pontos[0], *pontos, pontos[-1]], float)
    c = []
    for a, b, d, e in zip(P, P[1:], P[2:], P[3:]):
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]
        c.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t ** 2 + (3 * b - a - 3 * d + e) * t ** 3))
    c = np.vstack([*c, P[-1:]])
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    q = np.linspace(0, s[-1], max(2, int(s[-1] / passo)))
    return np.stack([np.interp(q, s, c[:, 0]), np.interp(q, s, c[:, 1])], 1)


def distancia(x, y, c):
    """Distância de cada ponto à curva e em que parte dela (0 a 1) está o ponto mais próximo."""
    f = x.ravel(), y.ravel()
    d, k = np.empty(x.size), np.empty(x.size)
    for i in range(0, x.size, 20000):
        q = (f[0][i:i + 20000, None] - c[:, 0]) ** 2 + (f[1][i:i + 20000, None] - c[:, 1]) ** 2
        j = q.argmin(1)
        d[i:i + 20000], k[i:i + 20000] = np.sqrt(q[np.arange(len(j)), j]), j / (len(c) - 1)
    return d.reshape(x.shape), k.reshape(x.shape)


def chuva(Z, dx, forca, difusao, voltas=20, talude=2.3):
    """A erosão de mapa._erodir numa malha de qualquer forma, com forca e difusao por ponto.

    talude é a maior inclinação que a rocha aguenta: acima dela o cume desaba, e a agulha vira pico. Devolve as alturas e a água, de 0 a 1."""
    h, w = Z.shape
    viz = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    ids = np.arange(h * w).reshape(h, w)
    G = np.pad(ids, 1, mode="edge")
    vizinho = np.stack([G[1 + a:h + 1 + a, 1 + b:w + 1 + b] for a, b in viz])
    media = lambda P: P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]
    for _ in range(voltas):
        P = np.pad(Z, 1, mode="edge")
        quedas = np.stack([(Z - P[1 + a:h + 1 + a, 1 + b:w + 1 + b]) / math.hypot(a, b) for a, b in viz])
        k = quedas.argmax(0)[None]
        alvo = np.where(np.take_along_axis(quedas, k, 0)[0] > 1e-6, np.take_along_axis(vizinho, k, 0)[0], ids).ravel().tolist()
        ordem = Z.ravel().argsort().tolist()
        A = [dx * dx] * (h * w)
        for i in reversed(ordem):
            if alvo[i] != i:
                A[alvo[i]] += A[i]
        area = np.array(A)
        F, z = (forca.ravel() * area ** .45 / dx).tolist(), Z.ravel().tolist()
        for i in ordem:
            if alvo[i] != i:
                z[i] = (z[i] + F[i] * z[alvo[i]]) / (1 + F[i])
        Z = np.array(z).reshape(h, w)
        Z = Z + difusao * (media(np.pad(Z, 1, mode="edge")) - 4 * Z)
        for _ in range(6):
            P = np.pad(Z, 1, mode="edge")
            Z = np.minimum(Z, np.min([P[1 + a:h + 1 + a, 1 + b:w + 1 + b] + talude * dx * math.hypot(a, b) for a, b in viz], 0))
    agua = np.clip((np.log10(area) + 1.5) / 2.6, 0, 1).reshape(h, w)
    return Z, (media(np.pad(agua, 1, mode="edge")) + 2 * agua) / 6


class Lugar:
    """Relevo e campos de uma cena, calculados de uma vez para qualquer conjunto de pontos.

    Serra e colina saem de uma malha gasta pela chuva, feita uma vez por cena e guardada em GASTOS."""
    GASTOS = {}

    def __init__(self, c):
        self.c, self.s = c, c["semente"]
        R = random.Random(self.s)
        self.rios = [(curva(p), a, b) for p, a, b in c.get("rios", ())]
        self.estradas = [curva(p) for p in c.get("estradas", ())]
        self.picos = []
        for p, altura, base, n in c.get("serras", ()):
            q = curva(p)
            for i in range(n):
                t = (i + R.uniform(.25, .75)) / n
                x, y = q[int(t * (len(q) - 1))]
                meio = .62 + .38 * math.sin(math.pi * t)
                a = altura * meio * R.uniform(.62, 1.)
                self.picos.append((x + R.gauss(0, base * .2), y + R.gauss(0, base * .24), a, base * (.55 + .45 * a / altura)))

        self.morros = []
        u = c["copa"] / 1.75 * c.get("lombo", 1.)
        for a, b, r, q in c.get("colinas", ()):
            for i in range(-6, 7):
                for j in range(-6, 7):
                    x, y = a + (i + .5 * (j % 2) + R.uniform(-.3, .3)) * 3.9 * u, b + (j + R.uniform(-.3, .3)) * 4.3 * u
                    if math.hypot((x - a) / r, (y - b) / q) < .8:
                        self.morros.append((x, y, R.uniform(2.2, 4.6) * u * c.get("alto", 1.), R.uniform(1.5, 2.2) * u))
        self.escala = float(np.mean([p[3] for p in self.picos])) / 6 if self.picos else u      # tamanho da serra perto da do Mundo
        chave = repr((self.picos, self.morros, c.get("passo"), c.get("talude")))
        if chave not in self.GASTOS:
            self.GASTOS[chave] = self.gastar()
        self.malha = self.GASTOS[chave]

    def bruto(self, x, y):
        """Serra e colina antes da chuva, e onde a serra está (0 a 1)."""
        s, serra, soma = self.s, np.zeros(x.shape), np.zeros(x.shape)
        if self.picos:
            e = 1 / self.escala
            dx, dy = x + 1.7 / e * fractal(x * .2 * e, y * .2 * e, s + 12, 4), y + 1.7 / e * fractal(x * .2 * e, y * .2 * e, s + 13, 4)
            crista = arestas(x * .15 * e, y * .15 * e, s + 20)
            pares = [(a, b) for i, a in enumerate(self.picos) for b in self.picos[i + 1:i + 2] if math.hypot(a[0] - b[0], a[1] - b[1]) < 1.7 * (a[3] + b[3])]
            for a, b, alt, base in self.picos:
                d = np.hypot(dx - a, dy - b)
                serra = np.maximum(serra, 1.28 * alt * np.clip(1 - d / (base * 1.22), 0, 1) ** 1.3)
                soma = np.maximum(soma, np.clip(1 - d / base, 0, 1))
            for (a, b, h0, r0), (a1, b1, h1, r1) in pares:              # a cumeada baixa entre dois picos, sem deixar o vão até o chão
                ux, uy = a1 - a, b1 - b
                t = np.clip(((dx - a) * ux + (dy - b) * uy) / (ux * ux + uy * uy + 1e-6), 0, 1)
                d, sela = np.hypot(dx - a - t * ux, dy - b - t * uy), 1 - .42 * np.sin(math.pi * t)
                q = np.clip(1 - d / ((r0 + (r1 - r0) * t) * 1.02), 0, 1)
                serra = np.maximum(serra, (h0 + (h1 - h0) * t) * sela * 1.15 * q ** 1.4)
                soma = np.maximum(soma, q * .9)
            serra = serra * (.52 + .62 * crista)
        lombo = np.zeros(x.shape)
        for a, b, alt, base in self.morros:
            dx, dy = x - a, (y - b) * .9
            if "lombo" in self.c:                                   # visto de longe, morro redondo vira moita: dorso comprido, cada um no seu rumo
                g = .5 + .9 * math.sin(a * 1.7 + b)
                dx, dy = (dx * math.cos(g) + dy * math.sin(g)) / 2.1, (dy * math.cos(g) - dx * math.sin(g)) * 1.05
            lombo = lombo + (alt * np.exp(-(dx ** 2 + dy ** 2) / (2 * base * base))) ** 3
        lombo = np.cbrt(lombo)
        lombo = lombo + .5 * fractal(x * .45, y * .45, s + 5, 4) * np.minimum(1, lombo)
        return serra, np.maximum(lombo, 0), soma

    def gastar(self):
        """Malha do relevo depois da chuva: vales, bancos de rocha e a água que passou em cada ponto."""
        if not self.picos and not self.morros:
            return None
        caixas = [(a, b, 1.35 * r) for a, b, _, r in self.picos] + [(a, b, (6.6 if "lombo" in self.c else 3.4) * r) for a, b, _, r in self.morros]
        x0, x1 = min(a - r for a, _, r in caixas), max(a + r for a, _, r in caixas)
        y0, y1 = min(b - r for _, b, r in caixas), max(b + r for _, b, r in caixas)
        dx = max(self.c.get("passo", .3), max(x1 - x0, y1 - y0) / 460)
        x, y = np.meshgrid(np.arange(x0, x1 + dx, dx), np.arange(y0, y1 + dx, dx))
        serra, lombo, soma = self.bruto(x, y)
        e, monte = self.escala, suave(soma, .02, .2)
        fina = min(1, (.06 / (dx / e)) ** 2)                 # a difusão conta células: malha larga pede menos, senão a crista vira domo
        Z, agua = chuva(np.maximum(serra, lombo) / e, dx / e, .018 + .020 * monte, (.16 - .09 * monte) * fina, talude=self.c.get("talude", 2.3))
        # bancos de rocha inclinados: parede e patamar
        t = (Z + .10 * x / e + .05 * y / e + .9 * fractal(x * .3 / e, y * .3 / e, self.s + 33, 3)) / 1.5
        r = t - np.floor(t)
        quina = arestas(x * .42 / e, y * .42 / e, self.s + 34, 5) - .45      # esporões e fendas que a chuva não abre
        Z = Z + 1.5 * monte * quina * np.clip(Z / 2.5, 0, 1)
        Z = Z + (.05 + .13 * monte) * 1.5 * (np.clip((r - .5) / .3, 0, 1) - r) * np.clip(Z - .5, 0, 1)
        return x0, y0, dx, np.maximum(Z, 0) * e, agua

    def gasto(self, x, y):
        """Altura e água da malha gasta em qualquer ponto; fora dela, zero."""
        if self.malha is None:
            return np.zeros(x.shape), np.zeros(x.shape)
        x0, y0, dx, Z, A = self.malha
        h, w = Z.shape
        u, v = (x - x0) / dx, (y - y0) / dx
        dentro = (u >= 0) & (v >= 0) & (u < w - 1) & (v < h - 1)
        u, v = np.clip(u, 0, w - 1.001), np.clip(v, 0, h - 1.001)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        le = lambda M: ((M[j, i] * (1 - u) + M[j, i + 1] * u) * (1 - v) + (M[j + 1, i] * (1 - u) + M[j + 1, i + 1] * u) * v) * dentro
        return le(Z), le(A)

    def elipses(self, lista, x, y, onda=.32):
        """Maior que 0 dentro das manchas, com contorno irregular."""
        k = 1.1 / self.c["copa"]
        n = fractal(x * .13 * k, y * .13 * k * .8, self.s + 40, 5, .62) * onda * 2.6
        return np.max([1 - np.hypot((x - a) / r, (y - b) / q) for a, b, r, q in lista], 0) + n if lista else np.full(x.shape, -1.)

    def em(self, x, y):
        c, s = self.c, self.s
        G = {}
        longe = np.full(x.shape, 1e3)
        G["rio"] = longe.copy()                                    # distância da beira do rio, negativa dentro
        for q, a, b in self.rios:
            d, t = distancia(x, y, q)
            r = a + (b - a) * t
            G["rio"] = np.minimum(G["rio"], d - r * (1 + .6 * ruido(x * .16, y * .16, s + 3) + .28 * ruido(x * .55, y * .55, s + 6)))
        G["estrada"] = np.min([longe] + [distancia(x, y, q)[0] for q in self.estradas], 0) + c["estrada"] * .3 * fractal(x * .3, y * .3, s + 7, 3)
        G["castelo"] = np.min([longe] + [np.hypot(x - a, (y - b) * .9) for _, a, b in c["castelos"]], 0) / c["predio"]
        if "ilha" in c:                                            # distância da costa, negativa no mar
            a, b = c["ilha"]
            r = (np.abs(x / a) ** 2.7 + np.abs(y / b) ** 2.7) ** (1 / 2.7)
            G["costa"] = (1 - r + .30 * fractal(x * .034, y * .034, s + 9, 5)) * min(a, b)
        else:
            G["costa"] = longe
        n = fractal(x * .09, y * .09, s + 1, 4)
        z = .35 + n * .8
        calma = suave(G["castelo"], 3.6, 6.5) * suave(G["rio"], .4, 5.) * suave(G["estrada"], c["estrada"], c["estrada"] + 3.5) * suave(G["costa"], 1., 9.)
        G["colina"] = self.elipses(c.get("colinas"), x, y)
        _, _, soma = self.bruto(x, y)
        relevo, G["agua"] = self.gasto(x, y)
        monte = suave(soma, .02, .2)
        serra = relevo * (monte * (.35 + .65 * calma) + (1 - monte) * calma)
        serra = serra + .16 * self.escala * fractal(x * 1.1 / self.escala, y * 1.1 / self.escala, s + 30, 4) * np.minimum(1, serra)
        if "borda" in c:                                            # o relevo assenta antes de o chão se desfazer
            G["borda"] = np.min([np.hypot((x - a) / r, (y - b) / q) * min(r, q) - min(r, q) for a, b, r, q in c["borda"]], 0)
            assenta = suave(-G["borda"], .2, 3.4)
            z, serra = z * assenta + .2 * (1 - assenta), serra * assenta
        G["serra"] = soma
        z = np.maximum(z, .05) * calma + .12 * (1 - calma) + serra
        beira = np.minimum(G["rio"], G["costa"] * .6)
        if "ilha" in c:                                            # costa alta em parte da volta: barranco no lugar da praia
            z = z + 1.5 * suave(ruido(x * .06, y * .06, s + 8), -.05, .2) * suave(G["costa"], .4, 1.6) * (1 - suave(G["costa"], 2.5, 10.)) * suave(G["rio"], 2., 7.)
        z = np.minimum(z, -1.5 + (z + 1.5) * suave(beira + .5 * ruido(x * .5, y * .5, s + 4), -1.6, 1.3))
        G["z"], G["beira"] = z, beira
        G["mata"] = self.elipses(c.get("matas"), x, y)
        return G


# ------------------------------------------------------------------ cena
def pintar_chao(borda, escala=1., serra=1.):
    """O chão do Mundo: a cor de cada terreno entra pelo seu campo, com a beira quebrada por ruído.

    escala alarga as manchas do chão para uma vista de longe; serra alarga as camadas da rocha com o tamanho dela (Lugar.escala).
    Os campos agua (chuva que passou no ponto) e via (1 no meio da estrada, 0 na beira) são opcionais."""
    from mapa import MATA, TERRA_BATIDA
    mat = bpy.data.materials.new("relevo_atlas")
    mat.use_nodes = True
    N = Nos(mat)
    geo = N.n("NewGeometry")
    pos = geo.outputs["Position"]
    esticar = lambda *k: N.n("Mapping", i0=pos, Scale=k).outputs[0]
    r = lambda e, d=5., v=pos: N.n("TexNoise", Vector=v, Scale=e / escala, Detail=d, Roughness=.62).outputs[0]
    pedra = lambda e, d=5.: N.n("TexNoise", Vector=pos, Scale=e / serra, Detail=d, Roughness=.62).outputs[0]
    atr = lambda nome: N.n("Attribute", {"attribute_name": nome}).outputs["Fac"]
    vezes, mais = lambda a, b: N.conta("MULTIPLY", a, b), lambda a, b: N.conta("ADD", a, b)
    solto = lambda v, ru, q: mais(v, vezes(N.conta("SUBTRACT", ru, .5), q))
    campo = lambda nome, q=.5: N.faixa(solto(atr(nome), r(1.6), q), .38, .62)
    nz = N.n("SeparateXYZ", i0=geo.outputs["Normal"]).outputs[2]
    agua = atr("agua")

    # campo: umidade em manchas largas, fios deitados pelo vento, falhas de terra
    umido, seco, terra = esc(PRADO, .92), (.150, .172, .046), (.205, .160, .085)
    c = N.mistura(N.faixa(r(.13, 4.), .38, .62), umido, seco)
    c = N.mistura(N.faixa(r(.6), .42, .68, 0, .6), c, esc(umido, .60))
    fio = N.n("TexNoise", Vector=esticar(7., 2.2, 5.), Scale=1.3 / escala, Detail=5., Roughness=.7).outputs[0]
    c = N.mistura(N.faixa(fio, .5, .72, 0, .65), c, esc(seco, 1.5))
    c = N.mistura(N.faixa(fio, .48, .3, 0, .55), c, esc(umido, .5))
    falha = vezes(N.faixa(r(.37), .60, .67), N.faixa(r(3.), .38, .56))
    c = N.mistura(vezes(falha, .8), c, N.mistura(N.faixa(r(6., 4.), .4, .65), esc(terra, .7), esc(terra, 1.25)))
    # colina: palha no dorso, verde nas valas, barranco onde é íngreme
    morro = N.mistura(N.faixa(r(.5), .36, .64), esc(PRADO, .95), (.205, .184, .072))
    morro = N.mistura(N.faixa(fio, .5, .72, 0, .5), morro, (.225, .218, .088))
    morro = N.mistura(N.faixa(agua, .40, .68, 0, .7), morro, (.066, .098, .028))
    c = N.mistura(N.faixa(solto(atr("colina"), r(.7), 1.2), .2, .95), c, morro)
    # mata: folha caída
    folha = N.n("SeparateColor", i0=N.n("TexVoronoi", Vector=pos, Scale=4.5 / escala).outputs["Color"]).outputs[0]
    chao = N.mistura(N.faixa(r(.9), .35, .65), MATA, (.082, .080, .028))
    c = N.mistura(campo("mata", .8), c, N.mistura(N.faixa(folha, .6, .85, 0, .6), chao, (.105, .076, .030)))
    # rocha em camadas, com fendas, cascalho nos sulcos e capim nos patamares
    camada = N.n("TexNoise", Vector=esticar(.13, .16, 1.9), Scale=1.25 / serra, Detail=6., Roughness=.7, Distortion=.35).outputs[0]
    fenda = N.n("TexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=esticar(1.2, 1.2, .55), Scale=.8 / serra, Randomness=1.).outputs[0]
    p = N.mistura(N.faixa(camada, .36, .62), (.098, .096, .095), (.285, .264, .232))
    p = N.mistura(N.faixa(camada, .60, .68, 0, .7), p, (.205, .155, .105))
    p = N.mistura(N.faixa(pedra(.5, 4.), .45, .7, 0, .5), p, (.180, .182, .186))
    p = N.mistura(N.faixa(pedra(3.2), .52, .72, 0, .5), p, (.076, .071, .066))
    p = N.mistura(N.faixa(fenda, .03, .0, 0, .22), p, (.050, .040, .033))
    cascalho = N.mistura(N.faixa(pedra(5.5, 3.), .4, .62), (.165, .148, .120), (.310, .280, .230))
    p = N.mistura(vezes(N.faixa(agua, .42, .66), N.faixa(nz, .40, .60)), p, cascalho)
    manso = solto(nz, pedra(1.3), .42)
    relva = N.mistura(N.faixa(r(1.1), .4, .66), (.128, .142, .046), esc(PRADO, .62))
    p = N.mistura(vezes(N.faixa(manso, .62, .82), N.faixa(atr("rocha"), 1.4, .6, .55, 1.)), p, relva)
    banco = N.mistura(N.faixa(camada, .38, .62), (.105, .092, .072), (.270, .238, .185))      # pedra que aflora na encosta da colina
    c = N.mistura(vezes(vezes(N.faixa(solto(nz, r(.8), .7), .74, .64), N.faixa(atr("colina"), .3, .8)), .9), c, banco)
    c = N.mistura(campo("rocha", .9), N.mistura(vezes(N.faixa(solto(nz, r(1.3), .3), .62, .46), .9), c, N.mistura(N.faixa(camada, .4, .62), (.150, .120, .080), (.255, .215, .155))), p)
    # neve: nos sulcos e nos patamares, nunca na parede
    neve = vezes(N.faixa(mais(solto(atr("neve"), pedra(1.2), .9), vezes(N.conta("SUBTRACT", agua, .35), .7)), .46, .62), N.faixa(manso, .30, .48))
    c = N.mistura(neve, c, (.80, .82, .85))
    # seixo e barro da margem, molhado junto da água
    v = N.n("TexVoronoi", Vector=pos, Scale=3.4 / escala, Randomness=1.)
    cel = N.n("SeparateColor", i0=v.outputs["Color"])
    seixo = vezes(N.faixa(cel.outputs[0], .42, .5), N.faixa(v.outputs[0], .36, .26))
    barro = N.mistura(N.faixa(r(1.2), .36, .64), (.170, .132, .082), (.270, .218, .140))
    barro = N.mistura(N.faixa(r(.8), .54, .68, 0, .75), barro, esc(PRADO, .8))
    barro = N.mistura(vezes(seixo, .9), barro, N.mistura(cel.outputs[1], (.12, .112, .100), (.40, .37, .32)))
    z = N.n("SeparateXYZ", i0=pos).outputs[2]
    barro = N.mistura(N.faixa(z, NIVEL + .20, NIVEL + .02, 0, .6), barro, (.070, .058, .038))
    margem = campo("areia", .9)
    c = N.mistura(margem, c, barro)
    # estrada: dois sulcos fundos, lombo de capim ralo no meio, beira comida
    via = solto(atr("via"), r(2.6), .12)
    leito = N.mistura(N.faixa(r(.9), .36, .64), TERRA_BATIDA[0], TERRA_BATIDA[1])
    leito = N.mistura(N.faixa(r(3.), .48, .68, 0, .7), leito, TERRA_BATIDA[2])
    leito = N.mistura(vezes(seixo, .45), leito, (.33, .29, .235))
    sulco = vezes(N.faixa(via, .30, .42), N.faixa(via, .72, .58))
    leito = N.mistura(vezes(sulco, .75), leito, (.108, .078, .048))
    leito = N.mistura(vezes(N.faixa(via, .78, .92), N.faixa(r(1.7), .40, .56, .1, .75)), leito, esc(PRADO, .85))
    estrada = campo("estrada", .7)
    c = N.mistura(estrada, c, leito)
    ao = N.n("AmbientOcclusion", {"samples": 6}, Distance=1.2).outputs["AO"]
    c = N.mistura(vezes(N.faixa(ao, .25, .9, .5, 0.), atr("rocha")), c, (.035, .034, .030))
    h = mais(vezes(mais(vezes(camada, 1.6), mais(vezes(N.faixa(fenda, 0., .12), .12), vezes(pedra(3.4), .7))), campo("rocha", .9)), mais(vezes(fio, .6), vezes(r(2.4), .5)))
    h = mais(h, mais(vezes(vezes(seixo, margem), .5), vezes(vezes(sulco, estrada), -1.1)))
    b = N.n("BsdfPrincipled", Base_Color=c, Roughness=.94, Normal=N.n("Bump", Strength=.7, Distance=.2, Height=h).outputs[0])
    saida = N.n("OutputMaterial", i0=b.outputs[0])
    if borda:
        sumir(mat, N, b, saida)


def pintar_agua(borda, escala=1.):
    """Água com fundo à vista na beira, verde-escura no canal e azul-escura no mar; espuma onde o mar bate na costa."""
    mat = bpy.data.materials.new("agua_atlas")
    mat.use_nodes = True
    N = Nos(mat)
    pos = N.n("NewGeometry").outputs["Position"]
    r = lambda e, d=4., v=pos: N.n("TexNoise", Vector=v, Scale=e / escala, Detail=d).outputs[0]
    mais, vezes = lambda a, b: N.conta("ADD", a, b), lambda a, b: N.conta("MULTIPLY", a, b)
    fundo = N.n("Attribute", {"attribute_name": "fundo"}).outputs["Fac"]
    onda = r(1.5, 5., N.n("Mapping", i0=pos, Scale=(.7, 2.4, 1.)).outputs[0])
    c = N.mistura(N.faixa(r(.35), .38, .64), (.028, .078, .078), (.042, .104, .100))
    c = N.mistura(N.faixa(mais(fundo, vezes(N.conta("SUBTRACT", r(.12), .5), .5)), .08, .95), c, (.014, .058, .080))
    raso = N.mistura(N.faixa(r(2.4), .4, .62), (.110, .108, .062), (.160, .150, .092))
    c = N.mistura(N.faixa(mais(fundo, vezes(N.conta("SUBTRACT", r(1.1), .5), .03)), .0, .036, .85, 0.), c, raso)
    c = N.mistura(N.faixa(onda, .60, .76, 0, .18), c, (.130, .190, .195))
    espuma = vezes(N.n("Attribute", {"attribute_name": "espuma"}).outputs["Fac"], N.faixa(r(1.4, 6.), .48, .64, 0, .8))
    c = N.mistura(espuma, c, (.62, .66, .64))
    b = N.n("BsdfPrincipled", Base_Color=c, Roughness=.24, Normal=N.n("Bump", Strength=.35, Distance=.12, Height=onda).outputs[0])
    saida = N.n("OutputMaterial", i0=b.outputs[0])
    if borda:
        sumir(mat, N, b, saida)


def sumir(mat, N, luz, saida):
    """O chão se desfaz na borda, como as manchas do mapa."""
    pos = N.n("NewGeometry").outputs["Position"]
    d = N.n("Attribute", {"attribute_name": "borda"}).outputs["Fac"]
    for e, f in ((.5, .9), (2.6, .55), (9., .35)):
        d = N.conta("ADD", d, N.conta("MULTIPLY", N.conta("SUBTRACT", N.n("TexNoise", Vector=pos, Scale=e, Detail=2.).outputs[0], .5), f * 2))
    mix = N.n("MixShader", i0=N.faixa(d, -.35, .1))
    mat.node_tree.links.new(luz.outputs[0], mix.inputs[1])
    mat.node_tree.links.new(N.n("BsdfTransparent").outputs[0], mix.inputs[2])
    mat.node_tree.links.new(mix.outputs[0], saida.inputs[0])


def grade(nome, mat, x, y, z, campos):
    h, w = x.shape
    i = np.arange(h * w).reshape(h, w)
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(nome)
    me.from_pydata(np.stack([x, y, z], -1).reshape(-1, 3).tolist(), [], f.tolist())
    for k, v in campos.items():
        me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32).ravel())
    me.materials.append(bpy.data.materials[mat])
    me.shade_smooth()
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    return ob


class Carimbo:
    """Um modelo de Malha numa malha só do Blender, repetida como instância."""

    def __init__(self, m, nome):
        me = bpy.data.meshes.new(nome)
        V, F, U, T, K = [], [], [], [], []
        for k, (mat, (v, f, u, t)) in enumerate(m.g.items()):
            b = len(V)
            V += v
            F += [tuple(b + i for i in q) for q in f]
            U += u
            T += t
            K += [k] * len(f)
            me.materials.append(castelo.material(mat))
        me.from_pydata(V, [], F)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(U, np.float32).ravel())
        me.attributes.new("tom", "FLOAT", "FACE").data.foreach_set("value", np.array(T, np.float32))
        me.polygons.foreach_set("material_index", np.array(K, np.int32))
        self.me = me

    def em(self, x, y, z, rot=0., escala=1.):
        ob = bpy.data.objects.new(self.me.name, self.me)
        ob.location, ob.rotation_euler.z = (x, y, z), math.radians(rot)
        ob.scale = escala if isinstance(escala, tuple) else (escala,) * 3
        bpy.context.collection.objects.link(ob)


def um(faz, semente, nome):
    m = Malha(semente)
    faz(m)
    return Carimbo(m, nome)


def flora():
    """As árvores do Mundo, uma malha por idade e folhagem: pinheiros, copas largas, moitas e troncos secos.

    Cada lista tem Carimbo com o raio da copa em .raio."""
    import mapa

    def faz(nome, semente, raio, f):
        k = um(f, semente, nome)
        k.raio = raio
        return k
    pinhos = [faz(f"pinho{i}", 50 + i, q, lambda m: mapa.conifera(m, 0, 0, h, q, mat)) for i, (h, q, mat) in enumerate(
        ((3.3, .95, "mapa_pinho"), (4.3, 1.1, "mapa_pinho_claro"), (5.2, 1.25, "mapa_pinho"), (3.8, 1.2, "mapa_pinho_azul"), (4.8, 1.05, "mapa_pinho_claro"), (2.5, .8, "mapa_pinho_azul")))]
    copas = [faz(f"copa{i}", 60 + i, q, lambda m: mapa.folhosa(m, 0, 0, h, q, mat)) for i, (h, q, mat) in enumerate(
        ((3.5, 1.65, "mapa_copa_oliva"), (2.8, 1.2, "mapa_copa_verde"), (3.2, 1.4, "mapa_copa_verde"), (2.4, 1.05, "mapa_copa_clara"), (3.7, 1.5, "mapa_copa_salgueiro"),
         (2.1, .85, "mapa_copa_oliva"), (2.9, 1.3, "mapa_copa_dourada"), (3., 1.15, "mapa_copa_salgueiro")))]
    moitas = [faz(f"moita{i}", 70 + i, .5, lambda m: mapa.arbusto(m, 0, 0, q)) for i, q in enumerate((.42, .5, .36, .55))]
    secos = [faz(f"seco{i}", 76 + i, .6, lambda m: mapa.tronco_seco(m, 0, 0, q)) for i, q in enumerate((3., 3.7))]
    return pinhos, copas, moitas, secos


def semear(S, caixas, classes, aceita, aperto=.62):
    """Pontos sem encostar um no outro, dos raios maiores aos menores: é o que dá à mata idades e vãos desiguais.

    caixas = (x, y, meia largura, meia altura); classes = (raio, tentativas por raio ao quadrado); aceita recebe os pontos e diz quais servem.
    Devolve x, y e raio de cada um."""
    lado, casas, feitos = 2 * classes[0][0], {}, []
    for raio, vezes in classes:
        P = [S.uniform((a - r, b - q), (a + r, b + q), (int(4 * r * q * vezes / raio ** 2), 2)) for a, b, r, q in caixas]
        P = np.vstack(P) if P else np.zeros((0, 2))
        P = P[aceita(P[:, 0], P[:, 1])]
        for x, y in P.tolist():
            q = raio * S.uniform(.86, 1.14)
            i, j = int(x // lado), int(y // lado)
            if all(math.hypot(x - a, (y - b) * .85) > (q + c) * aperto for u in (i - 1, i, i + 1) for v in (j - 1, j, j + 1) for a, b, c in casas.get((u, v), ())):
                casas.setdefault((i, j), []).append((x, y, q))
                feitos.append((x, y, q))
    return feitos


def campos_de(c, L, G, x, y):
    """Os campos que pintar_chao lê, de um L.em(x, y)."""
    e, largo = c["estrada"], .5 + fractal(x * .07, y * .07, L.s + 44, 3) * 1.5
    seco = suave(G["rio"], -.2, .3)
    return {"colina": suave(G["colina"], -.06, .14), "mata": suave(G["mata"], -.08, .1), "rocha": suave(G["serra"], .05, .24), "agua": G["agua"],
            "neve": suave(G["z"] + 3.6 * L.escala * fractal(x * .75 / L.escala, y * .75 / L.escala, L.s + 45, 4), c["neve"] - 1.6 * L.escala, c["neve"] + 1.8 * L.escala) * suave(G["serra"], .1, .3), "areia": 1 - suave(G["beira"], .2, .9 + 1.5 * np.clip(largo, .1, 1.2)),
            "estrada": (1 - suave(G["estrada"], e * .75, e * 1.25)) * seco, "via": np.clip(1 - G["estrada"] / e, 0, 1) * seco}


def montar(c, super_, amostras, cpu):
    """Monta a cena e devolve a configuração de render."""
    import mapa
    if not castelo.ORIGEM:
        castelo.carregar_modulos()
    w, h = c["px"]
    alt = c["larg"] * h / w
    sc = castelo.cena(w * super_, h * super_, c["larg"], c.get("centro", 0.), amostras, cpu)
    sc.render.film_transparent = "borda" in c
    L = Lugar(c)
    meio = c["larg"] / 2 + 4
    y0, y1 = (-alt / 2 + c.get("centro", 0)) / SEN_ELEV - 14, (alt / 2 + c.get("centro", 0)) / SEN_ELEV + 4
    x, y = np.meshgrid(np.arange(-meio, meio, c["passo"]), np.arange(y0, y1, c["passo"] * 1.15))
    G = L.em(x, y)
    pintar_chao("borda" in c, c.get("mancha", 1.), L.escala)
    pintar_agua("borda" in c, c.get("mancha", 1.))
    z, borda = G["z"], {"borda": G["borda"]} if "borda" in c else {}
    e = c["estrada"]
    campos = {**campos_de(c, L, G, x, y), **borda}
    if borda:
        campos["borda"] = G["borda"] + 1.6 * suave(-G["rio"], -.9, .3)
    grade("chao", "relevo_atlas", x, y, z, campos)
    if c.get("rios") or "ilha" in c:
        fundo = 1 - suave(G["costa"], -11, -.5) if "ilha" in c else np.zeros(x.shape)
        espuma = suave(-G["costa"], -.4, .5) * (1 - suave(-G["costa"], .7, 2.4)) * suave(G["rio"], 1., 4.) if "ilha" in c else np.zeros(x.shape)
        if borda:                                      # nos recortes, água só no leito, e o leito some antes dela
            borda = {"borda": np.maximum(borda["borda"], (G["rio"] - 1.4) * 2)}
        grade("agua", "agua_atlas", x, y, np.full(x.shape, NIVEL), {"fundo": fundo + .05 * suave(-G["beira"], .1, 1.5), "espuma": espuma, **borda})
    R = random.Random(c["semente"])

    # castelos: na escala do mapa, sobre o chão aplainado
    feitos = {}
    for tipo, a, b in c["castelos"]:
        if tipo not in feitos:
            feitos[tipo] = Carimbo(mapa.PECAS[f"map_castle_{tipo}"]["modelo"](), tipo)
        feitos[tipo].em(a, b, .16, -45, c["predio"])

    # pontes onde a estrada corta o rio
    vaos = pontes(c, L, mapa)

    # mata: das árvores velhas às novas, pinheiro perto da serra e em manchas, copa larga no resto; na beira, mais baixa e rala
    k = c["arvore"]
    pinhos, copas, moitas, secos = flora()
    S = np.random.default_rng(c["semente"])
    fora = lambda a, b: np.min([np.full(a.shape, 99.)] + [np.hypot(a - i, b - j) for i, j in vaos], 0) > 5.5 * e
    livre = lambda g: (g["beira"] > .9) & (g["estrada"] > e + .9 * k) & (g["castelo"] > c.get("clareira", 4.1)) & (g["z"] > -.1) & (g.get("borda", np.full(g["z"].shape, -9.)) < -1.2)

    def cabe(a, b):
        g = L.em(a, b)
        mata = (g["mata"] > .07 * S.random(a.shape) ** 2) & (g["serra"] < .3) & (ruido(a * .28 / k, b * .28 / k, c["semente"] + 61) > -.42)
        encosta = (g["serra"] > .03) & (g["serra"] < .40) & (ruido(a * .22 / L.escala, b * .22 / L.escala, c["semente"] + 62) > .10)
        if "borda" in c and L.picos:                              # no recorte, pinheiro atrás da serra espeta por cima do pico
            encosta &= b < max(p[1] for p in L.picos) + .5
        return livre(g) & fora(a, b) & (mata | encosta)
    caixas = [(a, b, r * 1.5, q * 1.5) for a, b, r, q in c.get("matas", ())] + [(a, b, r * 1.1, r * 1.1) for a, b, _, r in L.picos]
    pes = np.array(semear(S, caixas, ((1.5 * k, .35), (1.1 * k, 1.1), (.72 * k, 1.6)), cabe)).reshape(-1, 3)
    g = L.em(pes[:, 0], pes[:, 1])
    pinho = ruido(pes[:, 0] * .09, pes[:, 1] * .09, c["semente"] + 60) + 1.6 * suave(g["serra"], 0, .2) + .006 * pes[:, 1]
    n = len(pes)
    for (a, b, q), zz, t, dentro, rocha in zip(pes, g["z"], pinho, g["mata"], g["serra"]):
        alto = t + R.gauss(0, .16) > .12
        m = R.choice(pinhos) if alto else R.choices(copas, (5, 5, 5, 3, 4, 4, 1, 3))[0]
        m = m if R.random() > .012 else R.choice(secos)
        f = min(q / m.raio, k * 1.5) * (1 if rocha > .03 else .78 + .22 * float(suave(dentro, 0, .25)))
        m.em(a, b, zz - .12 - .5 * f * min(1, rocha * 4), R.uniform(0, 360), (f, f, f * R.uniform(.88, 1.14)))

    # campo aberto: árvores soltas em grupos, moitas, pedras e capim
    def espalhar(quantos, grupo, onde, faz, solto=1.5):
        a, b = S.uniform(-meio, meio, quantos), S.uniform(y0, y1, quantos)
        a, b = np.repeat(a, grupo) + S.normal(0, solto * k, quantos * grupo), np.repeat(b, grupo) + S.normal(0, 1.2 * solto * k, quantos * grupo)
        q = L.em(a, b)
        for i in np.flatnonzero(livre(q) & fora(a, b) & onde(q)):
            faz(a[i], b[i], q["z"][i])
    aberto = lambda q: (q["mata"] < -.02) & (q["serra"] < .02)
    espalhar(c["soltas"] // 2, 2, aberto, lambda a, b, zz: R.choice(copas + copas + pinhos[:1]).em(a, b, zz - .1, R.uniform(0, 360), k * R.uniform(.6, .95)))
    espalhar(c["soltas"], 2, lambda q: q["serra"] < .05, lambda a, b, zz: R.choice(moitas).em(a, b, zz - .05, R.uniform(0, 360), k * R.uniform(.7, 1.3)))
    pedra = [um(lambda m: mapa._pedras(m, 5, .1, 1.1, (.35, .95)), 80 + i, f"pedra{i}") for i in range(3)]
    bloco = [um(lambda m: mapa._rocha(m, 0, 0, 0, 1.), 84 + i, f"bloco{i}") for i in range(4)]
    junco = [Carimbo(mapa.juncos(4230 + i)(), f"junco{i}") for i in range(4)]
    # blocos caídos nos sulcos e no pé da serra; seixos e juncos em trechos da margem
    espalhar(c.get("blocos", 260), 3, lambda q: (q["serra"] > .02) & (q["serra"] < .45) & (q["agua"] > .3), lambda a, b, zz: R.choice(bloco).em(a, b, zz - .08, R.uniform(0, 360), k * R.uniform(.25, 1.1) ** 1.4))
    espalhar(c.get("lascas", 700), 3, lambda q: (q["colina"] > .12) & (q["serra"] < .05) & (q["z"] > 1.), lambda a, b, zz: R.choice(bloco).em(a, b, zz - .1, R.uniform(0, 360), k * R.uniform(.2, .95) ** 1.3), .7)
    espalhar(c["pedras"], 1, aberto, lambda a, b, zz: R.choice(pedra).em(a, b, zz, R.uniform(0, 360), k * R.uniform(.6, 1.1)))
    if L.rios:
        P = np.vstack([q for q, _, _ in L.rios])
        P = P[S.integers(0, len(P), c.get("margem", 900))]
        P = P + S.normal(0, 1., P.shape) * (1.2 + max(b for _, _, b in L.rios))
        q = L.em(P[:, 0], P[:, 1])
        vao = fora(P[:, 0], P[:, 1]) & (q["estrada"] > e + .6) & (q.get("borda", np.full(len(P), -9.)) < -1.2)
        moita = ruido(P[:, 0] * .2, P[:, 1] * .2, c["semente"] + 63) > .12
        for i in np.flatnonzero(vao & (q["beira"] > -.25) & (q["beira"] < 1.1)):
            if moita[i] and q["beira"][i] < .8:
                R.choice(junco).em(*P[i], q["z"][i] - .05, R.uniform(-40, 40), k * R.uniform(.5, .95))
            else:
                R.choice(bloco).em(*P[i], q["z"][i] - .05, R.uniform(0, 360), k * R.uniform(.15, .75) ** 1.3)
    if c["tufos"]:
        tufos = [um(lambda m: capim(m, 1.6, 9), 90 + i, f"tufo{i}") for i in range(4)]
        espalhar(c["tufos"], 1, lambda q: q["serra"] < .1, lambda a, b, zz: R.choice(tufos).em(a, b, zz, R.uniform(0, 360), 1.9))
    print(f"árvores em mata={n} objetos={len(bpy.data.objects)}", flush=True)
    return sc


def pontes(c, L, mapa):
    """A ponte do mapa em cada cruzamento, girada com a estrada e na medida dela e do rio."""
    feita, onde = None, []
    for q in L.estradas:
        for r, a, b in L.rios:
            d, t = distancia(q[:, 0], q[:, 1], r)
            i = int(d.argmin())
            if d[i] > .35 or not 2 < i < len(q) - 3:
                continue
            feita = feita or Carimbo(mapa.PECAS["map_bridge_we"]["modelo"](), "ponte")
            v = q[i + 3] - q[i - 3]
            k = c["estrada"]
            meio = float(np.interp(0, *zip(*sorted((L.em(*(q[i:i + 1] + v / np.hypot(*v) * s)[0][:, None])["rio"][0], s) for s in np.arange(0, 7, .2)))))
            onde.append(q[i])
            feita.em(*q[i], 0, math.degrees(math.atan2(v[1], v[0])), ((meio + 1.3 * k + .5) / 5.95, k * 1.12 / 2.7, k * .5))
    return onde


def renderizar(nome, a):
    t = time.time()
    c = CENAS[nome]
    sc = montar(c, a.super, a.amostras, a.cpu)
    sc.render.filepath = os.path.join(a.saida, nome + ".png")
    bpy.ops.render.render(write_still=True)
    fontes = ["castelo.py", "mapa.py", "aliado.py", "castelos_mapa.py", "atlas.py"]
    dados = {"blender": bpy.app.version_string, "aparelho": "CPU, 4 threads" if a.cpu else "GPU", "data": datetime.date.today().isoformat(), "super": a.super, "amostras": a.amostras,
             "cpu": a.cpu, "segundos": round(time.time() - t, 1), "sha": {f: hashlib.sha256((AQUI / f).read_bytes()).hexdigest()[:16] for f in fontes}}
    Path(a.saida, nome + ".json").write_text(json.dumps(dados, indent=2) + "\n")
    print(f"PRONTO {nome} tempo={time.time() - t:.0f}s", flush=True)


# ------------------------------------------------------------------ arquivo final
def fechar(pasta, destino):
    from PIL import Image
    from montagem import paleta
    commit = subprocess.run(["git", "-C", str(AQUI), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    total = 0
    for nome, c in CENAS.items():
        if not (pasta / f"{nome}.png").exists():
            continue
        im, d = Image.open(pasta / f"{nome}.png"), json.loads((pasta / f"{nome}.json").read_text())
        if "borda" in c:
            im = im.convert("RGBA").resize(c["px"], Image.LANCZOS)      # o Pillow reduz com a cor pré-multiplicada
            v = np.array(im)
            v[v[..., 3] < 4] = 0
            f, modo = destino / f"{nome}.png", "RGBA, reduzido a 256 cores por `montagem.paleta`"
            paleta(Image.fromarray(v, "RGBA")).save(f, optimize=True)
        else:
            f, modo = destino / f"{nome}.jpg", "JPEG, qualidade 86"
            im.convert("RGB").resize(c["px"], Image.LANCZOS).save(f, quality=86, optimize=True, progressive=True)
        total += f.stat().st_size
        sha = ", ".join(f"`CastleRoyale/tools/blender/{k}` (SHA-256 começa em `{v}`)" for k, v in d["sha"].items())
        (destino / f"{nome}.prompt.md").write_text("\n".join([
            f"# {f.name}", "", c["descricao"], "",
            "- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros",
            f"- **Script:** {sha}", f"- **Commit:** `{commit}` mais alterações ainda não commitadas nesses scripts; vale o SHA-256",
            f"- **Blender:** {d['blender']}, Cycles na {d['aparelho']}, denoise OpenImageDenoise", f"- **Data:** {d['data']}",
            f"- **Parâmetros:** `atlas.py -- {nome} --super {d['super']} --amostras {d['amostras']}{' --cpu' if d['cpu'] else ''} --saida PASTA`; semente {c['semente']}, {c['larg']:g} unidades de largura",
            f"- **Tempo do render:** {d['segundos']} s", f"- **Pós-processamento:** `python3 tools/blender/atlas.py fechar PASTA apps/mobile/assets/map`",
            f"- **Saída:** {c['px'][0]}x{c['px'][1]} {modo}"]) + "\n")
        print(f.name, c["px"], round(f.stat().st_size / 1024), "KB")
    print("total", round(total / 1024), "KB")


def main():
    if bpy is None:
        if len(sys.argv) != 4 or sys.argv[1] != "fechar":
            sys.exit(__doc__)
        return fechar(Path(sys.argv[2]), Path(sys.argv[3]))
    p = argparse.ArgumentParser()
    p.add_argument("alvos", nargs="+", choices=[*CENAS, "tudo"])
    p.add_argument("--saida", required=True)
    p.add_argument("--super", type=int, default=2)
    p.add_argument("--amostras", type=int, default=32)
    p.add_argument("--cpu", action="store_true")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    a.saida = os.path.abspath(a.saida)
    os.makedirs(a.saida, exist_ok=True)
    for nome in CENAS if "tudo" in a.alvos else a.alvos:
        renderizar(nome, a)


if __name__ == "__main__":
    main()
