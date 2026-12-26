"""Os três castelos do Mundo e o kit de obra velha deles.

O seu é azul e termina numa ponta no meio; o de outro governador é vermelho, com uma torre quadrada de topo plano; o de
aliado, em aliado.py, é verde, com duas torres altas e o meio baixo. No telefone cada um tem uns 55 pt de largura: conta
a silhueta, o telhado e a pedra ao sol; ameia e janela são só textura.

mapa.py junta CASTELOS às suas PECAS, e o Atlas e a introdução usam os mesmos modelos. Este arquivo não importa mapa,
que seria um ciclo. As peças saem com os nomes de cor do kit, e vestir troca pelos materiais velhos.
"""
import math

from castelo import COR, TIPO, MalhaGasta, capim, esc

CORES = {                # cor do kit -> material do mapa; a telha e o pano mudam com o dono
    "pedra": ("mapa_pedra", (.80, .70, .54)),
    "pedra_escura": ("mapa_pe", (.36, .315, .25)),
    "bloco": ("mapa_bloco", (.84, .74, .57)),
    "bloco_escuro": ("mapa_rochedo", (.30, .275, .235)),
    "calca": ("mapa_laje", (.36, .315, .245)),
    "madeira": ("mapa_madeira", (.17, .088, .042)),
    "madeira_clara": ("mapa_madeira_clara", (.32, .19, .095)),
    "tabua": ("mapa_porta", (.19, .098, .046)),
    "ferro": ("mapa_chumbo", (.12, .125, .13)),
    "ouro": ("mapa_ouro", (.78, .48, .12)),
    "ouro_pano": ("mapa_bordado", (.74, .50, .16)),
    "vidro": ("mapa_vidro", (.075, .052, .032)),
    "palha": ("mapa_palha", (.44, .32, .15)),
}
DONOS = {                # telhas da mais escura à mais clara, líquen, pano
    "azul": (((.018, .055, .17), (.032, .105, .32), (.050, .155, .43), (.040, .125, .36), (.105, .165, .27), (.105, .25, .53)), (.20, .25, .27), (.022, .085, .40)),
    "verde": (((.030, .100, .092), (.050, .185, .165), (.075, .270, .235), (.060, .225, .195), (.150, .250, .220), (.140, .385, .335)), (.27, .36, .32), (.018, .36, .25)),
    "vermelho": (((.125, .026, .012), (.27, .052, .020), (.40, .086, .032), (.32, .066, .025), (.27, .125, .070), (.50, .140, .055)), (.33, .25, .16), (.42, .028, .018)),
}
COR.update(CORES.values())
COR.update({f"mapa_{k}_{d}": v for d, (t, _, p) in DONOS.items() for k, v in (("telha", t[2]), ("cume", esc(t[1], .8)), ("pano", p))})
COR["mapa_batida"] = (.255, .185, .108)
TIPO.update({"mapa_porta": "tabua", "mapa_vidro": "vidro", "mapa_palha": "palha", "mapa_batida": "terra"})


