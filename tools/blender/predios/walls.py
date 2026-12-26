"""Muralhas: muro velho com ameias e adarve que atravessa o lote, torres e portão com rastrilho de ferro na face -Y e escada atrás."""

import math

from mathutils import Vector

from castelo import MalhaGasta, alvenaria_lavada, cantaria_lavada, capim, lajes
from predios import barracks as velho

COR = {
    "muro_pedra": ((.49, .425, .335), (.29, .245, .185), (.095, .08, .06)),
    "muro_base": ((.22, .205, .18), (.135, .125, .11), (.05, .045, .038)),
    "muro_bloco": (.50, .435, .335),
    "muro_escuro": (.23, .215, .19),
    "muro_piso": (.24, .21, .17),
    "muro_grade": (.34, .36, .39),
    "muro_rebite": (.42, .44, .47),
    "muro_vao": (.004, .003, .003),
    "muro_tabua": (.235, .135, .07),
    "muro_viga": (.12, .062, .032),
    "muro_corrente": (.075, .07, .068),
    "muro_agua": (.030, .042, .030),
    "muro_lodo": (.075, .058, .034),
}
TIPO = {"muro_pedra": "pedra", "muro_base": "pedra", "muro_bloco": "bloco", "muro_escuro": "bloco", "muro_piso": "bloco",
        "muro_tabua": "madeira", "muro_viga": "madeira", "muro_agua": "agua", "muro_lodo": "terra"}
MEIO = 2.95              # meio lado do lote, no eixo do meio-fio
PONTA = 3.0              # o muro cobre o meio-fio e acaba em corte, com o adarve aberto
PORTA_2 = .804           # nos níveis 2 e 3 o portão anda uma pedra para a direita: sobra mais muro à esquerda
PORTA = .268             # eixo do portão: quatro pedras do meio-fio dão lugar à passagem


def tinta():
    """Pedra lavada de chuva, ferro oxidado, tábua cinzenta e água parada."""
    alvenaria_lavada("muro_pedra", ((.225, .19, .145), (.41, .355, .275), (.31, .285, .24), (.50, .435, .335), (.36, .29, .20), (.55, .495, .40)), larg=.5, alt=.22)
    alvenaria_lavada("muro_base", ((.085, .078, .065), (.18, .165, .14), (.13, .125, .11), (.235, .215, .18)), (.04, .035, .028), .56, .22, (.04, .036, .028))
    for n in ("muro_bloco", "muro_escuro", "muro_piso"):
        cantaria_lavada(n, COR[n])
    velho.madeira_velha("muro_tabua", COR["muro_tabua"], (.23, .195, .15))
    velho.madeira_velha("muro_viga", COR["muro_viga"])
    velho.metal_velho("muro_grade", COR["muro_grade"], (.17, .115, .08), .35, .55)
    velho.metal_velho("muro_rebite", COR["muro_rebite"], (.20, .15, .11), .35, .5)
    velho.metal_velho("muro_corrente", COR["muro_corrente"], (.10, .055, .032), .4, .6)
    N = velho.novo("muro_agua")
    if N:
        a = COR["muro_agua"]
        c = N.mistura(N.faixa(velho.ruido(N, 1.1), .35, .65), velho.esc(a, .55), velho.esc(a, 1.7))
        c = N.mistura(N.faixa(velho.ruido(N, 2.3, 6.), .55, .62, 0, .85), c, (.105, .135, .035))      # lentilha-d'água
        velho.fechar(N, c, .16, velho.ruido(N, 5.), .25, sombra=.9)


def fiada_ameias(m, x0, x1, y, z, larg, alt, t):
    """Ameias com uma em cada ponta e vão igual entre elas."""
    L = x1 - x0
    n = max(2, round((L - larg) / (larg * 1.75)) + 1)
    for i in range(n):
        ameia(m, x0 + larg / 2 + i * (L - larg) / (n - 1), y, z, larg, alt, t, 0 < i < n - 1)


def ameia(m, x, y, z, larg, alt, t, quebra=False):
    """Uma ameia de três fiadas com capa de chuva; com quebra, uma em cada sete está pela metade."""
    R = m.r
    alt *= R.uniform(.93, 1.06)
    curta = quebra and R.random() < .15
    for k in range(1 if curta else 2):
        m.caixa("muro_bloco", (x, y, z - .02 + k * alt * .5), (larg, t, alt * .51), .035)
    if curta:
        m.caixa("muro_bloco", (x - larg * .22, y, z + alt * .46), (larg * .5, t * .8, alt * .25), .05, torto=.25)
        return
    m.caixa("muro_bloco", (x, y, z + alt - .02), (larg + .025, t + .03, .06), .025)


