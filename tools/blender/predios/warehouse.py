"""Armazém: celeiro de pedra com telhado de laje, portão de duas folhas, guindaste de carga no oitão e alpendre cheio de sacas, barris e caixotes."""
import math

from castelo import Malha, capim, lajes
from predios import barracks as velho
from predios.lumber_mill import cedeu, deformar, grelha, parede, tabua_velha

COR = {
    "ware_laje": (.24, .21, .165),
    "ware_parede": ((.52, .44, .32), (.33, .275, .20), (.10, .08, .058)),
    "ware_cunhal": (.52, .45, .34),
    "ware_tabua": (.14, .085, .050),
    "ware_viga": (.105, .060, .033),
    "ware_vao": (.013, .010, .008),
    "ware_estopa": (.94, .77, .50),
    "ware_estopa_velha": (.80, .63, .40),
    "ware_caixa": (.62, .38, .16),
    "ware_caixa_viga": (.36, .185, .075),
    "ware_barril": (.40, .18, .07),
    "ware_saco": (.70, .56, .36),
    "ware_corda": (.93, .82, .58),
}
TIPO = {"ware_laje": "telha", "ware_parede": "pedra", "ware_cunhal": "bloco", "ware_tabua": "madeira", "ware_viga": "madeira",
        "ware_estopa": "pano", "ware_estopa_velha": "pano", "ware_caixa": "madeira", "ware_caixa_viga": "madeira", "ware_barril": "madeira"}


def tinta():
    """Laje de pedra com líquen, alvenaria manchada, tábua escura e estopa clara, que faz a carga ler de longe."""
    velho.envelhecer()
    velho.telha_velha("ware_laje", ((.105, .094, .078), (.200, .182, .150), (.285, .260, .212), (.230, .200, .158), (.370, .340, .282)), .55, (.34, .30, .20))
    velho.pedra_velha("ware_parede", *COR["ware_parede"], .40, .19)
    velho.bloco_velho("ware_cunhal", COR["ware_cunhal"])
    tabua_velha("ware_tabua", ((.045, .026, .015), (.100, .060, .035), (.150, .096, .056), (.125, .098, .072), (.200, .140, .086)), .2)
    velho.madeira_velha("ware_viga", COR["ware_viga"], (.16, .13, .10))
    velho.madeira_velha("ware_caixa", (.72, .46, .22), (.60, .48, .33))
    velho.madeira_velha("ware_caixa_viga", (.40, .235, .11), (.36, .28, .20))
    velho.madeira_velha("ware_barril", (.42, .205, .085), (.34, .24, .16))
    velho.madeira_velha("ware_corda", (.55, .43, .26), (.45, .37, .26))
    velho.pano_velho("ware_estopa", COR["ware_estopa"])
    velho.pano_velho("ware_estopa_velha", COR["ware_estopa_velha"])
    velho.metal_velho("ferro", (.055, .052, .052), (.110, .050, .026), .4, .6)


# ------------------------------------------------------------------ carga
def ampliada(m, x, y, k):
    """A carga do pátio é o sinal do tipo: cresce k vezes a partir do canto (x, y), encostado no prédio."""
    return m.em(x * (1 - k), y * (1 - k), 0, 0, k)


def caixote(m, x, y, z=0, s=.5, rot=0):
    """Caixote de tábuas com moldura e diagonal nas faces."""
    with m.em(x, y, z, rot):
        m.caixa("ware_caixa", (0, 0, .01), (s * .94, s * .94, s * .97), .012)
        e = s * .13
        for a in range(4):
            with m.em(rot=90 * a):
                for q in (-1, 1):
                    m.caixa("ware_caixa_viga", (q * (s - e) / 2, -s * .475, 0), (e, .05, s), .01)
                for zz in (0, s - e):
                    m.caixa("ware_caixa_viga", (0, -s * .475, zz), (s, .05, e), .01)
                m.viga("ware_caixa_viga", (-s * .4, -s * .475, e * .6), (s * .4, -s * .475, s - e * .6), e * .7)


