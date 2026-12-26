"""Torre de Vigia: torre alta com galeria aberta, vigia, sino e o fogo de alarme num braseiro de ferro."""
import math

import bpy
from mathutils import Vector, noise

from castelo import MalhaGasta, Nos, capim, esc, lajes, moita
from predios.barracks import (altura, bloco_velho, fechar, madeira_velha, metal_velho, novo, pano_velho, pedra_velha,
                              ruido, telha_velha)

COR = {
    "watchtower_telha": (.24, .15, .085),
    "watchtower_tabua": (.52, .34, .17),
    "watchtower_corte": (.66, .46, .25),
    "watchtower_chama": (1.0, .50, .10),
    "watchtower_carvao": (1.0, .20, .02),
    "watchtower_fogo": (1.0, .34, .03),      # fogo, brasa e lenha são da Introdução (historia.py)
    "watchtower_brasa": (1.0, .16, .02),
    "watchtower_lenha": (.50, .30, .14),
    "watchtower_ferro": (.045, .045, .052),
    "watchtower_bronze": (.62, .38, .13),
    "watchtower_terra": (.215, .152, .088),
    "watchtower_linho": (.74, .64, .46),
    "watchtower_couro": (.13, .060, .028),
    "watchtower_pele": (.55, .30, .18),
    "watchtower_aco": (.55, .56, .57),
    "watchtower_escuro": (.03, .022, .018),
}


# ------------------------------------------------------------------ materiais
def tinta():
    """Obra gasta, mas clara: a face do sol tem de se destacar da grama."""
    pedra_velha("pedra", (.80, .69, .52), (.53, .445, .33), (.20, .16, .115))
    pedra_velha("pedra_escura", (.46, .41, .335), (.29, .26, .215), (.11, .092, .07), .46, .2)
    bloco_velho("bloco", (.76, .66, .50))
    bloco_velho("bloco_escuro", (.40, .365, .31))
    madeira_velha("madeira", (.27, .145, .068), (.29, .235, .175))
    madeira_velha("madeira_clara", (.46, .29, .145), (.42, .345, .25))
    madeira_velha("watchtower_tabua", COR["watchtower_tabua"], (.50, .40, .28))
    telha_velha("watchtower_telha", ((.075, .046, .030), (.14, .084, .050), (.20, .13, .080), (.18, .14, .105), (.11, .064, .038)), .35, (.33, .30, .22))
    metal_velho("watchtower_ferro", (.075, .070, .070), (.115, .060, .036), .4, .6)
    metal_velho("watchtower_bronze", (.86, .52, .16), (.44, .36, .17), .45, .4)
    metal_velho("watchtower_aco", (.60, .61, .62), (.32, .28, .24))
    pano_velho("watchtower_linho", COR["watchtower_linho"])
    N = novo("watchtower_terra")
    if N:
        a = COR["watchtower_terra"]
        c = N.mistura(N.faixa(ruido(N, .8, 5.), .36, .64), esc(a, .70), esc(a, 1.15))
        c = N.mistura(N.faixa(ruido(N, 6., 6.), .48, .68, 0, .55), c, esc(a, .52))
        fechar(N, c, .95, ruido(N, 6., 6.), .7)
    fogo()


def fogo():
    """Chama: miolo quase branco, corpo amarelo, beira laranja que se desfaz. UV.y = altura na língua (0 a 1)."""
    N = novo("watchtower_chama")
    if N:
        v = N.n("SeparateXYZ", i0=N.n("UVMap").outputs[0]).outputs[1]
        beira = N.n("LayerWeight", Blend=.5).outputs["Facing"]
        fio = ruido(N, 1., 3., N.n("Mapping", i0=N.n("NewGeometry").outputs["Position"], Scale=(6.5, 6.5, 2.2)).outputs[0])
        q = N.conta("SUBTRACT", 1.12, N.conta("ADD", N.conta("MULTIPLY", v, .62), N.conta("MULTIPLY", beira, .62)))
        q = N.conta("ADD", q, N.conta("MULTIPLY", N.conta("SUBTRACT", fio, .5), 1.1))
        r = N.n("ValToRGB", i0=q)
        e = r.color_ramp.elements
        e[0].position, e[0].color = .05, (.85, .10, .004, 1)
        e[1].position, e[1].color = .95, (1., .58, .10, 1)
        e.new(.32).color = (1., .145, .004, 1)
        e.new(.62).color = (1., .32, .014, 1)
        luz = N.n("Emission", Color=r.outputs[0], Strength=N.faixa(q, .1, .95, 1.0, 2.1))
        mix = N.n("MixShader", Fac=N.faixa(q, .02, .30))
        N.t.links.new(N.n("BsdfTransparent").outputs[0], mix.inputs[1])
        N.t.links.new(luz.outputs[0], mix.inputs[2])
        N.n("OutputMaterial", i0=mix.outputs[0])
    N = novo("watchtower_carvao")
    if N:
        c = N.mistura(N.faixa(ruido(N, 9.), .40, .60), (.10, .012, .002), (1., .30, .03))
        N.n("OutputMaterial", i0=N.n("Emission", Color=c, Strength=2.).outputs[0])