def talude(m, x0, x1, y0, y1, h, r):
    """Pé de muro mais largo embaixo, com cordão em cima."""
    V = [(x0 - r * .5, y0 - r, 0), (x1 + r * .5, y0 - r, 0), (x1 + r * .5, y1 + r, 0), (x0 - r * .5, y1 + r, 0),
         (x0, y0 - .03, h), (x1, y0 - .03, h), (x1, y1 + .03, h), (x0, y1 + .03, h)]
    m.faces("muro_base", V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    m.caixa("muro_escuro", ((x0 + x1) / 2, (y0 + y1) / 2, h - .02), (x1 - x0 + .1, y1 - y0 + .14, .12), .04)


def pano(m, x0, x1, y0, y1, h, am=(.42, .42, .26), pe=.6):
    """Trecho de muro de x0 a x1 e y0 (frente) a y1: talude, mísulas, caminho de ronda e ameias na frente; atrás, só parapeito. am = largura, altura, espessura."""
    L, c, w = x1 - x0, (x0 + x1) / 2, y1 - y0
    m.caixa("muro_pedra", (c, (y0 + y1) / 2, 0), (L, w, h), .03)
    talude(m, x0, x1, y0, y1, pe, .16)
    n = max(2, round(L / .46))
    for s, y in ((-1, y0), (1, y1)):
        for i in range(n):
            m.caixa("muro_bloco", (x0 + (i + .5) * L / n, y + s * .08, h - .3), (.2, .26, .3), .04)
        m.caixa("muro_bloco", (c, y + s * .06, h - .02), (L + .12, .4, .14), .035)
        m.caixa("muro_pedra", (c, y + s * .08, h + .1), (L + .04, am[2], .2), .02)
        if s < 0:
            fiada_ameias(m, x0 - .02, x1 + .02, y - .08, h + .3, *am)
    m.caixa("muro_piso", (c, (y0 + y1) / 2, h + .01), (L, w, .06), .02)
    if x1 == PONTA:                                       # ponta cortada: cunhais e pedras salientes
        with m.em(x1, (y0 + y1) / 2, 0, 90):
            cunhais(m, -w / 2, w / 2, -.06, pe + .1, h - .1, .24)
            m.saltos(w - .5, pe + .1, h - .2, "muro_bloco", 1.4)
    with m.em(c, y0):
        m.saltos(L - .1, pe + .1, h - .35, "muro_bloco", 1.0)


def cunhais(m, x0, x1, y, z0, z1, e=.3):
    """Pedras de canto alternadas nas duas arestas de uma face."""
    n = int((z1 - z0) / .3)
    for i in range(n):
        a = e * (1.35 if i % 2 else .9)
        for x, s in ((x0, 1), (x1, -1)):
            m.caixa("muro_bloco", (x + s * (a / 2 - .035), y + .1, z0 + i * (z1 - z0) / n), (a, .28, (z1 - z0) / n - .02), .03)


def rastrilho(m, w, h, barras, e, sobe=.0, f=.3):
    """Portão em arco no plano y=0, voltado para -Y: moldura grossa, vão preto e grade de ferro com rebites e pontas embaixo."""
    m.prisma("muro_vao", m.arco(w, h, 12), -.02, .02)
    m.moldura(w, h, f, .3, "muro_bloco")
    m.prisma("muro_bloco", [(-f * .62, h - .06), (f * .62, h - .06), (f * .85, h + f * 1.35), (-f * .85, h + f * 1.35)], -.4, .02)
    r, passo = w / 2, w / barras
    topo = lambda x: h - r + math.sqrt(max(0, r * r - x * x))
    xs = [-r + (i + .5) * passo for i in range(barras)]
    zs = []
    z = sobe + e * 2.6
    while z < h - .3:
        zs.append(z)
        z += passo * 1.15
    for z in zs:
        l = r if z + e < h - r else math.sqrt(max(0, r * r - (z + e - h + r) ** 2))
        if l > passo * .5:
            m.caixa("muro_grade", (0, -.1, z), (2 * l + .04, e * .7, e * .85), .02, .6)
    for x in xs:
        z0, y, a, b = sobe + e * 2, -.17, e * .55, e * .4
        m.caixa("muro_grade", (x, y, z0), (e, e * .8, topo(x) - z0 + .04), .025, .75)
        m.faces("muro_grade", [(x - a, y - b, z0), (x + a, y - b, z0), (x + a, y + b, z0), (x - a, y + b, z0), (x, y, sobe)],
                [(0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], tom=.75)
        for z in zs:
            if z + e < topo(x) - .1:
                m.bola("muro_rebite", (x, y - b, z + e * .42), (e * .32, e * .22, e * .32), 8, .7)


def lateral(m, x, y0, y1, h, am):
    """Acabamento da face +X em x: mísulas, cordão, parapeito e ameias."""
    with m.em(rot=90):
        L, c = y1 - y0, (y0 + y1) / 2
        n = max(2, round(L / .46))
        for i in range(n):
            m.caixa("muro_bloco", (y0 + (i + .5) * L / n, -x - .08, h - .3), (.2, .26, .3), .04)
        m.caixa("muro_bloco", (c, -x - .06, h - .025), (L + .1, .4, .14), .035)
        m.caixa("muro_pedra", (c, -x - .07, h + .1), (L, am[2] * .95, .195), .02)
        if L > 1.2:
            k = max(1, round((L - 2 * am[0]) / (am[0] * 1.9)))
            for i in range(k):
                ameia(m, c + (i + .5 - k / 2) * (L - am[0]) / (k + 1) * 1.02, -x - .07, h + .3, am[0], am[1], am[2])


def corpo(m, x0, x1, y0, y1, h, am, pe):
    """Corpo maciço e baixo do portão."""
    pano(m, x0, x1, y0, y1, h, am, pe)
    cunhais(m, x0, x1, y0 - .06, pe + .1, h - .32, .22)
    fiada_ameias(m, x0 - .02, x1 + .02, y1 + .08, h + .3, *am)
    m.caixa("muro_pedra", (x0 - .04, (y0 + y1) / 2, h + .1), (am[2] * .9, y1 - y0 - am[2] * .5, .2), .02)
    lateral(m, x1, y0, y1, h, am)


def escada(m, x, w, y0, y1, h):
    """Escada maciça de pedra atrás do muro: sobe do chão em y1 até o caminho de ronda em y0."""
    n = round(h / .24)
    p = (y1 - y0) / n
    for i in range(n):
        z = h * (n - i) / n
        y = y0 + (i + .5) * p
        m.caixa("muro_pedra", (x, y, 0), (w - .06, p + .01, z - .1), .01)
        m.caixa("muro_bloco", (x, y + .02, z - .11), (w + .06, p + .05, .12), .025)
    with m.em(x + w / 2 - .03, y0 + .1, 0, 90):           # lado de fora: vão de despejo e pedras salientes
        L = y1 - y0
        with m.em(.48, 0):
            m.prisma("muro_vao", m.arco(.56, h * .46, 8), -.02, .02)
            m.moldura(.56, h * .46, .13, .07, "muro_bloco")
        m.saltos(2 * L, .2, h, "muro_bloco", 1.0, lambda q, z: q < .1 or z > h * (1 - q / L) - .45 or q < .95 and z < h * .46 + .15)


def verde(m, y0, y1, arb, porta=PORTA):
    """Gramado do lote com meio-fio aberto na passagem do portão, capim fora da faixa y0..y1 (muro e fosso) e arbustos (x, y, raio)."""
    m.caixa("terra", (0, 0, -.02), (5.9, 5.9, .05), .02)
    m.meio_fio(5.9, vao=(porta - .9, porta + .9))
    capim(m, 5.6, 230, lambda x, y: y0 < y < y1 or (abs(x - porta) < 1.4 and y < y0), "patio")
    for x, y, r in arb:
        m.arbusto(x, y, r, "folha_escura" if r > .27 else "folha")


def torre(m, w, h, am, pe=.6, cinta=None, frestas=()):
    """Torre quadrada: talude, cunhais, cinta, mísulas e ameias nos quatro lados."""
    m.caixa("muro_pedra", (0, 0, 0), (w, w, h), .03)
    talude(m, -w / 2, w / 2, -w / 2, w / 2, pe, .15)
    if cinta:
        m.caixa("muro_bloco", (0, 0, cinta), (w + .09, w + .09, .11), .03)
    m.caixa("muro_bloco", (0, 0, h - .02), (w + .36, w + .36, .13), .035)
    m.caixa("muro_pedra", (0, 0, h + .1), (w + .30, w + .30, .2), .02)
    m.caixa("muro_piso", (0, 0, h + .25), (w - .12, w - .12, .07), .02)
    n = max(2, round(w / .34))
    for g in (0, 90, 180, 270):
        with m.em(rot=g):
            fiada_ameias(m, -w / 2 - .15, w / 2 + .15, -w / 2 - .15 + am[2] / 2, h + .3, *am)
            if g > 90:
                continue
            for i in range(n):
                m.caixa("muro_bloco", (-w / 2 + (i + .5) * w / n, -w / 2 - .08, h - .28), (.17, .22, .27), .04)
            cunhais(m, -w / 2, w / 2, -w / 2 - .06, pe + .1, h - .3, .24)
            with m.em(0, -w / 2):
                m.saltos(w - .6, pe + .1, h - .35, "muro_bloco", 1.1, lambda x, z: any(abs(z - f - .15) < .5 for f in frestas) and abs(x) < .35)
                for f in frestas:
                    with m.em(0, 0, f):
                        fresta(m)


def torre_redonda(m, r, h, am, pe=.7, cintas=(), frestas=()):
    """Torre redonda com pé alargado, matacães salientes e ameias; frestas = (altura, ângulo)."""
    m.cil("muro_pedra", (0, 0, 0), r, r * .97, h, 32)
    m.cil("muro_base", (0, 0, 0), r + .24, r + .03, pe, 32)
    m.cil("muro_escuro", (0, 0, pe - .02), r + .07, r + .05, .11, 32)
    for z in cintas:
        m.cil("muro_bloco", (0, 0, z), r + .05, r + .05, .1, 32)
    R, n = r + .22, round(2 * math.pi * r / .36)
    for i in range(n):
        with m.em(rot=360 * i / n):
            m.caixa("muro_bloco", (r + .03, 0, h - .5), (.18, .17, .26), .04)
            m.caixa("muro_bloco", (r + .09, 0, h - .26), (.30, .17, .27), .04)
    m.cil("muro_bloco", (0, 0, h), R + .02, R + .02, .11, 32)
    m.cil("muro_pedra", (0, 0, h + .11), R, R, .24, 32, False)
    m.cil("muro_piso", (0, 0, h + .11), R - .1, R - .1, .16, 32)
    k = round(2 * math.pi * R / (am[0] * 1.75))
    for i in range(k):
        with m.em(rot=360 * (i + .5) / k):
            with m.em(R - am[2] / 2, 0, 0, 90):
                ameia(m, 0, 0, h + .33, am[0], am[1], am[2], True)
    for _ in range(int(26 * r * h / 3)):
        with m.em(rot=m.r.uniform(-150, 40)):
            m.caixa("muro_bloco", (r, 0, pe + .1 + .2 * m.r.randrange(int((h - pe - .7) / .2))), (.07, m.r.uniform(.2, .36), .17), .02)
    for z, g in frestas:
        with m.em(rot=g):
            with m.em(0, -r - .01, z):
                fresta(m)


def fresta(m, h=.5):
    """Seteira em cruz com moldura de pedra."""
    m.caixa("muro_bloco", (0, .02, -.08), (.34, .12, h + .16), .03)
    m.prisma("muro_vao", [(-.035, 0), (.035, 0), (.035, h), (-.035, h)], -.055, .02)
    m.prisma("muro_vao", [(-.1, h * .52), (.1, h * .52), (.1, h * .66), (-.1, h * .66)], -.055, .02)


def entulho(m, pontos):
    """Pedras caídas do muro, meio enterradas."""
    for x, y, q in pontos:
        with m.em(x, y, -.03, m.r.uniform(0, 90)):
            m.caixa("muro_bloco", (0, 0, 0), (q, q * .7, q * .55), .05, torto=.3)


def muralha_1():
    """Muro velho de pedra que atravessa o lote, com ameias e adarve, torre quadrada na ponta e portão em arco com rastrilho de ferro."""
    m = MalhaGasta(281)
    tinta()
    verde(m, -1.5, .7, ((2.45, -1.75, .24), (2.0, 1.3, .26), (.9, 2.35, .28), (-2.35, -2.3, .18)))
    am = (.34, .32, .24)
    pano(m, -PONTA, PONTA, -.95, .3, 2.05, am, .5)
    escada(m, 1.95, .9, .35, 2.5, 2.05)
    with m.em(-2.32, -.42):
        torre(m, 1.4, 3.35, am, .6, 2.2, (1.25, 2.5))
    with m.em(PORTA):
        corpo(m, -1.12, 1.12, -1.25, .35, 2.75, am, .55)
        with m.em(0, -1.25):
            rastrilho(m, 1.6, 2.15, 5, .135, .12, .25)
    with m.em(2.1, -.95):
        m.hera(.9, 1.7, 420)
    with m.em(PONTA, -.2, 0, 90):
        m.hera(.7, 1.3, 300)
    lajes(m, PORTA - .95, PORTA + .95, -3.0, -1.3, .36)
    entulho(m, ((-1.2, -1.6, .3), (-1.5, -1.45, .2), (1.75, -1.4, .26), (2.7, -1.35, .2)))
    return m


def muralha_2():
    """Portão entre duas torres quadradas gêmeas, muro alto, fosso de água parada e ponte de madeira presa por correntes."""
    m = MalhaGasta(282)
    tinta()
    verde(m, -2.95, .9, ((2.45, 1.5, .26), (1.0, 2.45, .28)), PORTA_2)
    am = (.34, .34, .25)
    pano(m, -PONTA, PONTA, -.8, .4, 2.5, am, .6)
    escada(m, 2.38, .85, .45, 2.75, 2.5)
    fosso(m, -.9)
    with m.em(-1.9, -.8):
        with m.em(0, -.01, 1.25):
            fresta(m)
    with m.em(-2.65, -.8):
        m.hera(.5, 2.0, 380)
    with m.em(PORTA_2):
        corpo(m, -1.0, 1.0, -1.1, .4, 3.15, am, .65)
        with m.em(0, -1.1):
            rastrilho(m, 1.7, 2.55, 5, .145, .3, .24)
        for s in (-1, 1):
            with m.em(s * 1.5, -.72):
                torre(m, 1.25, 4.3, am, .7, 2.95, (1.4, 3.3))
        ponte(m, 1.75, -1.1, -MEIO - .1, 2.75)
    return m


def muralha_3():
    """Fortaleza de portão: duas torres redondas altas com matacães, galeria de madeira sobre o arco, muro com contrafortes, fosso e ponte."""
    m = MalhaGasta(283)
    tinta()
    verde(m, -2.95, 1.2, ((2.5, 1.9, .24),), PORTA_2)
    am = (.34, .36, .25)
    pano(m, -PONTA, PONTA, -.75, .5, 3.2, am, .75)
    escada(m, 2.4, .85, .55, 2.9, 3.2)
    fosso(m, -.9)
    for x in (-2.75, -1.75):                              # contrafortes em degraus
        with m.em(x, -.72):
            m.caixa("muro_base", (0, -.17, 0), (.46, .5, .85), .04)
            m.caixa("muro_pedra", (0, -.12, .8), (.36, .38, 1.35), .03)
            m.prisma_lado(0, .36, -.31, .02, 2.15, 2.55, "muro_bloco")
    with m.em(-2.25, -.76, 1.45):
        fresta(m)
    with m.em(PORTA_2):
        corpo(m, -1.0, 1.0, -1.05, .5, 4.15, am, .8)
        with m.em(0, -1.05):
            rastrilho(m, 1.7, 2.95, 5, .15, .3, .24)
            galeria(m, 1.7, 3.42)
        for s in (-1, 1):
            with m.em(s * 1.5, -.62):
                torre_redonda(m, .74, 5.35, am, .85, (3.35,), ((1.7, -12), (3.9, -12), (2.5, 75), (4.1, 75)))
        ponte(m, 1.75, -1.05, -MEIO - .1, 3.1)
    return m


def galeria(m, w, z):
    """Balcão de tábuas sobre mãos-francesas, com frestas e telhado de uma água, acima do arco."""
    y = -.55
    for x in (-w / 2 + .1, 0, w / 2 - .1):
        m.viga("muro_viga", (x, 0, z - .42), (x, y + .06, z), .1)
        m.viga("muro_viga", (x, .02, z + .03), (x, y - .06, z + .03), .1)
    n = round(w / .19)
    for i in range(n):
        x = -w / 2 + (i + .5) * w / n
        if i % 3 != 1:
            m.caixa("muro_tabua", (x, y, z + .06), (w / n - .012, .06, .72 + m.r.uniform(-.03, .03)), .01)
        else:
            m.caixa("muro_tabua", (x, y, z + .06), (w / n - .012, .06, .34), .01)
            m.caixa("muro_vao", (x, y + .05, z + .38), (w / n, .04, .3), .005)
    m.caixa("muro_viga", (0, y - .03, z + .04), (w + .08, .1, .1), .015)
    m.caixa("muro_viga", (0, y - .03, z + .72), (w + .08, .1, .09), .015)
    m.telhas("muro_viga", (-w / 2 - .1, y - .2, z + .74), (w / 2 + .1, y - .2, z + .74), (w / 2 + .1, .05, z + 1.12), (-w / 2 - .1, .05, z + 1.12), .17, .2, .03, "muro_viga", .02)


def fosso(m, y0):
    """Fosso do pé do muro (y0) até o meio-fio da frente; em cada ponta a água passa por uma comporta de pedra com grade."""
    a, y1 = MEIO, -MEIO + .05
    m.faces("muro_agua", [(-a, y0, .07), (-a, y1, .07), (a, y1, .07), (a, y0, .07)], [(0, 1, 2, 3)])
    R = m.r
    for y, s in ((y0 - .02, -1), (y1 + .02, 1)):          # beira de lodo, torta, e pedras
        n = 40
        V = []
        for i in range(n + 1):
            x = -a + 2 * a * i / n
            V += [(x, y, .11), (x, y + s * (.10 + .13 * R.random()), .072)]
        m.faces("muro_lodo", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) if s > 0 else (2 * i + 2, 2 * i + 3, 2 * i + 1, 2 * i) for i in range(n)])
        for _ in range(16):
            q = R.uniform(.12, .26)
            with m.em(R.uniform(-a + .3, a - .3), y + s * R.uniform(-.02, .12), .02, R.uniform(0, 90)):
                m.caixa("muro_escuro", (0, 0, 0), (q, q * .8, q * .6), .04)
    for cx in (-2.35, -1.2, -.5, 2.45):                    # juncos na beira da frente
        for _ in range(16):
            x, h, k = cx + R.gauss(0, .13), R.uniform(.25, .5), R.gauss(0, .07)
            y = y1 + .12 + R.gauss(0, .05)
            m.faces("folha", [(x - .018, y, .05), (x + .018, y, .05), (x + k, y - .03, h)], [(0, 1, 2)], tom=R.random())
    c, L = (y0 + y1) / 2 - .02, y0 - y1 + .1
    for x in (-MEIO, MEIO):
        m.caixa("muro_pedra", (x, c, 0), (.3, L, .56), .03)
        m.caixa("muro_bloco", (x, c, .54), (.4, L + .06, .13), .035)
        with m.em(x + .15, c - .06, 0, 90):
            m.prisma("muro_vao", m.arco(.95, .46, 10), -.012, .02)
            for q in (-.3, -.1, .1, .3):
                m.caixa("muro_grade", (q, -.02, 0), (.065, .05, .44 if abs(q) < .2 else .33), .01, .6)