def barril(m, x, y, z=0, r=.24, h=.62):
    P = ((0, .80), (.28, .97), (.5, 1.0), (.72, .97), (1, .80))
    for (a, p), (b, q) in zip(P, P[1:]):
        m.cil("ware_barril", (x, y, z + h * a), r * p, r * q, h * (b - a), 16, b == 1, tom=.6)
    m.cil("ware_caixa", (x, y, z + h - .02), r * .68, r * .68, .03, 16)
    for k, p in ((.10, .90), (.30, 1.0), (.66, 1.0), (.86, .91)):
        m.cil("ferro", (x, y, z + h * k), r * p + .012, r * p + .012, .045, 16, False)


def saca(m, x, y, z=0, rot=0, c=.52, l=.32, h=.19, mat=None):
    """Saca deitada (comprida em X): almofada com cantos e barriga murcha."""
    R = m.r
    mat = mat or ("ware_estopa" if R.random() < .72 else "ware_estopa_velha")
    n, k = 20, 8
    fase = [R.uniform(0, 6.28) for _ in range(3)]
    sup = lambda t, e: math.copysign(abs(t) ** e, t)
    V = []
    for i in range(k + 1):
        b = math.pi * (i / k - .5)
        for j in range(n):
            a = 2 * math.pi * j / n
            q = 1 + .035 * math.sin(3 * a + fase[0]) + .025 * math.sin(5 * a + 2 * b + fase[1])
            px, py, pz = sup(math.cos(b), .55) * sup(math.cos(a), .55) * q, sup(math.cos(b), .55) * sup(math.sin(a), .55) * q, sup(math.sin(b), .75)
            V.append((c / 2 * px * (1 - .06 * abs(py) ** 3), l / 2 * py * (1 - .08 * px * px), h / 2 + h / 2 * pz * (1 - .16 * px * px + .05 * math.sin(4 * px + fase[2]))))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k) for j in range(n)]
    with m.em(x, y, z, rot + R.uniform(-5, 5)):
        m.faces(mat, V, F, tom=R.random())
        for s in (-1, 1):                                 # orelhas da costura
            for q in (-1, 1):
                m.bola(mat, (s * c * .47, q * l * .40, h * .52), (.045, .035, .035), 6)


def sacaria(m, x, y, nx, ny, nz, rot=0, z=0, estrado=True):
    """Pilha de sacas amarradas: cada camada cruza a de baixo e a de cima é menor."""
    with m.em(x, y, z, rot):
        L, P = nx * .50, ny * .32
        z0 = 0
        if estrado:
            for i in range(3):
                m.caixa("ware_viga", (0, (i - 1) * P * .38, -.01), (L + .06, .09, .08), .01)
            z0 = .07
        for k in range(nz):
            for i in range(nx):
                for j in range(ny):
                    if k == nz - 1 and nz > 1 and m.r.random() < .30:
                        continue
                    dx = .05 * (-1) ** k
                    saca(m, (i - (nx - 1) / 2) * .50 + dx, (j - (ny - 1) / 2) * .32 + m.r.uniform(-.015, .015), z0 + k * .165)


def saca_em_pe(m, x, y, z=0, r=.17, h=.44, aberta=False):
    """Saca em pé, de boca amarrada, ou arregaçada e cheia de grão."""
    P = ((0, .80), (.10, 1.0), (.42, 1.06), (.72, .92), (.88, .55)) if not aberta else ((0, .84), (.12, 1.02), (.5, 1.05), (.85, .98), (1, 1.05))
    t = m.r.random()
    for (a, p), (b, q) in zip(P, P[1:]):
        m.cil("ware_estopa", (x, y, z + h * a), r * p, r * q, h * (b - a), 14, False, tom=t)
    if aberta:
        m.cil("ware_estopa_velha", (x, y, z + h * .93), r * 1.13, r * 1.10, h * .10, 14, False)
        m.bola("ware_corda", (x, y, z + h * .93), (r * .96, r * .96, r * .38), 12, .5)
    else:
        m.cil("ware_corda", (x, y, z + h * .87), r * .56, r * .50, .035, 10)
        m.cil("ware_estopa", (x, y, z + h * .92), r * .38, r * .78, h * .17, 9, tom=t)


