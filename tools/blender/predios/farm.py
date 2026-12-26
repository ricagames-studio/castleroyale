"""Fazenda: celeiro de taipa e colmo velho, seara dourada entre leiras de couve e, no fundo do lote, o que cresce com o nível:
meda de feno (1), tulha redonda sobre pilares (2) e moinho de vento (3).
"""
import math
from contextlib import contextmanager

from mathutils import Matrix, Vector

from castelo import Malha, capim, esc
from predios import barracks as velho
from predios.quarry import tora
from predios.stable import cerca

COR = {
    "farm_trigo": (1., .60, .11),            # a Pesquisa (tecnologias.py) usa esta cor; aqui a seara é farm_espiga
    "farm_espiga": (.88, .62, .225),
    "farm_colmo": (.375, .275, .150),
    "farm_feno": (.58, .415, .175),
    "farm_cal": (.80, .68, .49),
    "farm_viga": (.105, .056, .030),
    "farm_ripa": (.40, .30, .19),
    "farm_tabua": (.170, .098, .054),
    "farm_couve": (.10, .20, .06),
    "farm_leira": (.085, .050, .028),
    "farm_vela": (.70, .60, .43),
    "farm_remendo": (.42, .31, .19),
    "farm_vao": (.014, .010, .008),
    "farm_trapo": (.23, .060, .042),
    "farm_galinha": (.62, .52, .40),
}
TIPO = {"farm_colmo": "palha", "farm_feno": "palha", "farm_cal": "reboco", "farm_viga": "madeira", "farm_ripa": "madeira", "farm_tabua": "madeira",
        "farm_couve": "folha", "farm_leira": "terra", "farm_vela": "pano", "farm_remendo": "pano", "farm_trapo": "pano"}


