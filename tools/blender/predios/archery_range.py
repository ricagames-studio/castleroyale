"""Campo de Tiro: alvos de palha trançada em cavaletes na ponta de uma raia de terra batida, com abrigo de taubilha para os arqueiros.

Tem também o telhado de taubilha (duas_aguas) e a armação de esteios que a Oficina de cerco usa."""
import math
from contextlib import contextmanager

from mathutils import Matrix, Vector, noise

from castelo import Malha, capim, esc, moita
from predios import barracks as velho
from predios.farm import palha_velha
from predios.lumber_mill import cedeu, deformar, parede, tabua_velha

COR = {
    "archery_telhado": (.33, .285, .225),
    "archery_cume": (.20, .165, .125),
    "archery_viga": (.175, .098, .050),
    "archery_tabua": (.30, .19, .105),
    "archery_anteparo": (.10, .060, .035),
    "archery_palha": (.62, .42, .165),
    "archery_alvo": (.80, .70, .50),
    "archery_terra": (.36, .245, .140),
    "archery_pena": (.84, .77, .62),
    "archery_pena_rubra": (.33, .024, .016),
    "archery_haste": (.56, .38, .19),
    "archery_arco": (.30, .13, .045),
    "archery_corda": (.50, .38, .22),
    "archery_couro": (.17, .080, .036),
}
TIPO = {"archery_telhado": "telha", "archery_cume": "madeira", "archery_viga": "madeira", "archery_tabua": "madeira", "archery_anteparo": "madeira",
        "archery_palha": "palha", "archery_terra": "terra", "archery_haste": "madeira", "archery_arco": "madeira"}
VIRA = 27                 # graus que os alvos giram para a câmera
V = "archery_viga"


# ------------------------------------------------------------------ materiais
def material_alvo():
    """Rolo de palha costurado em espiral; anéis pintados à mão, gastos onde as flechas batem. UV = posição sobre o raio."""
    N = velho.novo("archery_alvo")
    if not N:
        return
    uv = N.n("UVMap").outputs[0]
    d = N.n("VectorMath", {"operation": "LENGTH"}, i0=uv).outputs[1]
    torto = N.conta("ADD", d, N.conta("MULTIPLY", N.conta("SUBTRACT", velho.ruido(N, 3.5, 3., uv), .5), .10))
    palha, creme, breu, rubro = COR["archery_palha"], COR["archery_alvo"], (.050, .030, .022), (.36, .016, .012)
    c = palha
    for r, cor in ((.92, creme), (.76, breu), (.53, creme), (.27, rubro)):
        c = N.mistura(N.faixa(torto, r - .012, r + .012, 1., 0.), c, cor)
    rolo = N.conta("SINE", N.conta("MULTIPLY", d, 88.))
    fibra = velho.ruido(N, 26., 5., uv)
    gasto = N.conta("ADD", velho.ruido(N, 5.5, 6., uv), N.conta("MULTIPLY", rolo, .012))
    c = N.mistura(N.faixa(gasto, .57, .63, 0, .85), c, N.mistura(N.faixa(fibra, .4, .6), esc(palha, .62), esc(palha, 1.15)))
    c = N.mistura(N.faixa(rolo, -1., -.35, .22, 0.), c, (.12, .070, .028))
    c = N.mistura(N.faixa(velho.ruido(N, 2.1, 4., uv), .54, .72, 0, .35), c, (.26, .18, .09))
    velho.fechar(N, c, .95, N.conta("ADD", N.conta("MULTIPLY", rolo, .35), fibra), .6, sombra=.6)


def terra_velha(nome, cor, mancha):
    """Terra batida: poças secas, pisoteio e pedrisco."""
    N = velho.novo(nome)
    if not N:
        return
    c = N.mistura(N.faixa(velho.ruido(N, .8, 5.), .36, .64), esc(cor, .70), esc(cor, 1.18))
    c = N.mistura(N.faixa(velho.ruido(N, 2.2, 6.), .52, .68, 0, .55), c, mancha)
    c = N.mistura(N.faixa(velho.ruido(N, 9., 6.), .50, .68, 0, .5), c, esc(cor, .50))
    velho.fechar(N, c, .95, velho.ruido(N, 7., 6.), .7)