def _batida(porta, meia):
    """Terra pisada em volta do muro e no caminho do portão. A beira é rasgada pelo ruído, sem círculo nem quadrado."""
    from predios import barracks as velho
    nome = f"mapa_batida_{porta}_{meia}"
    COR[nome], TIPO[nome] = COR["mapa_batida"], "terra"
    N = velho.novo(nome)
    if not N:
        return nome
    p = N.n("TexCoord").outputs["Object"]            # do objeto: a mancha é a mesma em qualquer escala e lugar
    s = N.n("SeparateXYZ", i0=p)
    x, y = s.outputs[0], s.outputs[1]
    r = lambda e, d=4.: velho.ruido(N, e, d, p)
    quarta = lambda q: N.conta("POWER", N.conta("ABSOLUTE", q), 4.)
    muro = N.conta("SUBTRACT", N.conta("POWER", N.conta("ADD", quarta(x), quarta(y)), .25), meia)
    torto = N.conta("ADD", N.conta("SUBTRACT", x, porta), N.conta("MULTIPLY", N.conta("SINE", N.conta("MULTIPLY", y, 1.7)), .16))
    larga = N.conta("ADD", .84, N.conta("MULTIPLY", y, .155))              # afina ao se afastar do portão
    ponta = N.conta("MAXIMUM", N.conta("SUBTRACT", N.conta("MULTIPLY", y, -1.), 4.7), y)
    trilha = N.conta("MAXIMUM", N.conta("SUBTRACT", N.conta("ABSOLUTE", torto), larga), ponta)
    d = N.conta("MINIMUM", muro, trilha)
    for e, f in ((.75, 1.5), (2.6, .8), (9., .45)):
        d = N.conta("ADD", d, N.conta("MULTIPLY", N.conta("SUBTRACT", r(e), .5), f))
    a = COR["mapa_batida"]
    c = N.mistura(N.faixa(r(.9), .36, .64), esc(a, .72), esc(a, 1.22))
    c = N.mistura(N.faixa(r(5., 6.), .48, .66, 0, .55), c, esc(a, .55))
    c = N.mistura(N.faixa(muro, .30, -.05, 0, .62), c, esc(a, .36))        # úmida e sombreada junto do pé do muro
    c = N.mistura(N.conta("MULTIPLY", N.faixa(d, -.35, .10), N.faixa(r(3.4), .40, .56)), c, (.095, .120, .036))
    velho.fechar(N, c, .95, r(6., 6.), .6, sombra=.7)
    t = N.t
    saida = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    luz = saida.inputs[0].links[0].from_socket
    mix = N.n("MixShader", i0=N.faixa(d, .16, .50))
    t.links.new(luz, mix.inputs[1])
    t.links.new(N.n("BsdfTransparent").outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], saida.inputs[0])
    return nome


def chao(m, porta=0., meia=2.72, pedras=16):
    """Terra batida, pedras caídas e tufos no pé do muro; o caminho sai do portão, em x = porta."""
    q = 6.
    m.faces(_batida(porta, meia), [(-q, -q, .02), (q, -q, .02), (q, q, .02), (-q, q, .02)], [(0, 1, 2, 3)], tom=.5)
    R = m.r
    for i in range(pedras * 3):
        lado, u, v = R.randrange(4), R.uniform(-meia, meia), meia + abs(R.gauss(.02, .28))
        with m.em(rot=90 * lado):
            if lado == 0 and abs(u - porta) < .75:
                continue
            with m.em(u, -v, 0, 0, 1.7):
                capim(m, .22, 4)
            if i % 3 == 0:
                k = R.uniform(.12, .34)
                m.caixa("bloco_escuro", (u + .15, -v, -.05), (k, k * .8, k * .7), k * .28, torto=3)