# ------------------------------------------------------------------ sinal: fogo, sino e vigia
def labareda(m, x, y, z, r, h, vira=.25, fase=0.):
    """Língua de fogo: bojo baixo, ponta fina, espinha que serpenteia."""
    n, k = 14, 20
    V, F, U = [], [], []
    for i in range(k + 1):
        t = i / k
        q = max(.003, r * (.62 + .38 * math.sin(math.pi * min(.5, t / .44))) * (1 - max(0, (t - .16) / .84) ** 1.25) ** 1.15)
        sx = vira * math.sin(t * 4.6 + fase) * t ** 1.2 + .10 * h * t * t
        sy = vira * .6 * math.sin(t * 5.7 + fase * 1.7) * t
        for j in range(n):
            a = 2 * math.pi * j / n + t * 1.5
            g = q * (1 + .20 * math.sin(3 * a + fase * 5 + t * 6))
            V.append((x + (sx - sy) * .707 + g * math.cos(a), y + (sx + sy) * .707 + g * math.sin(a), z + h * t))
    for i in range(k):
        for j in range(n):
            l = (j + 1) % n
            F.append((i * n + j, i * n + l, (i + 1) * n + l, (i + 1) * n + j))
            U.append([(j / n, i / k), ((j + 1) / n, i / k), ((j + 1) / n, (i + 1) / k), (j / n, (i + 1) / k)])
    m.faces("watchtower_chama", V, F, U)


def fogareu(m, r=.44, pe=.5, chama=1.35):
    """Cesto de ferro batido sobre três pés, com lenha em brasa. z = 0 no piso."""
    ferro = "watchtower_ferro"
    for a in (20, 140, 260):
        with m.em(rot=a):
            m.viga(ferro, (r * .95, 0, 0), (r * .34, 0, pe + .04), .06)
            m.viga(ferro, (r * .72, 0, pe * .38), (0, 0, pe * .38), .035)
    m.cil(ferro, (0, 0, pe), r * .48, r * .62, .07, 16)
    n = 12
    p = lambda a, q, z: (q * math.cos(a), q * math.sin(a), z)
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        m.viga(ferro, p(a, r * .58, pe + .04), p(a, r * .98, pe + .46), .042)
        m.viga(ferro, p(a, r * .98, pe + .44), p(a, r * 1.10, pe + .57), .034)
        for q, z, e in ((.76, .22, .042), (.99, .43, .062)):
            m.viga(ferro, p(a, r * q, pe + z), p(b, r * q, pe + z), e)
    m.cil("watchtower_carvao", (0, 0, pe + .07), r * .55, r * .82, .26, 16)
    for i in range(8):
        a = i * 2.4
        m.viga("watchtower_corte" if i % 3 else "watchtower_couro", p(a + 3.1, r * .5, pe + .24), p(a, r * m.r.uniform(.72, 1.0), pe + m.r.uniform(.50, .66)), .085)
    z = pe + .30
    labareda(m, 0, 0, z, r * .70, chama, .16, .4)
    for g, d, q, h, v, f in ((45, .42, .40, .70, .12, 1.9), (225, .42, .42, .80, -.12, .2), (-45, .42, .40, .52, .10, 1), (0, .50, .32, .62, .12, 2.6),
                             (-90, .48, .34, .56, -.12, .4), (135, .40, .38, .74, -.10, 1.5), (90, .46, .32, .58, .10, 0), (180, .48, .32, .62, -.12, 2)):
        a = math.radians(g)
        labareda(m, r * d * 1.12 * math.cos(a), r * d * 1.12 * math.sin(a), z, q * r * 1.12, chama * h, v, f)
    for i in range(3):                    # labaredas soltas
        a, q = i * 2.2 + .6, m.r.uniform(.05, .22)
        labareda(m, q * math.cos(a), q * math.sin(a), z + chama * (.80 + .11 * i), r * .11, chama * .17, .05, i * 1.3)


def sino(m, z=0, r=.2):
    """Sino de bronze pendurado pelo topo em z, com corda."""
    P = ((0, .30), (.02, .52), (.35, .60), (.70, .72), (.92, .92), (1.02, 1.06), (1.10, 1.06))
    h = r * 1.75
    for (t, a), (u, b) in zip(P, P[1:]):
        m.cil("watchtower_bronze", (0, 0, z - h * u), r * b, r * a, h * (u - t) + .001, 22, t == 0, tom=.6)
    m.cil("watchtower_escuro", (0, 0, z - h * 1.09), r * .96, r * .96, .01, 22)
    m.caixa("watchtower_ferro", (0, 0, z - .02), (.07, .16, .12), .012)
    m.bola("watchtower_ferro", (0, 0, z - h * 1.14), r * .20, 8)
    m.viga("watchtower_linho", (0, 0, z - h * 1.1), (.03, -.02, z - h * 1.1 - .34), .022)