def palha_velha(nome, cor, cinza, forca=.7, nova=None):
    """Palha curtida: fios de tons próximos, manchas largas de chuva, água escorrida e um pouco de limo."""
    N = velho.novo(nome)
    if not N:
        return
    c = N.mistura(N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"], esc(cor, .50), esc(cor, 1.45))
    c = N.mistura(N.faixa(velho.ruido(N, .85, 5.), .38, .62, 0, forca), c, cinza)
    if nova:                                              # remendo de palha nova
        c = N.mistura(N.faixa(velho.ruido(N, .7, 2., N.n("Mapping", i0=N.n("NewGeometry").outputs["Position"], Location=(7., 3., 1.)).outputs[0]), .60, .64, 0, .65), c, nova)
    c = N.mistura(N.faixa(velho.escorrido(N, 6., .8), .50, .68, 0, .6), c, esc(cor, .30))
    limo = N.conta("MULTIPLY", N.faixa(velho.ruido(N, 1.1, 5.), .54, .66), N.faixa(velho.ruido(N, 6.), .42, .60, 0, forca))
    c = N.mistura(limo, c, (.075, .085, .028))
    velho.fechar(N, c, .95, velho.ruido(N, 24., 3.), .5)


def tinta():
    velho.envelhecer()
    velho.pedra_velha("pedra", (.46, .39, .30), (.27, .225, .165), larg=.34, alt=.17)
    palha_velha("farm_colmo", COR["farm_colmo"], (.265, .230, .175), .8, (.50, .36, .17))
    palha_velha("farm_feno", COR["farm_feno"], (.33, .25, .13), .5)
    palha_velha("palha", COR["farm_feno"], (.33, .25, .13), .4)
    velho.madeira_velha("farm_viga", COR["farm_viga"], (.125, .105, .082))
    velho.madeira_velha("farm_ripa", COR["farm_ripa"], (.34, .30, .24))
    velho.madeira_velha("farm_tabua", COR["farm_tabua"], (.215, .185, .150))
    velho.madeira_velha("stable_viga", (.120, .070, .040), (.17, .145, .115))
    velho.madeira_velha("stable_viga_clara", (.22, .145, .085), (.25, .215, .17))
    velho.metal_velho("ferro", (.055, .052, .052), (.095, .050, .028), .4, .6)
    velho.pano_velho("farm_remendo", COR["farm_remendo"])
    velho.pano_velho("farm_trapo", COR["farm_trapo"])
    N = velho.novo("farm_vela")                           # lona crua com mofo e barra encardida
    if N:
        a = COR["farm_vela"]
        c = N.mistura(N.faixa(velho.ruido(N, 1.8, 5.), .34, .66), esc(a, .66), esc(a, 1.12))
        c = N.mistura(N.faixa(velho.ruido(N, 5., 6.), .55, .70, 0, .55), c, (.24, .19, .12))
        velho.fechar(N, c, .95, velho.ruido(N, 30., 3.), .25)
    N = velho.novo("farm_cal")                            # cal lavada pela chuva, com o barro à mostra
    if N:
        a = COR["farm_cal"]
        c = N.mistura(N.faixa(velho.ruido(N, 1.5, 5.), .36, .64), esc(a, .68), esc(a, 1.10))
        c = N.mistura(N.faixa(velho.escorrido(N, 5., .5), .47, .68, 0, .65), c, (.23, .17, .10))
        barro = N.conta("MAXIMUM", N.faixa(velho.ruido(N, 2.3, 6.), .59, .63, 0, .9),
                        N.conta("MULTIPLY", N.faixa(velho.altura(N), .30, .95, 1., 0.), N.faixa(velho.ruido(N, 3., 5.), .42, .54)))
        c = N.mistura(barro, c, N.mistura(velho.ruido(N, 9.), (.17, .105, .058), (.32, .21, .12)))
        velho.fechar(N, c, .95, velho.ruido(N, 9., 5.), .5, sombra=.88)
    N = velho.novo("farm_leira")                          # terra revolvida e úmida
    if N:
        a = COR["farm_leira"]
        c = N.mistura(N.faixa(velho.ruido(N, 1.4, 5.), .36, .64), esc(a, .60), esc(a, 1.30))
        c = N.mistura(N.faixa(velho.ruido(N, 9., 6.), .48, .66, 0, .7), c, esc(a, .40))
        velho.fechar(N, c, .95, velho.ruido(N, 8., 6.), .9)
    N = velho.novo("farm_espiga")                         # seara: manchas maduras e manchas ainda pálidas
    if N:
        a = COR["farm_espiga"]
        c = N.mistura(N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"], esc(a, .38), esc(a, 1.2))
        c = N.mistura(N.faixa(velho.ruido(N, 1.2, 4.), .42, .66, 0, .45), c, (.62, .47, .24))
        velho.fechar(N, c, .9, sombra=.65)


@contextmanager
def empenado(m, f):
    """Desloca o que for criado dentro: f(p) devolve o deslocamento em z, com p nos eixos locais de quem chama."""
    antes = {k: len(g[0]) for k, g in m.g.items()}
    L = m.M.inverted()
    yield m
    for k, g in m.g.items():
        V = g[0]
        for i in range(antes.get(k, 0), len(V)):
            x, y, z = V[i]
            V[i] = (x, y, z + f(L @ Vector((x, y, z))))


# ------------------------------------------------------------------ palha
def palha_redonda(m, perfil, mat="farm_feno", fios=420, n=26):
    """Volume de palha de revolução. perfil = [(raio, z), ...] de baixo para cima; fios caem pela superfície."""
    R = m.r
    V, F = [], []
    fase = R.uniform(0, 6.28)
    for r, z in perfil:
        for i in range(n):
            a = 2 * math.pi * i / n
            q = r * (1 + .035 * math.sin(3 * a + fase) + R.uniform(-.02, .02))
            V.append((q * math.cos(a), q * math.sin(a), z))
    for k in range(len(perfil) - 1):
        F += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    F.append(tuple(range(n - 1, -1, -1)))
    m.faces(mat, V, F, tom=.36)
    cs = [0]
    for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
        cs.append(cs[-1] + math.hypot(r1 - r0, z1 - z0) * (r0 + r1 + .1))

    def em(s):
        for k in range(len(perfil) - 1):
            if s <= cs[k + 1] or k == len(perfil) - 2:
                t = (s - cs[k]) / (cs[k + 1] - cs[k])
                (r0, z0), (r1, z1) = perfil[k], perfil[k + 1]
                L = math.hypot(r1 - r0, z1 - z0)
                return r0 + (r1 - r0) * t, z0 + (z1 - z0) * t, (r0 - r1) / L, (z0 - z1) / L
    for _ in range(fios):
        r, z, dr, dz = em(R.uniform(0, cs[-1]))
        a, L, e = R.uniform(0, 2 * math.pi), R.uniform(.12, .30), R.uniform(.006, .014)
        b = a + R.gauss(0, .14) * L / max(.2, r)
        r *= 1 + .035 * math.sin(3 * a + fase)
        c, s, c2, s2 = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
        r1, r2 = r + .012, r + dr * L + .030
        z2 = max(.02, z + dz * L + .02)
        m.faces(mat, [(r1 * c + s * e, r1 * s - c * e, z), (r1 * c - s * e, r1 * s + c * e, z),
                      (r2 * c2 - s2 * e, r2 * s2 + c2 * e, z2), (r2 * c2 + s2 * e, r2 * s2 - c2 * e, z2)],
                [(0, 1, 2, 3)], tom=min(1, max(0, R.gauss(.5, .22))))


def meda(m, r, h, fios=2200):
    """Meda de feno em volta de um mastro, barriguda, com cordas e pesos de pedra."""
    palha_redonda(m, [(r * .90, 0), (r * 1.0, h * .14), (r * 1.04, h * .32), (r * .88, h * .54), (r * .56, h * .77), (r * .20, h * .94), (.04, h)], fios=fios)
    tora(m, "farm_viga", (0, 0, h * .85), (.03, .02, h * 1.12), .04)
    for k in range(5):                                    # cordas do mastro à barriga, com uma pedra na ponta
        a = 2 * math.pi * (k + .3) / 5
        P = [(r * q * math.cos(a), r * q * math.sin(a), h * z) for q, z in ((.10, .99), (.62, .77), (.94, .54), (1.09, .36))]
        for p, q in zip(P, P[1:]):
            m.viga("farm_ripa", p, q, .022)
        m.bola("bloco_escuro", (P[-1][0], P[-1][1], P[-1][2] - .04), (.055, .055, .07), 7)
    for _ in range(int(130 * r)):                         # feno espalhado no pé
        a, q = m.r.uniform(0, 6.28), r * m.r.uniform(1., 1.35)
        b, l = m.r.uniform(0, 6.28), m.r.uniform(.05, .14)
        x, y = q * math.cos(a), q * math.sin(a)
        m.viga("farm_feno", (x, y, .04), (x + l * math.cos(b), y + l * math.sin(b), .055), .012)


def cone_colmo(m, r, h, z, mat="farm_colmo"):
    """Telhado redondo de colmo em três camadas."""
    with m.em(z=z):
        for k, (q0, z0, q1, z1) in enumerate(((1, 0, .64, .42), (.69, .37, .34, .76), (.38, .70, .05, 1.))):
            palha_redonda(m, [(r * q0 * .88, h * z0 - .03), (r * q0, h * z0 + .03), (r * q0 * .98, h * z0 + .10), (r * q1, h * z1 + .03)], mat, int(1500 * r * (q0 + .12)), 28)
        for q, zz in ((.20, .86), (.40, .705)):           # vergas que prendem o cume
            for i in range(16):
                a, b = 2 * math.pi * i / 16, 2 * math.pi * (i + 1) / 16
                m.viga("farm_ripa", (r * q * math.cos(a), r * q * math.sin(a), h * zz), (r * q * math.cos(b), r * q * math.sin(b), h * zz), .024)
        tora(m, "farm_viga", (0, 0, h - .1), (0, 0, h + .22), .045)


def feixe(m, x, y, z=0, rot=0, e=1., deitado=False, inclina=12):
    """Molho de trigo atado no meio."""
    antes = m.M
    m.M = antes @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, "Z") @ Matrix.Rotation(math.radians(86 if deitado else inclina), 4, "Y") @ Matrix.Scale(e, 4)
    if deitado:
        m.M = m.M @ Matrix.Translation((-.09, 0, -.30))
    R = m.r
    for (a, r), (b, q) in zip(((0, .12), (.27, .065), (.45, .12)), ((.27, .065), (.45, .12), (.58, .15))):
        m.cil("farm_espiga", (0, 0, a), r, q, b - a, 9, tom=.25)
    for _ in range(70):
        a, q = R.uniform(0, 6.28), math.sqrt(R.random())
        c, s = math.cos(a), math.sin(a)
        haste(m, (.075 * q * c, .075 * q * s, .27), (.19 * q * c, .19 * q * s, .62 + .10 * (1 - q)), .011)
        if q > .7:
            m.viga("farm_feno", (.07 * c, .07 * s, .27), (.14 * c, .14 * s, .01), .014)
    m.cil("farm_viga", (0, 0, .25), .078, .078, .035, 9, False)
    m.M = antes


def rolheiro(m, x, y, e=1.):
    """Seis molhos encostados em pé, secando no restolho."""
    with m.em(x, y, 0, m.r.uniform(0, 60), e):
        for k in range(6):
            with m.em(rot=60 * k):
                feixe(m, .19, 0, .02, 0, 1., inclina=-17)


# ------------------------------------------------------------------ lavoura
def haste(m, a, b, e=.010, tom=None):
    """Colmo fino com a espiga na ponta."""
    a, b = Vector(a), Vector(b)
    R = m.r
    t = min(1, max(0, R.gauss(.52, .20))) if tom is None else tom
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    u = (u * math.cos(k := R.uniform(0, 6.28)) + d.cross(u) * math.sin(k)).normalized()
    v = d.cross(u)
    m.faces("farm_espiga", [a - u * e, a + u * e, b + u * e * .6, b - u * e * .6], [(0, 1, 2, 3)], tom=t * .55)
    w, L = e * 2.1, .105
    p = [b - d * .02, b + d * L * .4 + u * w, b + d * L * .4 + v * w, b + d * L * .4 - u * w, b + d * L * .4 - v * w, b + d * (L + .02)]
    m.faces("farm_espiga", p, [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 1, 5)], tom=min(1, t + .22))


