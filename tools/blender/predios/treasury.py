"""Tesouraria: casa-forte de pedra com telhado de bronze e cumeeira dourada, porta chapeada de ferro e baús abertos, sacas e barras de ouro na entrada."""
import math

import bpy
from mathutils import Matrix, Vector

from castelo import Malha, capim, esc, lajes
from predios import barracks as velho
from predios.embassy import cunhais

# tes_ouro_velho, tes_moeda*, tes_latao, moeda e pilha também são usados por tecnologias.py
COR = {
    "tes_ouro_velho": (.55, .33, .055),
    "tes_moeda": (.95, .58, .09),
    "tes_moeda_borda": (.62, .32, .035),
    "tes_moeda_fundo": (.78, .43, .05),
    "tes_latao": (.90, .50, .07),
    "tes_pedra": ((.66, .58, .45), (.43, .37, .28), (.14, .115, .085)),
    "tes_cunhal": (.66, .58, .45),
    "tes_bronze": (.21, .135, .055),
    "tes_cume": (.84, .46, .040),
    "tes_chapa": (.075, .074, .076),
    "tes_cravo": (.27, .26, .25),
    "tes_porta": (.120, .058, .028),
    "tes_bau": (.235, .105, .045),
    "relevo_tes_estopa": (.60, .46, .28),
    "tes_corda": (.36, .25, .13),
    "tes_tesouro": (1.0, .55, .024),
    "tes_barra": (1.0, .54, .026),
}
TIPO = {"tes_ouro_velho": "metal", "tes_pedra": "pedra", "tes_cunhal": "bloco", "tes_bronze": "telha", "tes_porta": "madeira", "tes_bau": "madeira",
        "tes_corda": "madeira"}