def engradado(m, x, y, z=0, s=.5, rot=0, h=None):
    """Caixote de tábuas de tom desigual, com frestas, quinas e uma travessa."""
    h, R = h or s, m.r
    with m.em(x, y, z, rot):
        m.caixa("ware_vao", (0, 0, .02), (s * .90, s * .90, h * .93), .005)
        n = 4
        for a in range(4):
            with m.em(rot=90 * a):
                for i in range(n):
                    m.caixa("ware_caixa", (0, -s * .455, h * (.02 + i * .245)), (s * .95, .035, h * .225), .008, R.random())
                for q in (-1, 1):
                    m.caixa("ware_caixa_viga", (q * s * .43, -s * .49, 0), (s * .13, .035, h), .008)
                if a % 2 == 0:
                    m.viga("ware_caixa_viga", (-s * .37, -s * .49, h * .10), (s * .37, -s * .49, h * .90), s * .10)
        for i in range(n):
            m.caixa("ware_caixa", ((i - 1.5) * s * .245, 0, h * .965), (s * .225, s * .98, .035), .008, R.random())


def lingada(m, z, zc, tipo="sacas", e=1.):
    """Carga suspensa do gancho: z = roldana, zc = base da carga."""
    topo = zc + (.60 if tipo == "sacas" else .66) * e
    m.viga("ware_corda", (0, 0, topo + .12), (0, 0, z), .038)
    m.caixa("ferro", (0, 0, topo + .02), (.05, .05, .13), .01)
    if tipo == "sacas":
        m.caixa("ware_viga", (0, 0, zc), (.62 * e, .44 * e, .05), .01)
        for k in range(2):
            for q in (-1, 1):
                saca(m, 0, q * .11 * e, zc + .05 + k * .155 * e, 0, .54 * e, .24 * e, .18 * e, "ware_estopa")
        cantos, base = [(sx * .30 * e, sy * .21 * e) for sx in (-1, 1) for sy in (-1, 1)], zc
    else:
        engradado(m, 0, 0, zc, .48 * e)
        cantos, base = [(-.25 * e, 0), (.25 * e, 0), (0, .25 * e), (0, -.25 * e)], zc
    for a, b in cantos:
        m.viga("ware_corda", (a, b, base), (a * .9, b * .9, zc + .40 * e), .026)
        m.viga("ware_corda", (a * .9, b * .9, zc + .40 * e), (0, 0, topo + .04), .026)


# ------------------------------------------------------------------ construção
def roldana(m, y, z):
    """Polia de madeira com cinta de ferro sob a ponta da viga."""
    m.caixa("ferro", (0, y, z - .02), (.10, .06, .10), .01)
    with m.em(0, y, z - .07, 90):
        m.prisma("ware_viga", [(.075 * math.cos(k * .524), .075 * math.sin(k * .524)) for k in range(12)], -.03, .03)


def laje(m, W, D, H, RH, o=.22, g=.16, tw=.23, th=.25, z=0):
    """Duas águas de laje de pedra, grossas no beiral, com cumeeira em Y e pontas de caibro."""
    k = RH / (W / 2)
    ze, zc = H - o * k + .04, H + RH + .04
    for s in (0, 180):
        with m.em(rot=90 + s):
            A = -D / 2 - g
            L = D + 2 * g
            m.telhas("ware_laje", (A, -W / 2 - o, ze), (A + L, -W / 2 - o, ze), (A + L, 0, zc), (A, 0, zc), tw, th, .05, "ware_forro", .028)
            m.g.pop("ware_forro")                         # o forro inteiro não acompanha a cumeeira que cede: vai em tiras
            q = max(1, round(L / .3))
            for i in range(q):
                a, b = A + L * i / q, A + L * (i + 1) / q
                m.faces("ware_viga", [(a, -W / 2 - o, ze - .06), (b, -W / 2 - o, ze - .06), (b, 0, zc - .06), (a, 0, zc - .06), (a, -W / 2 - o, ze - .01), (b, -W / 2 - o, ze - .01), (b, 0, zc - .01), (a, 0, zc - .01)],
                        [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)], tom=.4)
            n = max(2, round(D / .42))
            for i in range(n + 1):
                x = -D / 2 + .06 + (D - .12) * i / n
                m.viga("ware_viga", (x, -W / 2 - o + .04, ze - .10), (x, -W / 2 + .08, ze - .10 + (o + .04) * k), .08)
    for y in (-D / 2 - g - .01, D / 2 + g + .01):
        for s in (-1, 1):
            m.viga("ware_viga", (s * (W / 2 + o), y, ze - .05), (0, y, zc - .02), .11)
    n = max(2, round((D + 2 * g) / .30))
    for i in range(n):
        y = -D / 2 - g + (i + .5) * (D + 2 * g) / n
        m.caixa("ware_cunhal", (0, y, zc - .01), (.22 * m.r.uniform(.9, 1.1), (D + 2 * g) / n - .015, .10), .03)


