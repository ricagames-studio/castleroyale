"""Mercado: praça de pedra gasta com barracas de lona listrada e mercadoria à vista; cresce de feira de rua (1)
a pavilhão de lona (2) e a casa de feira de enxaimel sobre esteios (3).
"""
import math

from mathutils import Vector

from castelo import Malha, capim, esc
from predios import barracks as velho, tavern
from predios.quarry import tora

COR = {
    "relevo_mkt_vermelho": (.235, .030, .024),
    "relevo_mkt_creme": (.70, .59, .405),
    "marketplace_avesso": (.15, .085, .055),
    "marketplace_remendo": (.40, .27, .165),
    "marketplace_laje": (.33, .285, .22),
    "marketplace_viga": (.115, .062, .033),
    "marketplace_vara": (.27, .185, .11),
    "marketplace_tabua": (.235, .140, .075),
    "marketplace_corda": (.40, .30, .18),
    "marketplace_telha": (.145, .088, .062),
    "marketplace_bronze": (.33, .20, .075),
    "marketplace_laranja": (.70, .235, .03),
    "marketplace_maca": (.42, .030, .020),
    "marketplace_limao": (.72, .50, .10),
    "marketplace_couve": (.20, .33, .085),
    "marketplace_uva": (.14, .045, .12),
    "marketplace_pao": (.50, .27, .10),
    "marketplace_queijo": (.74, .56, .25),
    "marketplace_barro": (.38, .155, .075),
    "marketplace_barro_escuro": (.19, .075, .042),
    "marketplace_linho": (.60, .50, .335),
    "marketplace_ocre": (.36, .205, .065),
    "marketplace_vinho": (.20, .028, .045),
}
TIPO = {"relevo_mkt_vermelho": "pano", "relevo_mkt_creme": "pano", "marketplace_laje": "bloco", "marketplace_telha": "telha", "marketplace_viga": "madeira",
        "marketplace_vara": "madeira", "marketplace_tabua": "madeira", "marketplace_avesso": "pano", "marketplace_remendo": "pano"}
LISTRA = ("relevo_mkt_vermelho", "relevo_mkt_creme")