def tinta():
    """Pedra clara e gasta, bronze escurecido e ferro; o ouro dos baús é a única coisa que brilha."""
    velho.envelhecer()
    velho.pedra_velha("tes_pedra", *COR["tes_pedra"], .48, .235)
    velho.bloco_velho("tes_cunhal", COR["tes_cunhal"])
    velho.telha_velha("tes_bronze", ((.125, .070, .020), (.205, .118, .028), (.285, .170, .040), (.225, .125, .026), (.360, .225, .058)), .20, (.17, .22, .13))
    for b in bpy.data.materials["tes_bronze"].node_tree.nodes:
        if b.type == "BSDF_PRINCIPLED":                              # chapa batida, não tabuinha
            b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = .55, .42
        if b.type == "BUMP":
            b.inputs["Strength"].default_value = .10
    velho.metal_velho("tes_cume", COR["tes_cume"], (.36, .165, .024), .45, .42)
    velho.metal_velho("tes_chapa", COR["tes_chapa"], (.125, .060, .032), .4, .55)
    velho.metal_velho("tes_cravo", COR["tes_cravo"], (.17, .10, .06), .4, .5)
    velho.madeira_velha("tes_porta", COR["tes_porta"], (.13, .10, .075))
    velho.madeira_velha("tes_bau", COR["tes_bau"], (.20, .145, .095))
    velho.pano_velho("relevo_tes_estopa", COR["relevo_tes_estopa"])
    for n, k in (("tes_tesouro", .26), ("tes_barra", .16)):         # brilho próprio fraco: a sombra do baú apagava o ouro
        N = velho.novo(n)
        if N:
            a = COR[n]
            c = N.mistura(N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"], esc(a, .55), esc(a, 1.08))
            ao = N.n("AmbientOcclusion", {"samples": 8}, Distance=.10).outputs["AO"]
            c = N.mistura(N.faixa(ao, .25, .90, .75, 0.), c, (.22, .070, .004))
            b = N.n("BsdfPrincipled", Base_Color=c, Roughness=.36, Metallic=.45, Emission_Color=c, Emission_Strength=k)
            N.n("OutputMaterial", i0=b.outputs[0])


def moeda(m, x, y, z, r=.42, h=.13):
    """Moeda deitada: serrilha escura, orla e losango em relevo."""
    m.cil("tes_moeda_borda", (x, y, z), r * .97, r * .97, h * .9, 24, tom=.5)
    m.cil("tes_moeda", (x, y, z + h * .3), r, r, h * .7, 24, tom=m.r.uniform(.45, .8))
    m.cil("tes_moeda_fundo", (x, y, z + h), r * .8, r * .8, .008, 24, tom=.5)
    m.cil("tes_moeda", (x, y, z + h), r * .46, r * .42, .03, 4, tom=.8)


def pilha(m, x, y, n, r=.42, h=.135, z=0, solto=.05):
    for i in range(n):
        q = solto if i else 0
        moeda(m, x + m.r.uniform(-q, q), y + m.r.uniform(-q, q), z + i * h, r, h - .012)


# ------------------------------------------------------------------ tesouro
def monte(m, w, d, h, z, n):
    """Moedas amontoadas numa base w x d, mais altas no meio, com uma ou outra em pé."""
    m.bola("tes_tesouro", (0, 0, z), (w * .47, d * .47, h * .86), 16, .25)
    for i in range(n):
        a, k = i * 2.39996, math.sqrt((i + .5) / n)
        x, y = w * .46 * k * math.cos(a), d * .46 * k * math.sin(a)
        antes = m.M
        m.M = antes @ Matrix.Translation((x, y, z + h * math.sqrt(max(0, 1 - k * k)) * .88)) @ Matrix.Rotation(m.r.uniform(-.6, .6) - y / d * 1.1, 4, "X") @ Matrix.Rotation(m.r.uniform(-.5, .5) + x / w * 1.1, 4, "Y")
        m.cil("tes_tesouro", (0, 0, 0), .070, .070, .026, 12, tom=m.r.uniform(.45, 1))
        m.M = antes


def bau(m, x, y, rot=0, e=1., z=0):
    """Baú de tábuas com cintas de ferro, tampa abaulada aberta para trás e moedas até a borda; boca para -Y local."""
    w, d, h = .98, .62, .46
    with m.em(x, y, z, rot, e):
        for s in (-1, 1):
            m.caixa("tes_chapa", (s * .36, 0, -.02), (.12, d * .9, .06), .01)
        for i in range(3):
            m.caixa("tes_bau", (0, 0, .03 + i * h / 3), (w, d, h / 3 - .008), .015)
        for q in (-1, 0, 1):
            m.caixa("tes_chapa", (q * (w / 2 - .07), 0, .02), (.085, d + .04, h), .01)
            for z0 in (.12, .34):
                m.bola("tes_cravo", (q * (w / 2 - .07), -d / 2 - .025, z0), .022, 6)
        m.caixa("tes_cume", (0, -d / 2 - .035, h * .52), (.17, .04, .20), .015)
        m.caixa("tes_chapa", (0, -d / 2 - .058, h * .60), (.035, .012, .07), .002)
        for s in (-1, 1):
            m.viga("tes_chapa", (s * (w / 2 + .03), -.12, h * .66), (s * (w / 2 + .03), .12, h * .66), .035)
        arco = [(d * .5 * math.cos(math.pi * i / 10), .235 * math.sin(math.pi * i / 10)) for i in range(11)]
        antes = m.M
        m.M = antes @ Matrix.Translation((0, d / 2, h + .03)) @ Matrix.Rotation(math.radians(-122), 4, "X") @ Matrix.Translation((0, -d / 2, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z")
        m.prisma("tes_bau", arco, -w / 2, w / 2, .5)
        for q in (-1, 0, 1):
            c = q * (w / 2 - .07)
            m.prisma("tes_chapa", [(a * 1.05, b * 1.08) for a, b in arco], c - .042, c + .042)
        m.M = antes
        with m.em(0, -.01):
            monte(m, w * .96, d * .96, .25, h, 58)


def barras(m, x, y, rot=0, base=3, z=.09, e=1.):
    """Barras de ouro cruzadas em camadas sobre um estrado de madeira."""
    with m.em(x, y, 0, rot, e):
        for s in (-1, 0, 1):
            m.caixa("tes_bau", (s * .24, 0, 0), (.11, .60, .05), .01)
        for i in range(4):
            m.caixa("tes_corda", (0, -.225 + .15 * i, .045), (.66, .125, .04), .008)
        P = lambda c: [(c - .086, 0), (c + .086, 0), (c + .050, .100), (c - .050, .100)]
        for k in range(base):
            n = 3 if k < base - 1 else 2
            with m.em(z=z + .104 * k, rot=90 * (k % 2)):
                for i in range(n):
                    m.prisma("tes_barra", P((i - (n - 1) / 2) * .205), -.29, .29, m.r.uniform(.25, 1))


def saca(m, x, y, r=.19, h=.40, aberta=False):
    """Saca de estopa: amarrada, ou de boca arregaçada e cheia de moedas."""
    P = ((0, .86), (.10, 1.06), (.32, 1.14), (.55, 1.02), (.74, .74), (.86, .42)) if not aberta else ((0, .84), (.14, 1.04), (.5, 1.08), (.86, .96), (1, 1.05))
    t = m.r.random()
    for (a, p), (b, q) in zip(P, P[1:]):
        m.cil("relevo_tes_estopa", (x, y, h * a), r * p, r * q, h * (b - a), 16, False, tom=t)
    if aberta:
        m.cil("relevo_tes_estopa", (x, y, h * .91), r * 1.15, r * 1.12, h * .12, 16, False, tom=.9)
        with m.em(x, y):
            monte(m, r * 2, r * 2, .12, h * .95, 22)
    else:
        m.cil("tes_corda", (x, y, h * .84), r * .48, r * .45, .04, 12)
        m.cil("relevo_tes_estopa", (x, y, h * .90), r * .36, r * .62, h * .20, 11, tom=t)


# ------------------------------------------------------------------ casa-forte
def telhado(m, W, D, z, rh, o=.24, ponta=True):
    """Telhado de quatro águas de telha de bronze, cumeeira em X, com espigões e cumeeira dourados e gastos."""
    a, b = W / 2 + o, D / 2 + o
    c = max(0, a - b)                                       # meia cumeeira
    t = z + rh
    m.caixa("tes_cunhal", (0, 0, z - .16), (W + .22, D + .22, .15), .03)
    m.caixa("tes_chapa", (0, 0, z - .02), (2 * a - .04, 2 * b - .04, .05), .01)
    A, B, C, E = (-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)
    F, G = (-c, 0, t), (c, 0, t)
    for q in ((A, B, G, F), (B, C, G, G), (C, E, F, F, ), (E, A, F, F)):
        if q[0] is C:
            q = (C, E, F, G)
        m.telhas("tes_bronze", *q, .36, .44, .030, "tes_chapa", .006)      # chapas grandes de metal
    up = lambda p, k=.045: (p[0], p[1], p[2] + k)
    for p, q in ((A, F), (B, G), (C, G), (E, F)):
        p, q = Vector(up(p)), Vector(up(q))
        n = max(3, round((q - p).length / .42))
        for i in range(n):
            m.viga("tes_cume", p.lerp(q, i / n + .008), p.lerp(q, (i + 1) / n - .008), .105, m.r.random())
        m.bola("tes_cume", tuple(p), .10, 10)
    if c > .05:
        m.cumeeira(up(F, .06), up(G, .06), "tes_cume", .17)
        n = max(2, round(2 * c / .26))
        for i in range(1, n):                               # crista recortada
            x = -c + 2 * c * i / n
            m.prisma("tes_cume", [(x - .07, t + .12), (x + .07, t + .12), (x, t + .30)], -.022, .022)
    if ponta:
        for p in {F, G}:
            m.cil("tes_cume", (*p[:2], t + .04), .13, .07, .16, 12)
            m.bola("tes_cume", (*p[:2], t + .28), .115, 12)
            m.cil("tes_cume", (*p[:2], t + .36), .045, .005, .30, 10)


def grade(m, w=.32, h=.46):
    """Fresta funda com grade de ferro cravada, verga e peitoril de pedra."""
    m.prisma("escuro", [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], -.012, .02)
    for i in range(3):
        m.caixa("tes_cravo", ((i - 1) * w * .30, -.06, -.02), (.034, .034, h + .04), .004)
    for z in (.30, .70):
        m.caixa("tes_cravo", (0, -.065, h * z), (w + .06, .026, .032), .004)
    m.caixa("tes_cunhal", (0, -.03, h), (w + .28, .16, .14), .02)
    m.caixa("tes_cunhal", (0, -.04, -.11), (w + .28, .18, .11), .02)
    for s in (-1, 1):
        m.caixa("tes_cunhal", (s * (w / 2 + .06), -.02, 0), (.11, .11, h), .015)


def porta(m, w=1.0, h=1.45):
    """Porta de duas folhas de carvalho chapeadas de ferro: cintas, cravos, ferrolho e cadeado, em arco de aduelas grossas."""
    m.prisma("tes_porta", m.arco(w, h, 12), -.03, .02)
    m.caixa("escuro", (0, -.034, 0), (.022, .012, h - .02), .002)
    for s in (-1, 1):
        for i in range(1, 3):
            m.caixa("escuro", (s * i * w / 6, -.031, 0), (.010, .006, h - w * .28), .001)
        for z in (.10, .36, .62):
            m.caixa("tes_chapa", (s * w * .25, -.045, h * z), (w * .47, .035, .105), .008)
            for i in range(4):
                m.bola("tes_cravo", (s * w * (.07 + .12 * i), -.068, h * z + .052), .024, 6)
        m.viga("tes_cravo", (s * .10, -.075, h * .45), (s * .10, -.075, h * .57), .032)
    m.caixa("tes_cravo", (0, -.085, h * .50), (w * .74, .05, .065), .01)                 # ferrolho
    m.caixa("tes_cume", (0, -.13, h * .385), (.16, .07, .17), .02)                       # cadeado
    m.viga("tes_cravo", (-.05, -.13, h * .50), (-.05, -.13, h * .54), .03)
    m.moldura(w, h, .24, .24, "tes_cunhal")
    m.caixa("tes_cunhal", (0, -.16, h - .02), (.24, .24, .34), .03)


def corpo(m, W, D, H, pe=.55):
    """Bloco de cantaria com embasamento em talude, cunhais e cinta de pedra."""
    k = .17
    a, b = W / 2, D / 2
    V = [(-a - k, -b - k, 0), (a + k, -b - k, 0), (a + k, b + k, 0), (-a - k, b + k, 0), (-a, -b, pe), (a, -b, pe), (a, b, pe), (-a, b, pe)]
    m.faces("pedra_escura", V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    m.caixa("tes_pedra", (0, 0, .05), (W, D, H - .05), .03)
    m.caixa("tes_cunhal", (0, 0, pe - .02), (W + .09, D + .09, .10), .025)
    cunhais(m, W, D, pe + .08, H - pe - .20, ((-1, -1), (1, -1), (1, 1)))


def ancora(m, x, z):
    """Tirante de ferro em X que amarra a parede."""
    for s in (-1, 1):
        m.viga("tes_chapa", (x - .13, -.03, z - s * .13), (x + .13, -.03, z + s * .13), .05)
    m.bola("tes_cravo", (x, -.055, z), .04, 8)


def torreao(m, x, y, s, h, rh):
    """Torreão quadrado de canto com fresta gradeada e telhado de bronze."""
    with m.em(x, y):
        corpo(m, s, s, h)
        for rot in (0, 90):
            with m.em(rot=rot):
                with m.em(0, -s / 2, h - .82):
                    grade(m, .22, .42)
        telhado(m, s, s, h, rh, .16)


def lote(m, vao):
    m.caixa("terra_lote", (0, 0, -.02), (5.9, 5.9, .05), .02)
    m.meio_fio(5.9, vao=vao)


def tesouraria_1():
    """Casa-forte baixa de pedra com telhado de bronze e cumeeira dourada, porta chapeada de ferro, baú aberto, sacas e barras de ouro."""
    m = Malha(801)
    tinta()
    lote(m, (-1.7, .1))
    W, D, H, x0, y0 = 3.1, 2.7, 1.95, -.45, .75
    with m.em(x0, y0):
        corpo(m, W, D, H, .42)
        telhado(m, W, D, H, 1.35)
        with m.em(-.45, -D / 2):
            m.caixa("tes_cunhal", (0, -.14, 0), (1.75, .5, .10), .03)
            with m.em(0, -.05, .10):
                porta(m, .92, 1.28)
        with m.em(1.12, -D / 2, .95):
            grade(m)
        with m.em(W / 2, 0, 0, 90):
            for x in (-.62, .62):
                with m.em(x, 0, .95):
                    grade(m)
            ancora(m, 0, 1.18)
    lajes(m, -1.65, .05, -2.98, -.95)
    lajes(m, .35, 2.7, -2.5, -.85)
    bau(m, 1.15, -1.36, 38, 1.16)
    barras(m, 2.12, -1.05, 30, 4)
    barras(m, .45, -2.12, 20, 3, e=.95)
    saca(m, 1.55, -2.05, .21, .40, True)
    saca(m, 2.05, -1.75, .20, .42)
    saca(m, -1.98, -.95, .20, .42)
    saca(m, -2.25, -1.28, .18, .36)
    m.arbusto(2.35, 1.2, .26)
    m.arbusto(-2.45, -2.2, .22)
    capim(m, 5.5, 150, lambda x, y: (abs(x - x0) < 1.8 and y > -.8) or (-1.6 < x < .4 and y < 0) or (.3 < x and -2.6 < y < -.6))
    return m


def tesouraria_2():
    """Casa-forte de dois pisos com torreão de canto, telhados de bronze de cumeeira dourada, porta de ferro, dois baús abertos, sacas e barras."""
    m = Malha(802)
    tinta()
    lote(m, (-1.7, .3))
    W, D, H, x0, y0 = 3.5, 3.0, 2.75, -.40, .85
    with m.em(x0, y0):
        corpo(m, W, D, H)
        m.caixa("tes_cunhal", (0, 0, 1.72), (W + .08, D + .08, .10), .025)
        telhado(m, W, D, H, 1.45)
        with m.em(-.05, -D / 2):
            m.caixa("tes_cunhal", (0, -.16, 0), (1.9, .55, .12), .03)
            with m.em(0, -.05, .12):
                porta(m, 1.0, 1.38)
        for x in (-.20, 1.05):
            with m.em(x, -D / 2, 1.98):
                grade(m)
        with m.em(W / 2, 0, 0, 90):
            for x in (-.80, .05, .90):
                with m.em(x, 0, 1.98):
                    grade(m)
            for x in (-.75, .75):
                ancora(m, x, 1.28)
    torreao(m, x0 - W / 2 + .22, y0 - D / 2 + .30, 1.25, 3.75, 1.35)
    lajes(m, -1.2, .6, -2.98, -1.05)
    lajes(m, .55, 2.8, -2.7, -.85)
    bau(m, 1.08, -1.35, 32, 1.08)
    bau(m, 2.16, -1.42, 50, 1.08)
    barras(m, .62, -2.22, 20, 4)
    barras(m, 2.42, -.45, 60, 4, e=1.0)
    saca(m, 1.38, -2.05, .21, .40, True)
    saca(m, 1.85, -2.12, .20, .42)
    saca(m, 1.62, -2.45, .18, .36)
    saca(m, -2.30, -1.75, .20, .42)
    m.arbusto(2.5, 2.2, .22)
    m.arbusto(-2.55, -2.35, .20)
    capim(m, 5.5, 110, lambda x, y: (abs(x - x0) < 2. and y > -1.) or (-1.4 < x < .7 and y < 0) or (.4 < x and y < 0))
    return m


def tesouraria_3():
    """Casa-forte com torre central de telhado de bronze e ponta dourada, dois torreões, porta de ferro, três baús abertos, sacas e barras."""
    m = Malha(803)
    tinta()
    lote(m, (-1.7, .3))
    W, D, H, x0, y0 = 3.8, 3.2, 2.70, -.30, .85
    with m.em(x0, y0):
        corpo(m, W, D, H)
        m.caixa("tes_cunhal", (0, 0, 1.72), (W + .08, D + .08, .10), .025)
        telhado(m, W, D, H, 1.60, ponta=False)
        with m.em(0, .15):                                  # torre do cofre
            s, h = 1.95, 4.55
            m.caixa("tes_pedra", (0, 0, 2.4), (s, s, h - 2.4), .03)
            cunhais(m, s, s, 2.9, h - 3.02, ((-1, -1), (1, -1), (1, 1)))
            for rot in (0, 90):
                with m.em(rot=rot):
                    for x in (-.42, .42):
                        with m.em(x, -s / 2, h - .78):
                            grade(m, .26, .44)
            telhado(m, s, s, h, 1.45, .20)
        with m.em(.02, -D / 2):
            m.caixa("tes_cunhal", (0, -.16, 0), (2.0, .55, .12), .03)
            with m.em(0, -.05, .12):
                porta(m, 1.08, 1.45)
        with m.em(W / 2, 0, 0, 90):
            for x in (-.35, .45):
                with m.em(x, 0, 1.95):
                    grade(m)
                ancora(m, x, 1.28)
    for x, y in ((x0 - W / 2 + .10, y0 - D / 2 + .16), (x0 + W / 2 - .10, y0 + D / 2 - .16)):
        torreao(m, x, y, 1.02, 3.25, 1.05)
    lajes(m, -1.2, .6, -2.98, -1.05)
    lajes(m, .55, 2.8, -2.75, -1.35)
    bau(m, .95, -1.42, 25)
    bau(m, 2.02, -1.62, 45)
    bau(m, 2.68, -.66, 58)
    barras(m, .35, -2.42, 15, 4)
    barras(m, 2.62, -2.20, 45, 4, e=1.0)
    saca(m, 1.10, -2.40, .21, .40, True)
    saca(m, 1.55, -2.58, .20, .42)
    saca(m, 2.05, -2.55, .19, .38, True)
    saca(m, -1.60, -1.62, .20, .42)
    m.arbusto(-2.6, -2.3, .20)
    capim(m, 5.5, 80, lambda x, y: (abs(x - x0) < 2.3 and y > -1.3) or (-1.4 < x < .7 and y < 0) or (.3 < x and y < 0))
    return m


PREDIOS = {"treasury-level-1": tesouraria_1, "treasury-level-2": tesouraria_2, "treasury-level-3": tesouraria_3}