def tinta():
    velho.envelhecer()
    velho.telha_velha("archery_telhado", ((.120, .092, .066), (.270, .218, .158), (.410, .345, .262), (.300, .200, .115), (.560, .470, .350)), .85, (.36, .34, .25))
    velho.madeira_velha("archery_cume", COR["archery_cume"], (.27, .235, .185))
    velho.madeira_velha(V, COR[V], (.20, .165, .125))
    tabua_velha("archery_tabua", ((.150, .092, .050), (.255, .162, .090), (.350, .235, .135), (.285, .225, .160), (.430, .300, .180)), .2)
    tabua_velha("archery_anteparo", ((.042, .025, .015), (.080, .047, .027), (.120, .073, .042), (.105, .080, .058)), .25)
    palha_velha("archery_palha", COR["archery_palha"], (.44, .33, .17), .35)
    velho.madeira_velha("archery_haste", COR["archery_haste"], (.48, .38, .25))
    velho.madeira_velha("archery_arco", COR["archery_arco"], (.20, .10, .045))
    velho.madeira_velha("archery_corda", COR["archery_corda"], (.36, .30, .20))
    velho.pano_velho("archery_pena", COR["archery_pena"])
    velho.pano_velho("archery_pena_rubra", COR["archery_pena_rubra"])
    velho.pano_velho("archery_couro", COR["archery_couro"])
    velho.metal_velho("ferro", (.060, .057, .056), (.110, .055, .030), .4, .6)
    terra_velha("archery_terra", COR["archery_terra"], (.215, .150, .085))
    material_alvo()


# ------------------------------------------------------------------ construção
def duas_aguas(m, L, D, z, RH, mat, cume, viga, o=.24, g=.20, tw=.17, th=.24, sela=.06):
    """Telhado de duas águas, cumeeira em X que cedeu no meio, com caibros à vista no beiral e testeiras."""
    k = RH / (D / 2)
    ze, zc = z - o * k + .05, z + RH + .05
    with m.em(rot=-90):
        with deformar(m, cedeu(L + 2 * g, z, sela)):
            with m.em(rot=90):
                for s in (0, 180):
                    with m.em(rot=s):
                        n = max(2, round(L / 1.1))        # em panos, para a água acompanhar a cumeeira
                        for i in range(n):
                            a, b = (-L / 2 - g + (L + 2 * g) * q / n for q in (i, i + 1))
                            m.telhas(mat, (a, -D / 2 - o, ze), (b, -D / 2 - o, ze), (b, 0, zc), (a, 0, zc), tw, th, .034, viga, .028)
                        q = max(3, round(L / .42))
                        for i in range(q + 1):
                            x = -L / 2 + .05 + (L - .1) * i / q
                            m.viga(viga, (x, -D / 2 - o - .03, ze - .09), (x, -D / 2 + .15, ze - .09 + (o + .18) * k), .075)
                for x in (-L / 2 - g - .01, L / 2 + g + .01):
                    for s in (-1, 1):
                        m.viga(viga, (x, s * (D / 2 + o + .02), ze - .04), (x, 0, zc - .01), .11)
                n = max(2, round((L + 2 * g) / .55))
                for i in range(n):
                    a, b = (-L / 2 - g - .04 + (L + 2 * g + .08) * q / n for q in (i, i + 1))
                    for s in (-1, 1):
                        m.viga(cume, (a, s * .055, zc + .035 + m.r.uniform(0, .015)), (b - .01, s * .055, zc + .035 + m.r.uniform(0, .015)), .12)


def armacao(m, L, D, z, H, n, viga, t=.15, sapata=True, ys=(-1, 1)):
    """Esteios com sapata de pedra, frechais e mãos-francesas; n vãos ao longo de X."""
    for s in ys:
        y = s * (D / 2 - t / 2)
        for i in range(n + 1):
            x = -L / 2 + t / 2 + (L - t) * i / n
            if sapata:
                m.caixa("bloco_escuro", (x, y, z - .02), (t + .14, t + .14, .15), .035, torto=.1)
            m.caixa(viga, (x, y, z + (.10 if sapata else 0)), (t, t, H - (.10 if sapata else 0)), .02)
            for q in (-1, 1):
                if 0 <= i + q <= n:
                    m.viga(viga, (x, y, H + z - .42), (x + q * .32, y, H + z - .06), t * .55)
        m.viga(viga, (-L / 2 - .12, y, z + H - .02), (L / 2 + .12, y, z + H - .02), t)
    for i in range(n + 1):
        x = -L / 2 + t / 2 + (L - t) * i / n
        m.viga(viga, (x, -D / 2 - .08, z + H - .05), (x, D / 2 + .08, z + H - .05), t * .85)