def corpo(m, W, D, H, RH, oitao="ware_tabua", ced=.08):
    """Celeiro de pedra com cunhais, soco, oitão de tábua escura e telhado de laje; frente -Y."""
    m.caixa("pedra_escura", (0, 0, 0), (W + .18, D + .18, .28), .06)
    m.caixa("ware_parede", (0, 0, .2), (W, D, H - .2), .02)
    n = max(3, round((H - .28) / .23))
    for sx, sy in ((-1, -1), (1, -1), (1, 1)):
        for i in range(n):
            e, f = (.36, .24) if i % 2 else (.24, .36)
            m.caixa("ware_cunhal", (sx * (W / 2 - e / 2 + .03), sy * (D / 2 - f / 2 + .03), .28 + i * (H - .28) / n), (e, f, (H - .28) / n - .014), .024)
    for rot in (0, 180):
        with m.em(rot=rot):
            with m.em(0, -D / 2 + .03):
                m.prisma("ware_vao", [(-W / 2, H - .02), (W / 2, H - .02), (0, H + RH - .02)], 0, .05)
                parede(m, W - .04, H + .02, lambda x: H + RH * (1 - abs(x) / (W / 2)) - .02, oitao, .18)
                m.caixa("ware_viga", (0, -.05, H - .06), (W + .10, .14, .15), .02)
    with deformar(m, cedeu(D + .4, H, ced)):
        laje(m, W, D, H, RH)


def contraforte(m, x, y, h, w=.34, p=.34):
    """Contraforte de cantaria com pingadeira inclinada; encosta em y, sai para -Y."""
    m.caixa("ware_cunhal", (x, y - p / 2, 0), (w + .06, p + .06, h * .45), .035)
    m.caixa("ware_cunhal", (x, y - p * .36, h * .45), (w, p * .72, h * .37), .03)
    m.prisma_lado(x, w, y - p * .72, y, h * .82, h, "ware_cunhal")


def portao(m, w, h, abre=(112, 100)):
    """Vão largo de carga com verga de madeira, dobradiças e as duas folhas abertas; a escuridão atrás destaca a mercadoria."""
    m.prisma("ware_vao", [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], -.02, .02)
    for s in (-1, 1):
        n = max(3, round(h / .24))
        for i in range(n):
            e = .24 if i % 2 else .16
            m.caixa("ware_cunhal", (s * (w / 2 + e / 2), -.04, i * h / n), (e, .16, h / n - .012), .02)
    m.caixa("ware_viga", (0, -.07, h), (w + .52, .20, .20), .025)
    for s, g in zip((-1, 1), abre):
        with m.em(s * w / 2, -.12, .03, s * g):
            L = w / 2 - .02
            with m.em(-s * L / 2, 0):
                parede(m, L, 0, h - .06, "ware_tabua", .15, .04, .0)
                m.caixa("ware_tabua", (0, .03, 0), (L, .03, h - .06), .005)
                for y in (-.055, .055):
                    for z in (.14, h * .5, h - .28):
                        m.caixa("ware_viga", (0, y, z), (L - .04, .035, .10), .008)
                    for z in (.17, h - .25):
                        m.caixa("ferro", (s * L * .14, y * 1.45, z), (L * .70, .015, .045), .004)


def boca(m, w, h):
    """Porta alta de carga: vão escuro com folhas de tábua abertas contra a parede."""
    m.prisma("ware_vao", [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], -.075, .02)
    for s in (-1, 1):
        m.caixa("ware_viga", (s * (w / 2 + .05), -.07, -.03), (.10, .14, h + .06), .015)
        with m.em(s * (w / 2 + .10 + w * .25), -.085, 0):
            parede(m, w * .5, 0, h, "ware_tabua", .13, .035, 0)
            for z in (.12, h - .18):
                m.caixa("ware_viga", (0, -.05, z), (w * .46, .03, .07), .006)
    m.caixa("ware_viga", (0, -.09, h), (w + .34, .18, .13), .018)
    m.caixa("ware_viga", (0, -.13, -.09), (w + .30, .26, .08), .015)


