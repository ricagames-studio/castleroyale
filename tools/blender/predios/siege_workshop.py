"""Oficina de cerco: telheiro de carpintaria pesada com forja e, no pátio, a máquina em montagem: manganela no nível 1, trabucos nos outros."""
import math

from mathutils import Matrix, Vector

from castelo import Malha, capim
from predios import barracks as velho
from predios.archery_range import armacao, duas_aguas, escada, terra_velha
from predios.lumber_mill import parede, tabua_velha
from predios.quarry import pedregulho

COR = {
    "siege_lona": (.70, .53, .31),
    "siege_lona_costura": (.36, .235, .115),
    "siege_lona_avesso": (.22, .145, .075),
    "siege_viga": (.15, .066, .028),
    "siege_braco": (.50, .275, .115),
    "siege_corda": (.66, .50, .29),
    "siege_ferro": (.085, .085, .095),
    "siege_pedra": (.60, .585, .55),
    "siege_areia": (.36, .245, .125),
    "cerco_telha": (.24, .115, .065),
    "cerco_cume": (.17, .080, .048),
    "cerco_viga": (.130, .072, .038),
    "cerco_tabua": (.20, .125, .070),
    "cerco_nova": (.68, .46, .235),
    "cerco_braco": (.76, .54, .29),
    "cerco_corda": (.60, .46, .27),
    "cerco_ferro": (.085, .082, .085),
    "cerco_couro": (.20, .090, .042),
    "cerco_pedra": (.50, .47, .41),
    "cerco_tijolo": (.36, .31, .245),
    "cerco_brasa": (1., .28, .04),
    "cerco_carvao": (.020, .018, .017),
    "cerco_chao": (.29, .195, .110),
    "cerco_vao": (.016, .011, .008),
}
TIPO = {"siege_lona": "reboco", "siege_viga": "madeira", "siege_braco": "madeira", "siege_pedra": "bloco", "siege_areia": "terra",
        "cerco_telha": "telha", "cerco_viga": "madeira", "cerco_tabua": "madeira", "cerco_nova": "madeira", "cerco_braco": "madeira",
        "cerco_pedra": "bloco", "cerco_tijolo": "bloco", "cerco_chao": "terra"}
VC, F = "cerco_viga", "cerco_ferro"
V = "siege_viga"          # cores siege_*, deitado, roda, catapulta e pontas: só para tecnologias.py e historia.py


def tinta():
    velho.envelhecer()
    velho.telha_velha("cerco_telha", ((.075, .040, .027), (.175, .078, .045), (.270, .125, .070), (.150, .100, .072), (.370, .215, .130)), .95, (.33, .28, .19))
    velho.madeira_velha("cerco_cume", COR["cerco_cume"], (.24, .19, .14))
    velho.madeira_velha(VC, COR[VC], (.18, .15, .115))
    tabua_velha("cerco_tabua", ((.085, .050, .028), (.155, .095, .052), (.230, .150, .088), (.190, .150, .108), (.310, .210, .125)), .25)
    tabua_velha("cerco_nova", ((.46, .285, .135), (.62, .41, .205), (.74, .52, .275), (.84, .62, .36)), 0., .3, False)
    tabua_velha("cerco_braco", ((.50, .32, .155), (.72, .50, .265), (.84, .62, .36)), 0., .45, False)
    velho.madeira_velha("cerco_corda", COR["cerco_corda"], (.48, .39, .26))
    velho.pano_velho("cerco_couro", COR["cerco_couro"])
    velho.metal_velho(F, COR[F], (.150, .070, .035), .45, .5)
    velho.metal_velho("ferro", (.060, .057, .056), (.110, .055, .030), .4, .6)
    velho.bloco_velho("cerco_pedra", COR["cerco_pedra"])
    velho.pedra_velha("cerco_tijolo", (.42, .36, .285), (.27, .225, .175), (.075, .060, .046), .30, .15)
    terra_velha("cerco_chao", COR["cerco_chao"], (.165, .115, .068))
    N = velho.novo("cerco_brasa")
    if N:
        r = velho.ruido(N, 14., 4.)
        c = N.mistura(N.faixa(r, .38, .62), (.35, .025, .004), (1., .36, .06))
        N.n("OutputMaterial", i0=N.n("Emission", Color=c, Strength=N.faixa(r, .36, .62, .6, 5.5)).outputs[0])


