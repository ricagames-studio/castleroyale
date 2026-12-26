"""Serraria: moinho de tábua gasta com roda d'água na levada de pedra, serra pequena na bancada, toras e tábuas serradas.

Tem também a tábua velha, o telhado e a parede de tábuas soltas que o Armazém usa."""
import math
from contextlib import contextmanager

from mathutils import Matrix, Vector

from castelo import Malha, capim
from predios import barracks as velho
from predios.quarry import pedregulho

COR = {
    "lumber_telhado": (.17, .14, .11),
    "lumber_parede": (.15, .085, .045),
    "lumber_viga": (.12, .066, .034),
    "lumber_roda": (.50, .355, .215),
    "lumber_molhada": (.075, .046, .026),
    "lumber_casca": (.185, .108, .060),
    "lumber_corte": (1., .80, .50),
    "lumber_fresca": (.66, .43, .20),
    "lumber_agua": (.045, .075, .058),
    "lumber_espuma": (.62, .68, .64),
    "lumber_aco": (.55, .55, .54),
    "lumber_serragem": (.50, .33, .16),
    "lumber_chao": (.19, .125, .065),
    "lumber_vao": (.014, .010, .008),
    "lumber_junco": (.16, .20, .05),
}
TIPO = {"lumber_telhado": "madeira", "lumber_parede": "madeira", "lumber_viga": "madeira", "lumber_roda": "madeira", "lumber_molhada": "madeira",
        "lumber_casca": "madeira", "lumber_corte": "madeira", "lumber_fresca": "madeira", "lumber_agua": "agua", "lumber_aco": "metal",
        "lumber_serragem": "terra", "lumber_chao": "terra"}
Y_LEVADA = -2.16         # eixo da levada, que corre em X pela frente do lote
CINZAS = ((.110, .086, .064), (.205, .172, .136), (.300, .262, .212), (.235, .180, .122), (.385, .340, .280), (.60, .41, .215))   # a última é tábua nova


# ------------------------------------------------------------------ materiais
def tabua_velha(nome, cores, musgo=.35, forca=.5, pe=True):
    """Tábuas soltas: cada uma sorteia a cor; veio ao longo de V, nós, água escorrida, musgo e pé úmido."""
    N = velho.novo(nome)
    if not N:
        return
    tom = N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"]
    r = N.n("ValToRGB", i0=tom)
    q = r.color_ramp
    q.elements[0].color, q.elements[1].color = (*cores[0], 1), (*cores[-1], 1)
    for i, x in enumerate(cores[1:-1]):
        q.elements.new((i + 1) / (len(cores) - 1)).color = (*x, 1)
    v = N.n("VectorMath", {"operation": "ADD"}, i0=N.n("UVMap").outputs[0], i1=N.n("CombineXYZ", i0=N.conta("MULTIPLY", tom, 37.), i1=N.conta("MULTIPLY", tom, 53.)).outputs[0]).outputs[0]
    veio = velho.ruido(N, 1., 5., N.n("Mapping", i0=v, Scale=(24., 1.5, 1.)).outputs[0])
    c = N.mistura(N.faixa(veio, .46, .66, 0, .70), r.outputs[0], velho.esc(cores[0], .55))
    c = N.mistura(N.faixa(velho.ruido(N, 1., 2., N.n("Mapping", i0=v, Scale=(5., 2.2, 1.)).outputs[0]), .66, .74, 0, .7), c, velho.esc(cores[0], .5))
    c = N.mistura(N.faixa(velho.ruido(N, .9), .46, .70, 0, .45), c, velho.esc(cores[1], .60))
    m = N.conta("MULTIPLY", N.faixa(velho.ruido(N, 1.1, 5.), .52, .64), N.faixa(velho.ruido(N, 6., 5.), .42, .58, 0, musgo))
    c = N.mistura(m, c, (.070, .082, .024))
    if pe:
        c = N.mistura(N.conta("MULTIPLY", N.faixa(velho.altura(N), .1, .8, .7, 0.), N.faixa(velho.ruido(N, 3.), .30, .56)), c, (.040, .032, .020))
    velho.fechar(N, c, .86, veio, forca)


def material_agua(x0):
    """Água funda e parda; espuma em fios corrente abaixo da roda (x0 = eixo da roda, em X do modelo)."""
    N = velho.novo("lumber_agua")
    if not N:
        return
    ob = N.n("TexCoord").outputs["Object"]
    x = N.n("SeparateXYZ", i0=ob).outputs[0]
    onda = velho.ruido(N, 1., 5., N.n("Mapping", i0=ob, Scale=(1.6, 7., 1.)).outputs[0])
    c = N.mistura(N.faixa(onda, .36, .66), (.048, .092, .078), (.165, .260, .215))
    c = N.mistura(N.faixa(onda, .62, .72, 0, .55), c, (.30, .36, .33))
    perto = N.conta("MULTIPLY", N.faixa(x, x0 - .5, x0 + .35), N.faixa(x, x0 + .7, x0 + 2.9, 1., 0.))
    fio = velho.ruido(N, 1., 6., N.n("Mapping", i0=ob, Scale=(2.4, 6.5, 1.)).outputs[0], .7)
    c = N.mistura(N.conta("MULTIPLY", perto, N.faixa(fio, .47, .60, 0, .9)), c, COR["lumber_espuma"])
    velho.fechar(N, c, .16, onda, .5, 0., .5)