def vigia(m, x, y, z, rot=0, trompa=False):
    """Homem de guarda: túnica de linho, colete de couro, elmo e lança; olha para -Y."""
    with m.em(x, y, z, rot):
        for s in (-1, 1):
            m.viga("watchtower_couro", (s * .075, 0, 0), (s * .06, 0, .40), .10)
        for a, r, b, q in ((.30, .185, .52, .135), (.52, .135, .74, .165), (.74, .165, .82, .075)):
            m.cil("watchtower_linho", (0, 0, a), r, q, b - a, 14, tom=.7)
        m.cil("watchtower_couro", (0, 0, .50), .145, .145, .045, 14, False)
        m.cil("watchtower_couro", (0, 0, .60), .152, .170, .13, 14, False)
        m.bola("watchtower_pele", (0, -.01, .90), (.082, .085, .10), 12)
        m.bola("watchtower_aco", (0, .012, .945), (.105, .108, .10), 14)
        m.cil("watchtower_aco", (0, .012, .925), .15, .10, .025, 14)
        m.viga("watchtower_linho", (.16, 0, .76), (.25, -.12, .56), .075)
        m.bola("watchtower_pele", (.25, -.14, .55), .045, 8)
        m.viga("madeira_clara", (.25, -.15, 0), (.25, -.15, 1.36), .034)
        m.cil("watchtower_aco", (.25, -.15, 1.36), .045, .004, .22, 6)
        if trompa:
            m.viga("watchtower_linho", (-.16, 0, .76), (-.20, -.17, .84), .07)
            for i in range(5):
                t = i / 5
                m.viga("watchtower_corte", (-.03 - .22 * t, -.10 - .20 * t, .87 - .05 * math.sin(3 * t)), (-.03 - .22 * (t + .2), -.10 - .20 * (t + .2), .87 - .05 * math.sin(3 * t + .6)), .03 + .06 * t)
        else:
            m.viga("watchtower_linho", (-.16, 0, .76), (-.22, -.08, .54), .075)


# ------------------------------------------------------------------ carpintaria e pátio
def tabuado(m, G, z, mat="watchtower_tabua"):
    """Piso de tábuas soltas sobre duas vigas."""
    n = round(G / .2)
    for i in range(n):
        m.caixa(mat, (-G / 2 + (i + .5) * G / n, m.r.uniform(-.03, .03), z), (G / n - .012, G + m.r.uniform(0, .10), .07), .01)


def parapeito(m, G, z, vao=None, h=.52, vazado=False):
    """Guarda-corpo de tábuas desiguais nos quatro lados; vao = lado da subida."""
    for s in range(4):
        with m.em(rot=90 * s):
            m.caixa("madeira", (-G / 2 + .07, -G / 2 + .07, z), (.15, .15, h + .12), .025, torto=.05)
            n = round(G / .19)
            for i in range(n):
                x = -G / 2 + (i + .5) * G / n
                if s == vao and abs(x) < .30 or vazado and i % 3 == 1:
                    continue
                m.caixa("watchtower_tabua", (x, -G / 2 + .03, z + .03), (G / n - .018, .05, h - .06 + m.r.uniform(-.05, .05)), .012, torto=.03)
            for q in ((-1, 1) if s == vao else (0,)):
                larg = G / 2 - .30 if q else G
                m.caixa("madeira", (q * (G / 2 + .30) / 2, -G / 2 + .05, z + h), (larg, .13, .075), .02)


def escada(m, x, y0, y1, z, larg=.42):
    for s in (-1, 1):
        m.viga("madeira_clara", (x + s * larg / 2, y0, 0), (x + s * larg / 2, y1, z), .075)
    n = round(z / .21)
    for i in range(1, n):
        t = i / n
        m.viga("watchtower_corte", (x - larg / 2 - .04, y0 + (y1 - y0) * t, z * t), (x + larg / 2 + .04, y0 + (y1 - y0) * t + m.r.uniform(-.01, .01), z * t), .052)


def quatro_aguas(m, cx, cy, wx, wy, z, h):
    """Telhado de tabuinhas de quatro águas, com espigões."""
    with m.em(cx, cy, z):
        k = max(0, (wx - wy) / 2)
        c = [(-wx / 2, -wy / 2, 0), (wx / 2, -wy / 2, 0), (wx / 2, wy / 2, 0), (-wx / 2, wy / 2, 0)]
        a, b = (-k, 0, h), (k, 0, h)
        for p0, p1, p2, p3 in ((c[0], c[1], b, a), (c[1], c[2], b, b), (c[2], c[3], a, b), (c[3], c[0], a, a)):
            m.telhas("watchtower_telha", p0, p1, p2, p3, .15, .20, .038, solto=.03)
        for p, q in zip(c, (a, b, b, a)):
            m.viga("watchtower_telha", (p[0], p[1], p[2] + .03), (q[0], q[1], q[2] + .04), .08)
        m.viga("watchtower_telha", (a[0] - .05, 0, h + .04), (b[0] + .05, 0, h + .04), .10)