def leira(m, x, y0, y1, w, h):
    """Camalhão de terra revolvida ao longo de Y."""
    R, n = m.r, max(4, round((y1 - y0) / .11))
    perfil = ((-.5, 0), (-.36, .55), (-.14, .95), (.14, 1.), (.36, .55), (.5, 0))
    V = []
    for i in range(n + 1):
        y, k = y0 + (y1 - y0) * i / n, .25 if i in (0, n) else R.uniform(.75, 1.15)
        V += [(x + w * (a + R.uniform(-.035, .035)), y + R.uniform(-.02, .02), .02 + h * b * k) for a, b in perfil]
    q = len(perfil)
    m.faces("farm_leira", V, [(q * i + j, q * i + j + 1, q * i + q + j + 1, q * i + q + j) for i in range(n) for j in range(q - 1)])
    for _ in range(int((y1 - y0) * 9)):                   # torrões
        r = R.uniform(.015, .04)
        m.bola("farm_leira", (x + w * R.uniform(-.55, .55), R.uniform(y0, y1), h * .5), r, 5)


def seara(m, x, y0, y1, w, ceifado=0.):
    """Faixa de trigo maduro: hastes soltas, altura irregular e manchas acamadas; ceifado = trecho já cortado, do lado de y1."""
    R = m.r
    leira(m, x, y0, y1, w * 1.25, .08)
    yc = y1 - ceifado
    f1, f2 = R.uniform(0, 6), R.uniform(0, 6)
    n = max(3, round((yc - y0 - .1) / .16))
    for i in range(n):                                    # miolo escuro e irregular, que fecha a vista do chão
        y = y0 + .05 + (i + .5) * (yc - y0 - .1) / n
        m.caixa("farm_espiga", (x + R.uniform(-.02, .02), y, .05), (w * R.uniform(.62, .76), (yc - y0 - .1) / n + .03, R.uniform(.27, .35)), .06, .08, torto=.12)
    for _ in range(int((yc - y0) * 640 * w)):
        a, y = R.uniform(-.5, .5), R.uniform(y0, yc)
        borda = max(0, abs(a) - .28)
        alt = .52 + .05 * math.sin(2.1 * y + f1) + .035 * math.sin(5.3 * y + f2) - .35 * borda + R.gauss(0, .025)
        vento = .07 + .05 * math.sin(1.7 * y + f1)
        haste(m, (x + a * w, y, .05), (x + a * w * 1.12 + R.gauss(0, .025), y + vento + R.gauss(0, .035), alt))
    for _ in range(int(ceifado * 260 * w)):               # restolho
        a, y = R.uniform(-.5, .5) * w, R.uniform(yc, y1)
        m.viga("farm_feno", (x + a, y, .04), (x + a + R.gauss(0, .01), y + R.gauss(0, .01), R.uniform(.11, .17)), .014)