# ------------------------------------------------------------------ peças
def rolico(m, mat, a, b, r1, r2=None, n=14, tom=.5):
    """Cilindro entre dois pontos, com tampa nas duas pontas."""
    a, b, r2 = Vector(a), Vector(b), r1 if r2 is None else r2
    antes = m.M
    for p, q, ra, rb in ((a, b, r1, r2), (b, a, r2, r1)):
        m.M = antes @ Matrix.Translation(p) @ (q - p).to_track_quat("Z", "Y").to_matrix().to_4x4()
        m.cil(mat, (0, 0, 0), ra, rb, (q - p).length, n, tom=tom)
    m.M = antes


def corda(m, a, b, e=.045, queda=0., n=1):
    a, b = Vector(a), Vector(b)
    P = [a.lerp(b, i / n) - Vector((0, 0, queda * math.sin(math.pi * i / n))) for i in range(n + 1)]
    for p, q in zip(P, P[1:]):
        rolico(m, "cerco_corda", p, q, e / 2, n=7)


def roda_macica(m, x, y, z, r, e=.13, lado=-1):
    """Roda maciça de três pranchas, travessas, aro e cubo de ferro, no plano XZ; lado = face de fora."""
    rolico(m, F, (x, y - e / 2, z), (x, y + e / 2, z), r, n=26)
    ye = y + lado * (e / 2 + .012)
    n = 26
    for i, (a, b) in enumerate(((-1, -.34), (-.33, .33), (.34, 1))):
        k = 9
        X = [a + (b - a) * j / k for j in range(k + 1)]
        P = [(x + r * .90 * u, z - r * .90 * math.sqrt(max(0, 1 - u * u))) for u in X] + [(x + r * .90 * u, z + r * .90 * math.sqrt(max(0, 1 - u * u))) for u in reversed(X)]
        m.prisma("cerco_nova", P, min(y, ye), max(y, ye), tom=(.1, .5, .3)[i])
    for q in (-.42, .42):
        m.viga(VC, (x - r * .72, ye + lado * .02, z + q * r), (x + r * .72, ye + lado * .02, z + q * r), .055)
    rolico(m, F, (x, y, z), (x, ye + lado * .10, z), r * .20, n=12)


def pedra(m, x, y, z, r):
    pedregulho(m, x, y, z, r, "cerco_pedra", m.r.uniform(.78, .95))


def municao(m, x, y, r=.21, rot=0):
    """Pedras brutas empilhadas entre dormentes."""
    with m.em(x, y, 0, rot):
        for q in (-1, 1):
            m.viga(VC, (-2.3 * r, q * 2.35 * r, .06), (2.3 * r, q * 2.35 * r, .06), .12)
        for c, n, z in ((0, 3, 0), (1, 2, 1.25), (2, 1, 2.45)):
            for i in range(n):
                for j in range(n):
                    pedra(m, ((2 * i - n + 1) + m.r.uniform(-.12, .12)) * r * .88, ((2 * j - n + 1) + m.r.uniform(-.12, .12)) * r * .88, z * r * .92, r * m.r.uniform(.92, 1.10))


def vigas(m, x, y, rot, L, base=3, fiadas=2, e=.19):
    """Vigas recém-serradas empilhadas sobre dormentes."""
    R = m.r
    with m.em(x, y, 0, rot):
        for q in (-.34, .34):
            m.viga(VC, (q * L, -base * e * .62, .05), (q * L, base * e * .62, .05), .10)
        for k in range(fiadas):
            for i in range(base - k):
                yy = (i - (base - k - 1) / 2) * e * 1.12
                c = L * R.uniform(.88, 1.05) / 2
                m.viga("cerco_nova", (-c, yy, .10 + e * (k + .5)), (c + R.uniform(-.08, .08), yy + R.uniform(-.02, .02), .10 + e * (k + .5)), e, R.random())


def bancada(m, x, y, z=0, rot=0, w=1.25):
    """Mesa de carpinteiro com viga presa, serrote e maço."""
    with m.em(x, y, z, rot):
        for a in (-1, 1):
            for b in (-1, 1):
                m.viga(VC, (a * (w / 2 - .08), b * .20, 0), (a * (w / 2 - .13), b * .15, .54), .09)
        for q in (-.15, .15):
            m.viga("cerco_nova", (-w / 2, q, .58), (w / 2, q, .58), .11)
            m.prisma("cerco_nova", [(-w / 2, .56), (w / 2, .56), (w / 2, .63), (-w / 2, .63)], q - .145, q + .145)
        m.viga("cerco_braco", (-w * .42, .10, .70), (w * .46, .06, .70), .13)
        m.viga(VC, (.05, -.16, .66), (.34, -.20, .66), .035)
        rolico(m, "cerco_tabua", (.38, -.27, .68), (.38, -.12, .68), .055, n=10)
        m.prisma(F, [(-.45, .60), (-.05, .60), (-.05, .67), (-.45, .635)], -.21, -.20)