def material_corte():
    """Topo de tora: anéis, rachas e a beira escura da casca."""
    N = velho.novo("lumber_corte")
    if not N:
        return
    tom = N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"]
    uv = N.n("UVMap").outputs[0]
    p = N.n("VectorMath", {"operation": "ADD"}, i0=uv, i1=N.n("VectorMath", {"operation": "SCALE"}, i0=N.n("TexNoise", Vector=uv, Scale=7.).outputs[1], Scale=.05).outputs[0]).outputs[0]
    d = N.n("VectorMath", {"operation": "LENGTH"}, i0=p).outputs[1]
    anel = N.conta("SINE", N.conta("MULTIPLY", d, 170.))
    a = COR["lumber_corte"]
    c = N.mistura(tom, velho.esc(a, .84), velho.esc(a, 1.08))
    c = N.mistura(N.faixa(anel, -.2, .9, 0, .30), c, velho.esc(a, .46))
    c = N.mistura(N.faixa(d, .02, .10, .55, 0.), c, velho.esc(a, .38))
    c = N.mistura(N.faixa(velho.ruido(N, 6.), .50, .70, 0, .3), c, (.45, .33, .21))
    velho.fechar(N, c, .9, velho.ruido(N, 20.), .3, sombra=.45)


def material_casca():
    """Casca de sulcos compridos, com lascas de lenho à mostra."""
    N = velho.novo("lumber_casca")
    if not N:
        return
    a = COR["lumber_casca"]
    uv = N.n("UVMap").outputs[0]
    sulco = velho.ruido(N, 1., 5., N.n("Mapping", i0=uv, Scale=(13., 1.8, 1.)).outputs[0])
    c = N.mistura(N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"], velho.esc(a, .70), velho.esc(a, 1.45))
    c = N.mistura(N.faixa(sulco, .42, .58, .85, 0.), c, velho.esc(a, .22))
    c = N.mistura(N.faixa(velho.ruido(N, 2.3), .50, .66, 0, .5), c, (.15, .135, .105))
    c = N.mistura(N.conta("MULTIPLY", N.faixa(velho.ruido(N, 1.7), .60, .63), N.faixa(sulco, .40, .50, 0, .85)), c, (.42, .25, .12))
    velho.fechar(N, c, .95, sulco, .9)


def tinta(x0=-.8):
    velho.envelhecer()
    velho.pedra_velha("pedra", (.33, .295, .24), (.19, .168, .132), (.065, .055, .041), .42, .20)
    tabua_velha("lumber_telhado", CINZAS, .55, .55, False)
    tabua_velha("lumber_parede", ((.050, .028, .016), (.105, .060, .033), (.160, .095, .052), (.130, .098, .070), (.215, .145, .085)), .25)
    tabua_velha("lumber_fresca", ((.66, .44, .22), (.82, .58, .31), (.94, .72, .42), (1., .80, .50)), 0., .25, False)
    velho.madeira_velha("lumber_viga", COR["lumber_viga"], (.17, .14, .108))
    velho.madeira_velha("lumber_roda", COR["lumber_roda"], (.52, .455, .365))
    velho.madeira_velha("lumber_molhada", COR["lumber_molhada"], (.075, .085, .035))
    velho.metal_velho("ferro", (.055, .052, .052), (.110, .050, .026), .4, .6)
    velho.metal_velho("lumber_aco", (.92, .93, .94), (.66, .60, .54), .10, .40)
    material_agua(x0)
    material_corte()
    material_casca()
    for nome, k in (("lumber_serragem", 1.), ("lumber_chao", 1.)):
        N = velho.novo(nome)
        if N:
            a = COR[nome]
            c = N.mistura(N.faixa(velho.ruido(N, .8, 5.), .36, .64), velho.esc(a, .60), velho.esc(a, 1.15))
            c = N.mistura(N.faixa(velho.ruido(N, 6., 6.), .46, .66, 0, .6), c, velho.esc(a, .45))
            if nome == "lumber_chao":                     # serragem pisada em manchas
                c = N.mistura(N.faixa(velho.ruido(N, 1.5, 6.), .54, .66, 0, .65), c, (.38, .26, .135))
            velho.fechar(N, c, .95, velho.ruido(N, 8., 6.), .7)


# ------------------------------------------------------------------ peças de tábua
@contextmanager
def deformar(m, f):
    """Aplica f(Vector local) -> Vector aos vértices criados dentro do bloco: cumeeira que cedeu, esteio fora de prumo."""
    antes = {k: len(g[0]) for k, g in m.g.items()}
    M, I = m.M.copy(), m.M.inverted()
    yield m
    for k, g in m.g.items():
        V = g[0]
        for i in range(antes.get(k, 0), len(V)):
            V[i] = tuple(M @ f(I @ Vector(V[i])))


def cedeu(D, z0, s=.08):
    """Cumeeira que afunda s no meio do comprimento D (em Y), sem mexer abaixo de z0."""
    def f(p):
        k = max(0, 1 - (2 * p.y / D) ** 2) * min(1, max(0, (p.z - z0) / .8))
        return Vector((p.x, p.y, p.z - s * k))
    return f


def tabuado(m, p0, p1, p2, p3, mat="lumber_telhado", larg=.21, fiadas=2, esp=.035, nova=.05, forro="lumber_viga"):
    """Água de tábuas ao comprido, do cume p3-p2 ao beiral p0-p1, em fiadas sobrepostas, de largura e ponta desiguais."""
    p0, p1, p2, p3 = map(Vector, (p0, p1, p2, p3))
    R, n = m.r, (p1 - p0).cross(p3 - p0).normalized()
    L, A = (p1 - p0).length, (p3 - p0).length
    ns = max(1, round(L / .3))                            # forro em tiras, para acompanhar a cumeeira que cede
    for i in range(ns):
        a, b, c, d = p0.lerp(p1, i / ns), p0.lerp(p1, (i + 1) / ns), p3.lerp(p2, (i + 1) / ns), p3.lerp(p2, i / ns)
        m.faces(forro, [a - n * .05, b - n * .05, c - n * .05, d - n * .05, a, b, c, d], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], tom=.4)
    for i in range(fiadas):
        x = 0
        while x < L - .02:
            w = larg * R.uniform(.72, 1.3)
            if L - x - w < larg * .5:
                w = L - x
            t0, t1 = i / fiadas - R.uniform(-.02, .05) * (1 if i else .9), min(1, (i + 1) / fiadas + .06)
            b0, b1 = .012 + (.045 if i < fiadas - 0 and i else .0) + R.uniform(0, .018), .010 + R.uniform(0, .008)
            a, b = (x + .008) / L, (x + w - .008) / L
            j = R.uniform(-.008, .008) / L
            q = [(a, t0), (b, t0), (b + j, t1), (a + j, t1)]
            P = [p0.lerp(p1, u).lerp(p3.lerp(p2, u), t) if 0 <= t else p0.lerp(p1, u) + (p0 - p3) * -t for u, t in q]
            h = (b0, b0, b1, b1)
            V = [P[k] + n * h[k] for k in range(4)] + [P[k] + n * (h[k] + esp) for k in range(4)]
            u0, tom = R.uniform(0, 9), (1. if R.random() < nova else R.uniform(0, .84))
            U = [[(u0, 0), (u0 + w, 0), (u0 + w, A * (t1 - t0)), (u0, A * (t1 - t0))]] + [[(u0, 0), (u0 + w, 0), (u0 + w, .04), (u0, .04)]] + [[(u0, 0), (u0, A * (t1 - t0)), (u0 + .03, A * (t1 - t0)), (u0 + .03, 0)]] * 2
            m.faces(mat, V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], U, tom)
            x += w


