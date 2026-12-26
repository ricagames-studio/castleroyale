"""Hospital: enfermaria de pedra caiada e telha, estandarte claro de cruz verde na empena de tábuas, tendas de lona, ervas e lençóis no varal."""
import math

from mathutils import Matrix, Vector

from castelo import Malha, capim, esc, lajes
from predios import barracks as velho
from predios.embassy import cunhais, recorte

COR = {
    "hospital_cal": (.80, .74, .62),
    "hospital_telha": (.36, .125, .055),
    "hospital_cume": (.27, .10, .050),
    "hospital_tabua": (.085, .052, .032),
    "hospital_viga": (.115, .068, .038),
    "hospital_vara": (.36, .25, .145),
    "hospital_verde": (.050, .115, .060),
    "hospital_cruz": (.004, .105, .030),
    "hospital_bronze": (.36, .23, .085),
    "hospital_erva": (.20, .30, .075),
    "hospital_lavanda": (.36, .25, .50),
    "hospital_manta": (.42, .30, .15),
    "relevo_hosp_pano": (.93, .89, .78),
    "relevo_hosp_lona": (.88, .81, .66),
    "relevo_hosp_lencol": (.93, .92, .87),
    "hospital_avesso": (.36, .30, .21),
}
TIPO = {"hospital_cal": "reboco", "hospital_telha": "telha", "hospital_cume": "bloco", "hospital_tabua": "madeira", "hospital_viga": "madeira",
        "hospital_vara": "madeira", "hospital_erva": "folha"}


def tinta():
    """Cal gasta sobre pedra, barro desbotado de sol, madeira escura e panos claros: a cruz é a única cor forte."""
    velho.envelhecer()
    velho.telha_velha("hospital_telha", ((.140, .056, .034), (.270, .108, .058), (.370, .165, .092), (.300, .118, .062), (.470, .270, .165)), .55, (.46, .38, .24))
    velho.bloco_velho("hospital_cume", (.34, .135, .068))
    velho.madeira_velha("hospital_tabua", COR["hospital_tabua"], (.115, .092, .070))
    velho.madeira_velha("hospital_viga", COR["hospital_viga"], (.16, .13, .10))
    velho.madeira_velha("hospital_vara", COR["hospital_vara"], (.34, .29, .22))
    velho.madeira_velha("hospital_verde", COR["hospital_verde"], (.13, .16, .11))
    velho.metal_velho("ferro", (.055, .052, .052), (.110, .050, .026), .4, .6)
    N = velho.novo("hospital_cal")
    if N:
        a = COR["hospital_cal"]
        uv = N.n("UVMap").outputs[0]
        torto = N.n("VectorMath", {"operation": "SCALE"}, i0=N.n("TexNoise", Vector=N.n("NewGeometry").outputs["Position"], Scale=2.6).outputs[1], Scale=.08).outputs[0]
        t = N.n("TexBrick", {"offset": .5}, Vector=N.n("VectorMath", {"operation": "ADD"}, i0=uv, i1=torto).outputs[0],
                Color1=(.50, .41, .29), Color2=(.32, .255, .175), Mortar=(.17, .135, .095), Scale=1., Mortar_Size=.018, Mortar_Smooth=.4, Brick_Width=.38, Row_Height=.19)
        c = N.mistura(N.faixa(velho.ruido(N, 1.5, 5.), .36, .64), esc(a, .78), esc(a, 1.12))
        c = N.mistura(N.conta("MULTIPLY", t.outputs[1], .30), c, esc(a, .45))                        # junta que marca a cal
        c = N.mistura(N.faixa(velho.escorrido(N, 5., .5), .50, .70, 0, .50), c, (.34, .27, .175))
        c = N.mistura(N.faixa(velho.ruido(N, 1.9, 6.), .575, .62, 0, .92), c, t.outputs[0])         # cal caída, pedra à mostra
        pe = N.conta("MULTIPLY", N.faixa(velho.altura(N), .1, .95, .85, 0.), N.faixa(velho.ruido(N, 2.6), .32, .58))
        c = N.mistura(pe, c, (.17, .15, .080))
        velho.fechar(N, c, .92, N.conta("SUBTRACT", N.conta("MULTIPLY", velho.ruido(N, 9., 5.), .6), N.conta("MULTIPLY", t.outputs[1], .5)), .5, sombra=.7)
    for n, sujo, k in (("relevo_hosp_pano", (.52, .43, .28), .35), ("relevo_hosp_lona", (.38, .30, .18), .55), ("relevo_hosp_lencol", (.62, .57, .46), .3)):
        N = velho.novo(n)
        if N:
            a = COR[n]
            c = N.mistura(N.faixa(velho.ruido(N, 1.8, 5.), .36, .64), esc(a, .84), esc(a, 1.06))
            c = N.mistura(N.faixa(velho.escorrido(N, 6., .9), .50, .70, 0, k), c, sujo)
            c = N.mistura(N.faixa(velho.ruido(N, 4.5, 6.), .56, .70, 0, k), c, sujo)
            velho.fechar(N, c, .95, velho.ruido(N, 30., 3.), .18, sombra=.62)
    N = velho.novo("hospital_cruz")
    if N:
        a = COR["hospital_cruz"]
        c = N.mistura(N.faixa(velho.ruido(N, 3.5, 5.), .36, .66), esc(a, .75), (.020, .170, .058))
        velho.fechar(N, c, .95, velho.ruido(N, 30., 3.), .15, sombra=.3)