def oitao(m, W, H, RH, mat, z0=.1, viga=V):
    """Parede de tábuas em pé com empena, face -Y, com travessas."""
    parede(m, W, z0, lambda x: H + RH * (1 - abs(x) / (W / 2)) - .03, mat, .16)
    m.viga(viga, (-W / 2 - .02, -.07, H - .05), (W / 2 + .02, -.07, H - .05), .12)


def assoalho(m, L, D, z, mat="archery_tabua"):
    """Estrado de tábuas atravessadas sobre barrotes, com as pernas à vista."""
    for x in (-L / 2 + .1, 0, L / 2 - .1):
        for y in (-D / 2 + .1, D / 2 - .1):
            m.caixa(V, (x, y, 0), (.14, .14, z - .05), .02)
    for y in (-D / 2 + .1, D / 2 - .1):
        m.viga(V, (-L / 2, y, z - .10), (L / 2, y, z - .10), .12)
    x = -L / 2
    while x < L / 2 - .03:
        w = min(m.r.uniform(.15, .25), L / 2 - x)
        q = m.r.uniform(-.03, .03)
        m.viga(mat, (x + w / 2, -D / 2 - .04 + q, z - .02), (x + w / 2, D / 2 + .04 + q, z - .02), .05)
        m.prisma(mat, [(x + .006, z - .04), (x + w - .006, z - .04), (x + w - .006, z + .015), (x + .006, z + .015)], -D / 2 - .05 + q, D / 2 + .05 + q, tom=m.r.random())
        x += w


def escada(m, a, b, larg=.44):
    """Escada de mão de a (pé) a b (topo), larga em X."""
    a, b = Vector(a), Vector(b)
    for s in (-1, 1):
        m.viga("archery_tabua", a + Vector((s * larg / 2, 0, 0)), b + Vector((s * larg / 2, 0, 0)), .065)
    n = max(3, round((b - a).length / .23))
    for i in range(n):
        p = a.lerp(b, (i + .6) / n)
        m.viga("archery_tabua", p - Vector((larg / 2 + .04, 0, 0)), p + Vector((larg / 2 + .04, 0, 0)), .045)


# ------------------------------------------------------------------ tiro
@contextmanager
def deitado(m, graus):
    """Gira em torno do X local; 90 leva o eixo Z para -Y."""
    antes = m.M
    m.M = antes @ Matrix.Rotation(math.radians(graus), 4, "X")
    yield m
    m.M = antes


def flecha(m, a, d, L=.62, e=.026):
    """Flecha cravada em a, com o corpo saindo na direção d e três penas no fim."""
    a, d = Vector(a), Vector(d).normalized()
    b = a + d * L
    m.viga("archery_haste", a, b, e, .8)
    u = d.orthogonal().normalized()
    for i in range(3):
        v = Matrix.Rotation(2 * math.pi * i / 3 + .5, 3, d) @ u
        q = [b - d * .20, b - d * .15 + v * .062, b - d * .02 + v * .062, b - d * .02]
        w = d.cross(v) * .008
        m.faces("archery_pena_rubra" if i == 0 else "archery_pena", [p + w for p in q] + [p - w for p in q],
                [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)], tom=.8)