def parede(m, L, z0, topo, mat="lumber_parede", larg=.17, esp=.045, torto=.02):
    """Parede de tábuas em pé no plano y = 0, face -Y. topo = altura ou função de x."""
    R, x = m.r, -L / 2
    h = topo if callable(topo) else (lambda _: topo)
    while x < L / 2 - .02:
        w = larg * R.uniform(.7, 1.35)
        if L / 2 - x - w < larg * .5:
            w = L / 2 - x
        a, b = x + .006, x + w - .006
        pts = [(a, z0 - R.uniform(0, torto)), (b, z0 - R.uniform(0, torto)), (b, h(b))]
        if a < 0 < b and callable(topo):
            pts.append((0, h(0)))
        m.prisma(mat, pts + [(a, h(a))], -esp * R.uniform(.7, 1.3), .02, tom=R.random())
        x += w


def telhado(m, W, D, H, RH, o=.26, g=.24, fiadas=2, larg=.21, cume="lumber_viga"):
    """Duas águas de tábua gasta, cumeeira em Y; ripas de cume, testeiras e pontas de caibro."""
    k = RH / (W / 2)
    ze, zc = H - o * k + .05, H + RH + .05
    for s in (0, 180):
        with m.em(rot=90 + s):
            tabuado(m, (-D / 2 - g, -W / 2 - o, ze), (D / 2 + g, -W / 2 - o, ze), (D / 2 + g, 0, zc), (-D / 2 - g, 0, zc), fiadas=fiadas, larg=larg)
            n = max(2, round(D / .45))
            for i in range(n + 1):
                x = -D / 2 + .05 + (D - .1) * i / n
                m.viga("lumber_viga", (x, -W / 2 - o + .02, ze - .10), (x, -W / 2 + .1, ze - .10 + (o + .08) * k), .075)
    for y in (-D / 2 - g + .02, D / 2 + g - .02):
        for s in (-1, 1):
            m.viga("lumber_viga", (s * (W / 2 + o - .01), y, ze - .06), (0, y, zc - .04), .11)
    n = max(2, round((D + 2 * g) / .7))
    for i in range(n):                                    # cume de duas tábuas em ângulo, emendadas
        a, b = -D / 2 - g - .03 + (D + 2 * g + .06) * i / n, -D / 2 - g - .03 + (D + 2 * g + .06) * (i + 1) / n
        for s in (-1, 1):
            q = .17
            m.faces(cume, [(0, a, zc + .085), (0, b + .02, zc + .085), (s * q, b + .02, zc + .075 - q * k), (s * q, a, zc + .075 - q * k)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], tom=m.r.random())
        m.caixa(cume, (0, (a + b) / 2, zc + .05), (.07, b - a - .01, .06), .012)