def chao(m, x, y, rx, ry, mat="watchtower_terra"):
    n = 72
    V = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        k = 1 + .26 * noise.noise(Vector((c * 1.8, s * 1.8, x + y))) + .07 * noise.noise(Vector((c * 7, s * 7, x)))
        q = (abs(c) ** 3 + abs(s) ** 3) ** (-1 / 3)
        V.append((x + rx * k * q * c, y + ry * k * q * s, .052))
    m.faces(mat, V, [tuple(range(n))], tom=.5)
    for i in range(150):                  # capim que invade a beira
        a = m.r.randrange(n)
        q = m.r.gauss(.99, .045)
        with m.em(x + (V[a][0] - x) * q, y + (V[a][1] - y) * q, .03, m.r.uniform(0, 360), m.r.uniform(.8, 1.7)):
            moita(m, m.r)


def pilha(m, x, y, rot, nl=4, comp=.85, r=.10, base=5):
    """Pilha de achas para o fogo, com a ponta clara, entre estacas."""
    with m.em(x, y, 0, rot):
        for k in range(nl):
            for i in range(base - k % 2):
                yy, z = (i - (base - k % 2 - 1) / 2) * r * 2.05, r + k * r * 1.78
                c, d, n = comp * m.r.uniform(.88, 1.06), m.r.uniform(-.05, .05), 9
                q = r * m.r.uniform(.86, 1.04)
                V = [(s * c / 2 + d, yy + q * math.cos(6.2832 * j / n), z + q * math.sin(6.2832 * j / n)) for s in (-1, 1) for j in range(n)]
                m.faces("madeira", V, [(j, (j + 1) % n, (j + 1) % n + n, j + n) for j in range(n)])
                m.faces("watchtower_corte", V, [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))])
        for s in (-1, 1):
            for q in (-.32, .32):
                m.viga("madeira", (q * comp, s * (base / 2 + .30) * r * 2.05, 0), (q * comp, s * (base / 2 + .36) * r * 2.05, nl * r * 2.1), .065)


def cepo(m, x, y):
    m.cil("madeira", (x, y, 0), .23, .20, .30, 12, False)
    m.cil("watchtower_corte", (x, y, .29), .20, .20, .012, 12)
    m.viga("madeira_clara", (x, y, .36), (x - .26, y - .34, .70), .045)
    m.caixa("watchtower_aco", (x, y, .28), (.05, .19, .15), .01)
    for i in range(5):
        with m.em(x + m.r.uniform(-.55, .45), y + m.r.uniform(-.55, -.25), 0, m.r.uniform(0, 180)):
            m.caixa("watchtower_corte", (0, 0, 0), (.38, .11, .10), .025)


def lancas(m, x, y, rot):
    """Cavalete com lanças e escudo de madeira."""
    with m.em(x, y, 0, rot):
        for s in (-1, 1):
            m.viga("madeira", (s * .42, .10, 0), (s * .42, 0, .78), .07)
            m.viga("madeira", (s * .42, -.16, 0), (s * .42, 0, .72), .055)
        m.viga("madeira", (-.50, 0, .74), (.50, 0, .74), .06)
        for i in range(4):
            q = -.30 + .2 * i
            m.viga("madeira_clara", (q, -.24, 0), (q + .02, .05, 1.10), .032)
            m.cil("watchtower_aco", (q + .02, .05, 1.10), .042, .004, .20, 6)


def guarita(m, x, y, rot, w=1.35, d=1.05, h=.95, pedra=False):
    """Casa da guarda baixa, de uma água só, com porta e fogo dentro."""
    par = "pedra" if pedra else "watchtower_tabua"
    with m.em(x, y, 0, rot):
        m.caixa("bloco_escuro", (0, 0, 0), (w + .12, d + .12, .15), .04)
        if pedra:
            m.caixa(par, (0, 0, .1), (w, d, h), .03)
        else:
            m.caixa("watchtower_escuro", (0, 0, .1), (w - .06, d - .06, h), .02)
            for s, L, P in ((0, w, d), (1, d, w), (2, w, d), (3, d, w)):
                with m.em(rot=90 * s):
                    n = round(L / .17)
                    for i in range(n):
                        m.caixa(par, (-L / 2 + (i + .5) * L / n, -P / 2, .12), (L / n - .012, .06, h), .01, torto=.02)
                    m.caixa("madeira", (-L / 2, -P / 2, .1), (.12, .12, h + .04), .02)
        for s in (-90, 90):
            with m.em(rot=s):
                q = -s / 90
                m.prisma(par, [(-d / 2, h + .08), (d / 2, h + .08), (q * d / 2 * -1, h + .48)], -w / 2, -w / 2 + .10)
        z0, z1 = h + .06, h + .56
        o, g = .24, .16
        k = (z1 - z0) / d
        m.telhas("watchtower_telha", (-w / 2 - g, -d / 2 - o, z0 - o * k + .06), (w / 2 + g, -d / 2 - o, z0 - o * k + .06), (w / 2 + g, d / 2 + .1, z1 + .1 * k), (-w / 2 - g, d / 2 + .1, z1 + .1 * k), .15, .20, .036, solto=.03)
        with m.em(-.22, -d / 2 - .02, .12):
            m.prisma("watchtower_escuro", [(-.21, 0), (.21, 0), (.21, .74), (-.21, .74)], -.03, .02)
            for q in (-.24, .24):
                m.caixa("madeira", (q, -.03, 0), (.08, .10, .78), .015)
            m.caixa("madeira", (0, -.03, .74), (.60, .11, .09), .015)
            with m.em(-.20, -.05, 0, -62):
                m.caixa("madeira_clara", (.19, 0, .02), (.38, .045, .70), .01)
        with m.em(w * .28, -d / 2 - .02, .52):
            m.prisma("vidro", [(-.11, 0), (.11, 0), (.11, .22), (-.11, .22)], -.03, .02)
            for q in (-.12, .12):
                m.caixa("madeira", (q, -.03, -.03), (.05, .08, .28), .01)
            for q in (-.04, .22):
                m.caixa("madeira", (0, -.03, q), (.30, .09, .05), .01)