def viga_de_carga(m, z, prof, zc, tipo, e=1.):
    """Viga em balanço com escora, polia e lingada."""
    m.caixa("ware_viga", (0, -prof / 2 + .1, z), (.15, prof + .25, .16), .02)
    m.viga("ware_viga", (0, -.04, z - .32), (0, -prof * .55, z + .02), .09)
    roldana(m, -prof + .06, z - .04)
    with m.em(0, -prof + .06):
        lingada(m, z - .10, zc, tipo, e)


def guarita(m, z, w, h, rh, prof, zc, tipo="sacas", e=1.):
    """Casa do guincho: caixa de tábua que avança do oitão sobre mãos-francesas, com a carga pendurada embaixo."""
    with m.em(0, -prof / 2 + .05, z):
        P = prof + .1
        m.caixa("ware_viga", (0, 0, -.10), (w + .10, P + .06, .12), .02)
        m.caixa("ware_vao", (0, .02, 0), (w - .06, P - .08, h), .01)
        for rot, C, off in ((90, P, w / 2), (-90, P, w / 2)):
            with m.em(rot=rot):
                with m.em(0, -off):
                    parede(m, C, 0, h, "ware_tabua", .14)
        with m.em(0, -P / 2):
            for s in (-1, 1):
                with m.em(s * w * .36, 0):
                    parede(m, w * .28, 0, h, "ware_tabua", .12)
            parede(m, w, h - .02, lambda x: h + rh * (1 - abs(x) / (w / 2)) - .02, "ware_tabua", .13)
            m.caixa("ware_viga", (0, -.05, h - .08), (w + .04, .09, .10), .012)
            m.prisma("ware_vao", [(-w * .22, 0), (w * .22, 0), (w * .22, h - .08), (-w * .22, h - .08)], -.03, .02)
        laje(m, w, P, h, rh, .13, .10, .15, .17)
    for s in (-1, 1):
        m.viga("ware_viga", (s * w * .42, -.03, z - .62), (s * w * .42, -prof + .10, z - .08), .11)
    with m.em(0, -prof * .62):
        lingada(m, z - .06, zc, tipo, e)


def alpendre(m, L, prof, h0, h1, n, tw=.23):
    """Alpendre de laje encostado na parede (y = 0), aberto para -Y, sobre esteios em sapatas de pedra; fundo escuro."""
    m.caixa("ware_vao", (0, -.03, 0), (L - .06, .05, h1 - .12), .005)
    m.caixa("pedra_escura", (0, -prof / 2, 0), (L + .10, prof + .10, .10), .03)
    for i in range(n + 1):
        x = -L / 2 + .09 + (L - .18) * i / n
        m.caixa("bloco_escuro", (x, -prof + .10, .06), (.26, .26, .16), .035)
        m.caixa("ware_viga", (x, -prof + .10, .20), (.14, .14, h0 - .26), .02)
        for s in (-1, 1):
            if 0 <= i + s <= n:
                m.viga("ware_viga", (x, -prof + .10, h0 - .36), (x + s * .27, -prof + .10, h0 - .07), .075)
        m.viga("ware_viga", (x, -prof - .12, h0 - .06), (x, .02, h1 - .10), .085)
    m.caixa("ware_viga", (0, -prof + .10, h0 - .10), (L + .10, .13, .13), .018)
    m.telhas("ware_laje", (-L / 2 - .12, -prof - .18, h0 - .02), (L / 2 + .12, -prof - .18, h0 - .02), (L / 2 + .12, .02, h1), (-L / 2 - .12, .02, h1), tw, .25, .05, "ware_viga", .028)


def ancora(m, x, z):
    """Grampo de ferro em S que amarra o vigamento à parede."""
    P = [(-.08, .17), (.0, .20), (.06, .13), (0, .02), (-.06, -.08), (0, -.16), (.08, -.13)]
    for a, b in zip(P, P[1:]):
        m.viga("ferro", (x + a[0], -.03, z + a[1]), (x + b[0], -.03, z + b[1]), .042)