def alvo(m, x, y, r, zc, flechas=(), rot=VIRA, incl=10):
    """Alvo de palha em rolos costurados, apoiado num cavalete de três paus."""
    R = m.r
    with m.em(x, y, 0, rot):
        topo = zc + r * 1.22
        for s in (-1, 1):
            m.viga(V, (s * r * .98, -.20, 0), (s * .07, .24, topo), .10)
        m.viga(V, (0, .95, 0), (0, .26, topo - .05), .10)
        zb = zc - r * 1.0
        m.viga(V, (-r * .95, -.17, zb - .03), (r * .95, -.17, zb - .03), .11)
        for s in (-1, 1):                                # cavilhas que seguram o alvo
            m.viga(V, (s * r * .42, -.12, zb + .02), (s * r * .42, -.42, zb + .05), .06)
        m.viga("archery_corda", (0, .22, topo - .04), (0, .02, zc + r * .95), .035)
        with m.em(0, 0, zc):
            with deitado(m, 90 - incl):
                n = 40
                f = R.uniform(0, 6)
                raio = lambda a: r * (1 + .012 * math.sin(3 * a + f) + .010 * math.sin(7 * a + 2 * f))
                perfil = [(.90, -.20)]                    # três rolos de palha na borda
                for c in range(3):
                    perfil += [(.99, -.19 + .085 * c), (1.03, -.15 + .085 * c), (.99, -.11 + .085 * c)]
                perfil += [(.94, .085)]
                P = [(raio(a) * k * math.cos(a), raio(a) * k * math.sin(a), z) for k, z in perfil for a in (2 * math.pi * i / n for i in range(n))]
                m.faces("archery_palha", P, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(perfil) - 1) for i in range(n)], tom=.62)
                for i in range(22):                       # amarrilhos
                    a = 2 * math.pi * i / 22
                    c, s = math.cos(a) * r, math.sin(a) * r
                    m.viga("archery_corda", (c * 1.04, s * 1.04, -.18), (c * 1.035, s * 1.035, .07), .022)
                A = [(raio(a) * .955 * math.cos(a), raio(a) * .955 * math.sin(a), .085) for a in (2 * math.pi * i / n for i in range(n))]
                m.faces("archery_alvo", A + [(0, 0, .105)], [(i, (i + 1) % n, n) for i in range(n)],
                        [[(A[i][0] / r, A[i][1] / r), (A[(i + 1) % n][0] / r, A[(i + 1) % n][1] / r), (0, 0)] for i in range(n)], .5)
                for i in range(60):                       # palha solta na borda
                    a, h = R.uniform(0, 6.28), R.uniform(.05, .13)
                    q = a + R.uniform(-.2, .2)
                    m.viga("archery_palha", (r * math.cos(a), r * math.sin(a), R.uniform(-.15, .06)), ((r + h) * math.cos(q), (r + h) * math.sin(q), R.uniform(-.1, .1)), .012)
                for px, py in flechas:
                    flecha(m, (px * r, py * r, .02), (R.uniform(-.45, -.15), R.uniform(.20, .45), 1), R.uniform(.56, .66), .034)


def fardo(m, x, y, z=0, rot=0, e=1.):
    """Fardo de palha amarrado, com fios soltos."""
    R = m.r
    with m.em(x, y, z, rot, e):
        m.caixa("archery_palha", (0, 0, 0), (.74, .42, .36), .06, torto=.05)
        for q in (-.19, .19):
            m.caixa("archery_corda", (q, 0, -.004), (.028, .436, .372), .008)
        for _ in range(46):
            a, b = R.uniform(-.36, .36), R.uniform(-.2, .2)
            p = Vector((a, -.21, R.uniform(.04, .34))) if R.random() < .5 else Vector((a, b, .355))
            m.viga("archery_palha", p, p + Vector((R.gauss(0, .08), R.uniform(-.06, 0) if p.y < -.2 else R.gauss(0, .06), R.uniform(-.02, .05))), .012)


def anteparo(m, x0, x1, y, h):
    """Paredão de pranchas escuras atrás dos alvos, escorado por trás, com flechas perdidas."""
    L = x1 - x0
    with m.em((x0 + x1) / 2, y):
        f = m.r.uniform(0, 9)
        parede(m, L, 0, lambda x: h * (1 + .10 * noise.noise(Vector((x * 2.3, f, 0)))), "archery_anteparo", .22, .07, .02)
        n = max(2, round(L / 1.1))
        for i in range(n + 1):
            x = -L / 2 + L * i / n
            m.caixa(V, (x, .10, 0), (.14, .14, h + .10), .02)
        for _ in range(3):
            flecha(m, (m.r.uniform(-L / 2 + .2, L / 2 - .2), -.05, m.r.uniform(h * .55, h * .9)), (.1, -1, .15), .5)