def lote(m, rx=2.35, ry=2.3, livre=1.4):
    m.caixa("grama_chao", (0, 0, -.02), (5.3, 5.3, .06), .02)
    chao(m, .1, -.35, rx, ry)
    m.meio_fio(5.1, vao=(-.8, .8))
    capim(m, 5.2, 170, lambda x, y: max(abs(x), abs(y + .3)) < 2.0)


# ------------------------------------------------------------------ níveis
def torre_1():
    """Torre alta de troncos, aberta e contraventada, com escada de mão, galeria com vigia e sino e fogo de alarme num braseiro de ferro."""
    m = MalhaGasta(71)
    tinta()
    lote(m)
    A, B, z = 1.20, .84, 3.90             # meia largura no chão e na galeria
    q = lambda t: A + (B - A) * t / z
    andares = (.16, 1.42, 2.66, z - .06)
    for s in range(4):
        with m.em(rot=90 * s):
            m.caixa("bloco", (-A, -A, 0), (.50, .50, .20), .06, torto=.2)
            m.viga("madeira", (-A, -A, .12), (-B, -B, z), .23)
            for t in andares[1:]:
                m.viga("madeira", (-q(t) - .14, -q(t), t), (q(t) + .14, -q(t), t), .135)
            for a, b in zip(andares, andares[1:]):
                for d in (1, -1):         # a face da escada tem uma só diagonal por andar
                    if s == 0 and d < 0:
                        continue
                    m.viga("madeira_clara", (-d * q(a), -q(a) - .05 * d, a + .06), (d * q(b), -q(b) - .05 * d, b - .06), .10)
                    m.bola("watchtower_ferro", (0, -q((a + b) / 2) - .12, (a + b) / 2), .035, 6)
            for p in (-.55, .0, .55):     # mãos-francesas da galeria
                m.viga("madeira", (p * 1.4, -B, z - .42), (p * 1.4, -1.16, z + .04), .09)
    G = 2.36
    for p in (-.95, -.32, .32, .95):
        m.viga("madeira", (-G / 2 - .05, p, z + .03), (G / 2 + .05, p, z + .03), .12)
    tabuado(m, G, z + .09)
    zp = z + .16
    parapeito(m, G, zp, 0)
    escada(m, 0, -1.95, -G / 2 - .05, zp + .45)
    with m.em(-.02, .02, zp):             # braseiro sobre lajes, longe da madeira
        m.caixa("bloco_escuro", (0, 0, 0), (1.15, 1.15, .10), .03)
        with m.em(z=.10):
            fogareu(m, .56, .52, 1.62)
    vigia(m, -.80, -.78, zp, -20, True)
    for a, b in ((.52, 1.02), (1.04, .44)):   # forca do sino, no canto direito
        m.viga("madeira", (a, b, zp), (a, b, zp + 1.42), .11)
    m.viga("madeira", (.42, 1.13, zp + 1.40), (1.14, .33, zp + 1.40), .12)
    with m.em(.78, .73, 0, -48):
        sino(m, zp + 1.34, .27)
    pilha(m, 1.75, -1.35, 0, 4, .95)
    cepo(m, -1.75, -1.35)
    lancas(m, 1.95, .75, 60)
    m.barril(-1.75, .15, 0, .19, .44)
    m.barril(-2.05, -.28, 0, .17, .38)
    m.caixote(-1.62, .62, 0, .36, 20)
    m.arbusto(2.15, 2.05, .28)
    m.arbusto(-2.25, 1.0, .24, "folha_escura")
    return m


