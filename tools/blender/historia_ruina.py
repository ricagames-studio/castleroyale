"""Duas cenas de historia.py: o Palácio em ruína (fallen-empire) e a lâmina na forja (royal-guard).

historia.py importa CENAS_RUINA daqui. O topo não usa bpy, porque o `fechar` roda em python3 puro; as funções
buscam historia, castelo e atlas na hora, sem criar segunda cópia do script em execução.

A alvenaria é uma malha densa por parede (`Obra.parede`): fiadas e pedras de tamanho desigual, cada uma com saliência e tom
próprios, junta funda, vão com aduelas, dois paramentos com miolo de cascalho e topo quebrado pedra a pedra.
"""
import math, random

import numpy as np

INTRO = (1640, 1720)


def _k():
    """Os módulos do kit, só quando há Blender."""
    import historia as h
    return h


def _suave(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ malha densa
class Obra:
    """Acumula malhas de NumPy num só material, com quatro valores por vértice: tom, junta, queima e miolo."""

    def __init__(self, semente=1):
        import atlas
        from castelo import Malha
        self.m, self.S, self.r = Malha(semente), np.random.default_rng(semente), random.Random(semente)
        self.fr, self.ru = atlas.fractal, atlas.ruido
        self.V, self.F, self.A, self.n, self.soltas = [], [], [], 0, []

    def em(self, *a, **k):
        return self.m.em(*a, **k)

    def juntar(self, P, F, A):
        M = np.array(self.m.M)
        usa, inv = np.unique(F, return_inverse=True)
        self.V.append(P[usa] @ M[:3, :3].T + M[:3, 3])
        self.A.append(A[usa])
        self.F.append(inv.reshape(F.shape) + self.n)
        self.n += len(usa)

    def criar(self, nome, mat, graus=48):
        import atlas, bpy
        me = bpy.data.meshes.new(nome)
        me.from_pydata(np.concatenate(self.V), [], np.concatenate(self.F))
        A = np.concatenate(self.A).astype(np.float32)
        for i, k in enumerate(("tom", "junta", "queima", "miolo")):
            me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", A[:, i].copy())
        me.materials.append(bpy.data.materials[mat])
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(graus))
        c = atlas.Carimbo.__new__(atlas.Carimbo)
        c.me = me
        return c

    # -------------------------------------------------------------- alvenaria
    def pedras(self, u, v, alt, larg):
        """Fiadas e pedras desiguais: tom, saliência e sorteio de cada uma, distância à junta e centro."""
        S, fr = self.S, self.fr
        s = int(S.integers(1, 9999))
        v = v + alt * .34 * self.ru(u / alt * .13, v / alt * .1, s) + alt * .10 * self.ru(u / alt * .8, v / alt * .8, s + 1)
        u = u + alt * .16 * self.ru(u / alt * .7, v / alt * .9, s + 2)
        n = int((v.max() - v.min()) / (alt * .7)) + 4
        Z = v.min() - alt * .5 + np.concatenate(([0], np.cumsum(alt * S.uniform(.68, 1.36, n))))
        j = np.clip(np.searchsorted(Z, v) - 1, 0, n - 1)
        tom, sal, sorte, cu, cv, dx = (np.zeros(u.shape) for _ in range(6))
        for q in np.unique(j):
            f = j == q
            k = int((u.max() - u.min()) / (larg * .5)) + 5
            X = u.min() - larg * S.uniform(.2, 1.2) + np.concatenate(([0], np.cumsum(larg * S.uniform(.5, 1.55, k))))
            i = np.clip(np.searchsorted(X, u[f]) - 1, 0, k - 1)
            tom[f], sal[f], sorte[f] = S.random(k)[i], S.random(k)[i], S.random(k)[i]
            cu[f], cv[f] = (X[i] + X[i + 1]) / 2, (Z[q] + Z[q + 1]) / 2
            dx[f] = np.minimum(u[f] - X[i], X[i + 1] - u[f])
        dz, r = np.minimum(v - Z[j], Z[j + 1] - v), alt * .30
        b = np.where((dx < r) & (dz < r), r - np.hypot(r - dx, r - dz), np.minimum(dx, dz))
        return tom, sal, sorte, b, cu, cv

    def folha(self, forma, L, H, alto, vaos, alt, larg, passo, esp, queima, tosco=1., frente=1, miolo=0., falta=.02):
        """Um paramento: face com relevo de pedra e as bordas do que quebrou, com a espessura esp."""
        nu, nv = max(3, round(L / passo)) + 1, max(3, round(H / passo)) + 1
        u, v = (a.ravel() for a in np.meshgrid(np.linspace(0, L, nu), np.linspace(0, H, nv)))
        tom, sal, sorte, b, cu, cv = self.pedras(u, v, alt, larg)
        fica, fogo = np.ones(u.shape, bool), np.full(u.shape, float(queima))
        for x, w, z0, z1 in vaos:                         # vão em arco, com aduelas e a fuligem que saiu por ele
            mola = z1 - w / 2
            sd = np.where(v > mola, np.hypot(u - x, v - mola), np.abs(u - x)) - w / 2
            sd = np.where(v < z0, np.maximum(sd, z0 - v), sd)
            aro = alt * 1.35
            q = np.where(v > mola, np.arctan2(v - mola, u - x) * (w / 2 + aro / 2), np.where(u > x, v - mola, math.pi * (w / 2 + aro / 2) - v + mola))
            i = np.floor(q / (alt * 1.02))
            f = (sd < aro * (1 + .22 * (np.mod(i, 2) - .5))) & (v >= z0)
            rnd = np.modf(np.abs(np.sin(i * 12.9898 + x * 7.1) * 43758.5))[0]
            tom[f], sal[f], sorte[f] = rnd[f], .8 + .25 * rnd[f], 1.
            b[f] = np.minimum(np.minimum(np.mod(q, alt * 1.02), alt * 1.02 - np.mod(q, alt * 1.02)), np.minimum(np.abs(sd), np.abs(aro - sd)))[f]
            cu[f], cv[f] = u[f], v[f]
            fica &= sd > 0
            fogo += queima * 2.4 * np.exp(-np.maximum(sd, 0) / (w * .35)) * _suave(v, z0 + (z1 - z0) * .35, z1) + queima * 1.9 * np.exp(-((u - x) / (w * .62)) ** 2) * _suave(v, z1 - w * .3, z1) * np.exp(-np.maximum(v - z1, 0) / (w * 1.5))
        topo = np.array(alto(cu)) + alt * .7 * (sorte - .5) * tosco
        fica &= cv < topo
        fogo += queima * 1.2 * _suave(topo - v, alt * 7, 0)
        rel = alt * (.30 * (sal - .5) * tosco + .20 * _suave(b, 0, alt * .26) - .17 * (b < alt * .055) + .12 * tosco * self.fr(u / alt * .9, v / alt * .9, 40, 4) + .05 * self.fr(u / alt * 3.1, v / alt * 3.1, 41, 3))
        rel = np.where((sorte < falta) & (b > 0), -alt * .55 + rel * .5, rel)
        junta = 1 - _suave(b, alt * .02, alt * .13)
        P, T = np.stack(forma(u, v, rel), 1), np.stack(forma(u + alt * .16 * self.fr(u / alt, v / alt, 51, 3), v + alt * .16 * self.fr(u / alt, v / alt, 52, 3), np.full(u.shape, -esp)), 1)
        k = fica.reshape(nv, nu)
        c = k[:-1, :-1] & k[1:, 1:] & k[:-1, 1:] & k[1:, :-1]
        idx = np.arange(nu * nv).reshape(nv, nu)
        a0, a1, a2, a3 = idx[:-1, :-1][c], idx[:-1, 1:][c], idx[1:, 1:][c], idx[1:, :-1][c]
        F, N = [np.stack((a0, a1, a2, a3), 1)], nu * nv
        q = np.pad(c, 1)
        for p, s, t in ((q[:-2, 1:-1], idx[:-1, :-1], idx[:-1, 1:]), (q[2:, 1:-1], idx[1:, 1:], idx[1:, :-1]), (q[1:-1, 2:], idx[:-1, 1:], idx[1:, 1:]), (q[1:-1, :-2], idx[1:, :-1], idx[:-1, :-1])):
            e = c & ~p
            F.append(np.stack((s[e] + N, t[e] + N, t[e], s[e]), 1))
        F = np.concatenate(F)
        if not len(F):
            return
        A = np.stack((tom, junta, fogo, np.full(u.shape, miolo)), 1)
        self.juntar(np.concatenate((P, T)), F if frente > 0 else F[:, ::-1], np.concatenate((A, A * (1, 0, 1, 0) + (0, .5, 0, .8))))

    def parede(self, L, t, alto, vaos=(), alt=.125, larg=.25, passo=.03, queima=.1, tosco=1., tras=True, falta=.02, cascalho=True):
        """Parede de 0 a L em X, centrada em Y: dois paramentos e o miolo de cascalho à vista no topo partido."""
        x = np.linspace(0, L, 60)
        H = float(np.max(alto(x))) + alt * 1.5
        a = t * (.30 if tras else .5)
        self.folha(lambda u, v, d: (u, -t / 2 - d, v), L, H, alto, vaos, alt, larg, passo, a, queima, tosco, falta=falta)
        if tras:
            self.folha(lambda u, v, d: (u, t / 2 + d, v), L, H, lambda u: alto(u) - alt * .5, vaos, alt, larg, passo * 1.3, a, queima * 1.6, tosco, -1)
            fr = self.fr
            self.folha(lambda u, v, d: (u, -t * .22 - d * .4, v), L, H, lambda u: alto(u) - alt * .7 + alt * .8 * fr(u / alt * .4, u * 0, 9, 3), vaos, alt * .62, larg * .42, passo * 1.3, t * .46, queima, 1.4, miolo=1.)
        if cascalho:
            for _ in range(int(L / alt * 2.2)):                    # pedra solta sobre a parede quebrada
                u = self.r.uniform(0, L)
                z = float(alto(np.array([u]))[0])
                if not any(abs(u - vx) < w * .55 and z < z1 + alt for vx, w, z0, z1 in vaos):
                    self.solta((u, self.r.gauss(0, t * .2), z - alt * .25), alt * self.r.uniform(.35, 1.05))

    def cilindro(self, R, t, alto, vaos=(), alt=.125, larg=.25, passo=.03, queima=.1, tosco=1., tras=True, talude=0.):
        """Torre redonda; alto recebe o ângulo em graus."""
        L = 2 * math.pi * R
        f = lambda s, d0: (lambda u, v, d: ((R + talude * np.exp(-v * 2.2) + d0 + s * d) * np.cos(u / R), (R + talude * np.exp(-v * 2.2) + d0 + s * d) * np.sin(u / R), v))
        g = lambda u: alto(np.degrees(np.asarray(u) / R) % 360)
        H = float(np.max(alto(np.arange(0, 360, 5.)))) + alt
        self.folha(f(1, 0), L, H, g, vaos, alt, larg, passo, t * (.55 if tras else .95), queima, tosco)
        if tras:
            self.folha(f(-1, -t), L, H, lambda u: g(u) - alt * .4, vaos, alt, larg, passo * 1.4, t * .5, queima * 2, tosco, -1)
            for _ in range(int(L / alt * 1.4)):
                a = self.r.uniform(0, 360)
                q = R - t / 2 + self.r.gauss(0, t * .2)
                self.solta((q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), float(alto(np.array([a]))[0]) - alt * .2), alt * self.r.uniform(.35, .95))

    def solta(self, p, q):
        from mathutils import Vector
        self.soltas.append((tuple(self.m.M @ Vector(p)), q))

    def quadra(self, w, d, h, alto=None, vaos={}, **k):
        """Quatro paredes em volta de um corpo de w por d."""
        t = k.pop("t", .3)
        for i, (L, e) in enumerate(((w, d), (d, w), (w, d), (d, w))):
            with self.em(rot=90 * i), self.em(-L / 2, -e / 2 + t / 2):
                self.parede(L, t, alto or (lambda u: np.full(np.shape(u), h)), vaos.get(i, ()), **k)

    # -------------------------------------------------------------- pedra talhada e pedra solta
    def talhada(self, c, s, gasto=.05, n=9, tom=None, queima=0., giro=0., cortes=2, miolo=0., rude=1.):
        """Bloco com quinas comidas, faces onduladas e lascas; c = centro da base."""
        S = self.S
        P, F = _cubo(n)
        s = np.array(s, float)
        ch = max(gasto, .02) * min(s) * 4
        Q = P * s / 2                                           # arredonda as quinas em medida real
        lim = np.maximum(s / 2 - ch, 0)
        d = Q - np.clip(Q, -lim, lim)
        dist = np.linalg.norm(d, axis=1, keepdims=True)
        Q = np.where(dist > ch, np.clip(Q, -lim, lim) + d / np.maximum(dist, 1e-9) * ch, Q)
        for _ in range(cortes):                                 # lascas: um plano corta um canto
            nn = S.normal(size=3)
            nn /= np.linalg.norm(nn)
            e = Q @ nn
            lim_ = np.abs(nn) @ (s / 2) * S.uniform(.66, .90)
            Q = Q - np.maximum(e - lim_, 0)[:, None] * nn
        k, o = 1.6 / min(s), S.uniform(0, 90, 3)
        w = self.fr((Q[:, 0] + Q[:, 2] * .7) * k + o[0], (Q[:, 1] - Q[:, 2] * .6) * k + o[1], 5, 4)
        Q = Q * (1 + rude * .10 * w[:, None])
        g = math.radians(giro)
        R = np.array(((math.cos(g), -math.sin(g), 0), (math.sin(g), math.cos(g), 0), (0, 0, 1)))
        A = np.stack([np.full(len(Q), float(S.random() if tom is None else tom)), .22 * _suave(w, .1, -.5), np.full(len(Q), queima), np.full(len(Q), miolo)], 1)
        self.juntar(Q @ R.T + np.array(c) + (0, 0, s[2] / 2), F, A)

    def monte(self, x0, x1, y0, y1, altura, passo=.05):
        """Talude de cascalho: superfície contínua sob as pedras soltas."""
        nx, ny = round((x1 - x0) / passo) + 1, round((y1 - y0) / passo) + 1
        x, y = (a.ravel() for a in np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)))
        tom, sal, sorte, b, *_ = self.pedras(x, y, .10, .13)
        z = altura(x, y)
        rug = np.clip(z * 4, 0, 1)
        z = z + rug * (.07 * _suave(b, 0, .04) * (.3 + sal) + .10 * self.fr(x * 3, y * 3, 8, 4)) - .05
        idx = np.arange(nx * ny).reshape(ny, nx)
        F = np.stack((idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]), -1).reshape(-1, 4)
        F = F[z[F].max(1) > -.03]
        self.juntar(np.stack((x, y, z), 1), F, np.stack((tom, 1 - _suave(b, .0, .02), .30 + .5 * sorte, np.ones(len(x))), 1))