def vao(m, w, h, f=.09, mat="lumber_viga", soleira=True):
    """Vão retangular escuro no plano y = 0 com ombreiras e verga de madeira."""
    m.prisma("lumber_vao", [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], -.05, .02)
    for s in (-1, 1):
        m.caixa(mat, (s * (w / 2 + f / 2), -.05, 0), (f, .12, h), .012)
    m.caixa(mat, (0, -.06, h), (w + 2 * f + .10, .15, f * 1.15), .014)
    if soleira:
        m.caixa(mat, (0, -.08, -f * .6), (w + 2 * f + .04, .18, f * .6), .012)


def grelha(m, w, h, n=4):
    """Respiro de ripas inclinadas."""
    vao(m, w, h, .055)
    for i in range(n):
        m.viga("lumber_viga", (-w / 2, -.055, h * (i + .5) / n), (w / 2, -.055, h * (i + .5) / n), h / n * .42)


# ------------------------------------------------------------------ toras e tábuas
def tora(m, a, b, r):
    """Tora com casca; a ponta b mostra o corte."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    antes = m.M
    m.M = antes @ Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(m.r.uniform(0, 6.28), 4, "Z")
    n, R = 15, m.r
    k = [R.uniform(.94, 1.05) for _ in range(n)]
    P = lambda i, z, q: (r * q * k[i % n] * math.cos(2 * math.pi * i / n), r * q * k[i % n] * math.sin(2 * math.pi * i / n), z)
    V = [P(i, z, q) for z, q in ((0, 1.03), (L * .5, .99), (L, .97)) for i in range(n)]
    c, u0 = 2 * math.pi * r / n, R.uniform(0, 9)
    F, U = [], []
    for j in range(2):
        for i in range(n):
            F.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
            U.append([(u0 + c * i, L * j / 2), (u0 + c * (i + 1), L * j / 2), (u0 + c * (i + 1), L * (j + 1) / 2), (u0 + c * i, L * (j + 1) / 2)])
    m.faces("lumber_casca", V, F, U)
    m.faces("lumber_casca", [P(i, L, .97) for i in range(n)] + [P(i, L + .004, .88) for i in range(n)], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], tom=.3)
    T = [P(i, L + .004, .88) for i in range(n)]
    m.faces("lumber_corte", T, [tuple(range(n))], [[(p[0], p[1]) for p in T]])
    m.M = antes


def pilha(m, x, y0, y1, r, base, fileiras=None):
    """Toras deitadas em Y, cortes para a frente, sobre dormentes e presas por estacas."""
    R = m.r
    for f in range(fileiras or base):
        for i in range(base - f):
            q = r * R.uniform(.90, 1.02)
            c = (x + (i - (base - f - 1) / 2) * r * 2.02, .10 + r + f * r * 1.72)
            tora(m, (c[0] + R.uniform(-.03, .03), y1 + R.uniform(-.10, .10), c[1]), (c[0], y0 + R.uniform(-.13, .13), c[1]), q)
    for y in (y0 + .35, y1 - .35):
        m.caixa("lumber_viga", (x, y, -.02), (base * r * 2 + .30, .13, .12), .02)
        for s in (-1, 1):
            m.viga("lumber_viga", (x + s * (base * r + .07), y, 0), (x + s * (base * r + .10), y, r * 1.9), .085)


def tabuas(m, x, y, n, comp=1.5, larg=3, rot=0):
    """Tábuas recém-serradas, empilhadas com sarrafos entre as camadas."""
    R = m.r
    with m.em(x, y, 0, rot):
        for q in (-.36, .36):
            m.caixa("lumber_viga", (0, q * comp, -.02), (larg * .24 + .1, .11, .11), .015)
        for k in range(n):
            for i in range(larg):
                c = comp * R.uniform(.88, 1.03)
                z, X, w = .10 + k * .085, (i - (larg - 1) / 2) * .235 + R.uniform(-.012, .012), .215
                with m.em(X, R.uniform(-.06, .06), z, R.uniform(-1.6, 1.6)):
                    u0, t = R.uniform(0, 9), R.random()
                    V = [(s * w / 2, q * c / 2, h) for h in (0, .055) for s, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    m.faces("lumber_fresca", V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (2, 3, 7, 6)],
                            [[(u0, 0), (u0 + w, 0), (u0 + w, c), (u0, c)], [(u0, 0), (u0 + .03, 0), (u0 + .03, .05), (u0, .05)], [(u0, 0), (u0, c), (u0 + .05, c), (u0 + .05, 0)], [(u0, c), (u0, 0), (u0 + .05, 0), (u0 + .05, c)], [(u0, 0), (u0 + .03, 0), (u0 + .03, .05), (u0, .05)]], t)
            for q in (-.36, 0, .36) if k < n - 1 else ():
                m.caixa("lumber_viga", (0, q * comp, .155 + k * .085), (larg * .235, .045, .028), .004)


def monte(m, x, y, rx, ry, h, mat="lumber_serragem"):
    """Monte solto de contorno irregular que morre no chão."""
    n, k = 26, 6
    R = m.r
    f = [R.uniform(.8, 1.2) for _ in range(5)]
    borda = lambda a: 1 + .13 * math.sin(2 * a + f[0] * 5) + .08 * math.sin(3 * a + f[1] * 7) + .05 * math.sin(7 * a + f[2] * 9)
    V = [(x, y, h)]
    for j in range(1, k + 1):
        t = j / k
        for i in range(n):
            a = 2 * math.pi * i / n
            z = h * (1 - t) ** 1.25 * R.uniform(.92, 1.08) if j < k else .02
            V.append((x + rx * t * borda(a) * math.cos(a), y + ry * t * borda(a) * math.sin(a), z + .02))
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for j in range(k - 1):
        F += [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n) for i in range(n)]
    m.faces(mat, V, F, tom=.5)


def serra(m, x, y, comp=1.9, r=.60, eixo=None):
    """Bancada com a lâmina circular metida na fenda, a tora a meio corte e o eixo que vem do moinho (eixo = x da parede)."""
    h = .46
    for s in (-1, 1):
        m.caixa("lumber_viga", (x + s * .27, y, h - .09), (.13, comp, .12), .018)
        for q in (-.44, 0, .44):
            m.viga("lumber_viga", (x + s * .33, y + q * comp, 0), (x + s * .27, y + q * comp, h - .06), .10)
    for q in (-.44, 0, .44):
        m.caixa("lumber_viga", (x, y + q * comp, h - .20), (.62, .09, .09), .012)
    for s in (-1, 1):                                     # tampo de duas tábuas, com a fenda no meio
        m.caixa("lumber_roda", (x + s * .165, y - comp * .24, h + .03), (.26, comp * .50, .035), .006)
    R = .185
    tora(m, (x - .02, y + comp * .62, h + .05 + R), (x - .02, y - .02, h + .05 + R), R)
    cy, cz = y - r * .55, max(h + .02, r + .07)
    n, D = 22, []
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + .78) / n
        D += [(cy + r * .885 * math.cos(a), cz + r * .885 * math.sin(a)), (cy + r * math.cos(b), cz + r * math.sin(b))]
    with m.em(x + .03, 0, 0, 90):
        m.prisma("lumber_aco", D, -.012, .012, tom=.8)
        m.prisma("ferro", [(cy + r * .20 * math.cos(k * .785), cz + r * .20 * math.sin(k * .785)) for k in range(8)], -.05, .05)
    if eixo is not None:
        m.viga("ferro", (eixo, cy, cz), (x + .22, cy, cz), .055)
        with m.em(x - .27, cy, 0):
            m.caixa("ferro", (0, 0, h), (.13, .16, .09), .015)
    monte(m, x + .12, cy - .28, .46, .40, .15)


# ------------------------------------------------------------------ água
def levada(m, x_roda, larg):
    """Levada de pedra que entra e sai do lote, com barranco de pedra solta e junco na beira de fora."""
    R, y0, y1 = m.r, Y_LEVADA - .62, Y_LEVADA + .62
    m.faces("fundo:lumber_agua", [(-3.9, y0 - .1, .075), (3.9, y0 - .1, .075), (3.9, y1, .075), (-3.9, y1, .075)], [(0, 1, 2, 3)], tom=.5)
    x = -2.95
    while x < 2.9:                                        # muro de arrimo do lado do moinho
        w = R.uniform(.24, .46)
        for z, a in ((0, .16), (.15, R.uniform(.13, .19))):
            m.caixa("bloco_escuro", (x + w / 2 + (.09 if z else 0), y1 + .10 + R.uniform(-.025, .025), z), (w - .02, .26, a), .035, torto=.05)
        x += w
    x = -3.0
    while x < 2.95:                                       # beira de fora
        r = R.uniform(.09, .20)
        pedregulho(m, x, y0 - .12 + R.gauss(0, .05), -.03, r, "bloco_escuro", R.uniform(.65, .9))
        if R.random() < .5:
            pedregulho(m, x + R.uniform(-.1, .1), y0 + .10, -.04, r * .55, "bloco_escuro", .7)
        x += r * R.uniform(1.5, 2.3)
    for cx, n in ((-2.55, 26), (1.35, 20), (2.45, 32)):
        for _ in range(n):
            a, h = R.uniform(0, 6.28), R.uniform(.28, .60)
            bx, by = cx + R.gauss(0, .17), y0 + R.gauss(-.02, .05)
            dx, dy, e = math.cos(a) * h * .28, math.sin(a) * h * .28, .016
            m.faces("lumber_junco", [(bx - e, by - e, 0), (bx + e, by + e, 0), (bx + dx * .5 + e, by + dy * .5 + e, h * .7), (bx + dx * .5 - e, by + dy * .5 - e, h * .7), (bx + dx * 1.3, by + dy * 1.3, h)], [(0, 1, 2, 3), (3, 2, 4)])


def comporta(m, x, h=1.05):
    """Comporta que estrangula a água antes da roda."""
    y0, y1 = Y_LEVADA - .60, Y_LEVADA + .62
    for y in (y0, y1):
        m.caixa("lumber_viga", (x, y, 0), (.13, .13, h), .02)
    m.viga("lumber_viga", (x, y0 - .14, h - .08), (x, y1 + .14, h - .08), .12)
    with m.em(x, Y_LEVADA, 0, 90):
        with m.em(0, .03, .24):
            parede(m, 1.08, 0, .46, "lumber_parede", .16)
        for q in (-.28, .28):
            m.viga("lumber_viga", (q, -.02, .3), (q, -.02, h + .16), .05)


def respingo(m, x, y, rx, ry, n, z=.09, q0=.018, q1=.05):
    R = m.r
    for _ in range(n):
        a, k = R.uniform(0, 6.28), R.random() ** .5
        q = R.uniform(q0, q1)
        m.bola("lumber_espuma", (x + rx * k * math.cos(a), y + ry * k * math.sin(a), z + R.uniform(0, .02)), (q * 1.5, q, q * .4), 6, .8)


def roda_dagua(m, x, r, larg, parede_y):
    """Roda de pás tocada por baixo: dois aros de cambotas, oito raios, caixa de pás e eixo sobre mancal de pedra."""
    R = m.r
    y, z, n = Y_LEVADA, r * .985, 16
    P = lambda a, q: (x + q * math.cos(a), z + q * math.sin(a))
    for s in (-1, 1):
        ys = y + s * (larg / 2 - .04)
        for i in range(24):                               # cambotas em três por tábua, com emenda
            a, b = 2 * math.pi * i / 24, 2 * math.pi * (i + (1 if i % 3 < 2 else .93)) / 24
            m.prisma("lumber_roda", [P(a, r * .745), P(a, r * .905), P(b, r * .905), P(b, r * .745)], ys - .042, ys + .042, tom=(i // 3 * .37 + .15) % 1)
        for i in range(8):
            a = math.pi * i / 4 + .2
            p, q = P(a, r * .10), P(a, r * .79)
            m.viga("lumber_roda", (p[0], ys, p[1]), (q[0], ys, q[1]), .062 + .026 * r, R.uniform(.2, .9))
        for i in range(8):                                # chapas de ferro nas emendas
            a = 2 * math.pi * (i * 3 + 2.96) / 24
            c, t = P(a, r * .832), (-math.sin(a), math.cos(a))
            with m.em(0, 0, 0):
                m.viga("ferro", (c[0] - t[0] * .07, ys + s * .040, c[1] - t[1] * .07), (c[0] + t[0] * .07, ys + s * .040, c[1] + t[1] * .07), .034)
    for i in range(n):
        a = 2 * math.pi * i / n + .1
        t, c, s = .020, math.cos(a), math.sin(a)
        k = lambda q, d: (x + q * c - d * s, z + q * s + d * c)
        molhada = s < -.15 or (c > .2 and s < .55)        # sobe molhada do lado de jusante
        for j in range(2):                                # cada pá é de duas tábuas
            q0, q1 = r * (.74 + .15 * j), r * (.885 + .15 * j) + R.uniform(-.015, .015)
            m.prisma("lumber_molhada" if molhada else "lumber_roda", [k(q0, -t), k(q1, -t), k(q1, t), k(q0, t)], y - larg / 2 + (.03 if j == 0 else -.03), y + larg / 2 - (.03 if j == 0 else -.03), tom=R.uniform(.1, .8) if molhada else R.uniform(0, .6))
    m.viga("lumber_viga", (x, y - larg / 2 - .20, z), (x, parede_y + .1, z), .10 + .05 * r)
    for q in (-larg / 2 - .13, -larg / 2 + .13, larg / 2 + .12):
        m.caixa("ferro", (x, y + q, z - .06 - .03 * r), (.13 + .06 * r, .045, .13 + .06 * r), .01)
    yp = y - larg / 2 - .16                               # mancal de fora: esteio sobre sapata de pedra
    m.caixa("bloco_escuro", (x, yp, 0), (.36, .28, .26), .05)
    m.caixa("lumber_viga", (x, yp, .22), (.15, .14, z - .30), .02)
    m.caixa("lumber_viga", (x, yp, z - .16), (.34, .18, .09), .02)
    respingo(m, x + .05, y - larg / 2 - .05, .45 * r, .10, 46)
    respingo(m, x + .62 * r, y, .26 * r, larg * .55, 50)
    for i in range(3):                                    # fios de água que as pás largam ao subir
        a = -.62 + .30 * i
        c = P(a, r * 1.0)
        for _ in range(7):
            yy, d = y + R.uniform(-.45, .45) * larg, R.uniform(.10, .30)
            m.viga("lumber_espuma", (c[0], yy, c[1]), (c[0] + .02, yy, max(.09, c[1] - d)), .012)
    return z


# ------------------------------------------------------------------ corpo do moinho
def esteios(m, W, D, H, vaos, lados=(1,)):
    """Pavimento aberto: soco de pedra, assoalho, esteios com mãos-francesas, frechais; o fundo e o lado de trás são fechados."""
    m.caixa("pedra_escura", (0, 0, 0), (W + .14, D + .14, .20), .05)
    m.caixa("lumber_parede", (0, 0, .18), (W, D, .06), .02)
    m.caixa("lumber_vao", (-.16, .16, .24), (W - .38, D - .38, H - .32), .01)       # o miolo escuro dá o contraste
    t = .17
    for i in range(vaos + 1):
        y = -D / 2 + t / 2 + i * (D - t) / vaos
        for sx in lados:
            X = sx * (W / 2 - t / 2)
            m.caixa("bloco_escuro", (X, y, .16), (.26, .26, .14), .03)
            m.caixa("lumber_viga", (X, y, .26), (t, t, H - .28), .02)
            for q in (-1, 1):
                if 0 <= i + q <= vaos:
                    m.viga("lumber_viga", (X, y, H - .50), (X, y + q * .36, H - .1), .08)
    for sx in lados:
        m.caixa("lumber_viga", (sx * (W / 2 - t / 2), 0, H - .14), (t + .03, D + .10, .16), .02)


def frente_pedra(m, W, h, prof=.34):
    """Parede de pedra do lado da roda, que aguenta o eixo e a umidade; face -Y na origem."""
    m.caixa("pedra", (0, prof / 2, 0), (W, prof, h), .03)
    m.caixa("bloco_escuro", (0, prof / 2, h - .02), (W + .06, prof + .06, .08), .02)
    for s in (-1, 1):
        for i in range(max(2, round(h / .24))):
            e = .34 if i % 2 else .22
            m.caixa("bloco", (s * (W / 2 - e / 2 + .025), prof / 2 - .02, i * .24), (e, prof + .06, .225), .025)


def galpao(m, W, D, H, RH, vaos, pedra_h, ced=.09):
    """Moinho de um pavimento: frente de pedra e tábua, lado direito aberto em esteios, duas águas de tábua."""
    esteios(m, W, D, H, vaos)
    with m.em(0, -D / 2 - .02):
        frente_pedra(m, W + .04, pedra_h)
        with m.em(0, .03):
            parede(m, W, pedra_h + .04, lambda x: H + RH * (1 - abs(x) / (W / 2)) - .03)
            m.caixa("lumber_viga", (0, -.05, H - .1), (W + .1, .10, .13), .015)
    with m.em(0, D / 2, 0, 180):
        parede(m, W, .2, lambda x: H + RH * (1 - abs(x) / (W / 2)) - .03)
    with m.em(-W / 2, 0, 0, -90):
        parede(m, D, .2, H)
    with deformar(m, cedeu(D + .5, H, ced)):
        telhado(m, W, D, H, RH)


def lote(m):
    m.caixa("lumber_chao", (0, 0, -.02), (5.9, 5.9, .05), .02)
    m.meio_fio(5.9)


def lascas(m, x0, x1, y0, y1, n):
    """Cavacos e casca espalhados no pátio."""
    R = m.r
    for _ in range(n):
        with m.em(R.uniform(x0, x1), R.uniform(y0, y1), .03, R.uniform(0, 360)):
            m.caixa(R.choice(("lumber_fresca", "lumber_fresca", "lumber_casca")), (0, 0, 0), (R.uniform(.04, .15), R.uniform(.02, .05), .015), .003)


def serraria_1():
    """Telheiro de tábua gasta com frente de pedra, roda d'água na levada, comporta, bancada de serra, três toras e tábuas serradas."""
    m = Malha(601)
    tinta(-1.0)
    lote(m)
    levada(m, -1.0, .6)
    with m.em(-1.15, .05):
        galpao(m, 2.1, 2.5, 1.45, .95, 2, .95)
        with m.em(0, -1.27, 1.62):
            grelha(m, .34, .30)
    comporta(m, -2.62, .95)
    roda_dagua(m, -1.0, 1.14, .60, -1.2)
    serra(m, 1.02, -.35, 1.7, .56, -.15)
    pilha(m, 1.75, .95, 2.65, .33, 2)
    tabuas(m, 2.12, -.38, 4, 1.5, 4)
    lascas(m, .3, 2.6, -1.2, .8, 60)
    m.arbusto(-2.4, 2.2, .25)
    capim(m, 5.5, 130, lambda x, y: y < -1.2 or (x < .1 and y < 1.5) or (.3 < x < 2.7 and y < 2.7))
    return m