def torre_2():
    """Torre de pedra com galeria de madeira em balanço, alpendre de tabuinhas com o sino, vigia e fogo de alarme num braseiro de ferro."""
    m = MalhaGasta(72)
    tinta()
    lote(m)
    lajes(m, -.5, .55, -2.6, -1.4)
    W, H = 1.86, 2.75
    m.caixa("pedra_escura", (0, 0, 0), (2.5, 2.5, .22), .07)
    with m.em(z=.12):
        m.torre_q(W, H - .12, ameia=False)
    for s in range(4):
        with m.em(rot=90 * s):
            for x in (-.72, .72):
                m.caixa("bloco", (x, -W / 2 - .13, .2), (.34, .34, 1.0), .05)
                m.prisma_lado(x, .34, -W / 2 - .30, -W / 2, 1.2, 1.75)
            m.caixa("bloco", (0, -W / 2 - .01, 1.84), (W + .1, .1, .11), .025)
    with m.em(0, -W / 2 - .13, .34):
        m.prisma("bloco", m.arco(.80, 1.12), .0, .13)
        m.porta(.54, 1.0)
        with m.em(0, -.17, -.34):
            m.degraus(.95, 3, .20, .113)
    with m.em(.02, -W / 2, 2.0):
        m.seteira(.40)
    with m.em(W / 2, 0, 1.20, 90):
        m.seteira(.46)
    # câmara de madeira em balanço
    G, z = 2.42, H
    for s in range(4):
        with m.em(rot=90 * s):
            for x in (-.72, -.24, .24, .72):
                m.viga("madeira", (x, -W / 2 + .02, z - .66), (x, -G / 2 + .07, z + .03), .13)
                m.caixa("madeira", (x, -G / 2 + .10, z - .04), (.14, .50, .14), .02)
    m.caixa("madeira", (0, 0, z + .06), (G + .1, G + .1, .13), .03)
    zd = z + 1.02
    m.caixa("watchtower_escuro", (0, 0, z + .18), (G - .12, G - .12, .80), .02)
    for s in range(4):
        with m.em(rot=90 * s):
            n = 13
            for i in range(n):
                x = -G / 2 + (i + .5) * G / n
                janela = i in (3, 9)
                m.caixa("watchtower_tabua", (x, -G / 2 + .04, z + .18), (G / n - .014, .06, .34 if janela else .80), .012, torto=.02)
                if janela:
                    m.caixa("watchtower_tabua", (x, -G / 2 + .04, z + .80), (G / n, .06, .18), .012)
                    with m.em(x, -G / 2 - .02, z + .80):
                        m.viga("madeira_clara", (0, 0, .02), (0, -.22, -.12), .17)
            for x in (-G / 2 + .06, 0):
                m.caixa("madeira", (x, -G / 2 + .04, z + .16), (.15, .15, .84), .025)
            for d in (-1, 1):
                m.viga("madeira", (d * .12, -G / 2 - .005, z + .24), (d * .50, -G / 2 - .005, z + .94), .075)
    # galeria aberta
    m.caixa("madeira", (0, 0, zd - .04), (G + .22, G + .22, .11), .03)
    tabuado(m, G + .1, zd + .05)
    zp = zd + .12
    parapeito(m, G + .12, zp, h=.46, vazado=True)
    for x in (-.40, .50, 1.14):           # alpendre no canto do fundo, com o sino na boca
        for y in (.10, 1.14):
            m.caixa("madeira", (x, y, zp), (.13, .13, 1.18), .02)
        m.viga("madeira", (x, .0, zp + 1.20), (x, 1.24, zp + 1.20), .11)
    for y in (.10, 1.14):
        m.viga("madeira", (-.52, y, zp + 1.18), (1.26, y, zp + 1.18), .12)
    quatro_aguas(m, .37, .62, 2.15, 1.58, zp + 1.22, .72)
    with m.em(.82, .10, 0, 0):
        sino(m, zp + 1.10, .25)
    with m.em(-.60, -.42, zp):
        m.caixa("bloco_escuro", (0, 0, 0), (.95, .95, .10), .03)
        with m.em(z=.10):
            fogareu(m, .60, .72, 1.68)
    vigia(m, .72, -.78, zp, 25)
    guarita(m, 1.85, 1.35, 0, 1.15, 1.0, .86)
    pilha(m, 1.85, -1.15, 0, 5, .95)
    cepo(m, -1.85, -1.55)
    lancas(m, -1.75, .1, -70)
    m.barril(-1.55, -.75, 0, .19, .44)
    m.barril(1.15, -1.95, 0, .17, .38)
    m.arbusto(-2.2, 1.2, .26, "folha_escura")
    m.arbusto(2.3, .15, .20)
    return m