def _cubo(n):
    """Cubo de -1 a 1 com n divisões por face e vértices soldados."""
    t = np.linspace(-1, 1, n + 1)
    a, b = (q.ravel() for q in np.meshgrid(t, t))
    P, F, i = [], [], np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
    f = np.stack((i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]), -1).reshape(-1, 4)
    for e in range(3):
        for s in (-1, 1):
            q = np.zeros((len(a), 3))
            q[:, e], q[:, (e + 1) % 3], q[:, (e + 2) % 3] = s, a, b
            F.append((f if s > 0 else f[:, ::-1]) + len(P) * len(a))
            P.append(q)
    P, F = np.concatenate(P), np.concatenate(F)
    _, um_, inv = np.unique(np.round(P, 5), axis=0, return_index=True, return_inverse=True)
    return P[um_], inv.ravel()[F]


# ------------------------------------------------------------------ peças de madeira, pano e telha
def tubo(m, mat, pts, raios, n=8, quadrado=False, rude=.10, tom=None):
    """Peça roliça ou esquadriada que segue pts, com raio por ponto e superfície irregular."""
    from mathutils import Vector
    R, P = m.r, [Vector(p) for p in pts]
    V, F, U, s = [], [], [], 0.
    k = len(P)
    for i, (p, r) in enumerate(zip(P, raios)):
        d = (P[min(i + 1, k - 1)] - P[max(i - 1, 0)]).normalized()
        a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized()
        b = d.cross(a)
        for j in range(n):
            g = 2 * math.pi * (j + .5) / n
            q = r * R.uniform(1 - rude, 1 + rude) / (max(abs(math.cos(g)), abs(math.sin(g))) ** .85 if quadrado else 1)
            V.append(p + a * q * math.cos(g) + b * q * math.sin(g))
    for i in range(k - 1):
        s2 = s + (P[i + 1] - P[i]).length
        for j in range(n):
            l = (j + 1) % n
            F.append((i * n + j, i * n + l, (i + 1) * n + l, (i + 1) * n + j))
            U.append([(j * .1, s), (j * .1 + .1, s), (j * .1 + .1, s2), (j * .1, s2)])
        s = s2
    F += [tuple(range(n - 1, -1, -1)), tuple((k - 1) * n + j for j in range(n))]
    U += [[(0, 0)] * n] * 2
    m.faces(mat, V, F, U, tom=tom)


def trave(m, a, b, e=.06, mat="ruina_carvao", quebrada=True, n=9):
    """Viga esquadriada, um pouco empenada; o fogo afinou a ponta."""
    from mathutils import Vector
    a, b, R = Vector(a), Vector(b), m.r
    c = Vector([R.uniform(-.02, .02) * (b - a).length for _ in range(3)])
    P = [a.lerp(b, i / n) + c * math.sin(math.pi * i / n) for i in range(n + 1)]
    tubo(m, mat, P, [e * (1 if not quebrada or i < n - 2 else (.82, .6, .22)[i - n + 2]) for i in range(n + 1)], 8, True, .12)


def telhado(m, pt, W, H, falta, tw=.10, th=.13, mat="ruina_ardosia"):
    """Ardósia peça a peça sobre pt(u, v), v do beiral à ponta. W(v) = largura; falta(u, v) = chance de já ter caído."""
    from mathutils import Vector
    R = m.r
    for i in range(int(H / th)):
        v = i * th
        w = W(v)
        n = max(3, round(w / tw))
        for j in range(n):
            u0, u1 = (j + (i % 2) * .5 + R.uniform(-.06, .06)) / n, (j + .93 + (i % 2) * .5 + R.uniform(-.06, .06)) / n
            if R.random() < falta((u0 + u1) / 2 % 1, v / H):
                continue
            q = R.gauss(0, .02)
            desce = R.uniform(0, .025) + (.05 if R.random() < .06 else 0)
            A, B, C, D = (Vector(pt(a, b)) for a, b in ((u0, v - desce), (u1 + q * .4, v - desce + q), (u1, min(H, v + th * 1.5)), (u0, min(H, v + th * 1.5))))
            N = (B - A).cross(D - A)
            if N.length < 1e-9:
                continue
            N.normalize()
            e, g = R.uniform(.012, .024), R.uniform(.012, .035)
            V = [A + N * g, B + N * g, C, D, A + N * (g + e), B + N * (g + e), C + N * e, D + N * e]
            m.faces(mat, V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)])


def cone(m, r, h, falta, amassa=0., lado=0., semente=0, tw=.10, th=.12, passo=9):
    """Agulha de ardósia: caibros, ripas e telhas, com a saia aberta. amassa afunda o lado que bateu no chão."""
    H = math.hypot(r, h)

    def pt(u, v, dentro=0.):
        a, t = 2 * math.pi * u, min(1, v / H)
        q = r * (1 - t) ** .88 * (1 + .10 * (1 - t) ** 6) - dentro
        q *= 1 - amassa * max(0, math.cos(a - lado)) ** 1.5 * (1 - .5 * t) + amassa * .18 * math.sin(a * 5 + semente) * (1 - t)
        return (q * math.cos(a), q * math.sin(a), h * t - .05 * amassa * math.sin(a * 3 + t * 6))
    telhado(m, pt, lambda v: 2 * math.pi * r * (1 - v / H) + .05, H, falta, tw, th)
    for i in range(passo):
        tubo(m, "ruina_carvao", [pt(i / passo, H * k / 6, .05) for k in range(7)], [.032] * 7, 6, True)
    for k in range(1, 7):
        tubo(m, "ruina_carvao", [pt(i / 18, H * k / 7.5, .025) for i in range(19)], [.014] * 19, 5)
    # forro: impede ver o céu pelas frestas miúdas, mas não pelos rombos
    for i in range(24):
        for k in range(12):
            if falta((i + .5) / 24, (k + .5) / 12) < .45:
                m.faces("ruina_carvao", [pt((i + a) / 24, H * (k + b) / 12, .035) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], [(0, 1, 2, 3)], tom=.3)