def lote(m, vao):
    m.caixa("terra_lote", (0, 0, -.02), (5.9, 5.9, .05), .02)
    m.meio_fio(5.9, vao=vao)


def armazem_1():
    """Celeiro baixo de pedra com telhado de laje, portão aberto, viga de carga no oitão e alpendre com sacas, barris e caixotes."""
    m = Malha(701)
    tinta()
    lote(m, (-1.8, -.2))
    W, D, H, RH = 2.35, 3.3, 1.35, 1.30
    with m.em(-1.15, .70):
        corpo(m, W, D, H, RH)
        with m.em(0, -D / 2):
            portao(m, 1.10, 1.08)
            with m.em(0, 0, H + .22):
                boca(m, .42, .42)
            viga_de_carga(m, H + .95, .72, H + .16, "sacas", .66)
            for s in (-1, 1):
                contraforte(m, s * (W / 2 - .10), .02, 1.05, .30, .26)
        sacaria(m, .22, -D / 2 - .12, 1, 1, 3, 0, 0, False)
        barril(m, -.28, -D / 2 - .14, 0, .19, .50)
        with m.em(W / 2, .22, 0, 90):
            alpendre(m, 2.75, 1.05, 1.02, 1.52, 2)
            sacaria(m, -.68, -.62, 2, 2, 4, 0, .10)
            barril(m, .38, -.72, .10, .20, .54)
            barril(m, .82, -.72, .10, .20, .54)
            engradado(m, .62, -.30, .10, .46, 3)
    lajes(m, -1.75, -.45, -2.98, -1.15)
    lajes(m, .35, 2.7, -1.7, -.55)
    with ampliada(m, .45, -.70, 1.28):
        engradado(m, 1.55, -.95, 0, .52, 8)
        engradado(m, 2.12, -.86, 0, .46, -6)
        engradado(m, 1.66, -.90, .52, .38, 20)
        sacaria(m, .80, -1.45, 2, 2, 3, 4)
        barril(m, 1.72, -1.60, 0, .21, .56)
        barril(m, 2.20, -1.50, 0, .21, .56)
    m.arbusto(2.35, 2.35, .27)
    capim(m, 5.6, 150, lambda x, y: (-2.5 < x < 1.4 and y > -1.4) or (-1.9 < x < -.2 and y < 0) or (.2 < x < 2.8 and -2 < y < 1.6))
    return m


def armazem_2():
    """Armazém de dois pisos com casa do guincho no oitão, carga suspensa, portão aberto e alpendre comprido cheio de sacas, barris e caixotes."""
    m = Malha(702)
    tinta()
    lote(m, (-2.0, -.4))
    W, D, H, RH = 2.5, 4.1, 2.15, 1.45
    with m.em(-1.2, .50):
        corpo(m, W, D, H, RH, ced=.10)
        with m.em(0, -D / 2):
            portao(m, 1.20, 1.18)
            with m.em(0, 0, 1.52):
                boca(m, .52, .52)
            guarita(m, H + .42, .92, .62, .50, .72, 1.42, "sacas", .80)
            for s in (-1, 1):
                contraforte(m, s * (W / 2 - .10), .02, 1.55, .32, .30)
        sacaria(m, .26, -D / 2 - .12, 1, 1, 4, 0, 0, False)
        barril(m, -.30, -D / 2 - .16, 0, .20, .54)
        with m.em(W / 2, .28, 0, 90):
            for x in (-1.35, -.45, .45, 1.35):
                with m.em(x, -.02, 1.74):
                    grelha(m, .30, .24, 3)
            for x in (-.9, 0, .9):
                ancora(m, x, 1.86)
            alpendre(m, 3.5, 1.20, 1.08, 1.62, 3)
            sacaria(m, -1.12, -.72, 2, 2, 4, 0, .10)
            engradado(m, -.12, -.80, .10, .50, 2)
            engradado(m, -.10, -.30, .10, .50, 2)
            engradado(m, .40, -.62, .10, .42, -4)
            for x, y in ((.98, -.80), (1.42, -.82), (1.2, -.42)):
                barril(m, x, y, .10, .20, .54)
    lajes(m, -2.0, -.45, -2.98, -1.65)
    lajes(m, .30, 2.75, -2.5, -.3)
    with ampliada(m, .35, -.45, 1.20):
        sacaria(m, .85, -1.75, 2, 2, 4, 3)
        sacaria(m, 2.25, -.55, 1, 2, 3, 0)
        engradado(m, 1.75, -1.15, 0, .54, 6)
        engradado(m, 1.78, -1.75, 0, .50, -8)
        engradado(m, 1.76, -1.42, .54, .42, 18)
        barril(m, 2.35, -1.45, 0, .21, .56)
        barril(m, 2.38, -1.95, 0, .21, .56)
        saca_em_pe(m, 1.35, -2.35, 0, .17, .44)
        saca_em_pe(m, 1.75, -2.40, 0, .18, .38, True)
    m.arbusto(2.5, 2.45, .22)
    capim(m, 5.6, 100, lambda x, y: (x < 1.5 and y > -1.9) or (-2.1 < x < -.3 and y < 0) or (.2 < x and y > -2.6))
    return m