def serraria_2():
    """Moinho comprido de tábua gasta com ala de secagem aberta cheia de tábuas, roda d'água maior, comporta, bancada de serra e seis toras."""
    m = Malha(602)
    tinta(-1.0)
    lote(m)
    levada(m, -1.0, .7)
    with m.em(1.05, 1.75, 0, 90):                         # ala de secagem, oitão para a direita
        W, D, H, RH = 1.75, 3.1, 1.35, .75
        esteios(m, W, D, H, 3, (-1, 1))
        with m.em(0, -D / 2 - .01):
            parede(m, W, H - .04, lambda x: H + RH * (1 - abs(x) / (W / 2)) - .03)
        with deformar(m, cedeu(D + .4, H, .07)):
            telhado(m, W, D, H, RH, .22, .20)
    for x, n in ((.62, 7), (1.42, 5), (2.18, 8)):
        tabuas(m, x, 1.32, n, 1.05, 3)
    with m.em(-1.15, .55):
        galpao(m, 2.35, 3.6, 2.0, 1.25, 3, 1.25, .11)
        with m.em(0, -1.82, 2.12):
            vao(m, .46, .52)
            m.caixa("lumber_viga", (0, -.35, .68), (.11, .80, .12), .015)
            m.viga("ferro", (0, -.66, .30), (0, -.66, .68), .025)
            m.bola("ferro", (0, -.66, .28), .055, 8)
        with m.em(1.18, .2, 0, 90):
            parede(m, 3.55, 1.12, 1.92)
            for x in (-1.05, 0.):
                with m.em(x, -.05, 1.30):
                    grelha(m, .42, .34)
    comporta(m, -2.6, 1.05)
    roda_dagua(m, -1.0, 1.36, .68, -1.2)
    serra(m, 1.0, -.50, 1.7, .56, .05)
    pilha(m, 2.02, -1.18, .35, .275, 3)
    lascas(m, .3, 2.7, -1.3, .8, 60)
    capim(m, 5.5, 90, lambda x, y: y < -1.2 or x < .3 or (.2 < x and y < 2.6))
    return m