def forja(m, x, y, h, rot=0, w=.95, d=.72):
    """Forja de alvenaria: braseiro aceso à frente (-Y), coifa e chaminé até h."""
    with m.em(x, y, 0, rot):
        m.caixa("cerco_tijolo", (0, 0, 0), (w, d, .58), .03)
        m.caixa("bloco_escuro", (0, -.02, .56), (w + .08, d + .10, .08), .025)
        m.caixa("cerco_carvao", (0, -.08, .62), (w * .66, d * .62, .05), .02)
        for _ in range(26):
            q = m.r.uniform(.035, .075)
            m.bola("cerco_brasa" if m.r.random() < .7 else "cerco_carvao", (m.r.uniform(-.24, .24), -.10 + m.r.uniform(-.16, .14), .67 + m.r.uniform(0, .04)), (q, q, q * .8), 6)
        for s in (-1, 1):
            m.caixa("cerco_tijolo", (s * (w / 2 - .09), d * .16, .62), (.17, d * .66, .52), .02)
        m.caixa("cerco_tijolo", (0, d / 2 - .09, .62), (w, .18, .55), .02)
        A, B = [(-w / 2, -d * .20), (w / 2, -d * .20), (w / 2, d / 2), (-w / 2, d / 2)], [(-.19, -.04 + d * .10), (.19, -.04 + d * .10), (.19, d / 2 - .01), (-.19, d / 2 - .01)]
        P = [(*p, 1.12) for p in A] + [(*p, 1.62) for p in B]
        m.faces("cerco_tijolo", P, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)])
        m.viga(VC, (-w / 2 - .04, -d * .20, 1.12), (w / 2 + .04, -d * .20, 1.12), .11)
        cy = (B[0][1] + B[2][1]) / 2
        m.caixa("cerco_tijolo", (0, cy, 1.55), (.38, .38, h - 1.55), .02)
        m.caixa("bloco_escuro", (0, cy, h - .02), (.50, .50, .10), .03)
        for s in (-1, 1):
            m.caixa("bloco_escuro", (s * .15, cy, h + .08), (.09, .40, .15), .02)
        m.caixa("cerco_tabua", (0, cy, h + .22), (.52, .52, .05), .015)


def bigorna(m, x, y, rot=0):
    with m.em(x, y, 0, rot):
        m.cil(VC, (0, 0, 0), .17, .15, .36, 11)
        m.caixa(F, (0, 0, .35), (.22, .13, .08), .02)
        m.caixa(F, (0, 0, .42), (.12, .09, .07), .01)
        m.caixa(F, (.02, 0, .48), (.36, .15, .10), .02)
        rolico(m, F, (-.16, 0, .53), (-.36, 0, .55), .055, .012, 9)