def torre_3():
    """Torre alta de pedra com base em talude, mísulas e ameias, campanário aberto com sino, vigia e fogo de alarme num braseiro de ferro sobre pedestal."""
    m = MalhaGasta(73)
    tinta()
    lote(m)
    lajes(m, -.6, .65, -2.65, -1.7)
    W, H, Bw, Bh = 1.92, 4.45, 2.55, 1.05
    m.caixa("pedra_escura", (0, 0, 0), (Bw + .42, Bw + .42, .22), .07)
    with m.em(z=.14):
        m.torre_q(Bw, Bh - .14, ameia=False, base=.3)
    m.caixa("bloco", (0, 0, Bh), (Bw + .14, Bw + .14, .11), .03)
    a, b, z0, z1 = Bw / 2, W / 2, Bh + .11, Bh + .62
    for s in range(4):
        with m.em(rot=90 * s):
            m.faces("pedra", [(-a, -a, z0), (a, -a, z0), (b, -b, z1), (-b, -b, z1)], [(0, 1, 2, 3)])
            m.viga("bloco", (-a + .04, -a + .04, z0), (-b, -b, z1 + .02), .15)
    with m.em(z=Bh):
        m.torre_q(W, H - Bh, ameia=False, base=.62)
    m.caixa("bloco", (0, 0, 2.95), (W + .12, W + .12, .12), .03)
    with m.em(0, -Bw / 2 - .115, .34):
        m.prisma("bloco", m.arco(.80, 1.0), .0, .13)
        m.porta(.54, .88)
        with m.em(0, -.17, -.34):
            m.degraus(1.0, 3, .19, .113)
    for x in (-.42, .42):
        with m.em(x, -W / 2, 3.35):
            m.seteira(.48)
    with m.em(0, -W / 2, 2.02):
        m.janela(.24, .56)
    with m.em(W / 2, 0, 0, 90):
        for z in (2.0, 3.4):
            with m.em(0, 0, z):
                m.seteira(.48)
    # galeria de pedra: mísulas, piso e ameias
    G, z = 2.62, H
    for s in range(4):
        with m.em(rot=90 * s):
            for i in range(6):
                x = (i - 2.5) * W * .19
                m.caixa("bloco", (x, -W / 2 - .09, z - .52), (.19, .22, .28), .03)
                m.caixa("bloco", (x, -W / 2 - .19, z - .26), (.19, .42, .28), .03)
    m.caixa("bloco", (0, 0, z), (G + .1, G + .1, .15), .03)
    m.caixa("calca", (0, 0, z + .14), (G - .3, G - .3, .04), .01)
    zp, R = z + .18, G / 2 - .10
    for p, q in (((-R, -R), (R, -R)), ((R, -R), (R, R)), ((R, R), (-R, R)), ((-R, R), (-R, -R))):
        m.ameias(p, q, zp + .24, .22, .34, .34)
    for s in range(4):
        with m.em(rot=90 * s):
            m.caixa("pedra", (0, -R, zp - .04), (G - .04, .22, .30), .02)
    # campanário aberto no canto direito
    with m.em(.70, .70, zp):
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.caixa("pedra", (sx * .43, sy * .43, 0), (.21, .21, 1.22), .025)
                m.caixa("bloco", (sx * .43, sy * .43, 1.16), (.28, .28, .10), .025)
        m.caixa("bloco", (0, 0, 1.26), (1.18, 1.18, .12), .03)
        quatro_aguas(m, 0, 0, 1.52, 1.52, 1.38, .86)
        m.viga("madeira", (-.40, 0, 1.20), (.40, 0, 1.20), .11)
        sino(m, 1.12, .26)
    with m.em(-.48, -.48, zp):            # pedestal do braseiro
        m.caixa("bloco", (0, 0, 0), (.92, .92, .34), .04)
        m.caixa("bloco_escuro", (0, 0, .34), (1.02, 1.02, .10), .03)
        with m.em(z=.44):
            fogareu(m, .62, .46, 1.64)
    vigia(m, .66, -.72, zp, 25, True)
    guarita(m, 2.0, 1.35, 0, 1.15, 1.05, .92, True)
    pilha(m, 2.05, -1.0, 90, 5, .85)
    lancas(m, -1.95, -.35, -75)
    m.barril(-1.75, -1.35, 0, .20, .46)
    m.barril(-2.1, -1.12, 0, .17, .38)
    m.caixote(1.35, -2.05, 0, .38, 15)
    m.arbusto(-2.2, 1.3, .26, "folha_escura")
    m.arbusto(2.35, .25, .20)
    return m


# ------------------------------------------------------------------ fogo da Introdução
# historia.py monta as fogueiras com estas quatro funções; a Torre não as usa.
def _materiais():
    """Fogo emissivo: miolo amarelo, bordas e pontas laranja. UV.y = altura da língua (0 a 1)."""
    if "watchtower_fogo" in bpy.data.materials:
        return
    mat = bpy.data.materials.new("watchtower_fogo")
    mat.use_nodes = True
    N = Nos(mat)
    v = N.n("SeparateXYZ", i0=N.n("UVMap").outputs[0]).outputs[1]
    borda = N.n("LayerWeight", Blend=.35).outputs["Facing"]
    f = N.conta("ADD", N.conta("MULTIPLY", v, .62), N.conta("MULTIPLY", borda, .75))
    r = N.n("ValToRGB", i0=f)
    e = r.color_ramp.elements
    e[0].position, e[0].color = .12, (1., .70, .13, 1)
    e[1].position, e[1].color = .95, (.62, .025, .0, 1)
    x = e.new(.42)
    x.color = (1., .25, .008, 1)
    N.n("OutputMaterial", i0=N.n("Emission", Color=r.outputs[0], Strength=1.3).outputs[0])
    mat = bpy.data.materials.new("watchtower_brasa")
    mat.use_nodes = True
    N = Nos(mat)
    N.n("OutputMaterial", i0=N.n("Emission", Color=COR["watchtower_brasa"], Strength=1.3).outputs[0])