def couve(m, x, y, r):
    """Uma couve: roda de folhas abertas em volta do repolho."""
    R = m.r
    z = .09
    m.bola("farm_couve", (x, y, z + r * .55), (r * .50, r * .50, r * .48), 8, .75)
    for volta, (k, lev, comp) in enumerate(((8, .30, 1.05), (6, .85, .80))):
        for i in range(k):
            a = 6.283 * (i + .5 * volta) / k + R.uniform(-.2, .2)
            c, s, L, w = math.cos(a), math.sin(a), r * comp * R.uniform(.85, 1.15), r * .36
            P = lambda d, t, h: (x + c * d - s * t, y + s * d + c * t, z + h)
            m.faces("farm_couve", [P(r * .15, 0, .01), P(L * .55, -w, L * lev * .62), P(L, 0, L * lev), P(L * .55, w, L * lev * .62), P(L * .55, 0, L * lev * .45)],
                    [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], tom=R.uniform(.25, .85))


def espantalho(m, x, y, rot=0):
    """Espantalho da altura de um homem: cruz de pau, camisa rasgada, palha nas mangas e chapéu mole."""
    with m.em(x, y, 0, rot):
        R = m.r
        tora(m, "farm_viga", (0, 0, 0), (.02, 0, 1.08), .032)
        tora(m, "farm_viga", (-.42, 0, .80), (.42, 0, .86), .024)
        for a, b, r, q in ((.42, .62, .17, .12), (.62, .86, .12, .11)):
            m.cil("farm_trapo", (0, 0, a), r, q, b - a, 9, False, .5)
        for s in (-1, 1):
            m.viga("farm_trapo", (s * .06, 0, .82 + s * .005), (s * .31, 0, .83 + s * .02), .10, .4)
            for _ in range(9):
                m.viga("farm_feno", (s * .30, 0, .83 + s * .02), (s * R.uniform(.40, .48), R.uniform(-.05, .05), .82 + R.uniform(-.09, .06)), .013)
        for _ in range(14):
            a = R.uniform(0, 6.28)
            m.viga("farm_feno", (.12 * math.cos(a), .12 * math.sin(a), .46), (.17 * math.cos(a), .17 * math.sin(a), R.uniform(.28, .36)), .013)
        m.bola("farm_remendo", (.02, 0, .98), (.085, .085, .10), 10, .7)
        m.cil("farm_feno", (.02, 0, 1.03), .20, .17, .025, 12, tom=.5)
        m.cil("farm_feno", (.02, 0, 1.05), .10, .06, .12, 10, tom=.4)


def galinha(m, x, y, rot=0, mat="farm_galinha"):
    with m.em(x, y, .03, rot, .85):
        for s in (-1, 1):
            m.viga("farm_espiga", (0, s * .025, 0), (0, s * .025, .07), .012)
        m.bola(mat, (0, 0, .115), (.085, .055, .058), 8, .6)
        m.bola(mat, (.075, 0, .175), (.030, .026, .045), 7, .7)
        m.faces(mat, [(-.05, -.02, .13), (-.05, .02, .13), (-.14, 0, .21), (-.12, 0, .10)], [(0, 2, 1), (0, 3, 2), (1, 2, 3)], tom=.2)
        m.bola("farm_trapo", (.082, 0, .222), (.022, .008, .016), 6, .9)
        m.viga("farm_espiga", (.10, 0, .177), (.125, 0, .170), .014)


# ------------------------------------------------------------------ celeiro
def telhado_colmo(m, W, D, zt, rh, o=.26, g=.24, sela=.09):
    """Colmo grosso de duas águas, cumeeira em X e selada pelo peso; zt = topo da parede."""
    k = rh / (D / 2)
    ze, zc = zt - o * k + .04, zt + rh + .04
    with empenado(m, lambda p: -sela * max(0, 1 - (2 * p.x / W) ** 2) * min(1, max(0, (p.z - zt + .2) / (rh * .6)))):
        for s in (0, 180):
            with m.em(rot=s):
                m.colmo((-W / 2 - g, -D / 2 - o, ze), (W / 2 + g, -D / 2 - o, ze), (W / 2 + g, 0, zc), (-W / 2 - g, 0, zc), .17, "farm_colmo", 330)
        m.cume_colmo((-W / 2 - g - .04, 0, zc + .07), (W / 2 + g + .04, 0, zc + .07), .17, "farm_colmo", .36, k)
        for s in (-90, 90):
            with m.em(rot=s):
                y = -W / 2 - g + .05
                for q in (-1, 1):                         # caibros da empena, sob o colmo
                    m.viga("farm_viga", (q * (D / 2 + o - .02), y, ze - .07), (0, y, zc - .05), .10)