def raia(m, x0, x1, y0, y1):
    """Terra batida de contorno irregular, com pisoteio mais claro na linha de tiro."""
    n, P = 90, []
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        k = 1 + .11 * noise.noise(Vector((c * 2.4, s * 2.4, 3.1)))
        q = (abs(c) ** 6 + abs(s) ** 6) ** (-1 / 6)
        P.append((cx + rx * k * q * c, cy + ry * k * q * s, .037))
    m.faces("archery_terra", P, [tuple(range(n))], tom=.5)
    for x, y, _ in P:                                     # capim que invade a beira
        for _ in range(2):
            if m.r.random() < .6:
                with m.em(x + m.r.gauss(0, .07), y + m.r.gauss(0, .07), .01, 0, m.r.uniform(.7, 1.15)):
                    moita(m, m.r)
    for _ in range(46):                                   # pedrisco
        m.bola("bloco_escuro", (m.r.uniform(x0, x1), m.r.uniform(y0, y1), .04), (m.r.uniform(.02, .05),) * 2 + (.02,), 6)


def estacas(m, a, b, n, h=.46):
    """Linha de tiro: estacas fincadas com corda frouxa."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    P = [a.lerp(b, i / (n - 1)) for i in range(n)]
    for p in P:
        t = Vector((m.r.uniform(-.04, .04), m.r.uniform(-.04, .04), h * m.r.uniform(.9, 1.1)))
        m.viga(V, p, p + t, .085)
    for p, q in zip(P, P[1:]):
        k = [p.lerp(q, i / 5) + Vector((0, 0, h * .78 - .10 * math.sin(math.pi * i / 5))) for i in range(6)]
        for u, v in zip(k, k[1:]):
            m.viga("archery_corda", u, v, .030)


def arco(m, h=1.05):
    """Arco longo em pé no plano XZ, base na origem, corda para +X."""
    n = 12
    P = [Vector((-.17 * h * (1 - (2 * i / n - 1) ** 2), 0, h * i / n)) for i in range(n + 1)]
    for i, (a, b) in enumerate(zip(P, P[1:])):
        m.viga("archery_arco", a, b, .042 + .026 * (1 - abs(2 * (i + .5) / n - 1)), .7)
    m.viga("archery_pena", P[0], P[-1], .016)
    m.viga("archery_couro", P[n // 2 - 1], P[n // 2 + 1], .060)


def cabide(m, x, y, rot=0, n=4, L=1.1):
    """Suporte com arcos encostados; frente em -Y."""
    with m.em(x, y, 0, rot):
        for s in (-1, 1):
            m.viga(V, (s * L / 2, .06, 0), (s * L / 2, .06, .92), .075)
        for z in (.34, .82):
            m.viga("archery_tabua", (-L / 2 - .06, .02, z), (L / 2 + .06, .02, z), .06)
        for i in range(n):
            antes = m.M
            m.M = antes @ Matrix.Translation((-L / 2 + .24 + (L - .32) * i / max(1, n - 1), -.16, .03)) @ Matrix.Rotation(math.radians(-8), 4, "X")
            arco(m, 1.12)
            m.M = antes


def barrica(m, x, y, z=0, n=9):
    """Tina de aduelas com flechas em pé."""
    with m.em(x, y, z):
        m.barril(0, 0, 0, .17, .40)
        for i in range(n):
            a = i * 2.4
            k = .035 + .09 * (i / n)
            flecha(m, (k * math.cos(a), k * math.sin(a), .25), (.20 * math.cos(a), .20 * math.sin(a), 1), .60, .024)


def biruta(m, x, y, h=2.2):
    """Vara com tira de pano, para ler o vento."""
    m.viga(V, (x, y, 0), (x + .03, y, h), .06)
    with m.em(x + .02, y, h - .36):
        m.flamula(.34, .72, .24, "archery_pena_rubra")


def abrigo(m, L, D, H, RH, n, piso=0., fundo=True, meia=.0):
    """Abrigo aberto para a raia (face -Y): esteios, fundo e oitões de tábua, telhado de taubilha."""
    if piso:
        assoalho(m, L, D, piso)
    armacao(m, L, D, piso, H, n, V, .14, not piso)
    if fundo:
        with m.em(0, D / 2 - .02, piso):
            parede(m, L, .05, H - .05, "archery_anteparo", .18)
    for s in (-1, 1):
        with m.em(s * (L / 2 + .01), 0, piso, 90 * s):
            oitao(m, D, H, RH, "archery_tabua", .05)
    if meia:                                              # peitoril para a raia, com vão de saída
        for a, b in ((-L / 2, -L * .16), (L * .16, L / 2)):
            with m.em((a + b) / 2, -D / 2 + .02, piso):
                parede(m, b - a, .02, meia, "archery_tabua", .16)
                m.viga(V, (-(b - a) / 2, -.03, meia), ((b - a) / 2, -.03, meia), .09)
    duas_aguas(m, L, D, piso + H, RH, "archery_telhado", "archery_cume", V)


def torre(m, s=1.45, z=2.05, H=1.15, RH=.75):
    """Torre de tiro de madeira: pernas abertas com travamento em X, plataforma com peitoril e telhado."""
    b = s * .60
    t = s / 2 - .08
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        m.caixa("bloco_escuro", (i * b, j * b, -.02), (.34, .34, .18), .05, torto=.1)
        m.viga(V, (i * b, j * b, .10), (i * t, j * t, z), .17)
        m.caixa(V, (i * t, j * t, z), (.13, .13, H), .02)
    P = lambda i, j, h: Vector((i * (b + (t - b) * h / z), j * (b + (t - b) * h / z), h))
    for (i, j), (k, l) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        m.viga(V, P(i, j, .32), P(k, l, z - .25), .09)
        m.viga(V, P(k, l, .32), P(i, j, z - .25), .09)
        m.viga(V, P(i, j, z * .52), P(k, l, z * .52), .10)
    with m.em(0, 0, z):
        m.caixa(V, (0, 0, -.12), (s + .22, s + .22, .12), .02)
        m.caixa("archery_tabua", (0, 0, 0), (s + .26, s + .26, .045), .01)
        for a in range(4):
            with m.em(rot=90 * a):
                with m.em(0, -s / 2 - .06):
                    parede(m, s + .14, .0, .50, "archery_tabua", .15)
                    m.viga(V, (-s / 2 - .10, -.02, .50), (s / 2 + .10, -.02, .50), .09)
        for a in (0, 1, 2, 3):
            with m.em(rot=90 * a):
                m.viga(V, (-s / 2 - .05, -t, H - .02), (s / 2 + .05, -t, H - .02), .12)
        for q in (-1, 1):
            with m.em(q * (s / 2 - .05), 0, 0, 90 * q):
                parede(m, s - .1, H, lambda x: H + RH * (1 - abs(x) / (s / 2)) - .05, "archery_tabua", .16)
        duas_aguas(m, s, s, H, RH, "archery_telhado", "archery_cume", V, .24, .20, .16, .22, .03)


def lote(m, livre):
    m.caixa("grama_chao", (0, 0, -.02), (6.0, 6.0, .05), .02)
    m.meio_fio(5.9)
    capim(m, 5.5, 190, livre)


def cravadas(m, pontos):
    for x, y in pontos:
        flecha(m, (x, y, .02), (m.r.uniform(-.25, .25), -.9, m.r.uniform(.8, 1.5)), .55)


def arqueiros_1():
    """Raia de terra com dois alvos de palha em cavaletes, anteparo de pranchas, fardos e abrigo baixo de taubilha."""
    m = Malha(701)
    tinta()
    raia(m, -.95, 2.6, -2.6, 2.6)
    anteparo(m, -.75, 2.65, 2.62, 1.0)
    alvo(m, .05, 1.70, .74, 1.02, ((-.30, .25), (.12, -.10), (.40, .42)))
    alvo(m, 1.75, 1.75, .74, 1.02, ((.10, .16), (-.45, -.30)))
    fardo(m, 2.55, .75, 0, 86)
    fardo(m, 2.55, -.05, 0, 93)
    fardo(m, 2.55, .36, .36, 88)
    with m.em(-1.95, -1.05, 0, 90):
        abrigo(m, 2.3, 1.25, 1.15, .62, 2)
    cabide(m, -1.05, .95, 62, 4, 1.15)
    estacas(m, (-.6, -1.75), (2.2, -1.75), 5)
    barrica(m, -.75, -1.35)
    cravadas(m, ((.55, .6), (1.15, .25), (-.35, .85)))
    m.arbusto(-2.4, 1.9, .28)
    lote(m, lambda x, y: x > -1. or (x < -1. and y < .4))
    return m


def arqueiros_2():
    """Raia com três alvos de palha, anteparo mais alto e galeria coberta de taubilha sobre estrado."""
    m = Malha(702)
    tinta()
    raia(m, -.95, 2.6, -2.6, 2.6)
    anteparo(m, -1.05, 2.68, 2.64, 1.45)
    alvo(m, -.10, 1.85, .76, 1.14, ((-.30, .25), (.12, -.10), (.40, .42)))
    alvo(m, 1.75, 1.85, .76, 1.08, ((.10, .16), (-.45, -.30)))
    alvo(m, 1.95, -.15, .60, .84, ((.05, .30), (.20, -.25)))
    fardo(m, .95, 2.25, 0, 4)
    fardo(m, .95, 2.25, .36, -5)
    fardo(m, 2.62, .75, 0, 86)
    with m.em(-1.90, -.62, 0, 90):
        abrigo(m, 3.7, 1.40, 1.35, .82, 3, .42, True, .50)
        with m.em(0, -.72):
            m.degraus(.8, 2, .20, .20, "archery_tabua")
    estacas(m, (-.4, -1.85), (2.2, -1.85), 5)
    barrica(m, -.60, -1.45)
    barrica(m, -.65, .25)
    biruta(m, -1.6, 1.75, 2.6)
    cravadas(m, ((.15, .35), (.75, .05), (.9, -.75)))
    m.arbusto(-2.4, 2.2, .26)
    lote(m, lambda x, y: x > -1. or y < 1.4)
    return m


def arqueiros_3():
    """Raia com três alvos de palha, galeria coberta de taubilha e torre de tiro de madeira com telhado próprio."""
    m = Malha(703)
    tinta()
    raia(m, -.95, 2.6, -2.6, 2.6)
    anteparo(m, -1.05, 2.68, 2.64, 1.6)
    alvo(m, -.02, 1.85, .80, 1.22, ((-.30, .25), (.12, -.10), (.40, .42), (-.1, -.5)))
    alvo(m, 1.80, 1.85, .80, 1.14, ((.10, .16), (-.45, -.30), (.35, .1)))
    alvo(m, .72, .10, .60, .84, ((.05, .30), (.20, -.25)))
    alvo(m, 2.25, -.45, .58, .82, ((-.15, .20), (.30, .05)))
    fardo(m, .95, 2.25, 0, 4)
    fardo(m, .95, 2.25, .36, -5)
    fardo(m, 2.62, .75, 0, 86)
    with m.em(-1.92, .80, 0, 90):
        abrigo(m, 2.9, 1.40, 1.30, .78, 3, .42, True, .50)
        with m.em(0, -.72):
            m.degraus(.8, 2, .20, .20, "archery_tabua")
    with m.em(-1.75, -1.75, 0, 90):
        torre(m, 1.45, 2.95, 1.15, .95)
    with m.em(-1.75, -1.75, 0, 90):
        escada(m, (.25, -1.25, 0), (.25, -.86, 3.35))
    estacas(m, (-.1, -1.95), (2.2, -1.95), 4)
    barrica(m, -.45, -.75)
    barrica(m, .05, -1.55)
    cravadas(m, ((.0, -.55), (1.35, -.75), (1.55, .75)))
    lote(m, lambda x, y: x > -1. or y < 2.3)
    return m


PREDIOS = {"archery_range-level-1": arqueiros_1, "archery_range-level-2": arqueiros_2, "archery_range-level-3": arqueiros_3}
ESCALA = {n: 1.02 for n in PREDIOS}