def pano(m, w, h, mat, barra, furos=(), dobra=.05, n=44, vento=0.):
    """Estandarte pendurado em X, de z = 0 para baixo, com dobras e a barra desfiada. UV de 0 a 1."""
    k = round(n * h / w)
    P = []
    for i in range(k + 1):
        for j in range(n + 1):
            u, v = j / n, i / k
            y = dobra * (math.sin(u * 17 + 1.3 * math.sin(v * 3)) * (.35 + v) * .6 + .5 * math.sin(u * 7 + v * 2.)) - vento * v * v
            P.append(((u - .5) * w * (1 - .05 * v * math.sin(v * 5)), y, -v * h - .03 * w * math.sin(u * math.pi)))
    F, U = [], []
    for i in range(k):
        for j in range(n):
            u, v = (j + .5) / n, (i + .5) / k
            if v > barra(u) or any(math.hypot((u - a) * w, (v - b) * h) < c * (1 + .3 * math.sin(9 * math.atan2(v - b, u - a))) for a, b, c in furos):
                continue
            a = i * (n + 1) + j
            q = (a + n + 1, a + n + 2, a + 1, a)
            F.append(q)
            U.append([((p % (n + 1)) / n, 1 - (p // (n + 1)) / k) for p in q])
    m.faces(mat, P, F, U, tom=.5)


def aneis(m, mat, A, n=48, quad=5., rude=0., tom=.5, eixo="z"):
    """Corpo por seções: (posição, meia largura, meia profundidade, desvio). quad alto = seção quase retangular."""
    V, F = [], []
    for z, a, b, c in A:
        for j in range(n):
            g = 2 * math.pi * j / n
            C, S = math.cos(g), math.sin(g)
            p = (abs(C) ** quad + abs(S) ** quad) ** (-1 / quad) * (1 + m.r.uniform(-rude, rude))
            x, y = a * p * C + (c if eixo == "z" else 0), b * p * S
            V.append((x, y, z) if eixo == "z" else (z, x, y + c))
    k = len(A)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
    F += [tuple(range(n - 1, -1, -1)), tuple((k - 1) * n + j for j in range(n))]
    m.faces(mat, V, F, tom=tom)


# ------------------------------------------------------------------ materiais
def materiais():
    from predios import barracks as v
    import bpy
    r, esc = v.ruido, v.esc

    def principal(N, c, rug, alto, forca, dist=.05, metal=0.):
        b = N.n("BsdfPrincipled", Base_Color=c, Roughness=rug, Metallic=metal, Normal=N.n("Bump", Strength=forca, Distance=dist, Height=alto).outputs[0])
        N.n("OutputMaterial", i0=b.outputs[0])
        return b
    at = lambda N, k: N.n("Attribute", {"attribute_name": k}).outputs["Fac"]

    palacio = ((.205, .178, .140), (.440, .385, .300), (.315, .290, .250), (.560, .490, .380), (.375, .300, .215), (.480, .440, .375))
    for nome, cores, musgo, fino in (("ruina_pedra", palacio, .75, 1.), ("ruina_solta", palacio, .10, 1.),      # a que acabou de cair não tem musgo
                                     ("forja_pedra", ((.225, .195, .160), (.430, .368, .285), (.310, .285, .250), (.540, .465, .358), (.370, .288, .205), (.470, .428, .362)), .40, 1.3)):
        N = v.novo(nome)
        t = N.conta("FRACT", N.conta("ADD", at(N, "tom"), N.n("ObjectInfo").outputs["Random"]))
        q = N.n("ValToRGB", i0=t)
        e = q.color_ramp
        e.interpolation = "CONSTANT"
        e.elements[0].color, e.elements[1].color, e.elements[1].position = (*cores[0], 1), (*cores[-1], 1), 5 / 6
        for i, x in enumerate(cores[1:-1]):
            e.elements.new((i + 1) / 6).color = (*x, 1)
        c = N.mistura(N.faixa(r(N, 5.5 * fino, 6.), .36, .66, 0, .75), q.outputs[0], esc(cores[0], .85))
        c = N.mistura(N.faixa(r(N, 13. * fino, 5.), .54, .70, 0, .55), c, esc(cores[3], 1.35))
        c = N.mistura(N.faixa(r(N, .55, 5.), .44, .68, 0, .55), c, (.105, .092, .074))             # umidade em manchas largas
        c = N.mistura(N.faixa(v.escorrido(N, 3.4, .30), .50, .68, 0, .75), c, (.060, .053, .044))      # água que escorreu
        c = N.mistura(N.faixa(v.escorrido(N, 5.1, .22), .60, .72, 0, .40), c, (.52, .48, .40))         # salitre
        c = N.mistura(at(N, "miolo"), c, N.mistura(N.faixa(r(N, 6.), .36, .64), (.105, .086, .064), (.300, .255, .190)))
        c = N.mistura(N.conta("MULTIPLY", at(N, "junta"), .86), c, N.mistura(r(N, 3.), (.045, .036, .028), (.175, .145, .108)))
        nz = N.n("SeparateXYZ", i0=N.n("NewGeometry").outputs["Normal"]).outputs[2]
        verde = N.conta("ADD", N.faixa(v.altura(N), 0., 2.6, .62, 0.), N.conta("ADD", N.faixa(nz, .25, .8, 0., .42), N.conta("MULTIPLY", at(N, "junta"), .16)))
        verde = N.conta("MULTIPLY", N.faixa(N.conta("ADD", verde, r(N, 1.1, 6.)), .92, 1.22, 0., musgo), N.faixa(at(N, "queima"), .7, .3))
        c = N.mistura(verde, c, N.mistura(N.faixa(r(N, 9.), .36, .64), (.030, .038, .014), (.105, .110, .038)))
        fu = N.conta("ADD", at(N, "queima"), N.conta("MULTIPLY", N.conta("SUBTRACT", r(N, .85, 6.), .5), 1.7))
        c = N.mistura(N.faixa(fu, .28, .84, 0., .93), c, N.mistura(N.faixa(r(N, 6.), .4, .7), (.013, .011, .010), (.055, .047, .041)))
        alto = N.conta("ADD", N.conta("MULTIPLY", r(N, 4.2 * fino, 8., r=.68), 1.), N.conta("MULTIPLY", N.faixa(r(N, 10. * fino, 3.), .62, .74), -.5))
        principal(N, c, .93, alto, .75, .16 / fino)

    N = v.novo("ruina_carvao")
    veio = r(N, 1., 6., N.n("Mapping", i0=N.n("NewGeometry").outputs["Position"], Scale=(5., 5., 5.)).outputs[0])
    racha = N.n("TexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=N.n("NewGeometry").outputs["Position"], Scale=5.5).outputs[0]
    c = N.mistura(N.faixa(veio, .40, .66), (.010, .009, .008), (.060, .050, .043))
    c = N.mistura(N.faixa(r(N, 1.4, 4.), .56, .72, 0, .75), c, (.105, .066, .040))
    c = N.mistura(N.faixa(r(N, 3.1, 4.), .62, .72, 0, .6), c, (.20, .19, .18))                       # cinza presa
    principal(N, c, .72, N.conta("ADD", N.faixa(racha, 0., .12), veio), .8, .08)

    N = v.novo("ruina_ardosia")
    tom = at(N, "tom")
    q = N.n("ValToRGB", i0=tom)
    e = q.color_ramp
    e.elements[0].color, e.elements[1].color = (.022, .032, .056, 1), (.085, .110, .150, 1)
    for p, x in ((.3, (.040, .066, .115)), (.55, (.030, .052, .100)), (.8, (.062, .070, .080))):
        e.elements.new(p).color = (*x, 1)
    c = N.mistura(N.faixa(r(N, 3.2, 6.), .42, .66, 0, .6), q.outputs[0], (.022, .024, .029))
    c = N.mistura(N.faixa(r(N, 2.1, 6.), .56, .70, 0, .55), c, (.145, .140, .100))                    # líquen
    c = N.mistura(N.faixa(r(N, .7, 4.), .48, .68, 0, .7), c, (.016, .014, .013))
    principal(N, c, N.faixa(r(N, 4.), .3, .7, .42, .75), r(N, 9., 5.), .5, .04)

    def madeira(nome, cor, cinza, k=1.):
        N = v.novo(nome)
        uv = N.n("UVMap").outputs[0]
        t = N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"]
        fio = r(N, 1., 6., N.n("Mapping", i0=uv, Scale=(26. * k, 1.7 * k, 1.)).outputs[0], .7)
        c = N.mistura(t, esc(cor, .62), esc(cor, 1.25))
        c = N.mistura(N.faixa(fio, .44, .66, 0, .85), c, esc(cor, .22))
        c = N.mistura(N.faixa(r(N, 1.7 * k, 5.), .44, .66, 0, .65), c, cinza)
        c = N.mistura(N.faixa(r(N, 3.6 * k, 6.), .55, .70, 0, .7), c, esc(cor, .20))
        principal(N, c, .78, fio, .7, .05)
    madeira("ruina_madeira", (.130, .068, .034), (.165, .135, .105))
    madeira("forja_madeira", (.175, .095, .046), (.205, .165, .120), .8)

    def couro(nome, cor):
        N = v.novo(nome)
        c = N.mistura(N.faixa(r(N, 2.3, 6.), .36, .66), esc(cor, .5), esc(cor, 1.35))
        c = N.mistura(N.faixa(r(N, 7., 6.), .56, .70, 0, .7), c, (.27, .185, .115))
        principal(N, c, N.faixa(r(N, 4.), .35, .65, .42, .7), N.conta("ADD", r(N, 6., 5.), N.n("TexVoronoi", Vector=N.n("NewGeometry").outputs["Position"], Scale=30.).outputs[0]), .5, .03)
    couro("ruina_couro", (.105, .046, .024))
    couro("forja_couro", (.085, .038, .020))

    # azul de anil desbotado, com o losango de fio dourado gasto; a barra guarda a cor do fogo
    for nome, velho in (("ruina_pano", 1.), ("forja_pano", .25)):
        N = v.novo(nome)
        s = N.n("SeparateXYZ", i0=N.n("UVMap").outputs[0])
        u, w = N.conta("ABSOLUTE", N.conta("SUBTRACT", s.outputs[0], .5)), N.conta("ABSOLUTE", N.conta("SUBTRACT", s.outputs[1], .52))
        gasto = r(N, 3.4, 6.)
        c = N.mistura(N.faixa(r(N, 1.2, 5.), .36, .66), *(((.010, .034, .130), (.030, .080, .215)) if nome == "ruina_pano" else ((.003, .024, .175), (.010, .060, .300))))      # à luz do fogo o azul perde cor
        c = N.mistura(N.faixa(gasto, .48, .68, 0, .12 + .48 * velho), c, (.090, .100, .125))
        d = N.conta("ADD", N.conta("MULTIPLY", u, 1.), N.conta("MULTIPLY", w, 1.1))
        los = N.conta("MULTIPLY", N.faixa(d, .185, .175), N.faixa(gasto, .66, .50, .50, .97))
        orla = N.conta("MULTIPLY", N.faixa(N.conta("ABSOLUTE", N.conta("SUBTRACT", u, .435)), .032, .026), N.faixa(gasto, .62, .50, .40, .92))
        c = N.mistura(N.conta("MAXIMUM", los, orla), c, (.500, .325, .120) if nome == "ruina_pano" else (.500, .270, .060))
        c = N.mistura(N.faixa(N.conta("ADD", s.outputs[1], N.conta("MULTIPLY", N.conta("SUBTRACT", r(N, 1.6, 5.), .5), .9)), .52, .18, 0, .9 * velho), c, (.014, .011, .010))
        trama = N.n("TexWave", {"bands_direction": "Z"}, Vector=N.n("NewGeometry").outputs["Position"], Scale=14., Distortion=1.).outputs[1]
        principal(N, c, .95, N.conta("ADD", trama, r(N, 9.)), .25, .02)

    # aço: fio e cantos claros, carepa, ferrugem, riscos e mossas
    for nome, cor, ferr, met, rug in (("aco_lamina", (.40, .405, .41), .35, .92, (.24, .50)), ("aco_ferro", (.105, .100, .098), .75, .70, (.38, .72)), ("aco_mesa", (.36, .355, .35), .35, .9, (.26, .48)), ("aco_bronze", (.36, .235, .095), .15, .85, (.30, .58))):
        N = v.novo(nome)
        pos = N.n("TexCoord").outputs["Object"]
        risco = lambda s_, g: N.faixa(r(N, 1., 2., N.n("Mapping", i0=pos, Rotation=(0., g, .3), Scale=s_).outputs[0]), .62, .68)
        rs = N.conta("MAXIMUM", risco((1.6, 1.6, 40.), .62), risco((38., 2., 1.4), .16))
        c = N.mistura(N.faixa(r(N, 2.4, 6., pos), .36, .66), esc(cor, .50), esc(cor, 1.45))
        c = N.mistura(N.faixa(r(N, 5.5, 7., pos, .7), .55, .68, 0., ferr), c, (.105, .040, .016) if nome != "aco_bronze" else (.045, .062, .042))
        c = N.mistura(N.faixa(r(N, 1.5, 6., pos), .58, .70, 0., .6), c, esc(cor, .22))
        c = N.mistura(N.conta("MULTIPLY", rs, .45), c, esc(cor, 2.2))
        mossa = N.faixa(N.n("TexVoronoi", Vector=pos, Scale=5.2).outputs[0], .0, .26)
        alto = N.conta("SUBTRACT", N.conta("ADD", N.conta("MULTIPLY", mossa, .5), N.conta("MULTIPLY", r(N, 8., 5., pos), .8)), N.conta("MULTIPLY", rs, .22))
        principal(N, c, N.faixa(r(N, 3.6, 6., pos), .34, .66, *rug), alto, .30 if nome == "aco_lamina" else .6, .045, met)

    # escudo: tábuas pintadas em quartéis; UV leva a posição de -1 a 1
    N = v.novo("escudo_pintado")
    s = N.n("SeparateXYZ", i0=N.n("UVMap").outputs[0])
    pos = N.n("TexCoord").outputs["Object"]
    lado = N.conta("LESS_THAN", N.conta("MULTIPLY", N.conta("ADD", s.outputs[0], N.conta("MULTIPLY", N.conta("SUBTRACT", r(N, 5., 3., pos), .5), .03)), s.outputs[1]), 0.)
    fio = r(N, 1., 6., N.n("Mapping", i0=pos, Scale=(16., 3., 1.3)).outputs[0], .7)
    tinta = N.mistura(lado, N.mistura(N.faixa(r(N, 2.4, 6., pos), .36, .66), (.34, .295, .215), (.52, .465, .350)), N.mistura(N.faixa(r(N, 2.4, 6., pos), .36, .66), (.014, .036, .110), (.036, .080, .200)))
    lenho = N.mistura(N.faixa(fio, .40, .64), (.165, .098, .052), (.052, .029, .016))
    lasca = N.conta("ADD", r(N, 3.3, 8., pos, .72), N.conta("MULTIPLY", N.conta("SUBTRACT", fio, .5), .55))
    corte = lambda g, e_: N.faixa(r(N, 1., 1., N.n("Mapping", i0=pos, Rotation=(0., g, 0.), Scale=(e_, 1., .9)).outputs[0]), .69, .72)
    talho = N.conta("MAXIMUM", corte(.7, 14.), corte(-.55, 17.))
    tabua = N.conta("ABSOLUTE", N.conta("SUBTRACT", N.conta("FRACT", N.conta("MULTIPLY", s.outputs[0], 2.6)), .5))
    fresta = N.faixa(tabua, .485, .50)
    c = N.mistura(N.conta("MAXIMUM", N.faixa(lasca, .555, .60), talho), tinta, lenho)
    c = N.mistura(N.faixa(r(N, 1.3, 5., pos), .46, .70, 0, .62), c, (.050, .038, .028))
    c = N.mistura(fresta, c, (.018, .012, .008))
    alto = N.conta("SUBTRACT", N.conta("MULTIPLY", fio, .5), N.conta("ADD", N.conta("MULTIPLY", N.faixa(lasca, .555, .60), .45), N.conta("ADD", talho, N.conta("MULTIPLY", fresta, 1.5))))
    principal(N, c, .70, alto, .65, .04)

    mat = bpy.data.materials.new("ruina_brasa")
    mat.use_nodes = True
    N = v.Nos(mat)
    q = N.faixa(r(N, 6., 4.), .42, .62)
    N.n("OutputMaterial", i0=N.n("Emission", Color=N.mistura(q, (.035, .008, .003), (1., .23, .03)), Strength=N.faixa(q, 0., 1., .5, 3.2)).outputs[0])


# ------------------------------------------------------------------ fogo
_FOGOS = {}


def fogo(sc, x, y, z, larg, alt, semente, forca=1., vento=.10):
    """Chama em plano virado para a câmera: línguas de ruído que se soltam, miolo claro e ponta rubra."""
    import bpy
    from castelo import Nos
    nome = f"fogo_{semente % 7}"
    if nome not in bpy.data.materials:
        mat = bpy.data.materials.new(nome)
        mat.use_nodes = True
        mat["sem_nevoa"] = 1
        mat.cycles.emission_sampling = "NONE"
        N = Nos(mat)
        s = N.n("SeparateXYZ", i0=N.n("UVMap").outputs[0])
        u, v = s.outputs[0], s.outputs[1]
        k = 7.7 * (semente % 7)
        ruido = lambda a, b, d, o, dist=0.: N.n("TexNoise", Vector=N.n("CombineXYZ", i0=N.conta("MULTIPLY", u, a), i1=N.conta("MULTIPLY", v, b), i2=k + o).outputs[0], Scale=1., Detail=d, Roughness=.55, Distortion=dist).outputs[0]
        ginga = N.conta("MULTIPLY", N.conta("SUBTRACT", ruido(1.2, 2.6, 2., 3.), .5), N.conta("MULTIPLY", v, .9))
        dx = N.conta("ABSOLUTE", N.conta("SUBTRACT", N.conta("ADD", u, ginga), .5))
        meia = N.conta("ADD", N.conta("MULTIPLY", N.conta("POWER", N.conta("SUBTRACT", 1., v), .85), .40), .015)
        d = N.conta("SUBTRACT", 1., N.conta("DIVIDE", dx, meia))
        lingua = N.conta("MULTIPLY", N.conta("SUBTRACT", ruido(7., 2.1, 4., 0., .8), .5), N.faixa(v, 0., .7, 1.1, 3.4))
        c = N.conta("ADD", d, lingua)
        a = N.conta("MULTIPLY", N.faixa(c, .02, .55), N.conta("MULTIPLY", N.faixa(v, .0, .06), N.faixa(v, 1., .72)))
        r = N.n("ValToRGB", i0=N.conta("SUBTRACT", c, N.conta("MULTIPLY", v, .55)))
        e = r.color_ramp.elements
        e[0].position, e[0].color = .0, (.55, .045, .004, 1)
        e[1].position, e[1].color = .95, (1., .60, .20, 1)
        e.new(.38).color = (1., .22, .022, 1)
        mix = N.n("MixShader", i0=N.conta("MULTIPLY", a, .88))
        N.t.links.new(N.n("BsdfTransparent").outputs[0], mix.inputs[1])
        N.t.links.new(N.n("Emission", Color=r.outputs[0], Strength=N.faixa(c, .1, 1., 1.1, 4.2)).outputs[0], mix.inputs[2])
        N.n("OutputMaterial", i0=mix.outputs[0])
        me = bpy.data.meshes.new(nome)
        me.from_pydata([(-.5, 0, 0), (.5, 0, 0), (.5, 0, 1), (-.5, 0, 1)], [], [(0, 1, 2, 3)])
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
        me.materials.append(mat)
    ob = bpy.data.objects.new(nome, bpy.data.meshes[nome])
    ob.location, ob.scale = (x, y, z), (larg, 1, alt)
    c = sc.camera.location
    ob.rotation_euler = (0, vento, math.atan2(y - c.y, x - c.x) - math.pi / 2)
    ob.visible_shadow = ob.visible_diffuse = False
    sc.collection.objects.link(ob)


# ------------------------------------------------------------------ 1. o império em ruínas
def pedras_soltas(n=9):
    """Variações de pedra partida, de lado perto de 1, para repetir como instância."""
    C = []
    for i in range(n):
        o = Obra(300 + i)
        S = o.r
        o.talhada((0, 0, -.4), (S.uniform(.9, 1.35), S.uniform(.7, 1.), S.uniform(.55, .85)), .035, 11, cortes=4 + i % 4, queima=(0, 0, .12, .5)[i % 4], miolo=.35 * (i % 3 == 0), rude=1.5)
        C.append(o.criar(f"solta{i}", "ruina_solta", 32))
    return C


def talude(x, y):
    """Altura do entulho em volta do Palácio, em unidades do modelo."""
    z = np.zeros(np.shape(x))
    for a, b, rx, ry, h in ((1.15, -2.85, 1.15, .75, .62), (2.65, -1.2, .95, 1.2, .66), (2.9, 1.1, 1., 1.1, .55), (.7, .4, 1.2, 1.1, 1.0), (2.3, -2.8, 1.1, .7, .45), (-1.3, -2.75, .9, .45, .26), (-.2, -2.95, .9, .55, .34), (-2.7, -2.6, .6, .6, .20), (.4, 2.4, 2.4, .8, .4)):
        q = np.hypot((x - a) / rx, (y - b) / ry)
        z = np.maximum(z, h * np.clip(1 - q, 0, 1) ** 1.15)
    return z


def ruina():
    """O Palácio depois do incêndio: a torre do meio rasgada, a nave sem telhado, o muro aberto e a agulha caída."""
    from castelo import Malha
    import tecnologias as tec
    o, m, s = Obra(404), Malha(405), 2.3
    onda = lambda x, k: .13 * np.sin(x * 5.3 + k) + .08 * np.sin(x * 13.1 + 2 * k) + .05 * np.sin(x * 29. + k)
    liga = lambda x, *p: np.interp(x, *zip(*p))
    # muro: esquerda de pé, direita desabada
    with o.em(-s, -s):
        o.parede(2 * s, .5, lambda x: liga(x, (0, 1.25), (1.2, 1.15), (1.5, 1.6), (2.8, 1.5), (3.1, .8), (4.6, .35)) + .5 * onda(x, 1), ((2.15, .95, -.1, 1.22),), queima=.14)
    with o.em(s, -s, 0, 90):
        o.parede(2 * s, .5, lambda x: .5 + .45 * np.abs(np.sin(x * 1.3 + .4)) + onda(x, 2), queima=.3)
    with o.em(-s, s, 0, -90):
        o.parede(2 * s, .5, lambda x: 1.15 + .6 * onda(x, 4), queima=.1)
    # torre do canto da frente: de pé, com a coroa roída e a agulha faltando telha
    with o.em(-s, -s):
        o.cilindro(.62, .3, lambda a: np.full(np.shape(a), 1.86), queima=.10, talude=.13, tras=False)
        for i in range(17):
            with o.em(rot=i * 360 / 17):
                o.talhada((.70, 0, 1.70), (.24, .13, .17), .05, 5)
        o.cilindro(.80, .3, lambda a: np.full(np.shape(a), .001), tras=False)
        with o.em(z=1.86):
            o.cilindro(.79, .26, lambda a: .20 + .22 * ((np.mod(a, 36) < 21) & (np.abs(a - 300) > 26)), queima=.2, tosco=.8, passo=.026)
            o.cilindro(.56, .2, lambda a: np.full(np.shape(a), .52), queima=.4, tras=False)
    with m.em(-s, -s, 2.32):
        cone(m, .80, 1.42, lambda u, v: .06 + .95 * (math.hypot((u - .86) * 3.2, (v - .36) * 2.) < .30) + .3 * (v > .8), semente=2)
        tubo(m, "aco_ferro", [(0, 0, 1.3), (.01, 0, 1.55), (.05, 0, 1.85)], [.05, .03, .008])
    with o.em(s, -s):
        o.cilindro(.66, .28, lambda a: 1.0 + .7 * np.cos(np.radians(a - 120)) + onda(a / 40, 3), queima=.28)
    with o.em(-s, s):                                     # torre alta de trás: só o vigamento
        o.cilindro(.64, .28, lambda a: 3.35 + .25 * np.sin(np.radians(a) * 2) + .5 * onda(a / 40, 1), queima=.3)
    with m.em(-s, s, 3.3):
        for i in range(9):
            a = 2 * math.pi * i / 9
            L = (1, .55, .9, 1, .35, 1, .7, 1, .9)[i]
            trave(m, (.62 * math.cos(a), .62 * math.sin(a), 0), (.62 * (1 - L) * math.cos(a) + .03, .62 * (1 - L) * math.sin(a), 1.55 * L), .042, quebrada=L < 1)
        for z, q in ((.45, .44), (.95, .24)):
            tubo(m, "ruina_carvao", [(q * math.cos(a), q * math.sin(a), z) for a in np.linspace(0, 5.2, 14)], [.026] * 14, 6)
    with o.em(s, s):
        o.cilindro(.66, .28, lambda a: 2.0 + .75 * np.cos(np.radians(a - 200)) + onda(a / 40, 2), queima=.32)
    # nave
    W, D, H, RH = 4.1, 2.4, 2.45, 1.45
    with o.em(-.15, .55), m.em(-.15, .55):
        with o.em(-W / 2, -D / 2):
            o.parede(W, .34, lambda x: liga(x, (0, H), (2.5, H), (3.0, 1.9), (3.5, 1.5), (4.1, .7)) + onda(x, 5), ((.62, .5, .9, 2.0), (3.2, .5, .7, 1.9)), queima=.26)
        with o.em(-W / 2, D / 2):
            o.parede(W, .34, lambda x: H + onda(x, 6) - .8 * np.exp(-((x - 2.9) / .5) ** 2), queima=.42)
        emp = lambda x: H + RH * (1 - np.abs(x - D / 2) / (D / 2))
        with o.em(-W / 2, D / 2, 0, -90):
            o.parede(D, .34, lambda x: emp(x) + .3 * onda(x, 2), ((D / 2, .7, 1.0, 2.6),), queima=.24)
        with o.em(W / 2, -D / 2, 0, 90):
            o.parede(D, .34, lambda x: np.minimum(emp(x), 1.4 + 1.05 * x) + onda(x, 7), ((D / 2, .7, .9, 2.3),), queima=.4)
        zc = H + RH
        trave(m, (-W / 2 - .05, 0, zc), (-.75, 0, zc - .12), .075)
        for x, a, b in ((-1.95, 1, 1), (-1.6, 1, .8), (-1.25, 1, 1), (-.9, .7, .4), (-.5, .35, 0)):
            for q, f in ((-1, a), (1, b)):
                if f:
                    trave(m, (x, q * (D / 2 + .15), H - .12), (x + .02, q * (D / 2 + .15) * (1 - f), H - .12 + (RH + .1) * f), .05, quebrada=f < 1)
        for q in (-1, 1):                                    # o pedaço de telhado que ficou, já selado no meio
            pt = lambda u, v, q=q: (-W / 2 - .12 + (u if q < 0 else 1 - u) * 1.15, q * (D / 2 + .2) * (1 - v / 1.98), H - .08 + (RH + .12) * v / 1.98 - .09 * math.sin(math.pi * v / 1.98))
            telhado(m, pt, lambda v: 1.15, 1.98, lambda u, v, q=q: .08 + 1.1 * ((u if q < 0 else 1 - u) > .92 - .55 * v + .12 * math.sin(v * 17)))
        for a, b in (((.7, -.9, .2), (1.6, .6, 2.2)), ((1.5, -1., .3), (.7, .4, 1.6)), ((-.4, -1., .3), (.6, .9, 1.9))):
            trave(m, a, b, .075)
    # ala da frente: empena com o vitral vazio e o fogo dentro
    with o.em(-.15, -1.25), m.em(-.15, -1.25):
        Wf, Df, Hf, Rf = 2.5, 1.4, 2.35, 1.6
        emf = lambda x: Hf + Rf * (1 - np.abs(x - Wf / 2) / (Wf / 2))
        with o.em(-Wf / 2, -Df / 2):
            o.parede(Wf, .36, lambda x: np.minimum(emf(x) - .25 * np.exp(-((x - 1.2) / .3) ** 2), np.where(x < 1.7, 9, 3.25 - 2.1 * (x - 1.7))) + .5 * onda(x, 3), ((Wf / 2, 1.05, 1.25, 2.95), (Wf / 2, .72, -.1, 1.0)), queima=.17)
        with o.em(-Wf / 2, Df / 2, 0, -90):
            o.parede(Df, .34, lambda x: Hf + .3 * onda(x, 1), queima=.16)
        with o.em(Wf / 2, -Df / 2, 0, 90):
            o.parede(Df, .34, lambda x: 1.0 + .95 * x + onda(x, 4), queima=.45)
        for q, h_ in ((-1, 2.75), (1, 1.35)):              # contrafortes em degraus
            for z0, h1, p in ((0, h_ * .42, .40), (h_ * .40, h_ * .36, .30), (h_ * .74, h_ * .28, .20)):
                with o.em(q * Wf / 2, -Df / 2 - .14 - p / 2, z0):
                    o.quadra(.34, p, h1, t=.14, tras=False, cascalho=False, queima=.12, tosco=.7)
                o.talhada((q * Wf / 2, -Df / 2 - .15 - p / 2, z0 + h1 - .02), (.40, p + .07, .08), .1, 7)
        with m.em(-Wf / 2, -Df / 2 - .22, 2.80):
            cone(m, .23, .95, lambda u, v: .10 + .5 * (v > .75), semente=1, tw=.08, th=.09, passo=5)
        ze = Hf - .1
        pt = lambda u, v: (-Wf / 2 - .2 + 1.12 * v / 1.65, -(-Df / 2 - .35 + (1 - u) * (Df + .45)), ze + 1.42 * v / 1.65 - .06 * math.sin(math.pi * v / 1.65))
        pt2 = lambda u, v: (pt(u, v)[0], -pt(u, v)[1], pt(u, v)[2])
        telhado(m, lambda u, v: pt2(1 - u, v), lambda v: Df + .45, 1.65, lambda u, v: .08 + 1.1 * (v > .72 + .2 * math.sin(u * 9)))
        for y, f in ((-.72, 1), (-.25, 1), (.2, .8), (.66, 1)):
            trave(m, (-Wf / 2 - .15, y, ze - .06), (-Wf / 2 - .15 + 1.38 * f, y, ze - .06 + 1.74 * f), .052, quebrada=f < 1)
        trave(m, (.02, -.95, ze + 1.70), (0, .8, ze + 1.62), .07)
        trave(m, (.05, -.5, ze + 1.62), (1.35, -.62, ze + .1), .062)        # caibro que escorregou para a direita
        trave(m, (1.0, -1.0, .1), (.1, -.2, 1.9), .07)
    # torre do meio, rasgada da ponta esquerda à direita
    T, x0, y0 = 2.5, .05, .95
    alto = lambda x, y: 6.95 - .85 * np.maximum(x + T / 2 - .75, 0) ** 1.12 * 1.1 - .28 * (T / 2 - y) + .8 * onda(x * 1.3 + y, 3) - 1.1 * _suave(x, -.62, -.42) * _suave(x, 0., -.3)
    jan = ((1.55, .42, 3.55, 4.45), (1.95, .36, 2.3, 3.0))
    with o.em(x0, y0), m.em(x0, y0):
        for rot in range(0, 360, 90):
            g = math.radians(rot)
            f = lambda x, c=math.cos(g), s_=math.sin(g): alto((x - T / 2) * c + T / 2 * s_, (x - T / 2) * s_ - T / 2 * c)
            with o.em(rot=rot), o.em(-T / 2, -T / 2 + .2):
                o.parede(T, .40, f, jan if rot in (0, 90) else (), queima=.2)
            with o.em(rot=rot):
                for z in (3.3, 5.35):                          # cordão de cantaria, falhado
                    for i in range(8):
                        x = -T / 2 + (i + .5) * T / 8
                        if z < f(np.array([x + T / 2]))[0] - .3 and o.r.random() < .85:
                            o.talhada((x, -T / 2 - .03, z), (T / 8 * .98, .16, .10), .08, 6, queima=.15)
        for z in (1.2, 3.1, 4.7):                              # barrotes dos pisos
            for i in range(5):
                trave(m, (-T / 2 + .3 + i * .45, -T / 2 + .2, z), (-T / 2 + .3 + i * .45, T / 2 - (.2 if i < 2 else 1.1), z - (.0 if i < 2 else .5)), .06)
        with m.em(-.62, -T / 2 - .12, 5.98):
            pano(m, .66, 1.95, "ruina_pano", lambda u: .74 + .13 * math.sin(u * 9 + 1) + .10 * math.sin(u * 23) + .05 * math.sin(u * 51) - .25 * (abs(u - .82) < .09), ((.24, .52, .05), (.68, .74, .07), (.4, .16, .025)))
            tubo(m, "ruina_madeira", [(-.42, 0, .02), (0, 0, .03), (.43, 0, -.01)], [.026] * 3, 7)
        with tec.pose(m, -T / 2 + .22, -T / 2 + .22, 6.35, ry=10):
            tubo(m, "ruina_carvao", [(0, 0, 0), (0, .01, .6), (.02, 0, 1.25)], [.042, .036, .022], 7)
            for i, (c_, cai) in enumerate(((.66, .34), (.40, .22), (.74, .56))):       # restos da bandeira
                P = []
                for q in range(15):
                    u = q / 14
                    e = .075 * (1 - .8 * u ** 1.6) * (1 + .25 * math.sin(u * 19 + i))
                    p = (u * c_, .10 * math.sin(u * 7 + i * 2), 1.12 - i * .15 - cai * u ** 1.5)
                    P += [(p[0], p[1], p[2] - e), (p[0], p[1], p[2] + e)]
                m.faces("ruina_trapo", P, [(2 * q, 2 * q + 2, 2 * q + 3, 2 * q + 1) for q in range(14)], tom=.5)
    # a agulha no chão, tombada para a direita, com o lado de baixo amassado
    with tec.pose(m, 1.62, -3.42, .60, ry=97, rz=-20):
        cone(m, .98, 1.95, lambda u, v: .10 + .95 * (math.hypot((u - .69) * 4., (v - .40) * 1.9) < .30 + .05 * math.sin(u * 90)) + .9 * (v < .07 + .07 * math.sin(u * 31)) + .95 * (math.hypot((u - .82) * 4., (v - .12) * 2.) < .24), .32, 0., 5)
        tubo(m, "aco_ferro", [(0, 0, 1.85), (.02, 0, 2.1), (.10, .02, 2.36)], [.06, .035, .008])
        for i in range(8):
            a = math.pi * i / 4
            trave(m, (.8 * math.cos(a), .8 * math.sin(a), .12), (.72 * math.cos(a + .2), .72 * math.sin(a + .2), -.25 - .28 * ((i * 5) % 3)), .038)
    R = m.r
    for _ in range(46):                                        # vigas e caibros no entulho
        a, b = R.choice(((1.15, -2.9), (2.7, -1.2), (2.9, 1.), (2.3, -2.9), (-.3, -3.), (-1.5, -2.9), (.6, .3)))
        x, y, g, L = a + R.gauss(0, .55), b + R.gauss(0, .32), R.uniform(0, 6.28), R.uniform(.35, 1.25)
        z = float(talude(x, y))
        trave(m, (x, y, z), (x + L * math.cos(g), y + L * math.sin(g) * .7, z + R.uniform(-.1, .42)), R.uniform(.025, .060), n=6)
    for _ in range(400):                                       # telhas espalhadas
        a, b, e = R.choice(((1.6, -3.5, .8), (2.4, -3.0, .8), (-2.4, -3.2, .45), (.4, -3.3, .6), (-1., -3., .5)))
        x, y = a + R.gauss(0, e), b + R.gauss(0, e * .6)
        with tec.pose(m, x, y, float(talude(x, y)) + R.uniform(.03, .09), R.uniform(-24, 24), R.uniform(-24, 24), R.uniform(0, 360)):
            m.caixa("ruina_ardosia", (0, 0, 0), (R.uniform(.06, .11), R.uniform(.08, .16), .014), .003)
    for _ in range(130):
        a, b = R.choice(((1.0, -2.75), (2.6, -1.2), (.7, .3), (2.2, -2.8), (2.9, .9)))
        x, y, q = a + R.gauss(0, .36), b + R.gauss(0, .30), R.uniform(.03, .08)
        m.caixa("ruina_brasa", (x, y, float(talude(x, y)) + .03), (q, q, q * .6), .01, torto=3)
    o.monte(-3.8, 4.4, -4.1, 3.4, talude)
    return o, m


def trono(m):
    """Trono de carvalho: montantes torneados, espaldar em ponta, assento e encosto de pano azul pregado, com o losango do reino, já sem uma placa."""
    V = "ruina_madeira"
    for q in (-1, 1):
        for y, h in ((-.62, 1.42), (.55, 2.72)):
            z = np.linspace(0, h, 15)
            tubo(m, V, [(q * .74, y, a) for a in z], [.105 * (1 + .22 * math.sin(a * 9) * (.35 < a < h - .1)) for a in z], 10, rude=.03)
        m.bola("ruina_madeira", (q * .74, .55, 2.83), .15, 14)
        m.bola("ruina_madeira", (q * .74, -.62, 1.47), .125, 14)
        tubo(m, V, [(q * .74, -.80, 1.26), (q * .75, -.4, 1.34), (q * .74, .1, 1.31), (q * .74, .55, 1.36)], [.085, .10, .085, .075], 8, True, .05)     # braço
        trave(m, (q * .74, -.62, .28), (q * .74, .55, .30), .055, V, False)
        for i in range(4):
            tubo(m, V, [(q * .74, -.40 + i * .25, .80), (q * .74, -.40 + i * .25, 1.28)], [.04, .04], 7)
    for z, y in ((.72, -.62), (.26, -.62), (.72, .55), (1.05, .56), (2.42, .56)):
        trave(m, (-.74, y, z), (.74, y, z), .075, V, False)
    # espaldar: cinco tábuas de altura desigual, a quarta partida
    for i, h in enumerate((2.74, 3.02, 3.34, 2.38, 2.70)):
        x = -.56 + i * .28
        m.prisma(V, [(x - .132, 1.0), (x + .132, 1.0), (x + .132, h - .05 * (i >= 2) - .10 * (i == 3)), (x + .04, h + .06), (x - .132, h - .05 * (i < 2) - .16 * (i == 3))], .52 + .012 * (i % 2), .60, .2 + .15 * i)
    # estofo com volume, pregos e um rasgo
    def almofada(cx, cz, a, b, plano, falta):
        n, P, F = 22, [], []
        for i in range(n + 1):
            for j in range(n + 1):
                u, v = j / n * 2 - 1, i / n * 2 - 1
                alt = .10 * ((1 - u ** 6) * (1 - v ** 6)) ** .5 - .045 * math.exp(-(u * u + v * v) * 2.4) + .012 * math.sin(u * 9 + v * 4)
                P.append((cx + u * a, .50 - alt, cz + v * b) if plano else (cx + u * a, cz + v * b, .80 + alt))
        for i in range(n):
            for j in range(n):
                if not falta(j / n, i / n):
                    p = i * (n + 1) + j
                    F.append((p, p + 1, p + n + 2, p + n + 1))
        U = [((p % (n + 1)) / n, (p // (n + 1)) / n) for p in range(len(P))]
        m.faces("ruina_pano", P, F, [[U[p] if plano else (.2 + .6 * U[p][0], .80 + .18 * U[p][1]) for p in f] for f in F], tom=.5)
        for i in range(44):
            t = i / 11
            l, f = int(t), (t % 1) * 2 - 1
            u, v = ((f, -1), (1, f), (-f, 1), (-1, -f))[l]
            q = (cx + u * a * .95, .47, cz + v * b * .95) if plano else (cx + u * a * .95, cz + v * b * .95, .84)
            m.bola("aco_bronze", q, .022, 6)
    almofada(0, 1.70, .52, .62, True, lambda u, v: v > .80 + .12 * math.sin(u * 14) and u > .45)
    almofada(0, -.08, .66, .56, False, lambda u, v: False)


def arvore_morta(m, h=3.8):
    """Tronco queimado que se divide em galhos cada vez mais finos."""
    from mathutils import Vector
    R = m.r

    def ramo(p, d, L, r, nivel):
        n = 6
        P, q = [p], Vector(d)
        for _ in range(n):
            q = (q + Vector((R.gauss(0, .16), R.gauss(0, .16), R.gauss(.04, .10)))).normalized()
            P.append(P[-1] + q * L / n)
        fim = .55 if nivel < 3 else .15
        tubo(m, "ruina_carvao", P, [r * (1 - (1 - fim) * i / n) * (1.5 if nivel == 0 and i == 0 else 1) for i in range(n + 1)], 8 if nivel < 2 else 5)
        if nivel < 3:
            for i in range((5, 4, 3)[nivel]):
                k = R.randint(3 if nivel == 0 else 2, n)
                a = R.uniform(0, 6.28)
                lado = Vector((math.cos(a), math.sin(a), R.uniform(.25, .9)))
                ramo(P[k], (q * .5 + lado).normalized(), L * R.uniform(.38, .62), r * (1 - (1 - fim) * k / n) * R.uniform(.4, .62), nivel + 1)
    ramo(Vector((0, 0, -.15)), (R.uniform(-.1, .1), 0, 1), h * .72, .19, 0)


def lamacal(x, y, raio):
    """Chão do incêndio: barro pisado, cinza em manchas, poças rasas e grumos, sobre o terreno de atlas.py."""
    import bpy
    from castelo import Nos
    mat = bpy.data.materials["relevo_atlas"]
    N = Nos.__new__(Nos)
    N.t = mat.node_tree
    b = next(n for n in N.t.nodes if n.type == "BSDF_PRINCIPLED")
    pos = N.n("NewGeometry").outputs["Position"]
    r = lambda e, d=5.: N.n("TexNoise", Vector=pos, Scale=e, Detail=d, Roughness=.62).outputs[0]
    p = N.n("SeparateXYZ", i0=pos)
    dx, dy = N.conta("DIVIDE", N.conta("SUBTRACT", p.outputs[0], x), raio * 1.25), N.conta("DIVIDE", N.conta("SUBTRACT", p.outputs[1], y), raio)
    d = N.conta("POWER", N.conta("ADD", N.conta("MULTIPLY", dx, dx), N.conta("MULTIPLY", dy, dy)), .5)
    f = N.faixa(N.conta("ADD", d, N.conta("MULTIPLY", N.conta("SUBTRACT", r(.22, 6.), .5), 1.5)), 1.10, .62)
    barro = N.mistura(N.faixa(r(1.1), .36, .66), (.036, .028, .021), (.110, .084, .060))
    barro = N.mistura(N.faixa(r(5.5, 6.), .50, .70, 0, .7), barro, (.150, .118, .086))
    barro = N.mistura(N.faixa(r(.42, 6.), .48, .66, 0, .85), barro, N.mistura(N.faixa(r(3.1, 6.), .36, .64), (.070, .067, .064), (.245, .235, .225)))      # cinza
    barro = N.mistura(N.faixa(r(.8, 6.), .57, .68, 0, .9), barro, (.012, .011, .010))                                                              # queimado
    poca = N.conta("MULTIPLY", N.faixa(r(.33, 3.), .60, .645), f)
    barro = N.mistura(poca, barro, (.020, .018, .016))
    N.t.links.new(N.mistura(f, b.inputs["Base Color"].links[0].from_socket, barro), b.inputs["Base Color"])
    N.t.links.new(N.faixa(poca, 0., .8, .93, .10), b.inputs["Roughness"])
    alto = N.conta("ADD", N.conta("MULTIPLY", r(1.3, 6.), 1.), N.conta("MULTIPLY", r(6., 6.), .45))
    forca = N.conta("MULTIPLY", N.conta("SUBTRACT", 1., poca), N.faixa(f, 0., 1., .25, .85))
    ant = b.inputs["Normal"]
    ligado = {"Normal": ant.links[0].from_socket} if ant.links else {}
    N.t.links.new(N.n("Bump", Strength=forca, Distance=.22, Height=alto, **ligado).outputs[0], ant)


def queimar_capim():
    """O capim que sobrou perto do incêndio fica ralo, baixo e da cor da cinza."""
    import bpy
    for ob in bpy.data.objects:
        if ob.name.startswith("tufo"):
            ob.scale = [q * .60 for q in ob.scale]
    from castelo import Nos
    for nome in ("mapa_capim", "mapa_capim_seco", "hist_capim", "hist_capim_seco"):
        mat = bpy.data.materials.get(nome)
        b = mat and next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b and b.inputs["Base Color"].links:
            N = Nos.__new__(Nos)
            N.t = mat.node_tree
            r = N.n("TexNoise", Vector=N.n("NewGeometry").outputs["Position"], Scale=.6, Detail=4.).outputs[0]
            N.t.links.new(N.mistura(N.faixa(r, .35, .65, .42, .85), b.inputs["Base Color"].links[0].from_socket, (.066, .062, .046)), b.inputs["Base Color"])


def quebrar_serra():
    """Tira a cara de degrau da serra de historia.py: alturas desiguais, cristas e ravinas por cima dos bancos, e cor sem faixas retas."""
    import atlas, bpy
    from castelo import Nos
    me = next(ob for ob in bpy.data.objects if ob.name.startswith("chao")).data
    P = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    x, y, z = P.T
    f = _suave(z, 3., 16.) * (y > 60)
    alt = 1 + .42 * atlas.fractal(x / 46, y / 90, 91, 3)
    P[:, 2] = z * (1 + f * (alt - 1)) + f * (5.2 * atlas.fractal(x / 17, y / 17, 92, 5) + 6.5 * (atlas.arestas(x / 21 + z / 40, y / 34, 93, 5) - .38) + 1.4 * atlas.fractal(x / 3.6, y / 3.6, 94, 3))
    me.vertices.foreach_set("co", P.ravel())
    me.update()
    N = Nos.__new__(Nos)
    N.t = bpy.data.materials["relevo_atlas"].node_tree
    b = next(n for n in N.t.nodes if n.type == "BSDF_PRINCIPLED")
    pos = N.n("NewGeometry").outputs["Position"]
    r = lambda e, k, g=(0., 0., 0.): N.n("TexNoise", Vector=N.n("Mapping", i0=pos, Rotation=g, Scale=k).outputs[0], Scale=e, Detail=7., Roughness=.66, Distortion=.6).outputs[0]
    rocha = N.mistura(N.faixa(r(.11, (1.5, 1., .30), (0., .35, 0.)), .38, .62), (.070, .066, .064), (.215, .196, .170))
    rocha = N.mistura(N.faixa(r(.5, (1., 1., 1.)), .50, .68, 0, .6), rocha, (.050, .046, .042))
    onde = N.conta("MULTIPLY", N.n("Attribute", {"attribute_name": "rocha"}).outputs["Fac"], .72)
    N.t.links.new(N.mistura(onde, b.inputs["Base Color"].links[0].from_socket, rocha), b.inputs["Base Color"])


def faz_ruina(sc, c):
    h = _k()
    import atlas
    from mathutils import Matrix, Vector
    materiais()
    _trapo()
    k, g = c["terreno"]["predio"], -14
    M = Matrix.Translation((0, 0, .10)) @ Matrix.Rotation(math.radians(g), 4, "Z") @ Matrix.Scale(k, 4)
    o, m = ruina()
    o.criar("ruina", "ruina_pedra").em(0, 0, .10, g, k)
    h.Carimbo(m, "vigamento").em(0, 0, .10, g, k)
    quebrar_serra()
    lamacal(1., -9, 25)
    queimar_capim()
    P, R = pedras_soltas(), random.Random(8)

    def pedra(p, q, z=None):
        w = M @ Vector(p)
        P[R.randrange(len(P))].em(w.x, w.y, w.z if z is None else z, 0, q)
        ob = sc.collection.objects[-1]
        ob.rotation_euler = (R.uniform(-.7, .7), R.uniform(-.7, .7), R.uniform(0, 6.28))
    for p, q in o.soltas:
        pedra(p, q * k * 1.1)
    for a, b, e, n in ((1.15, -2.9, .62, 260), (2.7, -1.2, .62, 220), (2.9, 1.1, .6, 130), (2.3, -2.9, .6, 170), (-1.3, -2.85, .5, 80), (-.2, -3.0, .5, 110), (-2.7, -2.75, .5, 60), (.7, .4, .6, 110)):
        for _ in range(n):
            x, y = a + R.gauss(0, e), b + R.gauss(0, e * .72)
            q = .06 + .27 * R.random() ** 2.8
            z = float(talude(x, y))
            pedra((x, y, z + q * .12), q * k) if z > .02 else pedra((x, y, 0), q * k * .7, h.chao(c, *(M @ Vector((x, y, 0))).xy) + q * .5)
    for a, b, q in ((.55, -3.75, .42), (-.75, -3.65, .34), (.95, -4.15, .27), (-.25, -4.3, .22), (-1.75, -3.55, .30), (3.35, -3.5, .36), (3.75, -2.7, .44), (3.6, -1.9, .30), (.1, -3.45, .38), (4.3, -3.3, .24), (-3.4, -3.0, .26), (1.5, -4.9, .20)):
        pedra((a, b, 0), q * k, h.chao(c, *(M @ Vector((a, b, 0))).xy) + q * k * .22)          # silhares inteiros que caíram da torre
    for _ in range(620):                                       # o que rolou longe
        a, d = R.uniform(0, 6.28), 6. + abs(R.gauss(0, 6))
        x, y = d * math.cos(a) * 1.2, d * math.sin(a) * .9 - 2
        q = .09 + .50 * R.random() ** 4
        if y > -26:
            P[R.randrange(len(P))].em(x, y, h.chao(c, x, y) + q * .15, R.uniform(0, 360), q)
    lascas = [atlas.um(lambda m: [trave(m, (m.r.gauss(0, .7), m.r.gauss(0, .5), .04), (m.r.gauss(0, .9), m.r.gauss(0, .6), m.r.uniform(.03, .2)), m.r.uniform(.015, .05), n=4) for _ in range(7)], 40 + i, f"lascas{i}") for i in range(3)]
    for _ in range(60):
        a, d = R.uniform(0, 6.28), 6. + abs(R.gauss(0, 5))
        x, y = d * math.cos(a) * 1.2, d * math.sin(a) * .9 - 3
        lascas[R.randrange(3)].em(x, y, h.chao(c, x, y), R.uniform(0, 360), R.uniform(.7, 1.5))
    def torto(m):
        import tecnologias as tec
        with tec.pose(m, rx=6, ry=-6):
            trono(m)
    h.liso(atlas.um(torto, 21, "trono"), 40).em(-4.4, -13.4, h.chao(c, -4.4, -13.4) - .08, 26, 1.02)
    for _ in range(46):
        x, y, q = -4.2 + R.gauss(0, 1.5), -13.6 + R.gauss(0, 1.), .07 + .30 * R.random() ** 4
        P[R.randrange(len(P))].em(x, y, h.chao(c, x, y) + q * .2, R.uniform(0, 360), q)
    seca = [atlas.um(arvore_morta, 31 + i, f"tronco{i}") for i in range(4)]
    for i, (x, y, e_) in enumerate(((13.5, -9, 1.5), (-15, -4, 1.7), (17.5, 4, 1.9), (-19, 9, 1.8), (11.5, 12, 1.6), (-12.5, 16, 1.7), (22, 15, 2.), (24, -3, 1.8), (-25, 0, 1.9))):
        seca[i % 4].em(x, y, h.chao(c, x, y) - .05, i * 67, e_)
    # fogo só onde ainda há madeira: dentro da ala, na nave e no entulho da direita
    F = ((-.15, -1.55, .95, .85, 1.35), (.12, -1.35, .9, .6, 1.), (-.42, -1.4, .95, .5, .8), (1.55, -.65, 1.0, .7, .9), (2.55, -1.3, .5, .5, .75), (2.25, -2.6, .3, .42, .55), (1.1, .75, 3.2, .6, .9), (1.75, -2.3, .4, .4, .5), (-1.5, .4, 2.7, .45, .6), (2.75, .6, .4, .5, .7))
    for i, (x, y, z, w, a) in enumerate(F):
        for j in range(3):
            p = M @ Vector((x + (j - 1) * w * .28, y + .08 * j, z))
            fogo(sc, p.x, p.y, p.z, w * k * (1.1 if j == 1 else .75), a * k * (1.25 if j == 1 else .8), i * 3 + j)
    for x, y, z, w in ((.8, 1., 3.5, 900), (2.6, -3., 2.5, 380), (5.2, -5.6, 1.6, 260), (.3, 2, 9, 520), (-.4, -2.6, 4.0, 620)):
        h.lampada(sc, x, y, z, w, (1., .40, .12))
    h.lampada(sc, -6.5, -17, 4.5, 130, (1., .60, .34), 1.2)
    T = ((.036, .035, .038), (.150, .140, .140), (.25, .115, .055))
    h.fumaca(sc, 6.5, 2.6, 6.0, 26, 36, T, .88, 11, .30)
    h.fumaca(sc, -2.0, 5.5, 8.0, 20, 28, T, .62, 12, .26)
    h.fumaca(sc, 8.4, -3.8, 1.0, 9, 14, T, .50, 13, .28)
    h.fumaca(sc, 1.2, -3.2, 5.5, 9, 17, T, .42, 14, .30)


def _trapo():
    from predios import barracks as v
    N = v.novo("ruina_trapo")
    if N:
        c = N.mistura(N.faixa(v.ruido(N, 1.6, 5.), .36, .60), (.030, .078, .210), (.030, .028, .032))
        N.n("OutputMaterial", i0=N.n("BsdfPrincipled", Base_Color=c, Roughness=.95).outputs[0])


# ------------------------------------------------------------------ 3. a forja
def forja(o):
    """Forja encostada na muralha: boca em arco com aduelas, coifa em degraus e a chaminé baixa à esquerda."""
    reto = lambda q: (lambda u: np.full(np.shape(u), q))
    k = dict(alt=.40, larg=.74, passo=.055, cascalho=False)
    with o.em(-.25, 0):
        o.parede(6.5, 1.5, reto(5.44), ((3.25, 3.7, -.3, 4.55),), queima=.13, tras=False, **k)
    for s, r in ((-.25, 90), (6.25, 90)):
        with o.em(s, -.75, 0, r):
            o.parede(1.6, .5, reto(5.44), queima=.05, **k)
    for q in (0, 6):                                          # cunhais
        for i in range(12):
            w = .74 if (i + q) % 2 else .50
            o.talhada((q + (w / 2 - .32) * (1 if q == 0 else -1), -.76, i * .452), (w, .24, .44), .045, 9, queima=.05)
    for i in range(8):                                        # cimalha em peças
        o.talhada((-.32 + (i + .5) * .83, -.05, 5.42), (.82, 2., .30), .035, 10, queima=.08)
    for j in range(3):
        n = 7 - j
        for i in range(n):
            o.talhada((3 + (i - n / 2 + .5) * .74, .1, 5.68 + j * .27), (.75, 1.7 - j * .15, .31), .04, 8, tom=.1 + .3 * o.r.random(), queima=.28)
    with o.em(.42, .3, 5.6):
        o.quadra(1.0, 1.1, 1.0, t=.3, alt=.27, larg=.46, passo=.05, cascalho=False, queima=.35, tras=False)
        o.talhada((0, 0, .97), (1.26, 1.36, .18), .06, 10, queima=.45)
    with o.em(1.0, 1.2):                                      # fundo e soleira
        o.parede(4., .4, reto(5.), queima=.62, tras=False, **(k | dict(alt=.24, larg=.5)))
    with o.em(1.12, -.55):
        o.parede(3.76, .5, reto(1.10), queima=.22, tras=False, **(k | dict(alt=.33)))
    for i in range(5):
        o.talhada((1.5 + i * .75, -.1, 1.02), (.76, 1.5, .17), .05, 9, queima=.35)


def muralha(o):
    """Muralha de pedra irregular com ameias roídas e as duas torres nas margens."""
    k = dict(alt=.46, larg=.92, passo=.07, cascalho=False, queima=.03)
    R = o.r
    with o.em(-14.24, 0):
        o.parede(28.5, 1.5, lambda u: np.full(np.shape(u), 5.3), tras=False, **k)
    for i in range(17):
        x = -14.24 + i * 1.78 + .52
        a = R.uniform(.40, .62)
        o.talhada((x - .53 + a / 2, -.72, 5.34), (a, .56, .46), .06, 8)
        o.talhada((x + .53 - (1.05 - a) / 2, -.72, 5.34), (1.05 - a, .55, .47), .06, 8)
        if i not in (5, 12):                                  # duas ameias perderam a pedra de cima
            o.talhada((x, -.72, 5.79), (1.05, .54, .46), .06, 9, cortes=3)
            o.talhada((x, -.72, 6.23), (1.22, .68, .15), .07, 9)
    for i in range(36):                                       # cachorros sob o parapeito
        x = -14 + i * .8
        o.talhada((x, -.92, 4.72), (.34, .42, .50), .06, 7)
    for i in range(24):
        o.talhada((-14 + i * 1.2, -.94, 5.12), (1.21, .46, .22), .05, 8)
    for i in range(30):                                       # fiada contínua onde as ameias assentam
        o.talhada((-14 + i * .97, -.70, 4.98), (1.0, .66, .44), .045, 8)
    for x in (-10.6, 10.6):
        with o.em(x, -.3):
            o.quadra(3.9, 3.9, 9.7, t=.6, tras=False, **(k | dict(vaos={0: ((1.95, .62, 6.7, 8.1),)})))
            o.quadra(4.2, 4.2, 1.1, t=.6, tras=False, **k)
            for i in range(4):
                with o.em(rot=90 * i):
                    for j in range(7):
                        o.talhada((-1.95 + j * .65, -2.1, 9.05), (.32, .5, .55), .06, 7)
                    for j in range(5):
                        o.talhada((-1.9 + j * .95, -2.2, 9.55), (.94, .75, .24), .05, 8)
            with o.em(z=9.75):
                o.quadra(4.7, 4.7, .8, t=.55, tras=False, **k)
            for i in range(4):
                with o.em(rot=90 * i):
                    for j in range(5):
                        o.talhada((-1.92 + j * .96, -2.08, 10.16), (.99, .62, .42), .045, 8)
                    for j in range(4):
                        x_ = -1.85 + j * 1.23
                        o.talhada((x_, -2.08, 10.5), (.80, .56, .46), .06, 8)
                        if (i + j) % 5:
                            o.talhada((x_, -2.08, 10.94), (.78, .55, .44), .06, 8, cortes=3)
                            o.talhada((x_, -2.08, 11.36), (.92, .70, .15), .07, 8)


def espada(m, comp=4.65):
    """Espada de guerra, ponta em -Z e guarda em z = 0: fio com dentes, sulco, guarda forjada, couro cruzado e pomo em disco."""
    n, R = 90, m.r
    W = lambda z: .285 * (1 - .30 * z / comp) * (1 if z < comp * .9 else max(.06, 1 - ((z - comp * .9) / (comp * .1)) ** 1.6))
    dente = [0.] * (n + 1)
    for _ in range(15):
        i = R.randrange(4, n - 10)
        dente[i] = R.uniform(.008, .030)
    for q in (-1, 1):
        for f in (-1, 1):
            L = []
            for i in range(n + 1):
                z = comp * i / n
                w = W(z)
                e = .062 * (1 - .35 * z / comp)
                s_ = .30 * w * (1 if z < comp * .68 else max(0, 1 - (z - comp * .68) / (comp * .06)))
                x = w - (dente[i] if q > 0 else dente[n - i])
                L.append([(q * x, 0, -z), (q * w * .80, f * e * .62, -z), (q * (s_ + .02), f * e, -z), (q * s_ * .75, f * e * .60, -z), (0, f * e * (.45 if s_ else 1.), -z)])
            P = [p for l in L for p in l]
            for j, mat in enumerate(("aco_fio", "aco_lamina", "aco_lamina", "aco_lamina")):
                F = [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(n)]
                m.faces(mat, P, F if q * f > 0 else [t[::-1] for t in F], tom=.5)
    # guarda: barra que afina, cai e termina em volta achatada
    for q in (-1, 1):
        t = np.linspace(0, 1, 13)
        tubo(m, "aco_bronze", [(q * (.10 + 1.42 * a), 0, .10 - .46 * a ** 2) for a in t], [.150 - .062 * a for a in t], 12, True, .03)
        aneis(m, "aco_bronze", [(-.13, .06, .10, q * 1.58), (-.09, .13, .12, q * 1.58), (.0, .165, .13, q * 1.58), (.09, .13, .12, q * 1.58), (.13, .06, .10, q * 1.58)] and [(z - .37, a, b, q * 1.58) for z, a, b in ((-.15, .05, .08), (-.10, .13, .11), (0, .165, .12), (.10, .13, .11), (.15, .05, .08))], 20, 2.2)
    aneis(m, "aco_bronze", [(-.17, .16, .10, 0), (-.13, .27, .145, 0), (.20, .27, .15, 0), (.26, .17, .12, 0)], 32, 7.)
    aneis(m, "aco_lamina", [(-.42, .015, .076, 0), (-.16, .19, .085, 0)], 20, 6.)
    # punho: madeira encourada, com tira cruzada e dois anéis
    z = np.linspace(.24, 1.52, 22)
    aneis(m, "forja_couro", [(a, .135 + .022 * math.sin((a - .24) / 1.28 * math.pi), .115 + .018 * math.sin((a - .24) / 1.28 * math.pi), 0) for a in z], 24, 2.4)
    for s in (-1, 1):
        a = np.linspace(0, 1, 130)
        tubo(m, "forja_tira", [((.150 + .02 * math.sin(math.pi * q)) * math.cos(s * 38 * q), (.128 + .016 * math.sin(math.pi * q)) * math.sin(s * 38 * q), .27 + 1.2 * q) for q in a], [.017] * 130, 5, rude=.04)
    for a in (.24, .86, 1.50):
        aneis(m, "aco_bronze", [(a - .045, .165, .145, 0), (a, .182, .160, 0), (a + .045, .165, .145, 0)], 28, 2.3)
    # pomo em disco com o losango gravado
    P, F, kk = [], [], 40
    for y, r in ((-.17, .16), (-.15, .245), (-.075, .30), (.075, .30), (.15, .245), (.17, .16)):
        P += [(r * math.cos(2 * math.pi * j / kk), y, 1.84 + r * math.sin(2 * math.pi * j / kk)) for j in range(kk)]
    F = [(i * kk + j, i * kk + (j + 1) % kk, (i + 1) * kk + (j + 1) % kk, (i + 1) * kk + j) for i in range(5) for j in range(kk)] + [tuple(range(kk)), tuple(range(6 * kk - 1, 5 * kk - 1, -1))]
    m.faces("aco_bronze", P, F, tom=.5)
    m.prisma("forja_esmalte", [(0, 1.70), (.10, 1.84), (0, 1.98), (-.10, 1.84)], -.182, -.165, .5)
    aneis(m, "aco_bronze", [(2.12, .07, .07, 0), (2.19, .085, .085, 0), (2.24, .05, .05, 0)], 16, 2.)


def bigorna(m):
    """Bigorna de um só corpo, de pés abertos e cintura fina, mesa gasta e chifre, sobre um cepo rachado com aro de ferro."""
    r0 = [m.r.uniform(-.035, .035) for _ in range(64)]
    V, F, U, n = [], [], [], 64
    H = (0, .12, .4, .75, .96, 1.0)
    for z, r in zip(H, (1.42, 1.36, 1.29, 1.25, 1.24, 1.20)):
        for j in range(n):
            g = 2 * math.pi * j / n
            q = r + r0[j] + .05 * math.sin(3 * g + 1) + .03 * math.sin(7 * g) - (.16 if j in (47, 12) else 0) * (.4 + .6 * z)
            V.append((q * math.cos(g), q * math.sin(g), z + .012 * math.sin(5 * g)))
    for i in range(len(H) - 1):
        for j in range(n):
            l = (j + 1) % n
            F.append((i * n + j, i * n + l, (i + 1) * n + l, (i + 1) * n + j))
            U.append([(j * .13, H[i]), (j * .13 + .13, H[i]), (j * .13 + .13, H[i + 1]), (j * .13, H[i + 1])])
    F.append(tuple((len(H) - 1) * n + j for j in range(n)))
    U.append([(V[i][0] * .5, V[i][1]) for i in F[-1]])
    m.faces("forja_madeira", V, F, U, tom=.45)
    for z, a in ((.24, 1.40), (.72, 1.31)):
        P = [(a * math.cos(g), a * math.sin(g), z) for g in np.linspace(0, 2 * math.pi, 60)]
        for dz in (-.045, 0, .045):
            tubo(m, "aco_ferro", [(x, y, z + dz) for x, y, _ in P], [.048] * 60, 6, True, .04)
        for g in (-101, -94, -60, -22, 25):
            m.bola("aco_ferro", (1.03 * a * math.cos(math.radians(g)), 1.03 * a * math.sin(math.radians(g)), z), .045, 10)
    z0 = .99
    C = [(0, 1.10, .74), (.05, 1.14, .77), (.20, 1.12, .76), (.30, 1.00, .68), (.42, .80, .56), (.60, .60, .46), (.80, .52, .42), (.98, .58, .44), (1.10, .78, .50), (1.20, 1.02, .56), (1.26, 1.16, .60), (1.32, 1.20, .62), (1.62, 1.22, .63)]
    aneis(m, "aco_ferro", [(z0 + z, a, b, -.10) for z, a, b in C], 64, 6.)
    aneis(m, "aco_mesa", [(z0 + z, a, b, -.12) for z, a, b in ((1.60, 1.25, .645), (1.63, 1.27, .655), (1.71, 1.265, .65), (1.735, 1.235, .625))], 64, 9.)
    t = np.linspace(0, 1, 16)                                 # chifre, seção redonda que sobe
    aneis(m, "aco_ferro", [(1.02 + 1.02 * a, .53 * (1 - a) ** .62 + .035, .34 * (1 - a) ** .62 + .035, z0 + 1.30 + .24 * a) for a in t], 40, 2.3, eixo="x")
    aneis(m, "aco_ferro", [(-1.62 + .3 * a, .34 + .28 * a, .10 + .08 * a, z0 + 1.52) for a in t[::3]], 32, 6., eixo="x")
    m.caixa("ruina_carvao", (-.95, .1, z0 + 1.73), (.17, .17, .012), .002)
    m.caixa("ruina_carvao", (-.1, 0, z0 + 1.725), (.62, .20, .018), .004)
    with m.em(-.1, 0, 7.02):                                  # a ponta entra na mesa
        espada(m)


def escudo(m):
    """Escudo de cavaleiro: tábuas curvas, couro costurado na borda, umbo e reforços de ferro, talhos na pintura."""
    n, k = 40, 52
    W = lambda v: 1.02 * (1 if v < .34 else max(0., 1 - ((v - .34) / .66) ** 2.15) ** .82)        # v = 0 no topo, 1 na ponta
    pt = lambda u, v, y=0.: (u * W(v), .30 * (u * W(v)) ** 2 - .10 * math.sin(v * 3.1) + y, 1.30 - 2.62 * v + .05 * (1 - u * u) * (v < .5) * (1 - 2 * v))
    P = [pt(j / n * 2 - 1, min(i / k, .995)) for i in range(k + 1) for j in range(n + 1)]
    F = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(k) for j in range(n)]
    uv = lambda p: ((p % (n + 1)) / n * 2 - 1, .84 - (p // (n + 1)) / k * 2)
    m.faces("escudo_pintado", P, [f[::-1] for f in F], [[uv(p) for p in f[::-1]] for f in F], tom=.5)
    m.faces("forja_madeira", [(x, y + .09, z) for x, y, z in P], F, [[(P[p][0], P[p][2]) for p in f] for f in F], tom=.4)
    volta = [pt(-1 + 2 * i / 16, 0) for i in range(16)] + [pt(1, .985 * i / 40) for i in range(40)] + [pt(0, 1.)] + [pt(-1, .985 * (1 - i / 40)) for i in range(40)] + [pt(-1, 0)]
    tubo(m, "forja_couro", [(x, y + .035, z) for x, y, z in volta], [.082] * len(volta), 10, rude=.05)
    for i, (x, y, z) in enumerate(volta[:-1]):
        if i % 2 == 0:
            m.bola("aco_ferro", (x * .955, y - .045, z * .975), .026, 8)
    for a in (0, 90):                                          # cruz de ferro sob o umbo
        P = [((t if a == 0 else 0), .30 * (t if a == 0 else 0) ** 2 - .125, .24 + (t if a else 0)) for t in np.linspace(-.52, .52, 9)]
        for d in (-.05, 0, .05):
            tubo(m, "aco_ferro", [(x + (d if a else 0), y, z + (0 if a else d)) for x, y, z in P], [.030] * 9, 6, True, .05)
    V, F, q = [], [], 30
    for y, r in ((-.10, .36), (-.135, .355), (-.15, .27), (-.22, .245), (-.29, .19), (-.335, .11), (-.35, .03)):
        V += [(r * math.cos(2 * math.pi * j / q), y, .24 + r * math.sin(2 * math.pi * j / q)) for j in range(q)]
    F = [(i * q + j, i * q + (j + 1) % q, (i + 1) * q + (j + 1) % q, (i + 1) * q + j) for i in range(6) for j in range(q)] + [tuple(6 * q + j for j in range(q))]
    m.faces("aco_mesa", V, F, tom=.5)
    for j in range(8):
        m.bola("aco_ferro", (.315 * math.cos(j * .785), -.15, .24 + .315 * math.sin(j * .785)), .032, 8)


def cavalete(m):
    import tecnologias as tec
    V = "forja_madeira"
    for s in (-1, 1):
        trave(m, (s * .95, -.36, 0), (s * .40, .32, 3.30), .085, V, False)
    trave(m, (.05, 1.25, 0), (0, .34, 3.25), .08, V, False)
    trave(m, (-.62, .28, 3.02), (.62, .30, 3.05), .07, V, False)
    trave(m, (-1.0, -.38, .72), (1.02, -.36, .70), .095, V, False)
    trave(m, (0, -.2, .72), (.02, 1.02, .74), .055, V, False)
    for s in (-1, 1):
        tubo(m, "forja_tira", [(s * .80 + .13 * math.cos(a), -.36 + .15 * math.sin(a), .66 + .01 * a) for a in np.linspace(0, 19, 50)], [.022] * 50, 5)
    with tec.pose(m, 0, -.24, 2.14, rx=-12):
        escudo(m)


def braseiro(m):
    """Cesto de ferro batido com lenha."""
    I = "aco_ferro"
    aneis(m, I, [(0, .34, .34, 0), (.06, .36, .36, 0), (.12, .20, .20, 0), (.24, .17, .17, 0), (.34, .42, .42, 0), (.46, .72, .72, 0), (.52, .78, .78, 0)], 32, 2.)
    for z, r in ((.56, .80), (.86, .92), (1.08, .98)):
        P = [(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 40)]
        tubo(m, I, P, [.036] * 40, 6, True, .06)
    for i in range(14):
        a = 2 * math.pi * i / 14 + m.r.uniform(-.03, .03)
        tubo(m, I, [(q * math.cos(a), q * math.sin(a), z) for q, z in ((.74, .46), (.86, .74), (.97, 1.08), (1.07, 1.24 + m.r.uniform(-.04, .04)))], [.036, .034, .034, .014], 6, True, .06)
    for i in range(11):
        a, z = i * 2.4, .55 + .05 * i
        trave(m, (-.62 * math.cos(a), -.62 * math.sin(a), z), (.66 * math.cos(a), .66 * math.sin(a), z + .22), .085, "ruina_carvao" if i % 3 else "forja_madeira", n=5)
    for _ in range(120):
        a, r, q = m.r.uniform(0, 6.28), .72 * m.r.random() ** .5, m.r.uniform(.06, .15)
        m.caixa("ruina_brasa", (r * math.cos(a), r * math.sin(a), .54 + m.r.uniform(0, .22)), (q, q, q * .7), .02, torto=3)


def lajeado():
    """Pátio de lajes desiguais, gastas e afundadas, com terra nas juntas."""
    o = Obra(77)
    nx, ny, e = 620, 690, .82
    x, y = (a.ravel() for a in np.meshgrid(np.linspace(-13, 13, nx), np.linspace(-15, 9.5, ny)))
    X, Y = (x + .16 * o.fr(x * .9, y * .9, 3, 3)) / e, (y + .16 * o.fr(x * .9, y * .9, 4, 3)) / e
    G = o.S.uniform(.12, .88, (3, 60, 60))
    ix, iy = np.floor(X).astype(int), np.floor(Y).astype(int)
    D = np.stack([np.hypot(ix + a + G[0][(ix + a) % 60, (iy + b) % 60] - X, iy + b + G[1][(ix + a) % 60, (iy + b) % 60] - Y) for a in (-1, 0, 1) for b in (-1, 0, 1)])
    T = np.stack([G[2][(ix + a) % 60, (iy + b) % 60] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    i = D.argsort(0)
    d1, d2, tom = np.take_along_axis(D, i[:1], 0)[0], np.take_along_axis(D, i[1:2], 0)[0], np.take_along_axis(T, i[:1], 0)[0]
    b = (d2 - d1) * e
    z = .06 * _suave(b, .02, .16) + .05 * (tom - .5) + .022 * o.fr(x * 1.7, y * 1.7, 6, 4) + .05 * o.ru(x * .3, y * .3, 7) - .10
    idx = np.arange(nx * ny).reshape(ny, nx)
    F = np.stack((idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]), -1).reshape(-1, 4)
    fu = .55 * np.exp(-((np.hypot(x, (y - 2.6) * .9) / 3.6) ** 2)) + .06
    o.juntar(np.stack((x, y, z), 1), F, np.stack(((tom * 1.37) % 1, 1 - _suave(b, .05, .17), fu, 0 * x), 1))
    return o


def faz_guarda(sc, c):
    h = _k()
    import atlas, bpy
    from mathutils import Vector
    from predios import barracks as v
    materiais()
    _trapo()
    for nome, cor, rug, met in (("aco_fio", (.62, .62, .61), .22, .95), ("forja_tira", (.20, .115, .058), .8, 0.), ("forja_esmalte", (.012, .040, .150), .3, 0.)):
        N = v.novo(nome)
        q = N.mistura(N.faixa(v.ruido(N, 6., 6.), .40, .66), v.esc(cor, .55), v.esc(cor, 1.15))
        N.n("OutputMaterial", i0=N.n("BsdfPrincipled", Base_Color=q, Roughness=rug, Metallic=met).outputs[0])
    lajeado().criar("patio", "forja_pedra", 60).em(0, 0, 0)
    piso = bpy.data.materials["forja_pedra"].copy()          # o mesmo calçado, mais escuro e úmido
    piso.name = "forja_piso"
    N = h.Nos.__new__(h.Nos)
    N.t = piso.node_tree
    b = next(n for n in N.t.nodes if n.type == "BSDF_PRINCIPLED")
    N.t.links.new(N.mistura(.64, b.inputs["Base Color"].links[0].from_socket, (.030, .027, .025)), b.inputs["Base Color"])
    N.t.links.new(N.faixa(v.ruido(N, .55, 5.), .46, .64, .88, .34), b.inputs["Roughness"])
    bpy.data.meshes["patio"].materials[0] = piso

    o = Obra(6)
    forja(o)
    o.criar("forja", "forja_pedra").em(-3.0, 5.6, 0)
    o = Obra(7)
    muralha(o)
    o.criar("muralha", "forja_pedra").em(0, 9.8, 0)
    h.liso(atlas.um(bigorna, 5, "bigorna"), 40).em(0, 0, 0, -10, 1.)
    esc_ = h.liso(atlas.um(cavalete, 9, "escudo"), 40)
    esc_.em(-3.35, .7, 0, 17, .94)
    esc_.em(3.85, .9, 0, -17, .94)

    def bandeira(m):
        pano(m, 2.05, 2.55, "forja_pano", lambda u: .95 - .10 * abs(u - .5) + .025 * math.sin(u * 31) + .015 * math.sin(u * 77), ((.82, .78, .05), (.2, .60, .035)), .10, 60)
        tubo(m, "forja_madeira", [(-1.22, 0, .03), (0, 0, .05), (1.22, 0, .02)], [.05] * 3, 8)
        for s in (-1, 1):
            m.bola("aco_ferro", (s * 1.24, 0, .03), .085, 12)
    for i, x in enumerate((-5.7, 5.7)):
        h.liso(atlas.um(bandeira, 20 + i, f"bandeira{i}"), 70).em(x, 8.62, 4.75)
    pe = Obra(11)
    pe.quadra(1.15, 1.15, 1.9, t=.4, alt=.27, larg=.48, passo=.04, cascalho=False, tras=False, queima=.06)
    pe.talhada((0, 0, -.05), (1.55, 1.55, .34), .035, 14, queima=.05)
    pe.talhada((0, 0, 1.86), (1.42, 1.42, .20), .05, 14, queima=.25)
    pe = pe.criar("pe", "forja_pedra")
    cesto = h.liso(atlas.um(braseiro, 10, "braseiro"), 40)
    for i, x in enumerate((-5.6, 5.6)):
        pe.em(x, 3.3, 0, 7 * (1 - 2 * i))
        cesto.em(x, 3.3, 2.06, 40 * i, 1.1)
        for j, (dx, w, a) in enumerate(((0, 1.9, 2.5), (-.42, 1.2, 1.6), (.45, 1.25, 1.75), (.1, 1.4, 1.3))):
            fogo(sc, x + dx, 3.3 - .1 * j, 2.62, w, a, i * 4 + j, vento=.06 - .12 * i)
        h.lampada(sc, x, 2.7, 4.3, 980, (1., .41, .125), .5)
        h.lampada(sc, x * .92, 6.4, 5.4, 250, (1., .40, .12), .8)          # a chama na muralha e no estandarte
    # carvão aceso no fundo da forja, com chama baixa
    def carvao(m):
        R = m.r
        for _ in range(420):
            q = R.uniform(.08, .24)
            x = max(-1.6, min(1.6, R.gauss(0, .8)))
            m.caixa(R.choice(("ruina_brasa", "ruina_carvao", "ruina_brasa")), (x, R.uniform(-.55, .6), 1.14 + .34 * math.exp(-x * x) * R.random()), (q, q * R.uniform(.7, 1.2), q * .75), .02, torto=3)
        for i in range(7):
            trave(m, (R.uniform(-1.4, -.2), R.uniform(-.3, .3), 1.3), (R.uniform(.2, 1.4), R.uniform(-.3, .3), 1.5 + R.uniform(0, .3)), .085, n=6)
    atlas.um(carvao, 12, "carvao").em(0, 5.5, 0)
    for j, (x, w, a) in enumerate(((0, 2., 2.3), (-.85, 1.4, 1.9), (.9, 1.5, 2.1), (-1.35, .9, 1.1), (1.35, .9, 1.2), (.35, 1.3, 1.5))):
        fogo(sc, x, 5.7 - .09 * j, 1.25, w, a, j + 2)
    h.lampada(sc, 0, 4.6, 2.9, 1650, (1., .41, .125), .7)
    h.lampada(sc, 0, 5.9, 2.4, 260, (1., .36, .09), .5)
    # frio de fora: o aço e as arestas pedem o que refletir
    for x, y, z, w, cor, lado in ((-11, -9, 6.5, 520, (.58, .72, 1.), 5.), (9, -11, 6, 430, (1., .50, .22), 5.), (0, -12, 11, 260, (.55, .68, 1.), 7.)):
        ob = bpy.data.objects.new("painel", bpy.data.lights.new("painel", "AREA"))
        ob.data.energy, ob.data.color, ob.data.size, ob.location = w, cor, lado, (x, y, z)
        ob.rotation_euler = (Vector((0, 0, 4.0)) - ob.location).to_track_quat("-Z", "Y").to_euler()
        ob.visible_camera = False
        sc.collection.objects.link(ob)
    P, R = pedras_soltas(5), random.Random(4)
    for p in P:
        p.me.materials[0] = bpy.data.materials["forja_pedra"]
    for _ in range(170):                                       # cascalho no pé dos muros e entre as lajes
        perto = R.random() < .6
        x, y = R.uniform(-9, 9), (8.6 - abs(R.gauss(0, .35)) if perto else R.uniform(-6, 7))
        q = .04 + (.22 if perto else .10) * R.random() ** 3
        P[R.randrange(5)].em(x, y, q * .2, R.uniform(0, 360), q)
    h.fumaca(sc, -2.5, 6.0, 6.6, 9, 11, ((.022, .023, .032), (.080, .068, .078)), .75, 61, .25, escala=2.8)
    faisca = atlas.um(lambda m: [m.caixa("ruina_brasa", (m.r.gauss(0, 1.5), m.r.gauss(0, .5), m.r.uniform(1.6, 6.8)), (.026,) * 3, .003) for _ in range(34)], 12, "faiscas")
    faisca.em(0, 3.6, 0)


CENAS_RUINA = {
    "fallen-empire": dict(
        descricao="O ocaso do velho império: o Palácio em ruína depois do incêndio, com a alvenaria grossa desabada, o miolo de cascalho à vista, as vigas em carvão, a agulha de ardósia no chão e o trono de carvalho e pano azul no barro com cinza, sob a tempestade.",
        px=INTRO, camera=(0, -40, 7.5), alvo=(.6, 0, 6.6), fov=44, alcance=(9, 420), faz=faz_ruina, exposicao=.55,
        sol=(-.75, -.42, .50), sol_forca=3.6, sol_cor=(.92, .86, .84), sol_mole=6,
        horizonte=(.27, .238, .230), brilho=(.60, .33, .165), brilho_em=(.35, 1, .02), brilho_foco=14, topo=(.048, .058, .078), topo_em=.36,
        nuvens=(.36, .60), nuvem_sombra=(.036, .042, .055), nuvem_luz=(.215, .20, .208), nuvem_escala=1.0, nuvem_forca=.95,
        luz_baixa=(.42, .37, .36), luz_alta=(.46, .54, .70), luz=.60, nevoa=(.0036, .005, 5., 34),
        terreno=dict(semente=7, predio=2.25, castelos=[("clareira", 0, 0)], clareira=7., estrada=1.6, neve=99, mata_ate=170, soltas=0, moitas=0, pedras=40, tufos=620,
                     serras=[([(-104, 150), (-74, 160)], 66, 44, 2), ([(-58, 172), (-8, 190)], 30, 34, 4), ([(22, 190), (64, 176)], 30, 32, 4), ([(84, 158), (126, 138)], 60, 44, 3)],
                     matas=[(-44, 38, 20, 14), (48, 44, 20, 16)], pinhal=.6, manchas=[(0, 0, 60, (.095, .088, .066), .55, .5)])),
    "royal-guard": dict(
        descricao="A guarda e a lâmina ancestral: noite no pátio da forja, a espada de guerra cravada na bigorna gasta diante do fogo, entre escudos de madeira e couro em cavaletes e braseiros, com a muralha de pedra irregular e os estandartes atrás.",
        px=INTRO, camera=(0, -16.4, 4.6), alvo=(0, 0, 4.5), fov=42, alcance=(9, 100), faz=faz_guarda, exposicao=.5,
        sol=(-.62, -.55, .56), sol_forca=.6, sol_cor=(.66, .74, 1.), sol_mole=4,
        horizonte=(.060, .042, .064), brilho=(.25, .092, .047), brilho_em=(.35, 1, .04), brilho_foco=9, topo=(.0065, .0115, .033), topo_em=.42,
        nuvens=(.42, .68), nuvem_sombra=(.009, .0115, .026), nuvem_luz=(.110, .054, .058), nuvem_forca=.85,
        luz_baixa=(.42, .34, .36), luz_alta=(.26, .38, .74), luz=.22, nevoa=(.002, .006, 3., 18)),
}