def serraria_3():
    """Moinho alto de pedra e tábua com andar saliente, lanternim, ala de dois pavimentos cheia de tábuas, roda d'água grande, bancada de serra e toras."""
    m = Malha(603)
    tinta(-1.0)
    lote(m)
    levada(m, -1.0, .8)
    with m.em(1.05, 1.70, 0, 90):                         # ala de dois pavimentos, oitão para a direita
        W, D, H, H2, RH = 1.95, 3.2, 1.25, 2.25, .95
        esteios(m, W, D, H, 3, (-1, 1))
        with m.em(z=H - .02):
            m.caixa("lumber_parede", (0, 0, 0), (W + .16, D + .16, .09), .02)
        m.caixa("lumber_vao", (0, 0, H), (W - .3, D - .3, H2 - H), .01)
        for rot, C, off in ((0, W, D / 2), (-90, D, W / 2)):
            with m.em(0, 0, 0, rot):
                with m.em(0, -off - .02):
                    parede(m, C, H + .05, H + .50)
                    k = 2 if rot == 0 else 3
                    for i in range(k + 1):
                        m.caixa("lumber_viga", (-C / 2 + .06 + (C - .12) * i / k, -.02, H), (.13, .13, H2 - H), .015)
                    m.caixa("lumber_viga", (0, -.02, H2 - .12), (C + .1, .13, .14), .015)
        with m.em(0, -D / 2 - .01):
            parede(m, W, H2 - .04, lambda x: H2 + RH * (1 - abs(x) / (W / 2)) - .03)
        with deformar(m, cedeu(D + .4, H2, .08)):
            telhado(m, W, D, H2, RH, .24, .22)
    for x, n in ((.62, 6), (1.42, 8), (2.2, 5)):
        tabuas(m, x, 1.16, n, 1.0, 3)
    with m.em(-1.15, .60):
        W, D, H, H2, RH, j = 2.45, 3.7, 1.75, 3.15, 1.45, .12
        esteios(m, W, D, H, 3)
        with m.em(0, -D / 2 - .02):
            frente_pedra(m, W + .04, H)
        m.caixa("lumber_vao", (0, 0, H), (W, D, H2 - H), .01)
        for rot, C, off, k in ((0, W + 2 * j, D / 2 + j, 2), (90, D + 2 * j, W / 2 + j, 4)):       # andar saliente
            with m.em(rot=rot):
                n = 5 if rot == 0 else 8
                for i in range(n):
                    m.caixa("lumber_viga", (-C / 2 + .1 + (C - .2) * i / (n - 1), -off + .10, H - .04), (.11, .42, .12), .015)
                with m.em(0, -off):
                    parede(m, C, H + .06, (lambda x: H2 + RH * (1 - abs(x) / (C / 2)) - .03) if rot == 0 else H2)
                    for z in (H + .05, H2 - .10):
                        m.caixa("lumber_viga", (0, -.05, z), (C + .06, .10, .13), .015)
                    for i in range(k + 1):
                        m.caixa("lumber_viga", (-C / 2 + .06 + (C - .12) * i / k, -.05, H + .1), (.12, .10, H2 - H - .15), .015)
                    if rot:
                        for i in (0, 1):
                            with m.em(-C / 2 + (i + .5) * C / k, -.045, H + .52):
                                grelha(m, .46, .46, 5)
                    else:
                        with m.em(0, -.045, H2 + .12):
                            vao(m, .50, .60)
                            m.caixa("lumber_viga", (0, -.38, .76), (.12, .88, .13), .015)
                            m.viga("ferro", (0, -.72, .36), (0, -.72, .76), .025)
                            m.bola("ferro", (0, -.72, .34), .06, 8)
        with deformar(m, cedeu(D + .7, H2, .12)):
            telhado(m, W + 2 * j, D + 2 * j, H2, RH, .24, .22, 3)
            with m.em(0, .35, 0):                         # lanternim que tira o pó da serra
                zb = H2 + RH - .32
                for rot, C, off in ((0, .80, .75), (90, 1.5, .40), (180, .80, .75), (270, 1.5, .40)):
                    with m.em(0, 0, 0, rot):
                        with m.em(0, -off):
                            parede(m, C, zb, zb + .74 if rot % 180 else (lambda x: zb + .74 + .38 * (1 - abs(x) / .40)), larg=.14)
                            if rot == 90:
                                for x in (-.42, .1, .55):
                                    with m.em(x * .9, -.045, zb + .42):
                                        grelha(m, .32, .22, 3)
                telhado(m, .80, 1.5, zb + .74, .38, .14, .14, 1, .17)
    comporta(m, -2.62, 1.15)
    roda_dagua(m, -1.0, 1.58, .78, -1.2)
    serra(m, 1.0, -.55, 1.6, .57, .05)
    pilha(m, 2.03, -1.20, .22, .275, 3)
    lascas(m, .3, 2.7, -1.3, .8, 60)
    capim(m, 5.5, 60, lambda x, y: y < -1.2 or x < .4 or (.2 < x and y < 2.6))
    return m


PREDIOS = {"lumber-mill-level-1": serraria_1, "lumber-mill-level-2": serraria_2, "lumber-mill-level-3": serraria_3}
ESCALA = {"lumber-mill-level-1": 1.02, "lumber-mill-level-2": 1.02, "lumber-mill-level-3": 1.02}