def folha_de_porta(m, w, h, s):
    """Folha de tábuas desiguais com travessas e escora de madeira clara; s = lado da dobradiça."""
    n = max(3, round(w / .115))
    for i in range(n):
        m.caixa("farm_tabua", (-w / 2 + (i + .5) * w / n, 0, m.r.uniform(0, .05)), (w / n - .010, .045, h - m.r.uniform(.01, .06)), .008)
    for z in (h * .12, h * .82):
        m.caixa("farm_ripa", (0, -.040, z), (w - .03, .035, .085), .008)
        m.caixa("ferro", (s * w * .22, -.062, z + .025), (w * .5, .014, .034), .004)
    m.viga("farm_ripa", (s * w * .42, -.040, h * .14 + .05), (-s * w * .42, -.040, h * .84), .070)
    m.viga("farm_ripa", (-s * w * .42, -.036, h * .14 + .05), (s * w * .42, -.036, h * .84), .064)


def celeiro(m, W, D, H, rh, z=.42):
    """Celeiro de taipa caiada sobre pedra, com oitão para -Y; W = fundo (em Y), D = frente (em X)."""
    R = m.r
    m.caixa("pedra_escura", (0, 0, -.03), (D + .16, W + .16, .20), .05)
    m.caixa("pedra", (0, 0, .1), (D + .06, W + .06, z - .1), .035)
    m.caixa("farm_cal", (0, 0, z), (D, W, H), .02)
    zt = z + H
    m.prisma("farm_cal", [(-D / 2, zt - .01), (D / 2, zt - .01), (0, zt + rh)], -W / 2, -W / 2 + .12)
    m.prisma("farm_cal", [(-D / 2, zt - .01), (D / 2, zt - .01), (0, zt + rh)], W / 2 - .12, W / 2)
    with m.em(rot=-90):
        telhado_colmo(m, W, D, zt, rh)

    def pe(x, zz, h, e=.12):
        m.viga("farm_viga", (x, -.02, zz), (x + R.uniform(-.025, .025), -.02, zz + h), e)
    # lateral direita: esteios tortos, travessa, escoras, janela e porta baixa
    with m.em(D / 2, 0, 0, 90):
        q = max(3, round(W / .62))
        for zz in (z + .05, zt - .06):
            m.viga("farm_viga", (-W / 2, -.02, zz), (W / 2, -.02, zz + R.uniform(-.02, .02)), .12)
        for i in range(q + 1):
            pe(-W / 2 + .05 + (W - .1) * i / q, z, H)
        for i, inv in ((0, 0), (q - 1, 1)):
            a, b = -W / 2 + W * i / q, -W / 2 + W * (i + 1) / q
            m.viga("farm_viga", (b if inv else a, -.015, z + .10), (a if inv else b, -.015, zt - .12), .085)
        x = -W / 2 + W * 1.5 / q
        with m.em(x, -.01, z + H * .38):                  # postigo com a tampa erguida por uma vara
            m.caixa("farm_vao", (0, 0, 0), (.30, .03, .30), .005)
            for s in (-1, 1):
                m.caixa("farm_viga", (s * .17, -.02, -.03), (.045, .06, .36), .008)
            m.caixa("farm_viga", (0, -.03, -.05), (.40, .08, .045), .008)
            m.faces("farm_tabua", [(-.18, -.04, .33), (.18, -.04, .33), (.18, -.25, .22), (-.18, -.25, .22), (-.18, -.04, .30), (.18, -.04, .30), (.18, -.25, .19), (-.18, -.25, .19)],
                    [(3, 2, 1, 0), (7, 6, 2, 3), (4, 5, 6, 7), (6, 5, 1, 2), (4, 7, 3, 0)], tom=.7)
        for i in range(3):                                # lenha empilhada sob o beiral
            for j in range(7 - i):
                tora(m, "farm_tabua", (W * .16 + (j + .5 * i) * .105, -.06, .07 + i * .092), (W * .16 + (j + .5 * i) * .105, -.36, .07 + i * .092), .050)
    # frente
    y = -W / 2
    w, h = D * .235, H * .90 + z * .55
    with m.em(0, y, 0):
        for s in (-1, 1):
            pe(s * (D / 2 - .05), z, H, .13)
            pe(s * (w + .08), .02, z + H - .06, .13)
            m.viga("farm_viga", (s * (D / 2 - .06), -.015, z + .12), (s * (w + .12), -.015, zt - .16), .085)
        m.viga("farm_viga", (-D / 2 - .03, -.03, zt), (D / 2 + .03, -.03, zt), .14)
        zq = zt + rh * .60
        m.viga("farm_viga", (-D * .20, -.015, zq), (D * .20, -.015, zq), .09)
        for s in (-1, 1):
            m.viga("farm_viga", (s * D * .36, -.012, zt + .05), (s * D * .19, -.012, zq), .08)
        # vão escuro, com o feno guardado à vista; folha esquerda fechada, direita escancarada
        m.caixa("farm_vao", (0, -.035, .02), (2 * w + .02, .05, h), .005)
        m.folhas((w * .52, -.07, .20), (w * .42, .05, .20), 170, .13, "farm_feno")
        with m.em(-w / 2, -.085, .05):
            folha_de_porta(m, w - .03, h - .06, -1)
        with m.em(w + .06, -.09, .05, 24):
            with m.em(w / 2, 0, 0):
                folha_de_porta(m, w - .03, h - .06, -1)
        # boca do feno no oitão, com viga de içar, corda e gancho
        a, b = D * .19, rh * .30
        with m.em(0, -.03, zt + .11):
            m.caixa("farm_vao", (0, 0, 0), (a, .05, b), .005)
            m.folhas((0, -.05, .05), (a * .46, .07, .10), 130, .12, "farm_feno")
            for s in (-1, 1):
                m.caixa("farm_ripa", (s * (a / 2 + .03), -.02, -.04), (.06, .07, b + .08), .01)
            m.caixa("farm_ripa", (0, -.03, b), (a + .18, .09, .06), .01)
        zv = zt + .11 + b + .16
        m.viga("farm_viga", (0, .1, zv), (0, -.58, zv), .09)
        tora(m, "farm_ripa", (0, -.52, zv), (0, -.52, zv - .62), .012)
        m.viga("ferro", (0, -.52, zv - .62), (.03, -.52, zv - .72), .03)
    # rampa de terra batida e palha caída
    m.prisma_lado(0, 2 * w + .1, y - .55, y - .05, 0, .09, "terra")
    for _ in range(110):
        x, yy, a, l = R.gauss(0, w * .9), y - abs(R.gauss(0, .38)) - .08, R.uniform(0, 6.28), R.uniform(.05, .13)
        m.viga("farm_feno", (x, yy, .05), (x + l * math.cos(a), yy + l * math.sin(a), .06), .012)