def lingua(m, x, y, z, r, h, vira=.25, fase=0.):
    """Língua de fogo: gota de seção redonda que serpenteia até a ponta, no plano da tela."""
    n, k = 14, 16
    V, F, U = [], [], []
    for i in range(k + 1):
        t = i / k
        q = r * (math.sin(math.pi * min(1, t * 1.55 + .22) ** .9) if t < .30 else 1.0 * (1 - (t - .30) / .70) ** 1.15) if t else r * .55
        q = max(q, .004)
        s = vira * math.sin(t * 4.4 + fase) * t
        for j in range(n):
            a = 2 * math.pi * j / n
            V.append((x + s * .707 + q * math.cos(a), y + s * .707 + q * math.sin(a), z + h * t))
    for i in range(k):
        for j in range(n):
            l = (j + 1) % n
            F.append((i * n + j, i * n + l, (i + 1) * n + l, (i + 1) * n + j))
            U.append([(j / n, i / k), ((j + 1) / n, i / k), ((j + 1) / n, (i + 1) / k), (j / n, (i + 1) / k)])
    m.faces("watchtower_fogo", V, F, U)


def braseiro(m, r=.8, fogo=1.75):
    """Cesto de ferro sobre pé de pedra; z = 0 no topo do telhado."""
    m.caixa("bloco", (0, 0, 0), (.86, .86, .16), .03)
    m.cil("bloco", (0, 0, .16), .3, .26, .16, 12)
    m.cil("watchtower_ferro", (0, 0, .30), .26, r * .86, .26, 16, False)
    m.cil("watchtower_brasa", (0, 0, .50), r * .8, r * .8, .06, 16)
    m.cil("watchtower_ferro", (0, 0, .54), r * .9, r * .9, .09, 16, False)
    n = 12
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = lambda t, q, z: (q * math.cos(t), q * math.sin(t), z)
        m.viga("watchtower_ferro", p(a, r * .86, .5), p(a, r * 1.03, .98), .075)
        m.viga("watchtower_ferro", p(a, r * 1.02, .90), p(b, r * 1.02, .90), .09)
        m.viga("watchtower_ferro", p(a, r * 1.03, .98), p(a, r * 1.10, 1.14), .06)
    for i in range(7):                    # lenha saindo do cesto
        a = i * 2.4
        m.viga("watchtower_lenha", (-.35 * math.cos(a), -.35 * math.sin(a), .6), (.55 * math.cos(a), .55 * math.sin(a), 1.02), .14)
    z = .62
    lingua(m, 0, 0, z, r * .58, fogo, .34, .3)
    # línguas menores em volta, abertas para fora, com alturas diferentes
    for g, d, q, h, v, f in ((45, .50, .34, .74, .26, .2), (225, .50, .34, .62, -.30, .2), (-45, .46, .36, .50, .12, 1), (0, .52, .30, .52, .2, .6),
                             (-90, .52, .30, .46, -.2, .4), (135, .45, .34, .7, -.15, .5), (90, .5, .28, .55, .16, 0), (180, .5, .28, .5, -.2, 0)):
        a = math.radians(g)
        lingua(m, r * d * math.cos(a), r * d * math.sin(a), z, q * r, fogo * h, v, f)


def lenha(m, x, y, rot, nl=4, comp=.85, r=.115):
    with m.em(x, y, 0, rot):
        for k in range(nl):
            for i in range(nl + 1 - k):
                yy, z = (i - (nl - k) / 2) * r * 2.05, r + k * r * 1.78
                c = comp * m.r.uniform(.93, 1.05)
                V, F, U, n = [], [], [], 9
                for s in (-1, 1):
                    V += [(s * c / 2, yy + r * math.cos(6.2832 * j / n), z + r * math.sin(6.2832 * j / n)) for j in range(n)]
                F = [(j, (j + 1) % n, (j + 1) % n + n, j + n) for j in range(n)]
                m.faces("madeira", V, F)
                m.faces("watchtower_lenha", V, [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))])
        for s in (-1, 1):
            m.caixa("madeira", (0, s * (nl / 2 + .62) * r * 2.05, 0), (.1, .09, nl * r * 1.9), .02)


PREDIOS = {"watchtower-level-1": torre_1, "watchtower-level-2": torre_2, "watchtower-level-3": torre_3}
ESCALA = {n: 1.0 for n in PREDIOS}