def _manchar(nome, cor, larga, chuva):
    """Séculos de chuva em marcas grandes, que ainda aparecem em 110 px: manchas largas e escorridos que descem do parapeito."""
    from predios import barracks as velho
    import bpy
    mat = bpy.data.materials[nome]
    if mat.get("manchado"):
        return
    mat["manchado"] = 1
    N = velho.Nos.__new__(velho.Nos)
    N.t = mat.node_tree
    b = next(n for n in N.t.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    p = N.n("TexCoord").outputs["Object"]
    c = N.mistura(N.faixa(velho.ruido(N, .95, 6., p), .47, .66, 0, larga), b.links[0].from_socket, cor)
    c = N.mistura(N.faixa(velho.escorrido(N, 3.6, .32, p), .50, .62, 0, chuva), c, esc(cor, .72))
    N.t.links.new(c, b)


def vestir(m, dono):
    """Troca as cores do kit pelos materiais velhos do mapa, com a telha e o pano do dono."""
    from predios import barracks as velho
    c = dict(CORES.values())
    telhas, liquen, pano = DONOS[dono]
    # desbotadas: a cor de fábrica fazia o castelo parecer brinquedo ao lado da pedra velha
    f = .13 if dono == "verde" else .24          # o verde perde menos: desbotado, some na grama
    telhas = [tuple((1 - f) * q + f * cinza * k for q, k in zip(esc(x, 1.28), (1.12, 1., .84))) for x in telhas for cinza in (sum(x) / 2.2,)]
    claro = dono == "verde"                      # o de aliado costuma ficar junto da mata: pedra mais clara, telha azulada
    velho.pedra_velha("mapa_pedra", (1., .94, .79) if claro else (1., .90, .71), (.78, .69, .55) if claro else (.62, .51, .37), (.17, .135, .095), .56, .27)
    velho.pedra_velha("mapa_pe", (.44, .39, .31), (.27, .235, .185), (.085, .072, .055), .5, .2)
    velho.bloco_velho("mapa_bloco", c["mapa_bloco"])
    velho.bloco_velho("mapa_rochedo", c["mapa_rochedo"])
    velho.bloco_velho("mapa_laje", c["mapa_laje"])
    velho.madeira_velha("mapa_madeira", c["mapa_madeira"])
    velho.madeira_velha("mapa_madeira_clara", c["mapa_madeira_clara"], (.30, .25, .19))
    velho.metal_velho("mapa_chumbo", c["mapa_chumbo"], (.07, .055, .045), .4, .55)
    velho.metal_velho("mapa_ouro", c["mapa_ouro"], (.34, .20, .07), .7, .4)
    velho.pano_velho("mapa_bordado", c["mapa_bordado"])
    velho.telha_velha(f"mapa_telha_{dono}", telhas, .6, liquen)
    velho.bloco_velho(f"mapa_cume_{dono}", esc(telhas[1], .8))
    velho.pano_velho(f"mapa_pano_{dono}", pano)
    _manchar("mapa_pedra", (.32, .25, .165), *((.40, .42) if claro else (.68, .66)))
    _manchar("mapa_bloco", (.36, .29, .195), .52, .45)
    _manchar(f"mapa_telha_{dono}", (.085, .072, .052), *((.25, .28) if claro else (.50, .50)))
    troca = {k: v[0] for k, v in CORES.items()} | {"ardosia": f"mapa_telha_{dono}", "bloco_ardosia": f"mapa_cume_{dono}", "azul": f"mapa_pano_{dono}"}
    m.g = {troca.get(k, k): v for k, v in m.g.items()}
    return m


# ------------------------------------------------------------------ peças
def muro(m, a, b, h, t=.36):
    """Cortina de a para b, com o lado de fora à direita de quem anda: pé inclinado, adarve e ameias miúdas."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    with m.em(a[0], a[1], 0, math.degrees(math.atan2(dy, dx))):
        m.caixa("pedra", (L / 2, 0, 0), (L, t, h), .02)
        y = t / 2
        m.faces("pedra_escura", [(0, -y - .16, 0), (L, -y - .16, 0), (L, -y - .005, .42), (0, -y - .005, .42)], [(0, 1, 2, 3)])
        m.caixa("calca", (L / 2, 0, h - .01), (L, t, .05), .01)
        m.caixa("bloco", (L / 2, -y - .02, h - .07), (L, .12, .08), .02)
        m.caixa("pedra", (L / 2, -y + .03, h), (L, .13, .13), .015)
        m.ameias((0, -y + .03), (L, -y + .03), h + .13, .13, .2, .21)
        with m.em(L / 2, -y):
            m.saltos(L - .3, .45, h - .1, dens=1.1)


def topo_redondo(m, r, h):
    """Coroa de ameias de uma torre redonda sem telhado."""
    m.cil("calca", (0, 0, h), r - .05, r - .05, .08, 24)
    n = max(7, round(2 * math.pi * r / .37))
    for i in range(n):
        with m.em(rot=360 * (i + .5) / n):
            m.caixa("bloco", (r - .06, 0, h + .13), (.13, .21, .2 * m.r.uniform(.75, 1.05)), .025)


def cone(m, r, h, z, n=16, fase=0., ouro=False, tw=.17, th=.2):
    """Telhado pontudo de n águas com beiral mais deitado, espigões de chumbo só nos de poucas águas e remate simples."""
    def pt(q, i, zz):
        a = 2 * math.pi * (i + fase) / n
        return (q * math.cos(a), q * math.sin(a), zz)
    r1, z1 = r * .82, z + h * .11
    for i in range(n):
        m.telhas("ardosia", pt(r, i, z), pt(r, i + 1, z), pt(r1, i + 1, z1), pt(r1, i, z1), tw, th, solto=.02)
        m.telhas("ardosia", pt(r1, i, z1), pt(r1, i + 1, z1), (0, 0, z + h), (0, 0, z + h), tw, th, solto=.02)
        if n <= 8:
            m.viga("bloco_ardosia", pt(r * 1.01, i, z + .02), pt(r1 * 1.02, i, z1 + .02), .08)
            m.viga("bloco_ardosia", pt(r1 * 1.02, i, z1 + .02), (0, 0, z + h), .08)
    m.cil("ouro" if ouro else "ferro", (0, 0, z + h - .2), .12, .025, .42, 10)


def torre(m, r, h, telhado=0., beiral=.2, janelas=(), n=28):
    """Torre redonda que afina para cima. telhado = altura do cone; 0 deixa o topo aberto, com ameias."""
    m.cil("pedra", (0, 0, 0), r * 1.03, r * .95, h, n)
    m.cil("pedra_escura", (0, 0, 0), r + .2, r + .02, .5, n)
    m.cil("bloco", (0, 0, h - .16), r * .95, r + .10, .16, n)
    m.cil("pedra", (0, 0, h), r + .09, r + .09, .2 if telhado else .13, n)
    if telhado:
        cone(m, r + beiral, telhado, h + .17)
    else:
        topo_redondo(m, r + .09, h)
    for _ in range(int(9 * r * h)):
        with m.em(rot=m.r.uniform(-120, 60)):
            z = m.r.uniform(.5, h - .4)
            m.caixa("bloco", (r * (1.02 - .08 * z / h), 0, z), (.07, m.r.uniform(.18, .32), .16), .02)
    for g, z in janelas:
        with m.em(rot=g):
            with m.em(0, -r * (1.03 - .08 * z / h), z):
                fresta(m)


def fresta(m, w=.13, l=.46):
    m.prisma("escuro", m.arco(w, l, 6), -.03, .02)
    m.moldura(w, l, .07, .06)


def quadrada(m, w, h, topo=.24):
    """Torre quadrada com contrafortes nos cantos, pé inclinado e parapeito saliente; topo = lado da ameia."""
    m.caixa("pedra", (0, 0, 0), (w, w, h), .03)
    a, b = w / 2 + .2, w / 2 + .01
    P = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    m.faces("pedra_escura", [(x * a, y * a, 0) for x, y in P] + [(x * b, y * b, .5) for x, y in P], [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)])
    f = w * .19
    for x, y in P[:3]:
        m.caixa("bloco", (x * (w / 2 - f / 2 + .06), y * (w / 2 - f / 2 + .06), 0), (f, f, h - .2), .03, tom=.62)
    m.caixa("bloco", (0, 0, h - .2), (w + .2, w + .2, .12), .03)
    m.caixa("pedra", (0, 0, h - .09), (w + .26, w + .26, .22), .02)
    m.caixa("calca", (0, 0, h + .1), (w + .02, w + .02, .05), .01)
    q = w / 2 + .06
    for g in range(4):
        with m.em(rot=90 * g):
            m.ameias((-q, -q), (q, -q), h + .13, .14, topo, topo * .95)


def portaria(m, x, y, w=1.25, h=1.55):
    """Portão entre dois torreões redondos, com um estandarte de cada lado."""
    with m.em(x, y):
        m.caixa("pedra", (0, .1, 0), (w, .8, h), .03)
        m.caixa("bloco", (0, .06, h - .08), (w + .04, .86, .1), .025)
        m.ameias((-w / 2 + .2, -.28), (w / 2 - .2, -.28), h + .02, .14, .22, .22)
        for s in (-1, 1):
            with m.em(s * w / 2, -.12):
                torre(m, .29, h + .28, n=20)
        with m.em(0, -.31, .02):
            m.portao(.62, 1.02)


def telheiro(m, x, y, rot, L=1.1, D=.62, h=.55):
    """Alpendre de palha encostado no muro, por dentro."""
    with m.em(x, y, 0, rot):
        m.casa(L, D, h, .36, "madeira_clara", "palha", .08, .05)


# ------------------------------------------------------------------ castelos
def castelo_do_jogador():
    """Castelo do jogador: torre de menagem de telhado azul em ponta no meio, naves, muralha e torres de cone."""
    m = MalhaGasta(5901)
    s = 2.3
    chao(m, -.1)
    P = [(-s, -s), (s - .08, .08 - s), (s, s), (-s, s)]
    for i, h in enumerate((1.02, 1.02, 1.1, 1.1)):
        muro(m, P[i], P[(i + 1) % 4], h)
    for (x, y), r, h, t in zip(P, (.50, .54, .50, .46), (1.95, 1.42, 2.15, 2.5), (1.5, 0, 1.6, 1.6)):
        with m.em(x, y):
            torre(m, r, h, t, janelas=((-20, h * .55), (75, h * .55)))
    portaria(m, -.1, -s)
    for x in (-.98, .78):
        with m.em(x - .1, -s - .2):
            m.estandarte(.26, .62, .92)

    cx, cy, T, H = -.3, .42, 2.0, 4.55
    with m.em(cx, cy):
        # nave para a frente e braço para a direita, com o oitão virado para fora
        with m.em(0, -1.45, 0, 90):
            m.casa(1.5, 1.6, 2.05, 1.35, "pedra", "ardosia", .16, .1, tw=.17, th=.2, viga="bloco")
        with m.em(0, -2.2):
            with m.em(0, 0, .85):
                m.janela(.55, 1.35, ponta=.12)
            for q in (-.8, .8):
                m.caixa("bloco", (q, -.04, 0), (.24, .3, 1.9), .03)
                m.prisma_lado(q, .24, -.19, .05, 1.9, 2.2)
        with m.em(1.5, .1):
            m.casa(1.5, 1.5, 1.75, 1.25, "pedra", "ardosia", .16, .1, tw=.17, th=.2, viga="bloco")
            with m.em(.75, 0, .75, 90):
                m.janela(.48, 1.15, ponta=.1)
        quadrada(m, T, H)
        for g, xs in ((0, (-.42, .42)), (90, (-.42, .42))):
            with m.em(rot=g):
                for x in xs:
                    with m.em(x, -T / 2, 3.35):
                        m.janela(.25, .66)
        cone(m, 1.30, 2.75, H + .16, 4, .5, True)
        with m.em(z=H + 3.1):
            m.flamula(.6, 1.1, .46)
        for x, y in ((-1, -1), (1, -1), (1, 1)):            # guaritas nos cantos
            with m.em(x * T / 2, y * T / 2):
                m.cil("bloco", (0, 0, H - .95), .06, .27, .4, 16)
                m.cil("pedra", (0, 0, H - .55), .27, .27, .95, 16)
                cone(m, .40, 1.05, H + .38, 10, tw=.13, th=.16)
    telheiro(m, 1.3, -1.62, 0, 1.0)
    m.arbusto(1.75, -.95, .22)
    with m.em(s + .2, .5, 0, 90):
        m.hera(1.2, 1.1, 420)
        with m.em(-1.35, -.02):
            m.estandarte(.24, .6, .92)
    return vestir(m, "azul")


def castelo_de_outro():
    """Castelo de outro governador: uma torre quadrada de topo plano, com salões de telhado vermelho no pé e muro."""
    m = MalhaGasta(5903)
    s = 2.32
    chao(m, -.35)
    P = [(-s, -s), (s, -s), (s, s), (-s, s)]
    for i in range(4):
        muro(m, P[i], P[(i + 1) % 4], .92)
    for (x, y), w, h in zip(P, (.86, .92, .86, .8), (1.75, 1.3, 1.95, 1.9)):
        with m.em(x * .96, y * .96):
            quadrada(m, w, h, .21)
            for g in (0, 90):
                with m.em(rot=g):
                    with m.em(0, -w / 2 - .01, h * .42):
                        fresta(m, .12, .4)
    with m.em(-.35, -s, 0):
        m.caixa("pedra", (0, 0, 0), (1.25, .78, 1.32), .03)
        m.caixa("bloco", (0, 0, 1.26), (1.35, .88, .1), .025)
        for y in (-.36, .36):
            m.ameias((-.62, y), (.62, y), 1.36, .14, .21, .21)
        with m.em(0, -.39, .02):
            m.portao(.62, .98)
        for q in (-.98, .98):
            with m.em(q, .18):
                m.estandarte(.24, .6, .86)

    T, H, cx, cy = 2.1, 5.0, -.25, .3
    # salões em L no pé da torre: a água comprida, virada para o sol, é a mancha vermelha do castelo
    with m.em(cx + .5, cy - T / 2 - .42):
        m.casa(3.3, 1.35, 1.35, 1.25, "pedra", "ardosia", .18, .12, tw=.18, th=.21, viga="bloco")
        for x in (-1.1, 0, 1.1):
            with m.em(x, -.675, .55):
                m.janela(.24, .5)
    with m.em(cx + T / 2 + .42, cy + .2, 0, 90):
        m.casa(3.0, 1.35, 1.35, 1.25, "pedra", "ardosia", .18, .12, tw=.18, th=.21, viga="bloco")
        for x in (-.75, .1, .95):
            with m.em(x, -.675, .55):
                m.janela(.24, .5)
    with m.em(cx, cy):
        quadrada(m, T, H, .3)
        m.caixa("bloco", (0, 0, 3.15), (T + .16, T + .16, .1), .03)
        for g in (0, 90):
            with m.em(rot=g):
                for x in (-.4, .4):
                    with m.em(x, -T / 2, 3.55):
                        m.janela(.26, .62)
        cone(m, 1.12, .85, H + .16, 4, .5)
        with m.em(z=H + .95):
            m.flamula(.75, 1.15, .5)
    with m.em(s + .2, .55, 0, 90):
        m.hera(1.1, .95, 420)
        with m.em(-1.35, -.02):
            m.estandarte(.24, .6, .86)
    with m.em(cx + .55, cy - T / 2 - .02, 2.2):
        m.hera(.6, 1.6, 300)
    return vestir(m, "vermelho")


def castelo_do_aliado():
    from aliado import castelo_aliado           # aliado.py usa o kit deste arquivo
    return castelo_aliado()


castelo_do_aliado.__doc__ = "Castelo de aliado: duas torres redondas de telhado verde, com o salão baixo entre elas."

QUADRO = dict(px=(448, 448), larg=17.5, base=5.6, rot=-45, escala=1.62)
CASTELOS = {
    "map_castle_player": dict(modelo=castelo_do_jogador, **QUADRO),
    "map_castle_ally": dict(modelo=castelo_do_aliado, **QUADRO),
    "map_castle_other": dict(modelo=castelo_de_outro, **QUADRO),
}