def forquilha(m, x, y, rot, alt=.95):
    """Forcado encostado na parede (y = 0 local, para dentro)."""
    with m.em(x, y, 0, rot):
        tora(m, "farm_ripa", (0, -.22, 0), (0, -.03, alt), .018)
        for q in (-1, 0, 1):
            m.viga("farm_ripa", (0, -.035, alt - .02), (q * .07, .0, alt + .20), .018)


def cesto(m, x, y, r=.14, z=0):
    """Cesto de vime com couves."""
    with m.em(x, y, z):
        for i, (a, b) in enumerate(((.78, .86), (.86, .95), (.95, 1.))):
            m.cil("farm_ripa", (0, 0, .06 * i), r * a, r * b, .055, 12, False, .3 + .2 * i)
        m.cil("farm_viga", (0, 0, .13), r * .9, r * .9, .02, 12)
        for i in range(4):
            a = 1.57 * i
            m.bola("farm_couve", (r * .48 * math.cos(a), r * .48 * math.sin(a), .19), r * .42, 8, .8)


# ------------------------------------------------------------------ tulha e moinho
def tulha(m, r=.92, h=2.15, z=.50):
    """Tulha redonda de tábuas cintadas, erguida sobre pilares com chapéu de pedra contra os ratos."""
    R = m.r
    for i in range(7):
        a = 2 * math.pi * (i + .5) / 7
        x, y = .78 * r * math.cos(a), .78 * r * math.sin(a)
        m.cil("bloco_escuro", (x, y, -.02), .13, .085, z - .10, 8)
        m.cil("bloco", (x, y, z - .15), .19, .15, .07, 10)
    m.cil("farm_vao", (0, 0, .02), r * .45, r * .45, z, 10)
    for i in range(5):                                    # vigas do estrado
        q = (i - 2) * r * .42
        c = math.sqrt(max(.1, r * r - q * q)) + .06
        m.viga("farm_viga", (q, -c, z - .02), (q, c, z - .02), .11)
    m.cil("farm_viga", (0, 0, z + .03), r + .05, r + .05, .07, 26)
    n = 34
    for i in range(n):                                    # aduelas, uma a uma
        a = 2 * math.pi * i / n
        e = R.uniform(-.012, .012)
        with m.em(rot=math.degrees(a)):
            m.caixa("farm_tabua", (r - .03 + e, 0, z + .08), (.07, 2 * math.pi * r / n - .010, h), .010)
    for q in (.16, .52, .88):                             # cintas de vara trançada
        for i in range(26):
            a, b = 2 * math.pi * i / 26, 2 * math.pi * (i + 1) / 26
            zz = z + .08 + h * q
            m.viga("farm_ripa", ((r + .03) * math.cos(a), (r + .03) * math.sin(a), zz), ((r + .03) * math.cos(b), (r + .03) * math.sin(b), zz), .055)
    cone_colmo(m, r * 1.42, 1.45, z + h - .06)
    with m.em(rot=16):                                    # porta alta e escada de mão
        with m.em(0, -r, z + .30):
            m.caixa("farm_vao", (0, 0, .0), (.42, .10, .78), .01)
            for s in (-1, 1):
                m.caixa("farm_ripa", (s * .24, -.03, -.05), (.07, .10, .90), .01)
            m.caixa("farm_ripa", (0, -.03, .80), (.60, .10, .07), .01)
            m.caixa("farm_ripa", (0, -.05, -.07), (.60, .16, .06), .01)
            m.folhas((0, -.02, .10), (.18, .07, .14), 90, .11, "farm_feno")
            with m.em(-.22, -.06, 0, -118):
                with m.em(.2, 0, 0):
                    folha_de_porta(m, .40, .78, -1)
        for s in (-1, 1):
            tora(m, "farm_ripa", (s * .13, -r - .52, 0), (s * .11, -r - .06, z + .42), .025)
        for i in range(5):
            t = (i + .6) / 5.4
            tora(m, "farm_ripa", (-.15, -r - .52 + .46 * t, (z + .42) * t), (.15, -r - .52 + .46 * t, (z + .42) * t), .019)