# ------------------------------------------------------------------ máquinas
def manganela(m, L=2.7, larg=1.05, H=1.55, ang=50):
    """Manganela de torção ao longo de X: chassi com rodas, feixe de corda torcida, braço com concha e travessa acolchoada."""
    z, x0, x1 = .46, -L / 2, L / 2
    for s in (-1, 1):
        y = s * larg / 2
        m.viga("cerco_nova", (x0, y, z), (x1, y, z), .22, .5)
        for x in (x0 + .38, x1 - .38):
            roda_macica(m, x, y + s * .24, .36, .36, lado=s)
        m.viga("cerco_nova", (.38, y, z), (.38, y, z + H), .20, .7)
        m.viga(VC, (1.16, y, z + .08), (.42, y, z + H * .84), .15)
        m.viga(VC, (-.34, y, z + .08), (.34, y, z + H * .56), .13)
        for x in (x0 + .12, .38, x1 - .12):
            m.caixa(F, (x, y, z - .13), (.13, .25, .26), .015)
        rolico(m, F, (-.18, y + s * .10, z + .02), (-.18, y + s * .18, z + .02), .21, n=16)
        m.viga("cerco_nova", (-.18, y + s * .20, z - .24), (-.18, y + s * .20, z + .28), .07)
    for x in (x0 + .12, x1 - .12, .75):
        m.viga(VC, (x, -larg / 2, z), (x, larg / 2, z), .17)
    m.viga("cerco_nova", (.38, -larg / 2 - .14, z + H), (.38, larg / 2 + .14, z + H), .21, .6)
    rolico(m, "cerco_couro", (.22, -.27, z + H - .02), (.22, .27, z + H - .02), .15)       # almofada
    for q in (-.18, 0, .18):
        rolico(m, "cerco_corda", (.22, q - .025, z + H - .02), (.22, q + .025, z + H - .02), .162)
    for i in range(9):                                    # feixe torcido
        a = 2 * math.pi * i / 9
        for s in (-1, 1):
            corda(m, (-.18 + .11 * math.cos(a), s * larg / 2, z + .02 + .11 * math.sin(a)), (-.18 + .05 * math.cos(a + 1.6), s * .08, z + .02 + .05 * math.sin(a + 1.6)), .07)
    a = math.radians(ang)
    d, o = Vector((-math.cos(a), 0, math.sin(a))), Vector((-.18, 0, z - .02))
    A = 2.35
    m.viga("cerco_braco", o - d * .12, o + d * A * .6, .19, .7)
    m.viga("cerco_braco", o + d * A * .5, o + d * A, .15, .7)
    for t in (.42, .56, .60, .64):
        m.viga("cerco_corda" if t > .5 else F, o + d * A * t, o + d * (A * t + .06), .215)
    c, n = o + d * (A + .16), Vector((math.sin(a), 0, math.cos(a)))
    antes = m.M                                           # concha de tábua com beiço claro
    m.M = antes @ Matrix.Translation(c) @ (n + Vector((0, 0, .9))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    m.cil(VC, (0, 0, -.12), .13, .27, .16, 14, False)
    m.cil(VC, (0, 0, -.12), .13, .13, .01, 14)
    m.cil("cerco_nova", (0, 0, -.01), .27, .315, .08, 14, tom=.8)
    m.cil("cerco_vao", (0, 0, .06), .235, .235, .015, 14)
    pedregulho(m, 0, 0, .04, .20, "cerco_pedra", .85)
    m.M = antes
    xg = x0 + .32                                         # sarilho
    for s in (-1, 1):
        m.viga(VC, (xg, s * .40, z), (xg, s * .40, z + .40), .13)
        for k in range(2):
            u = Vector((math.cos(.6 + k * 1.57), 0, math.sin(.6 + k * 1.57))) * .28
            p = Vector((xg, s * (larg / 2 + .02), z + .34))
            m.viga("cerco_nova", p - u, p + u, .045)
    rolico(m, VC, (xg, -larg / 2 - .06, z + .34), (xg, larg / 2 + .06, z + .34), .075)
    rolico(m, "cerco_corda", (xg, -.16, z + .34), (xg, .16, z + .34), .115)
    corda(m, (xg, 0, z + .44), o + d * A * .62, .05)


def trabuco(m, H=2.5, longo=3.1, curto=.95, ang=48, larg=1.0, base=(-2.0, 1.55), caixa=.85, funda=1.25):
    """Trabuco ao longo de X: soleiras, dois cavaletes altos com escoras, braço que afina, contrapeso de pedras e funda de couro."""
    x0, x1 = base
    zb, e = .17, .15 + .025 * H
    a = math.radians(ang)
    d, o = Vector((-math.cos(a), 0, math.sin(a))), Vector((0, 0, H))
    abre = H * .44
    for s in (-1, 1):
        y = s * larg / 2
        m.viga("cerco_nova", (x0, y, zb), (x1, y, zb), e * 1.15, .35)
        for q in (-1, 1):                                 # cavalete em A, com travessa e ferragem
            m.viga("cerco_nova", (q * abre, y, zb + .06), (q * .07, y, H + .16), e, .55 + .2 * q)
            m.caixa(F, (q * abre, y, zb - .02), (e * 1.7, e * 1.45, .22), .02)
        m.viga("cerco_nova", (0, y, zb), (0, y, H - .1), e * .85, .45)
        for t in (.36, .66):
            k = abre * (1 - t) + .13
            m.viga(VC, (-k, y + s * .04, zb + (H - zb) * t), (k, y + s * .04, zb + (H - zb) * t), e * .72)
        m.caixa(F, (0, y, H - .16), (e * 1.9, e * 1.35, .34), .03)
        ye = y + s * H * .23                              # escora lateral
        m.viga(VC, (0, ye, .12), (0, y + s * .02, H * .70), e * .8)
        m.viga(VC, (0, y, zb), (0, ye + s * .10, .11), e * .85)
    for x in (x0 + .10, -abre, 0, abre, x1 - .10):
        m.viga(VC, (x, -larg / 2 - .16, zb + .02), (x, larg / 2 + .16, zb + .02), e)
    rolico(m, F, (0, -larg / 2 - .22, H), (0, larg / 2 + .22, H), .085 + .01 * H)
    # calha do projétil, entre as soleiras
    for q in (-.13, .13):
        m.viga("cerco_tabua", (x0 + .05, q, zb + .10), (-abre * .4, q, zb + .10), .10)
    # braço
    g = .24 + .035 * H
    m.viga("cerco_braco", o - d * (curto + .12), o + d * longo * .38, g, .5)
    m.viga("cerco_braco", o + d * longo * .30, o + d * longo * .72, g * .78, .7)
    m.viga("cerco_braco", o + d * longo * .64, o + d * longo, g * .56, .6)
    for t, mat in ((-curto * .55, F), (longo * .13, F), (longo * .31, F), (longo * .36, "cerco_corda"), (longo * .65, F), (longo * .70, "cerco_corda")):
        m.viga(mat, o + d * t, o + d * (t + .09), (g if t < longo * .5 else g * .8) + .045)
    ponta = o + d * longo
    m.viga(F, ponta - d * .05, ponta + d * .16, .055)
    # funda pendente com a pedra
    b = ponta + Vector((-.06, 0, -funda))
    for s in (-1, 1):
        corda(m, ponta + d * .06, b + Vector((s * .17, s * .05, .12)), .042)
        for q in (-1, 1):
            m.viga("cerco_couro", b + Vector((s * .17, s * .05, .12)), b + Vector((s * .05, q * .10, -.13)), .05)
    m.bola("cerco_couro", (b.x, 0, b.z - .06), (.20, .15, .11), 12)
    pedregulho(m, b.x, 0, b.z - .08, .17, "cerco_pedra", .9)
    # contrapeso articulado
    p = o - d * curto
    rolico(m, F, (p.x, -larg * .36, p.z), (p.x, larg * .36, p.z), .065)
    ly, zt = larg * .66, p.z - .34
    for s in (-1, 1):
        for q in (-1, 1):
            m.viga(F, (p.x, s * ly * .46, p.z), (p.x + q * caixa * .42, s * ly * .47, zt - .06), .065)
    hc = min(caixa * .95, zt - .34)
    with m.em(p.x, 0):
        m.caixa(VC, (0, 0, zt - hc), (caixa - .06, ly - .06, hc - .04), .02)
        n = max(3, round(hc / .20))
        for i in range(n):
            for s in (-1, 1):
                z = zt - hc + hc * (i + .5) / n
                m.prisma(VC, [(-caixa / 2, z - hc / n * .47), (caixa / 2, z - hc / n * .47), (caixa / 2, z + hc / n * .47), (-caixa / 2, z + hc / n * .47)], s * ly / 2 - .03, s * ly / 2 + .03, tom=m.r.uniform(.2, .8))
                with m.em(rot=90):
                    m.prisma(VC, [(-ly / 2, z - hc / n * .47), (ly / 2, z - hc / n * .47), (ly / 2, z + hc / n * .47), (-ly / 2, z + hc / n * .47)], s * caixa / 2 - .03, s * caixa / 2 + .03, tom=m.r.uniform(.2, .8))
        for q in (-1, 1):
            m.caixa(F, (q * caixa * .32, 0, zt - hc - .03), (.08, ly + .10, hc + .05), .01)
        for i in range(3):
            for j in range(2):
                pedra(m, (i - 1) * caixa * .28, (j - .5) * ly * .45, zt - .14, caixa * .20)
    # sarilho na traseira, com cabo que segura o braço
    xg = x0 + .42
    for s in (-1, 1):
        m.viga(VC, (xg, s * larg * .38, zb), (xg, s * larg * .38, zb + .58), .13)
        for k in range(2):
            u = Vector((math.cos(.5 + k * 1.57), 0, math.sin(.5 + k * 1.57))) * .34
            c = Vector((xg, s * (larg / 2 + .12), zb + .50))
            m.viga("cerco_nova", c - u, c + u, .05)
    rolico(m, VC, (xg, -larg / 2 - .16, zb + .50), (xg, larg / 2 + .16, zb + .50), .085)
    rolico(m, "cerco_corda", (xg, -.2, zb + .50), (xg, .2, zb + .50), .135)
    corda(m, (xg, 0, zb + .62), o + d * longo * .52, .05)


# ------------------------------------------------------------------ lote
def chao(m, livre, n=150):
    m.caixa("cerco_chao", (0, 0, -.02), (5.9, 5.9, .05), .02)
    m.meio_fio(5.9)
    R = m.r
    for _ in range(90):                                   # cavacos claros no pátio
        with m.em(R.uniform(-2.3, 2.3), R.uniform(-2.3, .6), .03, R.uniform(0, 360)):
            m.caixa(R.choice(("cerco_nova", "cerco_nova", "cerco_tabua")), (0, 0, 0), (R.uniform(.04, .15), R.uniform(.02, .05), .015), .003)
    capim(m, 5.5, n, lambda x, y: max(abs(x), abs(y)) < 2.35 or livre(x, y))


def telheiro(m, L, D, H, RH, n):
    """Oficina aberta para o pátio (-Y): esteios pesados, fundo e oitões de tábua, telha velha."""
    m.caixa("cerco_tabua", (0, 0, .02), (L, D, .05), .01)
    armacao(m, L, D, 0, H, n, VC, .19)
    with m.em(0, D / 2 - .02):
        parede(m, L, .05, H - .05, "cerco_tabua", .20)
    for s in (-1, 1):
        with m.em(s * (L / 2 + .01), 0, 0, 90 * s):
            parede(m, D, .05, lambda x: H + RH * (1 - abs(x) / (D / 2)) - .03, "cerco_tabua", .18)
            m.viga(VC, (-D / 2, -.07, H - .05), (D / 2, -.07, H - .05), .13)
            for q in (-1, 1):
                m.viga(VC, (q * (D / 2 - .06), -.07, .05), (q * (D / 2 - .06), -.07, H), .13)
    duas_aguas(m, L, D, H, RH, "cerco_telha", "cerco_cume", VC, .30, .22, .18, .24, .07)


def oficina_1():
    """Telheiro baixo de telha velha com forja e bancada, manganela de rodas no pátio, vigas recém-serradas e pedras brutas."""
    m = Malha(301)
    tinta()
    with m.em(.50, 1.60):
        telheiro(m, 2.6, 1.5, 1.35, .72, 2)
        bancada(m, .55, -.25, .06)
    forja(m, 2.17, 1.55, 2.55, 90, .84, .64)
    with m.em(-.50, -1.00, 0, 0, 1.2):
        manganela(m)
    municao(m, 1.55, -2.20, .19, 12)
    vigas(m, 2.40, -.80, 88, 1.6, 3, 2)
    bigorna(m, 2.35, .55, 30)
    chao(m, lambda x, y: x > -.7 and y > .7)
    m.arbusto(-2.5, 2.5, .24)
    return m


def oficina_2():
    """Oficina mais alta e comprida com forja, trabuco de contrapeso no pátio, vigas recém-serradas e pedras brutas."""
    m = Malha(302)
    tinta()
    with m.em(.42, 1.62):
        telheiro(m, 3.1, 1.75, 1.85, 1.0, 3)
        bancada(m, .75, -.30, .06)
    forja(m, 2.33, 1.55, 3.40, 90, .92, .68)
    bigorna(m, 2.40, .45, 30)
    with m.em(-.15, -1.05):
        trabuco(m, 2.35, 3.0, .92, 47, .95, (-2.1, 1.45), .80, 1.15)
    municao(m, 2.15, -1.05, .20, 12)
    vigas(m, -1.35, -2.50, 1, 1.7, 3, 2)
    chao(m, lambda x, y: x > -1. and y > .7, 120)
    return m


def oficina_3():
    """Oficina de dois pavimentos com vão de carga e guincho, forja, e trabuco grande que passa do telhado."""
    m = Malha(303)
    tinta()
    L, D, H, H2, RH = 3.1, 1.85, 1.75, 2.95, 1.10
    with m.em(.40, 1.65):
        telheiro_2(m, L, D, H, H2, RH)
        bancada(m, .75, -.30, .06)
    forja(m, 2.36, 1.60, 4.60, 90, .95, .70)
    bigorna(m, 2.45, .45, 30)
    with m.em(-.10, -1.15):
        trabuco(m, 2.95, 3.75, 1.10, 50, 1.10, (-2.35, 1.75), .98, 1.45)
    municao(m, 2.30, -.75, .20, 12)
    vigas(m, -1.55, -2.55, 1, 1.7, 3, 3)
    chao(m, lambda x, y: x > -1.1 and y > .6, 100)
    return m


def telheiro_2(m, L, D, H, H2, RH):
    """Térreo aberto e andar fechado de tábuas, saliente, com porta de carga e viga de guincho na frente."""
    j = .10
    m.caixa("cerco_tabua", (0, 0, .02), (L, D, .05), .01)
    armacao(m, L, D, 0, H, 3, VC, .20)
    with m.em(0, D / 2 - .02):
        parede(m, L, .05, H - .05, "cerco_tabua", .20)
    for s in (-1, 1):
        with m.em(s * (L / 2 + .01), 0, 0, 90 * s):
            parede(m, D, .05, H, "cerco_tabua", .18)
    m.caixa("cerco_vao", (0, 0, H + .05), (L, D, H2 - H - .05), .01)
    for rot, C, off, k in ((0, L + 2 * j, D / 2 + j, 4), (180, L + 2 * j, D / 2 + j, 4), (90, D + 2 * j, L / 2 + j, 2), (-90, D + 2 * j, L / 2 + j, 2)):
        with m.em(rot=rot):
            for i in range(2 * k + 1):
                m.viga(VC, (-C / 2 + .1 + (C - .2) * i / (2 * k), -off - .06, H + .02), (-C / 2 + .1 + (C - .2) * i / (2 * k), -off + .4, H + .02), .11)
            with m.em(0, -off):
                parede(m, C, H + .06, H2 if rot % 180 == 0 else (lambda x: H2 + RH * (1 - abs(x) / (C / 2)) - .03), "cerco_tabua", .18)
                for z in (H + .12, H2 - .05):
                    m.viga(VC, (-C / 2 - .02, -.06, z), (C / 2 + .02, -.06, z), .13)
                for i in range(k + 1):
                    x = -C / 2 + .07 + (C - .14) * i / k
                    m.viga(VC, (x, -.05, H + .1), (x, -.05, H2), .12)
                if rot == 0:                              # porta de carga com guincho
                    x = -C / 8
                    m.prisma("cerco_vao", [(x - .30, H + .20), (x + .30, H + .20), (x + .30, H2 - .14), (x - .30, H2 - .14)], -.075, -.02)
                    m.viga("cerco_nova", (x, .3, H2 - .02), (x, -.80, H2 + .06), .15)
                    corda(m, (x, -.70, H2), (x, -.70, H + .55), .04)
                    m.viga("cerco_nova", (x - .5, -.70, H + .50), (x + .5, -.70, H + .54), .13)
    duas_aguas(m, L + 2 * j, D + 2 * j, H2, RH, "cerco_telha", "cerco_cume", VC, .28, .20, .18, .24, .08)


# ------------------------------------------------------------------ máquina antiga, da Pesquisa e da história
def deitado(m, mat, a, b, r1, r2=None, n=20, tom=.5):
    """Cilindro entre dois pontos, com tampa nas duas pontas."""
    a, b, r2 = Vector(a), Vector(b), r1 if r2 is None else r2
    antes = m.M
    for p, q, ra, rb in ((a, b, r1, r2), (b, a, r2, r1)):
        m.M = antes @ Matrix.Translation(p) @ (q - p).to_track_quat("Z", "Y").to_matrix().to_4x4()
        m.cil(mat, (0, 0, 0), ra, rb, (q - p).length, n, tom=tom)
    m.M = antes


def roda(m, x, y, z, r, e=.2):
    """Roda maciça de pranchas com aro de ferro e cubo, no plano XZ."""
    deitado(m, "siege_ferro", (x, y - e / 2, z), (x, y + e / 2, z), r, n=28)
    deitado(m, "siege_braco", (x, y - e / 2 - .03, z), (x, y, z), r * .84, n=28, tom=.45)
    for q in (-.3, .3):
        m.caixa(V, (x + q * r, y - e / 2 - .045, z - r * .7), (.05, .03, r * 1.4), .008)
    m.caixa(V, (x, y - e / 2 - .06, z - .07), (r * 1.4, .05, .14), .015)
    deitado(m, "siege_ferro", (x, y - e / 2 - .16, z), (x, y, z), r * .24, n=14)


def catapulta(m, H=3.35, longo=4.3, curto=1.75, ang=42, peso=1.15, base=(-2.45, 2.2), xp=.55, larg=1.5, r=.62):
    """Ao longo de X, disparo para +X: dois cavaletes em A, braço diagonal com colher e pedra em -X, caixa de contrapeso em +X."""
    a = math.radians(ang)
    d, n = Vector((-math.cos(a), 0, math.sin(a))), Vector((math.sin(a), 0, math.cos(a)))
    o = Vector((xp, 0, H))
    x0, x1 = base
    zb = .42
    for s in (-1, 1):                                # chassi, rodas e cavaletes
        y = s * larg / 2
        m.caixa(V, ((x0 + x1) / 2, y, zb), (x1 - x0, .28, .3), .035)
        for x in (x0 + .5, x1 - .5):
            roda(m, x, y + s * .3 if s < 0 else y + .34, .46, .46)
        for q in (-1, 1):
            m.viga(V, (xp + q * 1.12, y, zb + .2), (xp + q * .08, y, H + .22), .24)
            m.caixa("siege_ferro", (xp + q * 1.1, y, zb + .02), (.34, .34, .32), .02)
        zt = zb + (H - zb) * .47
        m.viga("siege_braco", (xp - .66, y - .02, zt), (xp + .66, y - .02, zt), .17)
        m.caixa("siege_ferro", (xp, y, H - .22), (.44, .32, .42), .04)
    for x in (x0 + .12, xp, x1 - .12):
        m.caixa(V, (x, 0, zb + .03), (.24, larg, .22), .03)
    deitado(m, "siege_ferro", (xp, -larg / 2 - .3, H), (xp, larg / 2 + .3, H), .15, n=16)
    # guincho no chassi e corda que segura o braço
    xg = x0 + .5
    for s in (-1, 1):
        m.caixa(V, (xg, s * .5, zb + .28), (.24, .16, .5), .02)
    deitado(m, "siege_braco", (xg, -.62, zb + .62), (xg, .62, zb + .62), .13, n=14)
    deitado(m, "siege_corda", (xg, -.24, zb + .62), (xg, .24, zb + .62), .19, n=16)
    m.viga("siege_corda", (xg, 0, zb + .7), o + d * (longo * .60) - n * .1, .085)
    # braço: viga dupla que afina, com cintas
    m.viga("siege_braco", o - d * (curto + .15), o + d * (longo * .52), .42, .75)
    m.viga("siege_braco", o + d * (longo * .3), o + d * longo, .31, .75)
    for t in (-curto * .5, longo * .16, longo * .32, longo * .48):
        m.viga("siege_ferro" if t < longo * .3 else "siege_corda", o + d * t, o + d * (t + .17), .49)
    # colher: meia esfera funda com a pedra dentro
    n = Vector((-.10, 0, 1)).normalized()            # boca quase para cima: a pedra se apoia no fundo
    c = o + d * (longo + r * 1.12) + n * r * .25
    antes = m.M
    m.M = antes @ Matrix.Translation(c) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4()
    k, R = 6, r * 1.52
    for q in range(k):
        b0, b1 = math.pi / 2 * q / k, math.pi / 2 * (q + 1) / k
        z0, z1 = -R * math.cos(b0), -R * math.cos(b1)
        m.cil(V, (0, 0, z0), max(.02, R * math.sin(b0)), R * math.sin(b1), z1 - z0, 24, False, .75)
    m.cil("escuro", (0, 0, -.1), R - .1, R - .1, .1, 24, True)
    for q in range(24):                              # beiço da colher
        t0, t1 = 2 * math.pi * q / 24, 2 * math.pi * (q + 1) / 24
        m.viga("siege_braco", (R * math.cos(t0), R * math.sin(t0), 0), (R * math.cos(t1), R * math.sin(t1), 0), .17, .9)
    m.M = antes
    m.bola("siege_pedra", c + n * r * .40, r, 40, .8)
    # contrapeso: caixa cintada cheia de pedra, pendurada no braço curto
    p = o - d * curto
    deitado(m, "siege_ferro", (p.x, -larg * .36, p.z), (p.x, larg * .36, p.z), .11, n=12)
    lx, ly, zt = peso, larg * .70, p.z - .52
    for s in (-1, 1):
        for q in (-1, 1):
            m.viga("siege_ferro", (p.x, s * ly * .44, p.z), (p.x + q * lx * .38, s * ly * .47, zt - .1), .1)
    m.caixa(V, (p.x, 0, zt - peso), (lx, ly, peso), .04, .9)
    for q in (-1, 1):
        m.caixa("siege_ferro", (p.x + q * lx * .33, 0, zt - peso - .02), (.13, ly + .07, peso + .04), .015)
    m.caixa("siege_ferro", (p.x, 0, zt - .14), (lx + .08, ly + .08, .13), .015)
    for i in range(7):
        m.bola("siege_pedra", (p.x + m.r.uniform(-.34, .34) * lx, m.r.uniform(-.34, .34) * ly, zt), .22, 9)


def pontas(m, a, b, h=.95, e=.2):
    """Paliçada de toras apontadas de a até b."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    n = round((b - a).length / (e * 1.12))
    for i in range(n + 1):
        p, q = a.lerp(b, i / n), h * m.r.uniform(.92, 1.08)
        m.cil("madeira", (p.x, p.y, 0), e / 2, e / 2, q, 8, tom=m.r.random())
        m.cil("madeira_clara", (p.x, p.y, q), e / 2, .012, e * 1.1, 8, tom=.6)
    s = (b - a).normalized().cross(Vector((0, 0, 1))) * e * .55
    s = s if s.x - s.y > 0 else -s
    m.viga(V, a + s + Vector((0, 0, h * .62)), b + s + Vector((0, 0, h * .62)), .09)


PREDIOS = {"siege_workshop-level-1": oficina_1, "siege_workshop-level-2": oficina_2, "siege_workshop-level-3": oficina_3}