def ponte(m, w, v0, v1, zc):
    """Ponte levadiça baixada: longarinas, pranchas gastas de v0 a v1, e correntes que sobem até zc na parede do portão."""
    m.caixa("muro_escuro", (0, v1 + .18, 0), (w - .06, .3, .2), .03)
    n = round((v0 - v1) / .2)
    for s in (-1, 1):
        m.caixa("muro_viga", (s * w * .36, (v0 + v1) / 2, .02), (.18, v0 - v1, .22), .03, .1)
    for i in range(n):
        m.caixa("muro_tabua", (m.r.uniform(-.045, .045), v0 - (i + .5) * (v0 - v1) / n, .23 + m.r.uniform(-.012, .012)), (w + m.r.uniform(-.1, .04), (v0 - v1) / n - .022, .08), .018, torto=.012)
    for s in (-1, 1):
        x = s * (w / 2 - .1)
        m.caixa("muro_viga", (x, (v0 + v1) / 2, .30), (.11, v0 - v1 - .1, .07), .012)
        a, b = Vector((x, v1 + .45, .38)), Vector((s * (w / 2 - .02), v0 - .02, zc))
        m.caixa("muro_vao", (b.x, v0 - .0, zc - .06), (.14, .06, .16), .01)
        m.bola("muro_corrente", tuple(a), .06, 8)
        k = 22
        for i in range(k):                                 # elos alternados, com barriga leve
            p, q = (a.lerp(b, t) - Vector((0, 0, .22 * math.sin(math.pi * t))) for t in (i / k, (i + 1) / k))
            m.viga("muro_corrente", p, q, .062 if i % 2 else .036)


PREDIOS = {"walls-level-1": muralha_1, "walls-level-2": muralha_2, "walls-level-3": muralha_3}
ESCALA = {k: 1.05 for k in PREDIOS}