def moinho(m, giro=25, fase=20, L=2.35, hub=4.35):
    """Moinho de torre oitavada: pé de pedra, tábuas sobrepostas, capelo de colmo e pás de lona encardida."""
    R = m.r
    m.cil("pedra_escura", (0, 0, -.03), 1.34, 1.28, .25, 8, fase=.5)
    m.cil("pedra", (0, 0, 0), 1.26, 1.14, 1.15, 8, fase=.5)
    m.cil("bloco", (0, 0, 1.13), 1.21, 1.21, .09, 8, fase=.5)
    n, z0, z1, r0, r1 = 17, 1.2, 3.98, 1.10, .76
    for i in range(n):                                    # tábuas deitadas, uma sobre a outra, em cada face
        t, t2 = i / n, (i + 1) / n
        a, b = r0 + (r1 - r0) * t, r0 + (r1 - r0) * t2
        za, zb = z0 + (z1 - z0) * t, z0 + (z1 - z0) * t2
        for k in range(8):
            c0, c1 = 2 * math.pi * (k + .5) / 8, 2 * math.pi * (k + 1.5) / 8
            fora = 1.035 + R.uniform(0, .012)
            P = lambda r, q, z: (r * math.cos(q), r * math.sin(q), z)
            d = R.uniform(-.008, .008)
            m.faces("farm_tabua", [P(a * fora, c0, za - .02 + d), P(a * fora, c1, za - .02 - d), P(b, c1, zb), P(b, c0, zb), P(a * .97, c0, za), P(a * .97, c1, za)],
                    [(0, 1, 2, 3), (1, 0, 4, 5)])
    for k in range(8):
        a = 2 * math.pi * (k + .5) / 8
        m.viga("farm_viga", (r0 * 1.045 * math.cos(a), r0 * 1.045 * math.sin(a), z0 - .02), (r1 * 1.03 * math.cos(a), r1 * 1.03 * math.sin(a), z1), .10)
    m.cil("farm_viga", (0, 0, z1 - .07), .90, .90, .13, 16)
    cone_colmo(m, 1.08, 1.25, z1 + .02)
    with m.em(rot=45):                                    # porta de tábuas sob verga
        with m.em(0, -1.22 * math.cos(math.pi / 8) + .02, 0):
            m.moldura(.46, .84, .12, .12)
            m.prisma("farm_vao", m.arco(.46, .84), -.03, .02)
            m.caixa("farm_tabua", (0, -.045, .02), (.42, .03, .62), .008)
            m.caixa("ferro", (0, -.066, .18), (.38, .014, .035), .004)
    for rot, z in ((0, 1.75), (45, 2.45), (45, 1.75)):
        q = (r0 + (r1 - r0) * (z + .15 - z0) / (z1 - z0)) * math.cos(math.pi / 8)
        with m.em(rot=rot):
            with m.em(0, -q - .03, z):
                m.caixa("farm_vao", (0, 0, 0), (.22, .04, .30), .005)
                for s in (-1, 1):
                    m.caixa("farm_ripa", (s * .13, -.01, -.03), (.045, .07, .36), .008)
                for zz in (-.05, .31):
                    m.caixa("farm_ripa", (0, -.02, zz), (.34, .09, .045), .008)
    with m.em(z=hub, rot=giro):
        y = -1.36
        tora(m, "farm_viga", (0, -.2, 0), (0, y - .12, 0), .13)
        m.caixa("farm_viga", (0, -.86, -.22), (.44, .30, .40), .04)
        m.caixa("ferro", (0, y - .02, -.14), (.28, .2, .28), .05)
        for k in range(4):
            a = math.radians(fase + 90 * k)
            c, s = math.cos(a), math.sin(a)
            P = lambda r, t, d=0: (r * c - t * s, y + d, r * s + t * c)
            m.viga("farm_viga", P(.05, 0, -.09), P(L, 0, -.09), .085)
            i0, w0, w1 = .50, .34, .46
            i1 = L - .05
            # lona amarrada na grade: bojo entre as travessas, beira ondulada e, numa das pás, meio colhida
            fim = i1 if k != 3 else i0 + (i1 - i0) * .66
            NU, NV = 28, 8
            V, F = [], []
            for i in range(NU + 1):
                t = (i / NU)
                r = i0 + (fim - i0) * t
                w = w0 + (w1 - w0) * (r - i0) / (i1 - i0)
                bojo = abs(math.sin(math.pi * 5 * (r - i0) / (i1 - i0)))
                for j in range(NV + 1):
                    u = -1 + 2 * j / NV
                    beira = 1 - .07 * bojo * abs(u) ** 3
                    V.append(P(r + R.uniform(-.006, .006), w * u * beira, -.05 - .05 * u * (1 - t) - .055 * bojo * (1 - abs(u) ** 2) + R.uniform(-.006, .006)))
            for i in range(NU):
                for j in range(NV):
                    q = i * (NV + 1) + j
                    F.append((q, q + 1, q + NV + 2, q + NV + 1))
            m.faces("farm_vela", V, F, tom=.7)
            if k == 3:                                    # sobra enrolada
                tora(m, "farm_vela", P(fim + .04, -.44, -.07), P(fim + .04, .44, -.07), .055, .4)
            if k in (0, 2):                               # remendo
                r = i0 + (i1 - i0) * (.62 if k else .34)
                m.faces("farm_remendo", [P(r, .06, -.125), P(r + .30, .08, -.125), P(r + .28, .32, -.115), P(r + .02, .30, -.115)], [(0, 1, 2, 3)], tom=.5)
            for q in (-1, 1):
                m.viga("farm_viga", P(i0, q * w0, q * .05), P(i1, q * w1, 0), .042)
            for i in range(6):
                t = i / 5
                r, w = i0 + (i1 - i0) * t, w0 + (w1 - w0) * t
                m.viga("farm_viga", P(r, -w - .04, -.05 * (1 - t) + .02), P(r, w + .04, .05 * (1 - t) + .02), .042)
                m.viga("farm_ripa", P(r, -w, -.075 - .05 * (1 - t)), P(r, w, -.075 + .05 * (1 - t)), .020)