def tinta(viva=False):
    """Lona desbotada e encardida, laje pisada, madeira de feira; o resto vem da Taverna e do Quartel.

    viva = lona mais nova, clara e saturada, para o toldo vencer o telhado da casa de feira."""
    tavern.tinta()
    velho.madeira_velha("marketplace_viga", COR["marketplace_viga"], (.145, .120, .092))
    velho.madeira_velha("marketplace_vara", COR["marketplace_vara"], (.27, .235, .185))
    velho.madeira_velha("marketplace_tabua", COR["marketplace_tabua"], (.27, .23, .175))
    velho.madeira_velha("marketplace_corda", COR["marketplace_corda"], (.33, .28, .20))
    velho.telha_velha("marketplace_telha", ((.060, .042, .034), (.115, .072, .052), (.165, .098, .066), (.105, .076, .060), (.225, .150, .105)), .6)
    velho.metal_velho("marketplace_bronze", COR["marketplace_bronze"], (.10, .15, .10))
    for n in ("marketplace_remendo", "marketplace_linho", "marketplace_ocre", "marketplace_vinho", "marketplace_avesso"):
        velho.pano_velho(n, COR[n])
    for n, sujo in (("relevo_mkt_vermelho", (.095, .040, .030)), ("relevo_mkt_creme", (.30, .225, .135))):
        N = velho.novo(n)
        if not N:
            continue
        a, g = COR[n], .75 if viva else 1.
        if viva:
            a = {"relevo_mkt_vermelho": (.37, .024, .018), "relevo_mkt_creme": (.90, .77, .55)}[n]
        c = N.mistura(N.faixa(velho.ruido(N, 1.5, 5.), .38, .62), esc(a, .82 if viva else .66), esc(a, 1.16))
        c = N.mistura(N.faixa(velho.escorrido(N, 7., 1.1), .44, .64, 0, .72 * g), c, sujo)
        c = N.mistura(N.faixa(velho.ruido(N, 4.2, 6.), .53, .66, 0, .62 * g), c, esc(sujo, .8))        # mofo e fuligem
        velho.fechar(N, c, .95, velho.ruido(N, 34., 3.), .22, sombra=.7)
    N = velho.novo("marketplace_laje")
    if N:
        a = COR["marketplace_laje"]
        c = N.mistura(N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"], esc(a, .62), esc(a, 1.30))
        c = N.mistura(N.faixa(velho.ruido(N, .9, 5.), .42, .64, 0, .55), c, (.17, .125, .078))      # barro trazido pelos pés
        c = N.mistura(N.faixa(velho.ruido(N, 8., 6.), .50, .70, 0, .55), c, esc(a, .45))
        velho.fechar(N, c, .9, velho.ruido(N, 12., 6.), .55)


# ------------------------------------------------------------------ lona
def tecido(m, P, nu, nv, n, avesso=True, mats=LISTRA):
    """Malha contínua P(u, v) em n listras ao longo de u; o avesso escuro fica logo abaixo."""
    k = max(2, round(nu / n))
    for i in range(n):
        V = [P((i + a / k) / n, b / nv) for b in range(nv + 1) for a in range(k + 1)]
        F = [(b * (k + 1) + a, b * (k + 1) + a + 1, (b + 1) * (k + 1) + a + 1, (b + 1) * (k + 1) + a) for b in range(nv) for a in range(k)]
        m.faces(mats[i % 2], V, F, tom=.5)
        if avesso:
            m.faces("marketplace_avesso", [Vector(v) - Vector((0, 0, .022)) for v in V], [f[::-1] for f in F], tom=.5)


def aba(m, P, n, alt, fora=(0, -1), mats=LISTRA):
    """Sanefa reta e gasta pendurada na borda P(u): barra desigual, ondulada pelo vento."""
    R = m.r
    f = R.uniform(0, 6.28)
    corte = [R.uniform(.82, 1.08) for _ in range(n + 1)]

    def Q(u, v):
        p = Vector(P(u))
        i = min(n - 1, int(u * n))
        t = u * n - i
        h = alt * (corte[i] * (1 - t) + corte[i + 1] * t) * (1 - .16 * (2 * t - 1) ** 2)
        o = .010 + .028 * v * math.sin(6.28 * n * .8 * u + f) + .02 * v
        return (p.x + fora[0] * o, p.y + fora[1] * o, p.z - h * v)
    k = 6
    for i in range(n):
        V = [Q(min(.9999, (i + a / k) / n) if a == k else (i + a / k) / n, b / 3) for b in range(4) for a in range(k + 1)]
        F = [((b + 1) * (k + 1) + a, (b + 1) * (k + 1) + a + 1, b * (k + 1) + a + 1, b * (k + 1) + a) for b in range(3) for a in range(k)]
        m.faces(mats[i % 2], V, F, tom=.5)


def toldo(m, w, y0, z0, y1, z1, n=6, vaos=2, barriga=.14, queda=.24):
    """Toldo de uma água esticado sobre varas: a lona cede entre os apoios e enruga perto das amarras."""
    R = m.r
    f = [R.uniform(0, 6.28) for _ in range(4)]

    def P(u, v):
        s = math.sin(math.pi * u * vaos) ** 2
        z = z0 + (z1 - z0) * v - barriga * math.sin(math.pi * v) * (.45 + .55 * s) - .035 * s * (1 - v)
        z += .012 * math.sin(6.28 * (5.3 * u + .9 * v) + f[0]) + .010 * math.sin(6.28 * (2.7 * u - 2.1 * v) + f[1])
        beira = .03 * math.sin(math.pi * v) * (1 if u < .5 else -1) * abs(2 * u - 1) ** 6      # beira puxada para dentro
        return (-w / 2 + u * w + beira, y0 + (y1 - y0) * v + .012 * math.sin(6.28 * 2 * u + f[2]), z)
    tecido(m, P, n * 6, 16, n)
    aba(m, lambda u: P(u, 0), n, queda)
    for q in (0, 1):                                      # corda na bainha
        for j in range(10):
            m.viga("marketplace_corda", P(q, j / 10), P(q, (j + 1) / 10), .028)
    for _ in range(2):                                    # remendos cosidos
        i, v = R.randrange(n), R.uniform(.25, .7)
        u0, u1 = (i + R.uniform(.15, .35)) / n, (i + R.uniform(.6, .85)) / n
        q = [Vector(P(a, b)) + Vector((0, -.01, .016)) for a, b in ((u0, v), (u1, v + .02), (u1 - .01, v + .11), (u0 + .01, v + .10))]
        m.faces("marketplace_remendo", q, [(0, 1, 2, 3)], tom=R.random())
    return P


def estai(m, a, b):
    """Corda esticada até uma estaca."""
    a, b = Vector(a), Vector(b)
    m.viga("marketplace_corda", a, b, .018)
    d = Vector((b.x - a.x, b.y - a.y, 0)).normalized()
    tora(m, "marketplace_vara", b - d * .02 - Vector((0, 0, .05)), b + d * .05 + Vector((0, 0, .13)), .024)


# ------------------------------------------------------------------ mercadoria
def tabuleiro(m, x, y, z, w, d, cor, r=.055, monte=.10, rot=0):
    """Caixa rasa de ripas, inclinada para o freguês, com fruta amontoada."""
    R = m.r
    with m.em(x, y, z, rot + R.uniform(-3, 3)):
        with velho.inclinado(m, -9):
            m.caixa("marketplace_tabua", (0, 0, 0), (w, d, .03), .006)
            for s in (-1, 1):
                m.caixa("marketplace_vara", (0, s * d / 2, 0), (w + .02, .025, .10), .006)
                m.caixa("marketplace_vara", (s * w / 2, 0, 0), (.025, d, .10), .006)
            p = r * 1.72
            nx, ny = max(1, int((w - .03) / p)), max(1, int((d - .03) / p))
            for i in range(nx):
                for j in range(ny):
                    a, b = (i + .5) / nx * 2 - 1, (j + .5) / ny * 2 - 1
                    h = monte * (1 - .55 * a * a - .55 * b * b)
                    q = r * R.uniform(.86, 1.10)
                    m.bola(cor, (a * (w / 2 - .02) * .94 + R.gauss(0, .008), b * (d / 2 - .02) * .94 + R.gauss(0, .008), .035 + r + h + R.gauss(0, .010)), (q, q, q * .92), 8)


def paes(m, x, y, z, w, d):
    R = m.r
    m.caixa("marketplace_linho", (x, y, z), (w, d, .015), .004)
    for i in range(max(2, int(w / .15))):
        for k in range(2):
            with m.em(x - w / 2 + .08 + i * .15 + R.gauss(0, .01), y + (k - .5) * d * .46, z + .055 + (.075 if i % 2 and k else 0), R.uniform(-25, 25)):
                m.bola("marketplace_pao", (0, 0, 0), (.062, .115, .050), 9)


def queijos(m, x, y, z, k=3):
    for i in range(k):
        for j in range(2 - i % 2):
            m.cil("marketplace_queijo", (x + (i - (k - 1) / 2) * .23, y, z + .085 * j), .105, .105, .08, 16)


def pote(m, x, y, z=0, e=1., cor="marketplace_barro"):
    """Pote torneado, com a boca escura."""
    with m.em(x, y, z, 0, e):
        P = ((0, .085), (.06, .135), (.15, .165), (.23, .150), (.30, .095), (.34, .075), (.37, .095))
        for (a, r), (b, q) in zip(P, P[1:]):
            m.cil(cor, (0, 0, a), r, q, b - a, 16, False, .5)
        m.cil("escuro", (0, 0, .355), .085, .085, .008, 14)
        for s in (-1, 1):
            m.viga(cor, (s * .14, 0, .22), (s * .165, 0, .29), .028, .4)
            m.viga(cor, (s * .165, 0, .29), (s * .085, 0, .335), .028, .4)


def rolo(m, x, y, z, cor, L=.52, r=.06):
    """Peça de tecido enrolada, deitada ao longo de Y."""
    tora(m, cor, (x, y - L / 2, z + r), (x + m.r.uniform(-.02, .02), y + L / 2, z + r), r, .6)
    tora(m, "marketplace_vara", (x, y - L / 2 - .04, z + r), (x, y + L / 2 + .04, z + r), .016)


def cesto(m, x, y, cor, r=.16, z=.06):
    """Cesto de vime trançado, cheio até a boca."""
    R = m.r
    with m.em(x, y, z):
        for i in range(5):
            m.cil("marketplace_vara", (0, 0, .042 * i), r * (.74 + .06 * i), r * (.78 + .06 * i), .038, 16, False, .25 + .5 * (i % 2))
        m.cil("marketplace_avesso", (0, 0, .17), r * .92, r * .92, .01, 14)
        q = .052
        for i in range(15):
            a, d = 2.4 * i, r * .80 * math.sqrt((i + .5) / 15)
            m.bola(cor, (d * math.cos(a), d * math.sin(a), .20 + .07 * (1 - (d / r) ** 2) + R.gauss(0, .006)), q * R.uniform(.9, 1.1), 8)


def saco(m, x, y, cor, e=1., z=.06):
    """Saco de estopa de boca arregaçada."""
    with m.em(x, y, z, m.r.uniform(0, 360), e):
        P = ((0, .135), (.07, .165), (.17, .160), (.27, .130), (.33, .125), (.31, .155), (.27, .160))
        for (a, r), (b, q) in zip(P, P[1:]):
            m.cil("marketplace_linho", (0, 0, a), r, q, b - a, 13, False, .5)
        m.bola(cor, (0, 0, .30), (.125, .125, .055), 12)


def caixa_ripas(m, x, y, z=.06, s=.34, rot=0, cor=None):
    """Engradado de ripas; com cor, cheio de fruta."""
    with m.em(x, y, z, rot):
        m.caixa("marketplace_avesso", (0, 0, .02), (s * .9, s * .7, .17), .01)
        for i in range(3):
            for q in (-1, 1):
                m.caixa("marketplace_tabua", (0, q * s * .39, .015 + .075 * i), (s, .018, .058), .004)
                m.caixa("marketplace_tabua", (q * s * .5, 0, .015 + .075 * i), (.018, s * .78, .058), .004)
        for a in (-1, 1):
            for b in (-1, 1):
                m.caixa("marketplace_viga", (a * s * .47, b * s * .36, 0), (.035, .035, .25), .005)
        if cor:
            for i in range(4):
                for j in range(3):
                    m.bola(cor, ((i - 1.5) * s * .22, (j - 1) * s * .22, .215 + m.r.uniform(0, .035)), .046, 8)


def balcao(m, w, d, h, y, saia=None):
    """Mesa de cavalete: tampo de três tábuas e, na frente, um pano ou tábuas velhas."""
    R = m.r
    for i in range(3):
        m.caixa("marketplace_tabua", (R.uniform(-.03, .03), y + (i - 1) * d / 3, h - .05), (w + R.uniform(-.04, .06), d / 3 - .012, .05), .010)
    for s in (-1, 1):
        x = s * (w / 2 - .16)
        for q in (-1, 1):
            m.viga("marketplace_viga", (x, y + q * (d / 2 - .02), .03), (x, y + q * .06, h - .05), .06)
        m.viga("marketplace_viga", (x, y - d * .3, h * .36), (x, y + d * .3, h * .36), .045)
    if saia:                                              # pano pregado no tampo
        f = R.uniform(0, 6)
        P = lambda u, v: (-w / 2 + .03 + u * (w - .06), y - d / 2 - .015 - .022 * math.sin(26 * u + f) * v - .012 * v, h - .03 - v * (h - .16) * (1 - .06 * math.sin(9 * u + f)))
        V = [P(i / 40, j / 5) for j in range(6) for i in range(41)]
        m.faces(saia, V, [((j + 1) * 41 + i, (j + 1) * 41 + i + 1, j * 41 + i + 1, j * 41 + i) for j in range(5) for i in range(40)], tom=.5)
    else:
        n = round(w / .16)
        for i in range(n):
            m.caixa("marketplace_tabua", (-w / 2 + (i + .5) * w / n, y - d / 2 + .02, .07 + R.uniform(0, .04)), (w / n - .012, .025, h - .16), .006)


FRUTAS = ("marketplace_laranja", "marketplace_couve", "marketplace_maca", "marketplace_limao", "marketplace_uva")


def expor(m, w, d, z, y, carga, fase=0):
    """Mercadoria sobre o tampo."""
    R = m.r
    if carga == "fruta":
        n = max(2, round(w / .50))
        for i in range(n):
            x, cor = -w / 2 + (i + .5) * w / n, FRUTAS[(i + fase) % 5]
            tabuleiro(m, x, y, z, w / n - .05, d - .08, cor, .078 if cor.endswith("couve") else .052, .11)
    elif carga == "pao":
        paes(m, -w * .25, y, z, w * .46, d - .10)
        queijos(m, w * .26, y - d * .14, z, 3)
        queijos(m, w * .26, y + d * .22, z, 3)
    else:
        cores = ("marketplace_ocre", "marketplace_vinho", "marketplace_linho", "marketplace_couve", "marketplace_barro")
        n = round(w / .15)
        for i in range(n):
            rolo(m, -w / 2 + (i + .5) * w / n, y, z, cores[(i * 2 + fase) % 5], d - .06)
            if i % 2 and i < n - 1:
                rolo(m, -w / 2 + (i + 1) * w / n, y, z + .11, cores[(i + 2 + fase) % 5], d - .08)


def barraca(m, w=2.4, d=1.35, h0=1.40, h1=2.05, n=6, carga="fruta", saia=None, fase=0, estais=(1, 1)):
    """Barraca de frente para -Y: seis varas fincadas, travessas amarradas, toldo de lona e balcão."""
    R = m.r
    y0, y1 = -d / 2, d / 2
    for x in (-w / 2 + .04, 0, w / 2 - .04):
        k = R.uniform(-.03, .03)
        if x:
            tora(m, "marketplace_vara", (x + k, y0, 0), (x, y0 + .02, h0 + .10), .038)
        tora(m, "marketplace_vara", (x - k, y1, 0), (x, y1, h1 + .12), .040)
        tora(m, "marketplace_vara", (x, y0 - .10, h0 - .05), (x, y1 + .08, h1 - .02), .028)
    for y, z in ((y0, h0 - .02), (y1, h1 - .01)):
        tora(m, "marketplace_vara", (-w / 2 - .12, y, z), (w / 2 + .12, y, z + .02), .032)
    toldo(m, w + .12, y0 - .16, h0 - .02, y1 + .05, h1 + .06, n)
    for s, liga in zip((-1, 1), estais):
        if liga:
            estai(m, (s * (w / 2 - .02), y0, h0 + .04), (s * (w / 2 + .10), y0 - .62, .03))
    yb = y0 + .02
    balcao(m, w - .22, .56, .62, yb, saia)
    expor(m, w - .30, .56, .62, yb, carga, fase)
    m.caixa("marketplace_tabua", (0, y1 - .16, .66), (w - .3, .24, .035), .008)     # prateleira do fundo
    for i in range(5):
        x = (i - 2) * (w - .5) / 4.4
        pote(m, x, y1 - .16, .69, .55 + .12 * (i % 2), ("marketplace_barro", "marketplace_barro_escuro", "marketplace_linho")[i % 3])


# ------------------------------------------------------------------ pavilhão, casa de feira, praça
def panos(m, P, n, nv=18, k=6):
    """Água triangular de panos paralelos, cortados na quina; P recebe u relativo à largura naquela altura."""
    def Q(x, v):
        L = 1 - v
        return P(.5 + .5 * max(-1, min(1, x / L)) if L > 1e-3 else .5, v)
    for i in range(n):
        X = [-1 + 2 * (i + a / k) / n for a in range(k + 1)]
        V = [Q(x, b / nv * (1 - abs(x))) for b in range(nv + 1) for x in X]
        F = [(b * (k + 1) + a, b * (k + 1) + a + 1, (b + 1) * (k + 1) + a + 1, (b + 1) * (k + 1) + a) for b in range(nv) for a in range(k)]
        m.faces(LISTRA[i % 2], V, F, tom=.5)
        m.faces("marketplace_avesso", [Vector(v) - Vector((0, 0, .022)) for v in V], [f[::-1] for f in F], tom=.5)


def pavilhao(m, r, z0, z1, n=9, queda=.26):
    """Tenda quadrada de quatro águas, côncava, puxada por cordas; armação de varas e mastro central."""
    R = m.r
    e = r - .16
    for s in range(4):
        with m.em(rot=90 * s):
            tora(m, "marketplace_viga", (-e, -e, 0), (-e, -e, z0 + .06), .055)
            m.cil("bloco_escuro", (-e, -e, 0), .13, .10, .10, 9)
            tora(m, "marketplace_vara", (-e - .1, -e, z0 - .03), (e + .1, -e, z0 - .03), .040)
            for q in (-1, 1):
                tora(m, "marketplace_vara", (q * e, -e, z0 - .42), (q * (e - .38), -e, z0 - .05), .025)
    tora(m, "marketplace_viga", (0, 0, 0), (0, 0, z1 + .30), .060)
    f = [R.uniform(0, 6.28) for _ in range(8)]

    def agua(lado):
        def P(u, v):                                      # u em 0..1 ao longo do beiral; v = 1 no mastro
            t = 2 * u - 1
            L = r * (1 - v) + .05 * v
            perfil = .62 * v + .38 * v * v               # a lona pende da ponta como um sino
            z = z0 + (z1 - z0) * perfil
            z -= .10 * (1 - t * t) * math.sin(math.pi * min(1, v * 1.1)) + .055 * (1 - v) * (1 - t * t)
            z += (.016 * math.sin(6.28 * 3.5 * u + f[lado]) + .010 * math.sin(6.28 * (6 * u + v) + f[lado + 4])) * (1 - v)
            return (t * L, -L - .03 * math.sin(math.pi * v) * (1 - t * t), z)
        return P
    for lado in range(4):
        with m.em(rot=90 * lado):
            P = agua(lado)
            panos(m, P, n)
            aba(m, lambda u: P(u, 0), n, queda)
            for j in range(12):                           # corda na quina
                m.viga("marketplace_corda", Vector(P(0, j / 12)) + Vector((0, 0, .012)), Vector(P(0, (j + 1) / 12)) + Vector((0, 0, .012)), .034)
            i, v = R.randrange(2, n - 2), R.uniform(.12, .28)
            q = [Vector(P(a, b)) + Vector((0, -.018, .016)) for a, b in (((i + .15) / n, v), ((i + .7) / n, v), ((i + .68) / n, v + .09), ((i + .18) / n, v + .08))]
            m.faces("marketplace_remendo", q, [(0, 1, 2, 3)], tom=.6)
    m.cil("marketplace_avesso", (0, 0, z1 - .06), .10, .06, .12, 10)
    m.cil("ferro", (0, 0, z1 + .28), .03, .008, .20, 7)
    with m.em(0, 0, z1 + .02):
        m.flamula(.46, .42, .17, "marketplace_vinho")


def casa_de_feira(m, W, h, andar, rh):
    """Praça coberta sobre esteios de carvalho, andar de enxaimel em balanço, telhado de quatro águas e sineira."""
    e, j = W / 2 - .1, .14
    m.caixa("bloco_escuro", (0, 0, -.02), (W + .30, W + .30, .14), .04)
    for x in (-e, 0, e):
        for y in (-e, 0, e):
            if x == y == 0:
                continue
            m.caixa("bloco", (x, y, .10), (.30, .30, .22), .04)
            m.viga("marketplace_viga", (x, y, .30), (x, y, h - .1), .17)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if abs(x + dx * .4) < W / 2 and abs(y + dy * .4) < W / 2 and (abs(y) == e if dx else abs(x) == e):
                    m.viga("marketplace_viga", (x, y, h - .56), (x + dx * .40, y + dy * .40, h - .12), .085)
    for s in range(4):
        with m.em(rot=90 * s):
            m.viga("marketplace_viga", (-W / 2, -e, h - .10), (W / 2, -e, h - .10), .19)
    m.caixa("marketplace_avesso", (0, 0, h - .04), (W, W, .05), .01)
    W2 = W + 2 * j
    for s in (0, 90):                                     # pontas das vigotas
        with m.em(rot=s):
            for i in range(9):
                m.caixa("marketplace_viga", (-W / 2 + .06 + i * (W - .12) / 8, -W / 2 - j / 2, h - .02), (.11, j + .16, .13), .015)
    m.caixa("tav_reboco", (0, 0, h + .10), (W2, W2, andar), .02)
    for s in (0, 90):
        with m.em(rot=s):
            with m.em(0, -W2 / 2, h + .10):
                tavern.enxaimel(m, W2, andar, 5, (1, 3), (0, 4), (.30, .40))
    # telhado
    zt, o, t = h + .10 + andar, .24, .30
    ze, zc, L = zt - .10, zt + rh, W2 / 2 + o
    for s in range(4):
        with m.em(rot=90 * s):
            m.telhas("marketplace_telha", (-L, -L, ze), (L, -L, ze), (t, -t, zc), (-t, -t, zc), .155, .19, .034, "marketplace_viga", .025)
            m.cumeeira((L, -L, ze + .05), (t, -t, zc + .04), "marketplace_telha", .11)
    # sineira
    m.caixa("marketplace_viga", (0, 0, zc - .10), (2 * t + .16, 2 * t + .16, .16), .03)
    for a in (-1, 1):
        for b in (-1, 1):
            m.viga("marketplace_viga", (a * (t - .06), b * (t - .06), zc), (a * (t - .06), b * (t - .06), zc + .62), .08)
    for (a, r), (b, q) in zip(((.18, .17), (.22, .145), (.36, .11)), ((.22, .145), (.36, .11), (.44, .04))):
        m.cil("marketplace_bronze", (0, 0, zc + a), r, q, b - a, 14, tom=.6)
    m.viga("marketplace_viga", (-t, 0, zc + .50), (t, 0, zc + .50), .07)
    for s in range(4):
        with m.em(rot=90 * s):
            m.telhas("marketplace_telha", (-t - .14, -t - .14, zc + .58), (t + .14, -t - .14, zc + .58), (0, 0, zc + 1.12), (0, 0, zc + 1.12), .13, .15, .03, "marketplace_viga", .02)
    m.cil("ferro", (0, 0, zc + 1.05), .03, .012, .42, 7)
    with m.em(0, 0, zc + 1.40):                           # cata-vento
        m.viga("ferro", (-.16, -.16, 0), (.14, .14, 0), .028)
        m.faces("ferro", [(.08, .08, -.08), (.24, .24, 0), (.08, .08, .08), (.08, .08, -.08), (.08, .08, .08), (.24, .24, 0)], [(0, 1, 2), (3, 4, 5)])


def praca(m, livre=lambda x, y: False):
    """Lajes pisadas, em fiadas tortas que rareiam na beira do lote, com barro e palha nas juntas."""
    R = m.r
    m.caixa("terra_lote", (0, 0, -.02), (5.9, 5.9, .05), .02)
    m.meio_fio(5.9)
    y = -2.85
    while y < 2.8:
        h = R.uniform(.30, .40)
        x = -2.9 + R.uniform(0, .2)
        while x < 2.8:
            w = R.uniform(.22, .60)
            d = max(abs(x + w / 2), abs(y + h / 2))
            if d < 2.45 or R.random() > (d - 2.45) / .55 + .1:
                if R.random() > .025:
                    m.caixa("marketplace_laje", (x + w / 2, y + h / 2, -.02), (w - .035, h - .035, R.uniform(.075, .105)), .028, torto=.06)
            x += w
        y += h
    for _ in range(150):                                  # palha caída
        x, y, a, l = R.uniform(-2.6, 2.6), R.uniform(-2.7, 2.6), R.uniform(0, 6.28), R.uniform(.05, .13)
        m.viga("marketplace_corda", (x, y, .088), (x + l * math.cos(a), y + l * math.sin(a), .092), .011)
    capim(m, 5.8, 160, lambda x, y: max(abs(x), abs(y)) < 2.5)


def carrinho(m, x, y, rot, cor="marketplace_couve"):
    """Carro de mão de feirante, carregado."""
    with m.em(x, y, .06, rot, .92):
        for i in range(5):
            m.caixa("marketplace_tabua", (0, (i - 2) * .115, .30), (.98, .105, .04), .008)
        for s in (-1, 1):
            m.viga("marketplace_viga", (.50, s * .27, .29), (-.98, s * .21, .30), .05)
            for k in range(2):
                m.caixa("marketplace_tabua", (0, s * .29, .35 + .085 * k), (1.0, .028, .072), .006)
            m.roda(.06, s * .37, .25, .25)
            m.viga("marketplace_viga", (-.42, s * .22, .29), (-.46, s * .22, .0), .045)
        for q in (-1, 1):
            m.caixa("marketplace_tabua", (q * .49, 0, .34), (.028, .56, .15), .006)
        for i in range(7):
            for j in range(4):
                h = .10 * (1 - ((i - 3) / 3.5) ** 2)
                m.bola(cor, ((i - 3) * .135 + m.r.gauss(0, .01), (j - 1.5) * .135, .42 + h), .074 * m.r.uniform(.9, 1.1), 9)


def louca(m, x, y, rot=0):
    """Louça de barro sobre um pano estendido."""
    with m.em(x, y, .085, rot):
        m.caixa("marketplace_ocre", (0, 0, 0), (1.25, .78, .014), .004, .5, .02)
        m.caixa("marketplace_vinho", (0, 0, .003), (1.12, .66, .014), .004, .5, .02)
        for i, (a, b, e) in enumerate(((-.42, .16, 1.), (-.10, .20, 1.25), (.26, .18, .95), (.48, .04, .7), (-.32, -.16, .72), (-.02, -.14, .85), (.26, -.17, .65))):
            pote(m, a, b, .02, e, ("marketplace_barro", "marketplace_linho", "marketplace_barro_escuro")[i % 3])


def mercado_1():
    """Feira de rua: duas barracas de lona listrada e gasta, fruta, pão e louça sobre as lajes e um carro de couves."""
    m = Malha(601)
    tinta()
    praca(m)
    with m.em(-.75, 1.20, 0, 2):
        barraca(m, 3.1, 1.5, 1.66, 2.55, 8, "fruta")
    with m.em(1.75, .75, 0, 92):
        barraca(m, 2.1, 1.15, 1.36, 1.96, 6, "pao", "marketplace_linho", estais=(1, 0))
    carrinho(m, -1.70, -1.20, 14)
    louca(m, 1.15, -1.75, 4)
    for x, y, c, r in ((-.35, -1.55, "marketplace_laranja", .17), (-.02, -1.80, "marketplace_maca", .16), (.02, -1.38, "marketplace_limao", .15)):
        cesto(m, x, y, c, r)
    saco(m, -2.15, -2.05, "marketplace_limao", 1.05)
    saco(m, -1.78, -2.22, "marketplace_linho", .95)
    caixa_ripas(m, -2.35, .20, rot=8, cor="marketplace_maca")
    caixa_ripas(m, -2.32, .58, rot=-6)
    caixa_ripas(m, -2.33, .40, .31, rot=14, cor="marketplace_laranja")
    tavern.barril(m, 2.35, -.75, .06, .17, .42)
    tavern.barril(m, 2.05, -.98, .06, .16, .40)
    return m


def mercado_2():
    """Praça de feira com uma tenda quadrada alta de lona listrada no meio, balcões de fruta em volta e duas barracas."""
    m = Malha(602)
    tinta()
    praca(m)
    with m.em(-.85, .90, 0):
        pavilhao(m, 1.55, 2.20, 4.05, 9)
        for lado, carga, f in ((0, "fruta", 0), (90, "fruta", 2)):
            with m.em(rot=lado):
                balcao(m, 2.3, .54, .64, -1.12)
                expor(m, 2.2, .54, .64, -1.12, carga, f)
        caixa_ripas(m, .2, .3, rot=20)
        caixa_ripas(m, -.3, .4, rot=-10)
    with m.em(-1.45, -1.78, 0, -2):
        barraca(m, 2.3, 1.15, 1.32, 1.92, 6, "pao", "marketplace_linho", estais=(1, 0))
    with m.em(1.80, 1.45, 0, 91):
        barraca(m, 2.3, 1.15, 1.36, 1.98, 6, "tecido", estais=(0, 1))
    louca(m, 1.45, -1.90, 3)
    cesto(m, .30, -2.30, "marketplace_laranja", .17)
    cesto(m, .32, -1.92, "marketplace_maca", .16)
    cesto(m, .66, -2.42, "marketplace_limao", .15)
    saco(m, 2.35, -.35, "marketplace_limao", 1.)
    saco(m, 2.05, -.62, "marketplace_linho", .95)
    caixa_ripas(m, 1.45, -.85, rot=12, cor="marketplace_couve")
    return m


def mercado_3():
    """Casa de feira de enxaimel sobre esteios, com telhado de quatro águas e sineira, toldos listrados nas duas frentes, balcões de fruta e uma barraca na praça."""
    m = Malha(603)
    tinta(True)
    praca(m)
    W, h = 2.9, 1.95
    with m.em(-.98, 1.02, 0):
        casa_de_feira(m, W, h, .82, 1.02)
        for rot, f in ((0, 0), (90, 2)):
            with m.em(rot=rot):
                y = -W / 2 - .08
                for x in (-1.42, 0, 1.42):
                    tora(m, "marketplace_vara", (x, y - 1.06, 0), (x, y - 1.06, 1.42), .040)
                    tora(m, "marketplace_vara", (x, y - 1.14, 1.36), (x, y + .02, 2.52), .028)
                tora(m, "marketplace_vara", (-1.60, y - 1.06, 1.38), (1.60, y - 1.06, 1.40), .032)
                toldo(m, 3.24, y - 1.24, 1.36, y, 2.62, 8, 2, .08, .28)
                balcao(m, 2.85, .56, .64, y - .72, None if rot else "marketplace_linho")
                expor(m, 2.75, .56, .64, y - .72, "fruta", f)
        for x, y in ((-.5, -.6), (.1, -.6), (.6, .1), (.6, -.5)):
            caixa_ripas(m, x, y, .13, .42, m.r.uniform(-20, 20), FRUTAS[m.r.randrange(5)])
    with m.em(-1.70, -2.18, 0, -2):
        barraca(m, 1.9, .95, 1.10, 1.55, 6, "tecido", estais=(1, 0))
    carrinho(m, 1.55, -.95, 38)
    louca(m, 1.35, -2.05, 3)
    cesto(m, .15, -2.05, "marketplace_laranja", .17)
    cesto(m, .15, -2.42, "marketplace_maca", .16)
    saco(m, 2.42, -.05, "marketplace_limao", 1.)
    saco(m, 2.42, .32, "marketplace_linho", .95)
    tavern.barril(m, 2.35, .85, .06, .17, .42)
    tavern.barril(m, 2.40, 1.24, .06, .16, .40)
    return m


PREDIOS = {"marketplace-level-1": mercado_1, "marketplace-level-2": mercado_2, "marketplace-level-3": mercado_3}
ESCALA = {n: 1.02 for n in PREDIOS}