def armazem_3():
    """Armazém de três pisos com duas portas de carga, casa do guincho no alto, ala de pedra com portão próprio e pátio cheio de sacas, barris e caixotes."""
    m = Malha(703)
    tinta()
    lote(m, (-2.0, -.4))
    W, D, H, RH = 2.6, 4.3, 3.15, 1.50
    with m.em(1.08, 1.25, 0, 90):                         # ala com oitão para a direita
        w, d, h, rh = 2.35, 2.95, 1.65, 1.25
        corpo(m, w, d, h, rh, ced=.07)
        with m.em(0, -d / 2):
            portao(m, 1.15, 1.18, (100, 112))
            with m.em(0, 0, h + .24):
                boca(m, .40, .40)
        sacaria(m, .24, -d / 2 - .06, 1, 1, 4, 0, 0, False)
        barril(m, -.28, -d / 2 - .08, 0, .20, .54)
    with m.em(-1.2, .40):
        corpo(m, W, D, H, RH, ced=.11)
        with m.em(0, -D / 2):
            portao(m, 1.25, 1.22)
            with m.em(0, 0, 1.62):
                boca(m, .54, .52)
            with m.em(0, 0, 2.48):
                boca(m, .54, .50)
            guarita(m, H + .46, .98, .66, .52, .78, 1.98, "sacas", .85)
            for s in (-1, 1):
                contraforte(m, s * (W / 2 - .10), .02, 2.1, .34, .34)
                for z in (1.72, 2.62):
                    ancora(m, s * .98, z)
        sacaria(m, .28, -D / 2 - .12, 1, 1, 4, 0, 0, False)
        barril(m, -.32, -D / 2 - .16, 0, .20, .54)
        with m.em(W / 2, 0, 0, 90):
            for x in (-1.72, -1.02):
                for z in (1.30, 2.30):
                    with m.em(x, -.02, z):
                        grelha(m, .34, .42, 4)
            for x in (-.32, .52, 1.36):
                with m.em(x, -.02, 2.45):
                    grelha(m, .32, .32, 3)
            ancora(m, -1.37, 2.0)
    lajes(m, -2.0, -.45, -2.98, -1.85)
    lajes(m, .30, 2.78, -2.6, .1)
    with ampliada(m, .20, .05, 1.20):
        sacaria(m, .72, -.42, 2, 2, 5, 0)
        sacaria(m, .80, -1.55, 2, 2, 4, -3)
        engradado(m, 1.68, -.42, 0, .54, 4)
        engradado(m, 1.70, -1.02, 0, .54, -5)
        engradado(m, 1.70, -.70, .54, .44, 14)
        engradado(m, 2.28, -.55, 0, .46, 9)
        for x, y in ((1.70, -1.68), (2.18, -1.50), (2.42, -1.05), (2.12, -2.00)):
            barril(m, x, y, 0, .21, .56)
        saca_em_pe(m, 1.35, -2.28, 0, .17, .44)
        saca_em_pe(m, 1.74, -2.36, 0, .18, .38, True)
    capim(m, 5.6, 70, lambda x, y: x < .4 or y > -2.6)
    return m


PREDIOS = {"warehouse-level-1": armazem_1, "warehouse-level-2": armazem_2, "warehouse-level-3": armazem_3}