# ------------------------------------------------------------------ lote
def base(m, ceifado=0.):
    """Terra batida, cerca de varas e a lavoura em faixas: trigo alto e claro, couve baixa e escura."""
    R = m.r
    m.caixa("terra", (0, 0, -.02), (5.5, 5.5, .05), .02)
    L = 2.65
    cerca(m, (-L, -L), (L, -L), .42)
    cerca(m, (L, -L), (L, -.55), .42)
    cerca(m, (L, .35), (L, L), .42)
    cerca(m, (-L, -L), (-L, L), .42)
    y0, y1 = -2.46, -.74
    n = 7
    p = 4.9 / n
    for i in range(n):
        x = -2.45 + (i + .5) * p
        if i % 2 == 0:
            seara(m, x, y0 + R.uniform(0, .06), y1 + R.uniform(-.06, .04), p * .74, ceifado if i in (4, 6) else 0)
        else:
            leira(m, x, y0, y1, p * .80, .11)
            q = 6
            for j in range(q):
                couve(m, x + R.uniform(-.03, .03), y0 + (j + .5) * (y1 - y0) / q + R.uniform(-.02, .02), R.uniform(.15, .19))
    capim(m, 5.5, 300, lambda x, y: abs(x) < 2.5 and abs(y) < 2.5 and not (y > 2.2 or x < -2.25 or x > 2.4))


def fazenda_1():
    """Celeiro pequeno de taipa e colmo, meda de feno e seara dourada com leiras de couve, parte já ceifada."""
    m = Malha(441)
    tinta()
    base(m, .62)
    with m.em(1.22, 1.32):
        celeiro(m, 2.1, 1.95, 1.02, 1.42)
    with m.em(-1.35, 1.15):
        meda(m, .92, 2.05)
    with m.em(-1.35, 1.15):
        with m.em(rot=20):
            for s in (-1, 1):                             # escada de mão na meda
                tora(m, "farm_ripa", (s * .13, -1.28, 0), (s * .11, -.70, 1.42), .024)
            for i in range(7):
                t = (i + .5) / 7
                tora(m, "farm_ripa", (-.15, -1.28 + .58 * t, 1.42 * t), (.15, -1.28 + .58 * t, 1.42 * t), .018)
    espantalho(m, -.35, -1.62, 8)
    rolheiro(m, -.20, -.30, .95)
    forquilha(m, 2.02, .27, 0, .80)
    cesto(m, .52, -.42)
    galinha(m, 1.35, -.32, 200)
    galinha(m, 1.75, -.12, 60, "farm_remendo")
    m.arbusto(-2.35, 2.35, .24)
    return m


def fazenda_2():
    """Celeiro grande de colmo, tulha redonda de tábuas sobre pilares de pedra, meda de feno e seara com couves."""
    m = Malha(442)
    tinta()
    base(m)
    with m.em(1.22, 1.18):
        celeiro(m, 2.6, 2.4, 1.42, 1.80)
    with m.em(-1.42, 1.50):
        tulha(m)
    with m.em(-2.05, -.10):
        meda(m, .50, 1.25, 900)
    rolheiro(m, -.62, -.22, .95)
    for i, (x, y, z) in enumerate(((-1.18, -.16, .08), (-1.18, .06, .08), (-1.18, -.05, .24))):
        feixe(m, x, y, z, 0, .9, True)
    forquilha(m, 2.18, -.12, 0, .85)
    cesto(m, .18, -.45)
    galinha(m, 1.75, -.45, 170)
    galinha(m, 2.15, -.30, 30, "farm_remendo")
    return m


def fazenda_3():
    """Moinho de vento de pás de lona, celeiro grande de colmo, meda de feno e seara com couves."""
    m = Malha(443)
    tinta()
    base(m)
    with m.em(1.38, 1.22):
        celeiro(m, 2.5, 2.2, 1.28, 1.62)
    with m.em(-1.4, 1.4):
        moinho(m)
    with m.em(-2.08, -.14):
        meda(m, .48, 1.2, 800)
    rolheiro(m, -.30, -.32, .92)
    for x, y, z in ((-1.05, -.34, .08), (-1.05, -.14, .08), (-1.05, -.24, .24)):
        feixe(m, x, y, z, 0, .85, True)
    cesto(m, .32, -.44)
    galinha(m, 1.75, -.42, 170)
    galinha(m, 2.10, -.25, 30, "farm_remendo")
    return m


PREDIOS = {"farm-level-1": fazenda_1, "farm-level-2": fazenda_2, "farm-level-3": fazenda_3}
ESCALA = {k: 1.07 for k in PREDIOS}