# ------------------------------------------------------------------ panos
def cruz(b=.19):
    """Cruz grega de lado 1, meia largura do braço = b."""
    return [([(-b, -.5), (b, -.5), (b, -b), (.5, -b), (.5, b), (b, b), (b, .5), (-b, .5), (-b, b), (-.5, b), (-.5, -b), (-b, -b)], [])]


def grelha(m, mat, sup, nu, nv, u0=0., u1=1., v0=0., v1=1., vira=False):
    V = [sup(u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    F = [(j * (nu + 1) + i, (j + 1) * (nu + 1) + i, (j + 1) * (nu + 1) + i + 1, j * (nu + 1) + i + 1) for j in range(nv) for i in range(nu)]
    m.faces(mat, V, [f[::-1] for f in F] if vira else F, tom=.5)


def estandarte(m, w, h, fase=0.):
    """Pano claro de cruz verde preso a uma vara por ilhoses, em dois ganchos de ferro; parede em y = 0, vara em z = 0."""
    for s in (-1, 1):
        m.caixa("ferro", (s * w * .36, -.10, -.02), (.035, .24, .045), .006)
        m.bola("hospital_viga", (s * (w / 2 + .12), -.19, 0), .05, 8)
    m.viga("hospital_viga", (-w / 2 - .11, -.19, 0), (w / 2 + .11, -.19, 0), .06)

    def sup(u, v, o=0.):
        cai = min(1, v * 3)
        y = .030 * (.3 + .7 * cai) * math.sin(6.28 * (1.9 * u + .2 * v + fase)) + .03 * v * math.sin(3 * v + 5 * fase)
        barra = 1 + .045 * math.sin(6.28 * (1.4 * u + fase)) * v
        return ((u - .5) * w * (1 - .04 * math.sin(math.pi * v)), -.215 - y - o, -.02 - h * v * barra - .02 * math.sin(5 * math.pi * u) ** 2 * (1 - cai))
    grelha(m, "relevo_hosp_pano", sup, 28, 28)
    b = .055 / w
    for u0, u1 in ((.02, .02 + b), (.98 - b, .98)):
        grelha(m, "hospital_cruz", lambda u, v: sup(u, v, .006), 2, 28, u0, u1)
    grelha(m, "hospital_cruz", lambda u, v: sup(u, v, .006), 28, 2, .02, .98, .94, .98)
    V, F = recorte(cruz(), w * .74, lambda x, z: sup(x / w + .5, (h * .47 - z) / h, .010))
    m.faces("hospital_cruz", V, F, tom=.5)


def tenda(m, w=1.5, d=2.0, h=1.5, hp=.55, simbolo=.8, lado=-1):
    """Tenda de enfermaria: lona cedida entre os esteios, estais, paredes com barra suja e catre; boca em -Y, cruz na água `lado`."""
    b = w / 2 + .10

    def agua(s, u, v, o=0.):             # u = da cumeeira ao beiral, v = ao longo de Y
        z = h - .055 * math.sin(math.pi * v) * (1 - .5 * u) - (h - hp) * u - .085 * math.sin(math.pi * u) - .035 * u * math.sin(3 * math.pi * v) ** 2
        k = math.hypot(h - hp, b)
        return (s * (b * u + o * (h - hp) / k), -d / 2 - .07 + v * (d + .14), z + o * b / k)
    for s in (-1, 1):
        grelha(m, "relevo_hosp_lona", lambda u, v: agua(s, u, v), 12, 24, vira=s > 0)
        grelha(m, "hospital_avesso", lambda u, v: agua(s, u, v, -.02), 6, 8)
        for v in (.15, .85):                                                     # costuras
            for i in range(5):
                m.viga("hospital_manta", agua(s, i / 5, v, .004), agua(s, (i + 1) / 5, v, .004), .016)
        grelha(m, "relevo_hosp_lona", lambda u, v: (s * (b + .012 + .015 * math.sin(20 * v)), -d / 2 - .07 + v * (d + .14), agua(s, 1, v)[2] - .15 * u * (1 + .15 * math.sin(40 * v))), 2, 40)
        grelha(m, "relevo_hosp_lona", lambda u, v: (s * (w / 2 - .02 + .025 * math.sin(16 * v) * u * u), -d / 2 + v * d, hp * (1 - u) + .01), 3, 24)
        for y in (-d / 2, 0, d / 2):                                             # estais e estacas
            y2 = y * 1.10
            m.viga("hospital_vara", (s * b, y, hp + .01), (s * (b + .30), y2, .05), .022)
            m.viga("hospital_viga", (s * (b + .33), y2, .12), (s * (b + .27), y2, -.02), .045)
    m.prisma("relevo_hosp_lona", [(-w / 2, 0), (w / 2, 0), (w / 2, hp), (0, h - .06), (-w / 2, hp)], d / 2 - .04, d / 2, .5)
    m.caixa("escuro", (0, .12, 0), (w - .08, d - .34, .03), .01)
    m.prisma("escuro", [(-w * .36, 0), (w * .36, 0), (w * .38, hp), (0, h - .16), (-w * .38, hp)], .1, .14, .5)
    for y in (-d / 2 - .03, d / 2 + .02):
        m.viga("hospital_viga", (0, y, 0), (0, y, h + .12), .065)
    for s in (-1, 1):                                                            # abas da boca, presas dos lados
        m.prisma("relevo_hosp_lona", [(s * w / 2, 0), (s * w / 2, hp), (0, h - .05), (s * w * .20, hp * .75), (s * w * .33, 0)][::s], -d / 2 - .02, -d / 2 + .02, .85)
    with m.em(0, -d * .27, 0):
        catre(m)
    if simbolo:
        L = math.hypot(b, h - hp)
        V, F = recorte(cruz(), simbolo, lambda x, z: agua(lado, .47 - z / L, .5 + x / d, .012))
        m.faces("hospital_cruz", V, F, tom=.5)


def catre(m):
    """Cama baixa de madeira com lençol, manta e travesseiro."""
    for x in (-.2, .2):
        for y in (-.42, .42):
            m.caixa("hospital_viga", (x, y, 0), (.06, .06, .26), .01)
    m.caixa("hospital_vara", (0, 0, .17), (.48, .96, .06), .015)
    m.caixa("relevo_hosp_lencol", (0, 0, .23), (.45, .92, .08), .035)
    m.caixa("hospital_verde", (0, -.16, .27), (.475, .52, .055), .02)
    m.caixa("relevo_hosp_lencol", (0, .34, .29), (.34, .19, .07), .03)


def varal(m, x0, x1, y, alt=1.25, n=3, hs=.86):
    """Lençóis e faixas numa corda entre dois paus escorados; pano de frente para -Y."""
    for x, s in ((x0, -1), (x1, 1)):
        m.viga("hospital_viga", (x, y, -.02), (x + s * .03, y, alt + .06), .07)
        m.viga("hospital_viga", (x + s * .25, y, 0), (x + s * .02, y, alt * .62), .045)
    corda = lambda x: alt - .10 * math.sin(math.pi * (x - x0) / (x1 - x0))
    for i in range(8):
        a, b = x0 + (x1 - x0) * i / 8, x0 + (x1 - x0) * (i + 1) / 8
        m.viga("hospital_vara", (a, y, corda(a)), (b, y, corda(b)), .022)
    x, p = x0 + .10, (x1 - x0 - .16) / n
    for i in range(n):
        w, h, f = p * m.r.uniform(.80, .92), hs * (1 if i != 1 else .72), m.r.uniform(0, 6)
        grelha(m, "relevo_hosp_lencol", lambda u, v: (x + u * w, y - .015 - .05 * v * math.sin(9 * u + f) - .05 * v, corda(x + u * w) + .012 - h * v * (1 + .03 * math.sin(7 * u + f))), 14, 12)
        for u in (.06, .94):
            m.caixa("hospital_viga", (x + u * w, y - .03, corda(x + u * w) - .05), (.03, .05, .10), .005)
        x += p


def ervas(m, x, y, w=1.1, d=.62, rot=0):
    """Canteiro de ervas em caixa de tábuas, em fileiras; uma delas em flor."""
    with m.em(x, y, 0, rot):
        m.caixa("horta", (0, 0, 0), (w - .06, d - .06, .15), .03)
        for s in (-1, 1):
            m.caixa("hospital_vara", (0, s * d / 2, 0), (w + .06, .055, .19), .012)
            m.caixa("hospital_vara", (s * w / 2, 0, 0), (.055, d, .18), .012)
        n = max(3, round(w / .24))
        for j in (0, 1):
            for i in range(n):
                px, py, a = -w / 2 + (i + .5) * w / n, (j - .5) * d * .48, m.r.uniform(.85, 1.15)
                m.folhas((px, py, .23), (.10 * a, .10 * a, .10 * a), 16, .12, "hospital_erva" if j == 0 else "folha")
                if j:
                    for _ in range(5):
                        q, r = m.r.uniform(-.08, .08), m.r.uniform(-.07, .07)
                        m.viga("hospital_lavanda", (px + q, py + r, .28), (px + 1.4 * q, py + r, .44), .032)


# ------------------------------------------------------------------ casa
def empena(m, W, rh, larg=.17):
    """Empena de tábuas escuras em pé, com cruzeta; frente em y = 0, base em z = 0."""
    n = max(6, round(W / larg))
    alt = lambda x: rh * (1 - abs(x) / (W / 2))
    for i in range(n):
        a, b = -W / 2 + W * i / n + .008, -W / 2 + W * (i + 1) / n - .008
        P = [(a, -.03), (b, -.03), (b, max(0, alt(b)))] + ([(0, rh)] if a < 0 < b else []) + [(a, max(0, alt(a)))]
        m.prisma("hospital_tabua", P, -.045 - m.r.uniform(0, .018), .02)
    m.caixa("hospital_viga", (0, -.05, -.09), (W + .08, .14, .13), .02)


def ala(m, W, D, H, rh, quais=((-1, -1), (1, -1), (1, 1)), o=.2, g=.2):
    """Ala de pedra caiada, cumeeira em Y, empena de tábuas para -Y."""
    m.caixa("pedra_escura", (0, 0, 0), (W + .16, D + .16, .24), .05)
    with m.em(rot=-90):
        m.casa(D, W, H, rh, "hospital_cal", "hospital_telha", o, g, tw=.155, th=.195, esp=.036, viga="hospital_viga", cume="hospital_cume")
    cunhais(m, W, D, .24, H - .30, quais)
    with m.em(0, -D / 2, H):
        empena(m, W, rh)


def ala_x(m, W, D, H, rh, quais=((1, -1), (1, 1))):
    """Ala com cumeeira em X e empena de tábuas para +X."""
    m.caixa("pedra_escura", (0, 0, 0), (W + .16, D + .16, .24), .05)
    m.casa(W, D, H, rh, "hospital_cal", "hospital_telha", .2, .2, tw=.155, th=.195, esp=.036, viga="hospital_viga", cume="hospital_cume")
    cunhais(m, W, D, .24, H - .30, quais)
    with m.em(W / 2, 0, H, 90):
        empena(m, D, rh)


def janela(m, w=.32, h=.5):
    m.janela_q(w, h, veneziana="hospital_verde")
    m.caixa("bloco", (0, -.03, h + .04), (w + .46, .12, .10), .02)
    m.caixa("bloco", (0, -.06, -.12), (w + .26, .18, .07), .02)


def chamine(m, x, y, z0, z1, s=.42):
    m.caixa("hospital_cal", (x, y, z0), (s, s, z1 - z0), .03)
    m.caixa("bloco", (x, y, z1 - .02), (s + .12, s + .12, .09), .03)
    m.cil("hospital_cume", (x, y, z1 + .06), .10, .08, .20, 10)


def alpendre(m, w, prof, h0=1.10, h1=1.50):
    """Meia-água de telha sobre esteios, encostada na parede em y = 0, para -Y, com catres à sombra."""
    n = max(2, round(w / .8))
    for i in range(n + 1):
        x = -w / 2 + .06 + (w - .12) * i / n
        m.caixa("bloco_escuro", (x, -prof + .06, 0), (.18, .18, .12), .03)
        m.viga("hospital_viga", (x, -prof + .06, .1), (x, -prof + .06, h0), .095)
        m.viga("hospital_viga", (x, -prof, h0 + .01), (x, .02, h1 - .04), .07)
    m.caixa("hospital_viga", (0, -prof + .06, h0 - .04), (w + .06, .10, .10), .012)
    m.telhas("hospital_telha", (-w / 2 - .08, -prof - .12, h0 + .03), (w / 2 + .08, -prof - .12, h0 + .03), (w / 2 + .08, .02, h1 + .03), (-w / 2 - .08, .02, h1 + .03), .155, .195, .036, "hospital_viga", .02)


def sineira(m, z, s=.62):
    """Sineira de madeira na cumeeira, com sino pequeno e telhado de quatro águas."""
    m.caixa("hospital_tabua", (0, 0, z - .35), (s, s, .62), .02)
    m.caixa("hospital_viga", (0, 0, z + .24), (s + .12, s + .12, .08), .02)
    for a in (-1, 1):
        for b in (-1, 1):
            m.caixa("hospital_viga", (a * (s / 2 - .05), b * (s / 2 - .05), z + .30), (.09, .09, .58), .012)
    m.cil("hospital_bronze", (0, 0, z + .42), .17, .09, .26, 14)
    m.bola("hospital_bronze", (0, 0, z + .68), .09, 10)
    q, t = s / 2 + .16, z + .86
    P = [(-q, -q, t), (q, -q, t), (q, q, t), (-q, q, t)]
    for i in range(4):
        m.telhas("hospital_telha", P[i], P[(i + 1) % 4], (0, 0, t + .62), (0, 0, t + .62), .14, .16, .03, "hospital_viga", .01)
        m.viga("hospital_cume", P[i], (0, 0, t + .64), .06)
    m.viga("ferro", (0, 0, t + .58), (0, 0, t + .84), .035)


def lote(m, vao):
    m.caixa("terra_lote", (0, 0, -.02), (5.6, 5.6, .06), .02)
    m.meio_fio(5.6, vao=vao)


def hospital_1():
    """Enfermaria de um cômodo, de pedra caiada e telha, com estandarte de cruz verde na empena, tenda de lona, ervas e varal."""
    m = Malha(71)
    tinta()
    lote(m, (-1.7, -.5))
    W, D, H, rh, x0, y0 = 2.35, 2.9, 1.40, 1.55, -1.05, .45
    with m.em(x0, y0):
        ala(m, W, D, H, rh)
        chamine(m, .55, .85, 1.9, 3.15)
        with m.em(0, -D / 2):
            with m.em(0, -.02, .08):
                m.porta(.60, .92)
            m.degraus(1.0, 1, .22, .08)
            with m.em(0, -.05, H + .96):
                estandarte(m, 1.12, 1.26, .1)
        with m.em(W / 2, 0, .55, 90):
            for x in (-.72, .55):
                with m.em(x):
                    janela(m)
    lajes(m, x0 - .5, x0 + .5, -2.75, -1.1)
    with m.em(1.35, -1.15, 0, 90):
        tenda(m, 1.5, 2.0, 1.50, .55, .92)
    varal(m, .75, 2.55, 1.05, 1.30)
    ervas(m, -2.25, -1.85, .62, 1.1)
    ervas(m, 1.7, 2.1, 1.3, .6)
    m.barril(.42, .15)
    m.arbusto(2.45, -2.45, .20)
    capim(m, 5.4, 170, lambda x, y: x < .3 and y > -1.2 or abs(x - x0) < .6 and y < 0 or .3 < x < 2.4 and -2 < y < -.2)
    return m


def hospital_2():
    """Hospital de pedra caiada em L, com estandarte de cruz verde na empena, duas tendas de lona, ervas e varal no pátio."""
    m = Malha(73)
    tinta()
    lote(m, (-1.8, -.6))
    with m.em(1.0, 1.65):
        ala_x(m, 3.1, 1.85, 1.75, 1.35)
        chamine(m, .60, .35, 2.5, 3.75)
        with m.em(0, -.925, .68):
            for x in (-.20, .85):
                with m.em(x):
                    janela(m)
        with m.em(1.55, 0, .68, 90):
            for x in (-.45, .45):
                with m.em(x):
                    janela(m, .28)
    W, D, H, rh, x0, y0 = 2.45, 3.5, 2.10, 1.65, -1.2, .10
    with m.em(x0, y0):
        ala(m, W, D, H, rh)
        with m.em(0, -D / 2):
            with m.em(0, -.02, .16):
                m.porta(.66, 1.08)
            m.degraus(1.1, 2, .18, .08)
            with m.em(0, -.05, H + 1.02):
                estandarte(m, 1.30, 1.62, .1)
        with m.em(W / 2, 0, .85, 90):
            for x in (-1.15, -.10):
                with m.em(x):
                    janela(m, .32, .56)
    lajes(m, x0 - .5, x0 + .5, -2.75, -1.9)
    with m.em(1.20, -1.90, 0, 90):
        tenda(m, 1.35, 2.0, 1.45, .55, .88)
    with m.em(1.85, -.45, 0, 90):
        tenda(m, 1.15, 1.35, 1.35, .52, .72)
    varal(m, .40, 2.65, .48, 1.30, 3, .8)
    ervas(m, -2.5, -2.05, .5, .95)
    m.barril(.30, -.55)
    m.arbusto(2.55, 2.55, .2)
    capim(m, 5.4, 130, lambda x, y: x < .3 and y > -2.0 or y > .6 or abs(x - x0) < .6 or .1 < x < 2.5 and y < .4)
    return m


def hospital_3():
    """Hospital de pedra caiada de dois andares em U, com sineira, estandarte de cruz verde na empena, alpendre de catres e duas tendas."""
    m = Malha(75)
    tinta()
    lote(m, (-1.9, -.7))
    with m.em(.95, 1.65):
        ala_x(m, 3.3, 1.95, 2.75, 1.35)
        chamine(m, .95, .40, 3.5, 4.75)
        m.caixa("bloco", (0, 0, 1.62), (3.38, 2.03, .10), .025)
        with m.em(1.65, 0, 0, 90):
            for x in (-.47, .47):
                for z in (.62, 2.02):
                    with m.em(x, 0, z):
                        janela(m, .28)
        with m.em(0, -.975, 2.02):
            for x in (-.35, .45, 1.2):
                with m.em(x):
                    janela(m, .28)
        with m.em(.42, -.975):
            alpendre(m, 2.35, .95, 1.12, 1.52)
            for x in (-.72, 0, .72):
                with m.em(x, -.52):
                    catre(m)
    W, D, H, rh, x0, y0 = 2.5, 3.5, 2.85, 1.62, -1.3, .05
    with m.em(x0, y0):
        ala(m, W, D, H, rh)
        m.caixa("bloco", (0, 0, 1.62), (W + .08, D + .08, .10), .025)
        with m.em(0, .55):
            sineira(m, H + rh - .16, .58)
        with m.em(0, -D / 2):
            with m.em(0, -.02, .16):
                m.porta(.70, 1.12)
            m.degraus(1.2, 2, .18, .08)
            with m.em(0, -.05, H + .84):
                estandarte(m, 1.38, 1.80, .1)
            for s in (-1, 1):
                with m.em(s * .86, 0, .62):
                    m.janela_q(.18, .44, veneziana="hospital_verde")
        with m.em(W / 2, 0, 0, 90):
            for x in (-1.2, -.25):
                for z in (.62, 2.05):
                    with m.em(x, 0, z):
                        janela(m, .32, .54)
    lajes(m, x0 - .5, x0 + .5, -2.75, -1.95)
    with m.em(1.25, -1.95, 0, 90):
        tenda(m, 1.35, 2.05, 1.45, .55, .90)
    with m.em(1.95, -.60, 0, 90):
        tenda(m, 1.10, 1.30, 1.30, .52, .70)
    ervas(m, -2.55, -2.1, .5, .95)
    m.barril(.32, -.75)
    m.barril(.30, -.38)
    capim(m, 5.4, 110, lambda x, y: x < .2 and y > -2.0 or y > -.2 or abs(x - x0) < .6 or .1 < x < 2.5)
    return m


PREDIOS = {"hospital-level-1": hospital_1, "hospital-level-2": hospital_2, "hospital-level-3": hospital_3}
ESCALA = {n: 1.05 for n in PREDIOS}
