"""Peças do Mundo: chão, manchas de terreno, água, estrada, relevo, árvores e castelos. Carregado por castelo.py.

Uma casa do mapa tem CELULA (10) unidades de largura e 256 px. O chão é plano e visto de cima; o que tem altura
usa a câmera dos prédios, com `base` no ponto em que toca o chão. As manchas não têm contorno de casa: passam
dela e se desfazem, e assim casas vizinhas do mesmo terreno formam uma área só. montagem.py junta tudo em
map_sprites.png e grava as posições. Campos de PECAS: ver cidade.py.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

from castelos_mapa import CASTELOS
from castelo import CELULA, PRADO, PREDIOS, SEN_ELEV, TIPO, COR, Malha, Nos, alvenaria_lavada, cantaria_lavada, capim, desfazer, esc

COR.update({"mapa_telha": (.30, .062, .022), "mapa_pano": (.42, .03, .018), "mapa_telha_verde": (.03, .15, .085), "mapa_pano_verde": (.02, .20, .10)})
TIPO.update({"mapa_telha": "telha", "mapa_telha_verde": "telha", "mapa_pano": "pano", "mapa_pano_verde": "pano"})
COR.update({
    "mapa_copa_oliva": (.060, .132, .028), "mapa_copa_verde": (.036, .112, .026), "mapa_copa_clara": (.092, .155, .032),
    "mapa_copa_salgueiro": (.066, .122, .054), "mapa_copa_dourada": (.100, .128, .030),
    "mapa_pinho": (.042, .102, .044), "mapa_pinho_claro": (.066, .122, .040), "mapa_pinho_azul": (.044, .096, .060),
    "mapa_seixo": (.200, .185, .160), "mapa_lenho": (.260, .225, .185), "mapa_tronco": (.105, .075, .050), "mapa_prancha": (.215, .140, .084),
    "mapa_capim": (.094, .142, .036), "mapa_capim_seco": (.125, .142, .050), "mapa_flor_mel": (.72, .46, .07)})
TIPO.update({**dict.fromkeys([c for c in COR if c.startswith(("mapa_copa", "mapa_pinho"))], "folha"), "mapa_seixo": "bloco", "mapa_lenho": "madeira", "mapa_tronco": "madeira",
             "mapa_prancha": "tabua", "mapa_capim": "folha", "mapa_capim_seco": "folha"})

MATA = (.034, .068, .022)
COLINA = (.142, .142, .044)
ROCHA = (.135, .130, .122)
AGUA = (.022, .115, .165)
AREIA = (.30, .235, .13)
ESTRADA = (.27, .195, .11)
TERRA_BATIDA = ((.215, .158, .098), (.275, .213, .138), (.165, .123, .076))


def _pos(N):
    geo = N.n("NewGeometry")
    pos = geo.outputs["Position"]
    ruido = lambda e, d=5., v=pos, r=.62: N.n("TexNoise", Vector=v, Scale=e, Detail=d, Roughness=r).outputs[0]
    esticar = lambda *k: N.n("Mapping", i0=pos, Scale=k).outputs[0]
    return geo, pos, ruido, esticar


def _novo(nome):
    if nome in bpy.data.materials:
        return None
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    return mat


def _campo(nome, umido, seco, terra, falhas=.60, some=None, folhada=0.):
    """Capim com manchas largas de umidade, fios deitados pelo vento e falhas de terra."""
    mat = _novo(nome)
    if not mat:
        return
    N = Nos(mat)
    _, _, ruido, esticar = _pos(N)
    c = N.mistura(N.faixa(ruido(.16, 4.), .36, .64), umido, seco)
    c = N.mistura(N.faixa(ruido(.75, 5.), .42, .68, 0, .6), c, esc(umido, .62))
    fio = N.n("TexNoise", Vector=esticar(7., 2.2, 1.), Scale=1.3, Detail=5., Roughness=.7).outputs[0]
    c = N.mistura(N.faixa(fio, .5, .72, 0, .7), c, esc(seco, 1.45))
    c = N.mistura(N.faixa(fio, .48, .3, 0, .6), c, esc(umido, .5))
    gasto = N.conta("MULTIPLY", N.faixa(ruido(.42, 5.), falhas, falhas + .08), N.faixa(ruido(3.2, 4.), .36, .56))
    c = N.mistura(gasto, c, N.mistura(N.faixa(ruido(6., 4.), .4, .65), esc(terra, .7), esc(terra, 1.3)))
    if folhada:                              # folha caída no chão da mata
        cel = N.n("SeparateColor", i0=N.n("TexVoronoi", Vector=esticar(1., 1., 1.), Scale=4.5).outputs["Color"]).outputs[0]
        c = N.mistura(N.conta("MULTIPLY", N.faixa(cel, .55, .8), folhada), c, (.100, .076, .028))
    b = N.n("BsdfPrincipled", Base_Color=c, Roughness=.95, Normal=N.n("Bump", Strength=.55, Distance=.14, Height=N.conta("ADD", fio, ruido(2.2))).outputs[0])
    N.n("OutputMaterial", i0=b.outputs[0])
    if some:
        desfazer(mat, *some[:2], ondas=some[2], achatado=SEN_ELEV, quadrado=False)


def _relevar(nome, some, rocha=True, neve=99., prado=(1.2, 3.), limiar=(.54, .72), seco=(1.5, 4.)):
    """Rocha em camadas com fendas, cascalho nos sulcos e capim onde a encosta é mansa.

    prado = alturas entre as quais o capim rareia; limiar = inclinação que separa rocha de capim; seco = alturas em que
    o capim passa de verde a palha. O atributo tom é a água que passa em cada ponto (ver _erodir)."""
    mat = _novo(nome)
    if not mat:
        return
    N = Nos(mat)
    geo, pos, ruido, esticar = _pos(N)
    agua = N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"]
    z = N.n("SeparateXYZ", i0=pos).outputs[2]
    nx, _, nz = N.n("SeparateXYZ", i0=geo.outputs["Normal"]).outputs
    camada = N.n("TexNoise", Vector=esticar(.13, .16, 1.9), Scale=1.25, Detail=4., Roughness=.7, Distortion=.35).outputs[0]
    fenda = N.n("TexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=esticar(1.2, 1.2, .55), Scale=.8, Randomness=1.).outputs[0]
    p = N.mistura(N.faixa(camada, .36, .62), (.088, .086, .086), (.255, .238, .212))
    p = N.mistura(N.faixa(camada, .60, .68, 0, .7), p, (.190, .145, .100))
    p = N.mistura(N.faixa(ruido(.5, 4.), .45, .7, 0, .5), p, (.165, .168, .172))
    p = N.mistura(N.faixa(ruido(3.2, 5.), .52, .72, 0, .5), p, (.070, .066, .062))
    p = N.mistura(N.faixa(fenda, .04, .0, 0, .4), p, (.050, .040, .033))
    # cascalho: nos sulcos e no pé da parede, claro e solto
    solto = N.conta("MULTIPLY", N.faixa(agua, .42, .66), N.faixa(nz, .42, .62))
    p = N.mistura(solto, p, N.mistura(N.faixa(ruido(5.5, 3.), .4, .62), (.150, .135, .112), (.300, .272, .225)))
    g = N.mistura(N.faixa(N.conta("ADD", z, N.conta("MULTIPLY", N.conta("SUBTRACT", ruido(.6), .5), 3.)), *seco), esc(PRADO, 1.02), (.165, .172, .058))
    g = N.mistura(N.faixa(ruido(1.1, 5.), .45, .7, 0, .65), g, esc(PRADO, .60))
    g = N.mistura(N.faixa(agua, .45, .75, 0, .6), g, (.062, .108, .026))
    fio = N.n("TexNoise", Vector=esticar(5., 2., 5.), Scale=1.2, Detail=5., Roughness=.7).outputs[0]
    g = N.mistura(N.faixa(fio, .5, .75, 0, .5), g, (.200, .205, .080))
    manso = N.conta("ADD", nz, N.conta("MULTIPLY", N.conta("SUBTRACT", ruido(1.3, 5.), .5), .42))
    verde = N.faixa(manso, *limiar)
    if rocha:
        alto = N.conta("ADD", z, N.conta("MULTIPLY", N.conta("SUBTRACT", ruido(.8), .5), 3.4))
        verde = N.conta("MULTIPLY", verde, N.faixa(alto, prado[1], prado[0]))
    c = N.mistura(verde, p, g)
    if neve < 50:                            # fica nos sulcos e do lado de lá do sol, em línguas
        frio = N.conta("ADD", N.conta("ADD", z, N.conta("MULTIPLY", N.conta("SUBTRACT", ruido(1.), .5), 4.2)), N.conta("ADD", N.conta("MULTIPLY", agua, 3.6), N.conta("MULTIPLY", nx, .9)))
        c = N.mistura(N.conta("MULTIPLY", N.faixa(frio, neve + .9, neve + 1.7), N.faixa(manso, .24, .40)), c, (.80, .82, .85))
    pe = N.faixa(N.conta("ADD", z, N.conta("MULTIPLY", N.conta("SUBTRACT", ruido(1.6), .5), 1.)), .75, .12)
    c = N.mistura(pe, c, N.mistura(N.faixa(ruido(.9, 5.), .4, .65), esc(PRADO, .85), esc(PRADO, 1.25)))
    h = N.conta("ADD", N.conta("MULTIPLY", camada, 1.3), N.conta("ADD", N.conta("MULTIPLY", N.faixa(fenda, 0., .12), .25), N.conta("MULTIPLY", ruido(3.4, 6.), .7)))
    h = N.conta("MULTIPLY", h, N.faixa(verde, 0., 1., 1., .35))
    ao = N.n("AmbientOcclusion", {"samples": 6}, Distance=1.1).outputs["AO"]
    c = N.mistura(N.faixa(ao, .25, .9, .5, 0.), c, (.035, .034, .030))
    b = N.n("BsdfPrincipled", Base_Color=c, Roughness=.93, Normal=N.n("Bump", Strength=.75, Distance=.22, Height=h).outputs[0])
    N.n("OutputMaterial", i0=b.outputs[0])
    desfazer(mat, *some[:2], ondas=some[2], achatado=some[3], quadrado=False)


def _leito(nome, cores, some, seixos=0., rug=.95):
    """Terra batida ou margem: barro, areia e seixos."""
    mat = _novo(nome)
    if not mat:
        return
    N = Nos(mat)
    _, pos, ruido, _ = _pos(N)
    c = N.mistura(N.faixa(ruido(.9), .36, .64), cores[0], cores[1])
    c = N.mistura(N.faixa(ruido(3.), .48, .68, 0, .7), c, cores[2])
    altura = ruido(3.4)
    if seixos:
        v = N.n("TexVoronoi", Vector=pos, Scale=3.6, Randomness=1.)
        cel = N.n("SeparateColor", i0=v.outputs["Color"])
        pedra = N.conta("MULTIPLY", N.faixa(cel.outputs[0], .5, .56), N.faixa(v.outputs[0], .34, .26))
        tom = N.mistura(cel.outputs[1], (.13, .12, .105), (.40, .37, .32))
        c = N.mistura(N.conta("MULTIPLY", pedra, seixos), c, tom)
        altura = N.conta("ADD", altura, N.conta("MULTIPLY", pedra, .8))
    b = N.n("BsdfPrincipled", Base_Color=c, Roughness=rug, Normal=N.n("Bump", Strength=.6, Distance=.12, Height=altura).outputs[0])
    N.n("OutputMaterial", i0=b.outputs[0])
    if some:
        desfazer(mat, *some[:2], ondas=some[2], achatado=SEN_ELEV, quadrado=False)


def _materiais():
    _campo("mapa_prado", esc(PRADO, .92), (.135, .168, .044), (.205, .160, .085), .61)
    _campo("mapa_mata", (.040, .066, .020), (.082, .088, .028), (.090, .066, .030), .55, (2.6, 8.2, 2.1), .55)
    _campo("mapa_colina", (.112, .140, .038), (.190, .172, .062), (.225, .165, .092), .54, (2., 8., 2.3))
    _leito("mapa_rocha", ((.170, .150, .110), (.270, .235, .175), esc(PRADO, 1.05)), (1.6, 7.8, 2.6), .9)
    _leito("mapa_areia", ((.250, .195, .115), (.330, .265, .165), (.150, .120, .066)), (4.3, 5.7, .8), .9)
    _leito("mapa_agua", ((.040, .118, .138), (.048, .132, .148), (.036, .106, .126)), (3.7, 4.6, .3), 0., .3)
    _leito("mapa_estrada", TERRA_BATIDA, (.75, 1.95, .6), .55)
    _relevar("relevo_colina", (3.4, 4.7, .7, 1.), False, limiar=(.34, .47), seco=(1.2, 3.))
    _relevar("relevo_rocha", (3.7, 4.9, .7, 1.), neve=3., prado=(1., 2.8))
    _relevar("relevo_serra", (7.2, 10.2, 1.2, .9), neve=5.2, prado=(1.6, 4.6))
    _relevar("relevo_penhasco", (4.6, 6.7, 1., .9), neve=3.9, prado=(1.1, 3.4))
    _relevar("relevo_pedreira", (2.6, 4., .7, .9), prado=(.7, 2.4))
    _relevar("relevo_lomba", (7., 11., 1.4, 1.25), False, limiar=(.38, .52), seco=(1.4, 3.8))
    _relevar("relevo_outeiro", (3.8, 6.4, 1., 1.1), False, limiar=(.36, .50), seco=(1.1, 3.))
    alvenaria_lavada("mapa_cantaria", ((.52, .445, .335), (.40, .335, .25)), larg=.62, alt=.27)
    cantaria_lavada("mapa_capa", (.56, .485, .375))


def _plano(mat, meia):
    def modelo():
        m = Malha(1)
        _materiais()
        x, y = meia, meia / SEN_ELEV
        m.faces(mat, [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [(0, 1, 2, 3)])
        return m
    return modelo


def mancha(mat, descricao, semente, meia=8.5, tufos=0):
    base = _plano(mat, meia)

    def modelo():
        m = base()
        R = random.Random(semente)
        m.r = R
        # o ruído do material é do mundo: outra mancha do mesmo terreno anda com a malha e o centro fica no objeto
        for _ in range(tufos):
            a, d = R.uniform(0, 6.283), 6.3 * R.random() ** .5
            with m.em(d * math.cos(a), d * math.sin(a) / SEN_ELEV, 0, 0, 1.8):
                capim(m, .1, 2)
        return m
    modelo.__doc__ = descricao
    return modelo


def _erodir(Z, dx, voltas, forca, difusao):
    """Chuva sobre a malha: cada ponto escoa para o vizinho mais baixo e cava conforme a água que recebe.

    É o que abre vales ramificados e deixa a crista viva. Devolve as alturas e a água de cada ponto, de 0 a 1."""
    n = Z.shape[0]
    viz = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    ids = np.arange(n * n).reshape(n, n)
    area = np.full(n * n, dx * dx)
    for _ in range(voltas):
        P = np.pad(Z, 1, mode="edge")
        G = np.pad(ids, 1, mode="edge")
        quedas = np.stack([(Z - P[1 + a:n + 1 + a, 1 + b:n + 1 + b]) / math.hypot(a, b) for a, b in viz])
        k = quedas.argmax(0)
        desce = np.take_along_axis(quedas, k[None], 0)[0] > 1e-6
        alvo = np.where(desce, np.take_along_axis(np.stack([G[1 + a:n + 1 + a, 1 + b:n + 1 + b] for a, b in viz]), k[None], 0)[0], ids).ravel().tolist()
        ordem = Z.ravel().argsort().tolist()
        A = [dx * dx] * (n * n)
        for i in reversed(ordem):
            if alvo[i] != i:
                A[alvo[i]] += A[i]
        area = np.array(A)
        F = (forca * area ** .45 / dx).tolist()
        z = Z.ravel().tolist()
        for i in ordem:
            j = alvo[i]
            if j != i:
                z[i] = (z[i] + F[i] * z[j]) / (1 + F[i])
        Z = np.array(z).reshape(n, n)
        P = np.pad(Z, 1, mode="edge")
        Z = Z + difusao * (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:] - 4 * Z)
    agua = np.clip((np.log10(area) + 1.5) / 2.6, 0, 1).reshape(n, n)
    P = np.pad(agua, 1, mode="edge")
    return Z, (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:] + 2 * agua) / 6


def _relevo(m, mat, altura, n=150, meia=5., semente=0, voltas=22, forca=.04, difusao=.05, degrau=0., passo=1.1, grao=.1):
    """Malha do relevo, gasta pela chuva. degrau = força das camadas de rocha, a cada `passo` de altura.

    Devolve a função da altura, para o que fica em pé sobre ele."""
    q = np.linspace(-meia, meia, n)
    dx = q[1] - q[0]
    Z, agua = _erodir(np.array([[altura(x, y) for x in q] for y in q]), dx, voltas, forca, difusao)
    torto = np.array([[noise.fractal(Vector((x * .3, y * .3, semente + 3.)), 1., 2., 3) for x in q] for y in q])
    fino = np.array([[noise.fractal(Vector((x * 1.7, y * 1.7, semente + 5.)), .8, 2.1, 4) for x in q] for y in q])
    if degrau:                               # bancos inclinados: parede e patamar
        X, Y = np.meshgrid(q, q)
        t = (Z + .10 * X + .05 * Y + .9 * torto) / passo
        r = t - np.floor(t)
        Z = Z + degrau * passo * (np.clip((r - .5) / .3, 0, 1) - r) * np.clip(Z - .5, 0, 1)
    Z = np.maximum(0, Z + grao * fino * np.clip(Z, 0, 1))
    V = [(x, y, Z[j, i]) for j, y in enumerate(q) for i, x in enumerate(q)]
    m.faces(mat, V, [(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(n - 1) for i in range(n - 1)], tom=.5)
    m.g[mat][3][-(n - 1) ** 2:] = ((agua[:-1, :-1] + agua[1:, :-1] + agua[:-1, 1:] + agua[1:, 1:]) / 4).ravel().tolist()

    def h(x, y):
        u, v = min(n - 1.001, max(0, (x + meia) / dx)), min(n - 1.001, max(0, (y + meia) / dx))
        i, j = int(u), int(v)
        u, v = u - i, v - j
        return float((Z[j, i] * (1 - u) + Z[j, i + 1] * u) * (1 - v) + (Z[j + 1, i] * (1 - u) + Z[j + 1, i + 1] * u) * v)
    return h


def _rocha(m, x, y, z, q, mat="mapa_seixo"):
    """Pedra lascada, meio enterrada."""
    R = m.r
    n, k = 9, 6
    fase, achata = R.uniform(0, 99), R.uniform(.55, .85)
    V, F = [], []
    for j in range(k + 1):
        a = math.pi * j / k
        for i in range(n):
            b = 2 * math.pi * i / n
            d = Vector((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)))
            r = q * .62 * (1 + .55 * noise.noise(d * 1.4 + Vector((fase, 0, 0))))
            V.append((x + d.x * r, y + d.y * r * .85, z + q * .12 + d.z * r * achata))
            if j < k:
                F.append((j * n + i, j * n + n + i, j * n + n + (i + 1) % n, j * n + (i + 1) % n))
    m.faces(mat, V, F, tom=R.random())


def _pedras(m, n, r0, r1, t=(.18, .5)):
    for _ in range(n):
        a, d, q = m.r.uniform(0, 6.283), m.r.uniform(r0, r1), m.r.uniform(*t)
        _rocha(m, d * math.cos(a), d * math.sin(a), -.04, q)


FOLHAGENS = ("mapa_copa_oliva", "mapa_copa_verde", "mapa_copa_clara", "mapa_copa_salgueiro", "mapa_copa_dourada")
AGULHAS = ("mapa_pinho", "mapa_pinho_claro", "mapa_pinho_azul")


def _lobo(m, c, r, n, tam, mat, luz=0.):
    """Punhado de folhagem: miolo escuro e folhas soltas para fora, mais claras no alto."""
    R = m.r
    m.bola(mat + "_miolo", c, tuple(x * .78 for x in r), 8)
    for _ in range(n):
        d = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(.25, 1))).normalized()
        k = R.uniform(.74, 1.16)
        p = Vector((c[0] + d.x * r[0] * k, c[1] + d.y * r[1] * k, c[2] + d.z * r[2] * k))
        nn = (d + Vector((R.gauss(0, .5), R.gauss(0, .5), R.gauss(.2, .5)))).normalized()
        u = nn.orthogonal().normalized()
        u = Matrix.Rotation(R.uniform(0, 6.28), 3, nn) @ u
        v = nn.cross(u)
        s = tam * R.uniform(.6, 1.4)
        m.faces(mat, [p - u * s * .5, p + v * s * .36, p + u * s * .6, p - v * s * .36], [(3, 2, 1, 0)], tom=min(1, max(0, .42 + luz + .34 * d.z + R.uniform(-.24, .24))))


def folhosa(m, x, y, h, r, mat=None, z=0.):
    """Árvore de copa larga e torta: poucos ramos grandes, nenhum igual ao outro. Cabe em r à volta e em h de altura."""
    R = m.r
    mat = mat or R.choices(FOLHAGENS, (5, 5, 3, 2.5, 1.5))[0]
    pende, luz = R.uniform(0, 6.283), R.uniform(-.04, .18)
    ox, oy = x + .18 * r * math.cos(pende), y + .18 * r * math.sin(pende)
    m.viga("mapa_tronco", (x, y, z - .1), (ox, oy, z + h * .62), .12 * r + .06)
    _lobo(m, (ox, oy, z + h - .46 * r), (r * .58, r * .55, r * .42), int(120 * r + 40), .23, mat, luz + .1)
    n = R.randint(6, 9)
    for i in range(n):
        a, k = pende + i * 2.4 + R.uniform(-.4, .4), R.uniform(.36, .68)
        q = r * R.uniform(.36, .54)
        alto = z + h * R.uniform(.50, .74) - .12 * r * k
        k = min(k, 1.02 - q / r)
        m.viga("mapa_tronco", (ox, oy, z + h * .42), (x + r * k * math.cos(a), y + r * k * math.sin(a), alto), .045 * r + .02)
        _lobo(m, (x + r * k * math.cos(a), y + r * k * math.sin(a), alto), (q, q * R.uniform(.8, 1.1), q * R.uniform(.6, .85)), int(130 * q + 36), .21, mat, luz + R.uniform(-.1, .1))


def conifera(m, x, y, h, r, mat=None, z=0.):
    """Pinheiro de ramos caídos em andares desiguais, com falhas."""
    R = m.r
    mat = mat or R.choice(AGULHAS)
    m.cil("mapa_tronco", (x, y, z - .1), .07 * r + .04, .02, h * .95, 6)
    m.cil(mat + "_miolo", (x, y, z + h * .16), r * .50, .02, h * .74, 8, False)
    luz, t = R.uniform(-.02, .18), .10
    while t < .985:
        alcance = r * (1 - t) ** .82 * R.uniform(.78, 1.12)
        n = max(4, round(10 * (1 - t) + 2))
        fase = R.uniform(0, 6.283)
        for i in range(n):
            if R.random() < .1:
                continue
            a = fase + 6.283 * i / n + R.uniform(-.25, .25)
            L = alcance * R.uniform(.7, 1.1) + .05
            d, w = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            o = Vector((x, y, z + h * t))
            for u0, u1, larg in ((.12, .62, .34), (.48, 1., .26)):
                p, q = o + d * L * u0 - Vector((0, 0, .30 * L * u0 ** 1.5)), o + d * L * u1 - Vector((0, 0, .42 * L * u1 ** 1.5))
                p.z, q.z = max(p.z, .03), max(q.z, .03)
                e = w * (larg * L * .62 + .05)
                m.faces(mat, [p - e * .8, q - e * .55, q + d * .12 * L, q + e * .55, p + e * .8, (p + q) / 2 + Vector((0, 0, .10 * L))],
                        [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 0, 5)], tom=min(1, max(0, .30 + luz + .30 * u1 + .18 * t + R.uniform(-.16, .16))))
        t += R.uniform(.055, .085) * (1.12 - .45 * t)


def tronco_seco(m, x, y, h, z=0.):
    """Árvore morta, de galhos nus."""
    R = m.r
    m.viga("mapa_lenho", (x, y, z - .1), (x + .12, y, z + h), .13)
    for _ in range(6):
        a, k = R.uniform(0, 6.283), R.uniform(.45, .95)
        L = h * R.uniform(.18, .34)
        m.viga("mapa_lenho", (x + .12 * k, y, z + h * k), (x + L * math.cos(a), y + L * math.sin(a), z + h * k + L * .55), .06)


def arbusto(m, x, y, r, z=0.):
    mat = m.r.choices(FOLHAGENS, (4, 4, 3, 3, .5))[0]
    for _ in range(2):
        a, q = m.r.uniform(0, 6.283), r * m.r.uniform(.6, .9)
        _lobo(m, (x + math.cos(a) * r * .4, y + math.sin(a) * r * .4, z + q * .55), (q, q, q * .75), 34, .15 + r * .1, mat)


def colinas(semente, cumes):
    def modelo():
        """Colinas de capim seco no dorso, com valas de chuva, bancos de pedra e árvores na dobra."""
        m = Malha(semente)
        _materiais()

        def h0(x, y):
            z = max(a * math.exp(-((x - u) ** 2 + (y - v) ** 2) / (2 * s * s)) for u, v, a, s in cumes)
            z += .5 * noise.fractal(Vector((x * .55, y * .55, semente)), 1., 2., 4) * min(1, z)
            r = math.hypot(x, y)
            return max(0, z * min(1, max(0, (4.9 - r) / 1.6)))
        h = _relevo(m, "relevo_colina", h0, 170, 5., semente, 18, .018, .16, .22, 1.1, .07)
        for _ in range(3):
            a, d = m.r.uniform(0, 6.283), m.r.uniform(1.6, 3.5)
            x, y = d * math.cos(a), d * math.sin(a)
            for _ in range(m.r.randint(2, 4)):
                u, v = x + m.r.gauss(0, .45), y + m.r.gauss(0, .45)
                if m.r.random() < .5:
                    folhosa(m, u, v, m.r.uniform(.9, 1.4), m.r.uniform(.42, .62), z=h(u, v) - .05)
                else:
                    arbusto(m, u, v, m.r.uniform(.24, .4), h(u, v) - .05)
        for _ in range(12):
            a, d = m.r.uniform(0, 6.283), m.r.uniform(1., 4.)
            x, y = d * math.cos(a), d * math.sin(a)
            _rocha(m, x, y, h(x, y) - .05, m.r.uniform(.18, .46))
        return m
    return modelo


def montanhas(semente, picos):
    def modelo():
        """Montanhas de rocha em camadas, com neve nos sulcos do alto e pinheiros na encosta."""
        m = Malha(semente)
        _materiais()

        def h0(x, y):
            u0 = x + .7 * noise.noise(Vector((x * .4, y * .4, semente + 7.)))
            v0 = y + .7 * noise.noise(Vector((x * .4, y * .4, semente + 19.)))
            z = 0
            for u, v, a, s in picos:
                r = math.hypot(u0 - u, v0 - v)
                crista = noise.ridged_multi_fractal(Vector((x * .26, y * .26, semente + u)), .8, 2.2, 5, 1., 2.)
                z = max(z, a * max(0, 1 - r / (s * 1.35)) ** 1.5 * (.64 + .34 * crista))
            return max(0, z * min(1, max(0, (4.95 - math.hypot(x, y)) / 2.2)))
        h = _relevo(m, "relevo_rocha", h0, 220, 5., semente, 20, .030, .08, .10, 1.5, .22)
        for _ in range(4):
            a = m.r.uniform(math.pi * .95, math.pi * 2.05)
            x, y = 3.6 * math.cos(a), 3.6 * math.sin(a)
            for _ in range(m.r.randint(2, 6)):
                u, v = x + m.r.gauss(0, .5), y + m.r.gauss(0, .4)
                if math.hypot(u, v) < 4.4:
                    conifera(m, u, v, m.r.uniform(1., 2.1), m.r.uniform(.34, .52), z=h(u, v) - .1)
        for _ in range(22):
            a, d = m.r.uniform(0, 6.283), m.r.uniform(2.8, 4.5)
            x, y = d * math.cos(a), d * math.sin(a)
            _rocha(m, x, y, h(x, y) - .06, m.r.uniform(.2, .7) ** 1.3)
        return m
    return modelo


def _longe(x, y, a, b):
    """Distância de (x, y) ao trecho a-b, e a que parte dele fica o ponto mais perto."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(1, max(0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy), t


def serra(mat, semente, cristas, meia, passo, pinheiros=(), blocos=0):
    """cristas = linhas de cumeada, cada uma ((x, y, altura, meia-largura), ...)."""
    def modelo():
        """Trecho de serra: cumeadas de rocha em camadas, com vales de chuva, que descem até sumir no chão e se emendam com as vizinhas."""
        m = Malha(semente)
        _materiais()

        def h0(x, y):
            u = x + 1.6 * noise.noise(Vector((x * .22, y * .22, semente + 7.)))
            v = y + 1.6 * noise.noise(Vector((x * .22, y * .22, semente + 19.)))
            sulco = noise.ridged_multi_fractal(Vector((x * passo * .6, y * passo * .6, semente)), .8, 2.2, 5, 1., 2.)
            z = 0
            for linha in cristas:
                for a, b in zip(linha, linha[1:] or linha):
                    d, t = _longe(u, v, a, b)
                    s = 1.4 * (a[3] + (b[3] - a[3]) * t)
                    if d < s:
                        z = max(z, (a[2] + (b[2] - a[2]) * t) * (1 - d / s) ** 1.45 * (.60 + .34 * sulco))
            r = math.hypot(x, y) + 1.6 * noise.noise(Vector((x * .3, y * .3, semente + 31.)))
            return max(0, z * min(1, max(0, (meia * .97 - r) / (meia * .5))))
        h = _relevo(m, mat, h0, min(270, round(26 * meia)), meia, semente, 20, .032, .08, .10, 1.9 if meia > 6 else 1.4, .22)
        for x, y, n in pinheiros:                # grupos na encosta, nunca em roda
            for _ in range(n * 2):
                px, py = x + m.r.gauss(0, 1.1 if meia > 5 else .5), y + m.r.gauss(0, .8 if meia > 5 else .5)
                conifera(m, px, py, m.r.uniform(1.2, 2.7), m.r.uniform(.42, .66), z=h(px, py) - .15)
        for _ in range(blocos * 3):
            a, d = m.r.uniform(0, 6.283), meia * m.r.uniform(.42, .82)
            x, y = d * math.cos(a), d * math.sin(a)
            _rocha(m, x, y, h(x, y) - .1, m.r.uniform(.25, .95) ** 1.3)
        return m
    return modelo


def lombas(mat, semente, dorsos, meia, moitas=6, blocos=4):
    """dorsos = trechos de lomba (x0, y0, x1, y1, altura, meia-largura)."""
    def modelo():
        """Colinas largas de capim, com valas de chuva, bancos de pedra e arvoredo nas dobras, que somem na grama e se emendam com as vizinhas."""
        m = Malha(semente)
        _materiais()

        def h0(x, y):
            u = x + 1.1 * noise.noise(Vector((x * .3, y * .3, semente + 7.)))
            v = y + 1.1 * noise.noise(Vector((x * .3, y * .3, semente + 19.)))
            soma = 0.
            for x0, y0, x1, y1, a, s in dorsos:
                d, _ = _longe(u, v, (x0, y0), (x1, y1))
                soma += (a * math.exp(-d * d / (2 * s * s))) ** 3
            z = soma ** (1 / 3)
            z += .55 * noise.fractal(Vector((x * .4, y * .4, semente)), 1., 2., 4) * min(1, z)
            return max(0, z * min(1, max(0, (meia - math.hypot(x, y * 1.15)) / (meia * .4))))
        h = _relevo(m, mat, h0, min(260, round(24 * meia)), meia, semente, 18, .020, .16, .22, 1.2, .07)
        for _ in range(moitas):
            a, d = m.r.uniform(0, 6.283), meia * .72 * m.r.random() ** .5
            x, y = d * math.cos(a), d * math.sin(a) / 1.15
            for _ in range(m.r.randint(1, 4)):
                u, v = x + m.r.gauss(0, .7), y + m.r.gauss(0, .5)
                if m.r.random() < .5:
                    folhosa(m, u, v, m.r.uniform(1., 1.7), m.r.uniform(.5, .8), z=h(u, v) - .05)
                else:
                    arbusto(m, u, v, m.r.uniform(.26, .46), h(u, v) - .05)
        for _ in range(blocos * 4):
            a, d = m.r.uniform(0, 6.283), meia * m.r.uniform(.15, .75)
            x, y = d * math.cos(a), d * math.sin(a) / 1.15
            _rocha(m, x, y, h(x, y) - .06, m.r.uniform(.2, .62))
        return m
    return modelo


def _plantar(m, lugares, pinheiros, alto=lambda x, y: 1.):
    """Árvores de idade diferente: as de cada canto da mata puxam para a mesma folhagem."""
    R = m.r
    for x, y, r in lugares:
        k = alto(x, y)
        vez = noise.noise(Vector((x * .3, y * .3, R.random() * .3 + pinheiros * 9))) * 1.1 + pinheiros
        if vez + R.uniform(-.12, .12) > .5:
            conifera(m, x, y, k * R.uniform(2.3, 3.2) * (.55 + .45 * r), k * min(1.12, .82 * r))
        else:
            folhosa(m, x, y, k * (1.15 + 1.35 * r) * R.uniform(.9, 1.12), k * r)


def mata(semente, pinheiros):
    def modelo():
        """Mata fechada, de copas largas e estreitas, com altura e folhagem diferentes e clareiras de folha caída."""
        m = Malha(semente)
        R = m.r
        lugares = []
        for i in range(2600):
            r = (1.75 if i < 200 else 1.25 if i < 900 else .8) * R.uniform(.88, 1.1)
            x, y = R.uniform(-4.3, 4.3), R.uniform(-6.3, 6.3)
            if abs(x) + r < 5.75 and all(math.hypot(x - a, (y - b) * .8) > (r + q) * .66 for a, b, q in lugares):
                if R.random() < (.05 if i < 200 else .5):
                    lugares.append((x, y, r))
        _plantar(m, lugares, pinheiros)
        tronco_seco(m, R.uniform(-3.5, 3.5), R.uniform(-4, 4), R.uniform(3., 3.8))
        for _ in range(16):
            arbusto(m, R.uniform(-4.4, 4.4), R.uniform(-5.8, 5.6), R.uniform(.3, .55))
        return m
    return modelo


def bosque(semente, raio, n, pinheiros, alto=1.):
    def modelo():
        """Arvoredo de contorno irregular, mais baixo e ralo na beira, para o contorno da mata."""
        m = Malha(semente)
        R = m.r
        grande = raio > 2
        lugares = []
        for i in range(4000):
            r = (1.6 if i < 60 else 1.15 if i < 500 else .74) * R.uniform(.88, 1.1) if grande else (1.12 if i < 40 else .72) * R.uniform(.88, 1.08)
            a, d = R.uniform(0, 6.283), raio * R.random() ** .5
            x, y = d * math.cos(a), d * math.sin(a) / SEN_ELEV
            if len(lugares) < n and d + r < raio * 1.68 and all(math.hypot(x - u, (y - v) * .8) > (r + q) * .64 for u, v, q in lugares):
                lugares.append((x, y, r))
        _plantar(m, lugares, pinheiros, lambda x, y: alto * (1.06 - .22 * math.hypot(x, y * SEN_ELEV) / raio))
        for _ in range(4 + n // 2):
            a, d = R.uniform(0, 6.283), raio * R.uniform(.7, 1.3)
            arbusto(m, d * math.cos(a), d * math.sin(a) / SEN_ELEV, R.uniform(.24, .46))
        return m
    return modelo


def juncos(semente):
    def modelo():
        """Juncos altos e seixos da beira do rio."""
        m = Malha(semente)
        R = m.r
        for _ in range(9):
            _rocha(m, R.uniform(-1.4, 1.4), R.uniform(-.9, .5), -.05, R.uniform(.22, .6))
        for _ in range(7):
            x, y = R.uniform(-1.2, 1.2), R.uniform(-.4, .8)
            for _ in range(16):
                a, h, u, v = R.uniform(0, 6.283), R.uniform(.7, 1.6), x + R.gauss(0, .14), y + R.gauss(0, .14)
                dx, dy = math.cos(a), math.sin(a)
                m.faces(R.choice(("mapa_capim", "mapa_capim", "mapa_capim_seco")), [(u - dy * .05, v + dx * .05, 0), (u + dy * .05, v - dx * .05, 0), (u + dx * h * .3, v + dy * h * .3, h)], [(0, 1, 2)])
        arbusto(m, R.uniform(-.9, .9), .6, .36)
        return m
    return modelo


def arvores_soltas():
    """Um carvalho largo, uma árvore nova e moitas no campo."""
    m = Malha(4104)
    folhosa(m, -.7, .3, 3.0, 1.5, "mapa_copa_oliva")
    folhosa(m, 1.35, -.5, 2.0, .82, "mapa_copa_clara")
    arbusto(m, -.1, -1.3, .42)
    arbusto(m, 2.2, .4, .34)
    _rocha(m, .7, -1.2, -.04, .4)
    return m


def pedras_do_campo():
    """Afloramento de pedra com moitas no campo."""
    m = Malha(4102)
    for x, y, q in ((-.3, .4, 1.5), (.75, .1, 1.1), (.1, -.6, .8), (-1.1, -.2, .7), (1.3, -.7, .5), (-.7, -1., .4), (1.8, .3, .35)):
        _rocha(m, x, y, -.05, q)
    arbusto(m, -1.5, .6, .44)
    arbusto(m, 1.3, .9, .4)
    return m


def castelo(predio, troca, descricao):
    def modelo():
        m = PREDIOS[predio]()
        for a, b in troca.items():
            if a in m.g:
                V, F, U, T = m.g.pop(a)
                v0, fs, uv, tons = m.g.setdefault(b, ([], [], [], []))
                n = len(v0)
                v0 += V
                fs += [tuple(n + i for i in f) for f in F]
                uv += U
                tons += T
        return m
    modelo.__doc__ = descricao
    return modelo


def ponte(sentido, casas=1):
    """Ponte de pedra com piso de tábuas. A estrada corre em s, no comprimento, e entra no nível do chão nas duas pontas.

    O chão do mapa é visto de cima e a câmera achata a profundidade: de norte a sul o comprimento é dividido por
    SEN_ELEV, e de oeste a leste a largura. Assim a ponte cobre as mesmas casas e a mesma estrada nos dois sentidos."""
    ns = sentido == "ns"
    ao_longo, atraves = (1 / SEN_ELEV, 1) if ns else (1, 1 / SEN_ELEV)
    fim = (casas * 5 + .95) * ao_longo                # .95 além da casa, em cima da estrada do vizinho
    subida, topo = 5.4 * ao_longo, 2.0 if ns else 2.5
    piso, mureta = 1.62 * atraves, .5 * (1.15 if ns else 1.4)
    fora = piso + mureta

    def z(s):
        return .06 + topo * math.sin(math.pi / 2 * min(1, max(0, fim - abs(s)) / subida))

    def modelo():
        m = Malha(4500 + casas + 10 * ns)
        _materiais()
        _leito("mapa_rampa", TERRA_BATIDA, None, .55)
        R = m.r

        def trecho(mat, s0, s1, t0, t1, baixo, alto, tom=None):
            """Bloco entre s0 e s1 que acompanha a curva: baixo e alto são funções de s."""
            V = [(s, t, f(s)) for s in (s0, s1) for t, f in ((t0, baixo), (t1, baixo), (t1, alto), (t0, alto))]
            m.faces(mat, V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)], tom=tom)

        meio_vao = 3.45 * ao_longo                     # um arco por casa; o pilar cai na divisa
        centros = [(2 * i + 1 - casas) * 5 * ao_longo for i in range(casas)]

        def vao(s):
            c = min(centros, key=lambda c: abs(c - s))
            u = abs(s - c) / meio_vao
            return max(-.02, (topo - .42) * math.sqrt(max(0, 1 - u * u)) - .02) if u < 1 else -.02
        with m.em(rot=90 if ns else 0):
            n = round(fim * 2 / .3)
            for i in range(n):
                a, b = -fim + 2 * fim * i / n, -fim + 2 * fim * (i + 1) / n
                if vao((a + b) / 2) > 0:               # abóbada e paredes, abertas no arco
                    trecho("mapa_cantaria", a, b, -fora, fora, lambda s: min(vao(s), z(s) - .3), lambda s: z(s) - .08, .5)
                else:
                    trecho("mapa_cantaria", a, b, -fora, fora, lambda s: -.05, lambda s: max(-.02, z(s) - .08), .5)
            for c in centros:                          # aduelas do arco nas duas faces
                q = [c + meio_vao * math.cos(math.pi * k / 13) for k in range(14)]
                for a, b in zip(q, q[1:]):
                    for lado in (-1, 1):
                        m.viga("mapa_capa", (a, lado * (fora + .03), max(0, vao(a))), (b, lado * (fora + .03), max(0, vao(b))), .34)
            p = .625 * ao_longo                        # 16 tábuas e 10 capas por casa: os cortes de montagem.py se encaixam
            tabuas = int((fim - 1.5 * ao_longo) / p)
            d = fim - tabuas * p                       # terra da estrada na entrada, tábuas depois dela
            for lado in (-1, 1):
                for k in range(8):
                    a, b = sorted((lado * (fim - d * k / 8), lado * (fim - d * (k + 1) / 8)))
                    trecho("mapa_rampa", a, b, -piso, piso, lambda s: z(s) - .1, lambda s: z(s) + .02, .5)
            for i in range(-tabuas, tabuas):
                a, h, j = i * p, R.uniform(0, .05), R.uniform(0, .12)
                trecho("mapa_prancha", a + .05 * ao_longo, a + p - .05 * ao_longo, -piso - j, piso + j, lambda s: z(s) - .1, lambda s: z(s) + .08 + h)
            capas = [i * ao_longo for i in range(-5 * casas, 5 * casas + 1)]
            capas = [.7 * ao_longo - fim, *capas, fim - .7 * ao_longo]
            for lado in (-1, 1):                       # muretas, com capa mais clara e larga
                t0, t1 = sorted((lado * piso, lado * fora))
                for a, b in zip(capas, capas[1:]):
                    trecho("mapa_cantaria", a, b, t0, t1, lambda s: z(s) - .2, lambda s: z(s) + .5, .5)
                    trecho("mapa_capa", a + .03, b - .03, t0 - .08, t1 + .08, lambda s: z(s) + .5, lambda s: z(s) + .72)
                t = lado * (piso + mureta / 2)
                pilares = [(-fim + .5 * ao_longo, .95), (fim - .5 * ao_longo, .95)]
                pilares += [(c + 5 * ao_longo, .5) for c in centros[:-1]]
                for s, h in pilares:
                    lx, ly = (1.0, 1.0) if ns else (1.0, 1.25)
                    pe = z(s)
                    m.caixa("mapa_capa", (s, t, -.05), (lx, ly, pe + h + .05), .05)
                    m.caixa("mapa_capa", (s, t, pe + h), (lx + .24, ly + .24, .2), .05)
                    m.caixa("mapa_capa", (s, t, pe + h + .2), (lx * .6, ly * .6, .22), .08)
                for c in centros[:-1]:                 # talha-mar do pilar no meio do rio
                    m.cil("mapa_capa", (c + 5 * ao_longo, lado * fora, -.05), .95, .7, topo * .62, 10)
            for sx in (-1, 1):                         # pedras e capim na margem, fora da estrada
                for lado in (-1, 1):
                    for _ in range(3):
                        s, t, q = sx * (fim - R.uniform(.4, 1.9) * ao_longo), lado * (fora + R.uniform(.25, .8) * atraves), R.uniform(.25, .55)
                        _rocha(m, s, t, -.04, q * 1.2)
                    with m.em(sx * (fim - .5 * ao_longo), lado * (fora + .55 * atraves), 0, 0, 1.8):
                        capim(m, .15, 4)
        return m
    modelo.__doc__ = f"Ponte de pedra gasta e tábuas, estrada {'norte-sul' if ns else 'oeste-leste'}, {'uma casa' if casas == 1 else f'{casas} casas, cortada em pontas e meio por montagem.py'}."
    return modelo


VERMELHO = {"ardosia": "mapa_telha", "bloco_ardosia": "mapa_telha", "azul": "mapa_pano", "azul_tinta": "mapa_pano"}


def _touceira(m, x, y, r, n, h, mat):
    """Capim alto que nasce junto e pende com o vento, para leste."""
    R = m.r
    for _ in range(n):
        u, v, k, a = x + R.gauss(0, r), y + R.gauss(0, r / SEN_ELEV), h * R.uniform(.55, 1.2), R.gauss(-.3, .9)
        dx, dy = math.cos(a), math.sin(a)
        m.faces(mat, [(u - dy * .035, v + dx * .035, 0), (u + dy * .035, v - dx * .035, 0), (u + dx * k * .6, v + dy * k * .6, k)], [(0, 1, 2)])


def _chao():
    """Campo do Mundo visto de cima: capim de altura e umidade diferentes, touceiras, flores e pedrisco."""
    m = Malha(4001)
    _materiais()
    R = m.r
    m.faces("mapa_prado", [(-40, -60, 0), (40, -60, 0), (40, 60, 0), (-40, 60, 0)], [(0, 1, 2, 3)])
    for _ in range(5200):
        x, y = R.uniform(-26, 26), R.uniform(-43, 43)
        vigor = noise.fractal(Vector((x * .16, y * .10, 3.)), 1., 2., 3)      # onde o capim é alto
        if vigor > R.uniform(-.35, .45):
            seco = noise.noise(Vector((x * .12, y * .07, 9.))) + R.gauss(0, .25) > .12
            _touceira(m, x, y, R.uniform(.12, .34), R.randint(5, 13), .34 + .5 * max(0, vigor), "mapa_capim_seco" if seco else "mapa_capim")
    for _ in range(60):
        x, y, cor = R.uniform(-26, 26), R.uniform(-43, 43), R.choice(("flor", "flor", "mapa_flor_mel"))
        for _ in range(R.randint(4, 12)):
            m.bola(cor, (x + R.gauss(0, .7), y + R.gauss(0, 1.), .16), R.uniform(.05, .085), 5)
    for _ in range(260):
        _rocha(m, R.uniform(-26, 26), R.uniform(-43, 43), -.03, R.uniform(.08, .24))
    return m


ALTO, LARGO = dict(px=(320, 384), larg=12.5, base=4.3), dict(px=(448, 448), larg=17.5)
SERRA, PENHASCO, ESPORAO = dict(px=(448, 448), larg=25., base=8.4), dict(px=(288, 288), larg=16., base=5.6), dict(px=(192, 160), larg=10., base=3.6)
LOMBA, OUTEIRO = dict(px=(448, 288), larg=25., base=7.4), dict(px=(256, 192), larg=14.5, base=4.6)
PLANO = dict(px=(448, 448), larg=17.5, base=8.75, plana=True)
PECAS = {
    "map_ground": dict(modelo=_chao, px=(1280, 1280), larg=50., base=0, opaca=True, qualidade=95),
    "map_patch_forest": dict(modelo=mancha("mapa_mata", "Chão de mata, de beira irregular.", 1, tufos=160), **PLANO),
    "map_patch_hills": dict(modelo=mancha("mapa_colina", "Chão de colina, de beira irregular.", 2, tufos=110), **PLANO),
    "map_patch_mountains": dict(modelo=mancha("mapa_rocha", "Chão de rocha, de beira irregular.", 3, tufos=40), **PLANO),
    "map_shore": dict(modelo=mancha("mapa_areia", "Margem de areia.", 4, 6.5), plana=True, px=(320, 320), larg=12.5, base=6.25),
    "map_water": dict(modelo=mancha("mapa_agua", "Água do rio.", 5, 6.), plana=True, px=(320, 320), larg=12.5, base=6.25),
    "map_road": dict(modelo=mancha("mapa_estrada", "Terra batida da estrada.", 6, 3.), plana=True, px=(128, 128), larg=5., base=2.5),
    "map_forest_a": dict(modelo=mata(4201, .35), **ALTO),
    "map_forest_b": dict(modelo=mata(4202, .75), **ALTO),
    "map_forest_c": dict(modelo=mata(4203, .1), **ALTO),
    **{f"map_grove_{l}": dict(modelo=bosque(4210 + i, 2.4, 12, p), px=(256, 288), larg=10., base=3.8) for i, (l, p) in enumerate((("a", .3), ("b", .7), ("c", .12)))},
    **{f"map_copse_{l}": dict(modelo=bosque(4220 + i, 1.3, 4, p, .86), px=(192, 192), larg=7.5, base=2.4) for i, (l, p) in enumerate((("a", .35), ("b", .8), ("c", 0.)))},
    **{f"map_reeds_{l}": dict(modelo=juncos(4230 + i), px=(128, 128), larg=5., base=1.8) for i, l in enumerate("ab")},
    "map_hills_a": dict(modelo=colinas(4301, ((-1.3, .5, 3.5, 1.45), (1.7, -.4, 2.5, 1.2), (-.2, -2.2, 1.3, 1.))), **ALTO),
    "map_hills_b": dict(modelo=colinas(4302, ((1.2, 1.1, 3.8, 1.5), (-1.7, -.5, 2.8, 1.25), (.7, -2.1, 1.5, 1.))), **ALTO),
    "map_mountains_a": dict(modelo=montanhas(4401, ((-.5, .5, 7.2, 4.4), (2.2, -.8, 4.3, 2.8), (-2.6, -1.2, 3.6, 2.4))), **ALTO),
    "map_mountains_b": dict(modelo=montanhas(4402, ((1.0, .6, 6.8, 4.2), (-2.0, .1, 5.4, 3.0), (.2, -2.2, 2.8, 2.2))), **ALTO),
    "map_range_a": dict(modelo=serra("relevo_serra", 4411, (((-8, 3.5, 4.7, 4.0), (-3.5, 1.5, 13.3, 6.8), (0, 2.8, 7.0, 4.6), (3.2, 1.6, 10.1, 5.5), (8.5, 3, 3.9, 3.5)), ((-3.5, 1.5, 10.1, 4.4), (-5.5, -6.5, 2.7, 3.3)), ((3.2, 1.6, 7.8, 4.0), (2.4, -3, 5.1, 3.5), (4, -7.5, 2.0, 3.1)), ((-8.5, -1.5, 3.9, 3.3), (-7.5, -3.5, 2.3, 2.9))), 10.8, .24, ((-6.5, -4, 5), (6, -6, 6), (0, -7.5, 4))), **SERRA),
    "map_range_b": dict(modelo=serra("relevo_serra", 4412, (((-8.5, 0.5, 5.5, 4.2), (-4.5, 2.5, 8.6, 5.1), (-1, 3.5, 6.2, 4.4), (3.6, 2.2, 14.0, 7.0), (8.5, 1, 5.5, 4.0)), ((3.6, 2.2, 10.1, 4.4), (5.6, -2.5, 5.5, 3.7), (4.5, -7.5, 2.3, 3.3)), ((-4.5, 2.5, 6.2, 4.0), (-2.5, -3.5, 4.7, 3.5), (-3.5, -7.5, 2.0, 2.9))), 10.8, .24, ((-7, -5.5, 5), (2, -7, 5), (8, -3.5, 4))), **SERRA),
    "map_range_c": dict(modelo=serra("relevo_serra", 4413, (((-6.5, 4, 10.1, 5.5), (-2, 2.8, 7.0, 4.4), (2, 0.6, 12.1, 6.4), (6, 1.8, 6.2, 4.4), (9, 0, 3.9, 3.3)), ((-6.5, 4, 7.8, 4.2), (-7, -2.5, 4.7, 3.7), (-5.5, -7, 2.0, 3.1)), ((2, 0.6, 8.6, 4.2), (-0.5, -4.5, 4.7, 3.5), (0.5, -8, 2.0, 2.9)), ((6, 1.8, 4.7, 3.5), (6.8, -5, 2.7, 3.3))), 10.8, .24, ((-8, -1, 3), (6, -5.5, 7), (-1, -5.5, 3))), **SERRA),
    "map_crag_a": dict(modelo=serra("relevo_penhasco", 4421, (((-4.2, 1.8, 3.9, 3.1), (-1, 0.8, 8.2, 4.6), (3, 0.4, 5.1, 3.5)), ((-1, 0.8, 5.5, 3.1), (-2.4, -4.2, 2.0, 2.4)), ((3, 0.4, 3.9, 2.6), (2.6, -3.8, 1.9, 2.4))), 6.8, .33, ((3, -4, 4),), 5), **PENHASCO),
    "map_crag_b": dict(modelo=serra("relevo_penhasco", 4422, (((-3.8, -0.4, 5.5, 3.5), (-0.6, 1.8, 4.3, 3.3), (2.4, 1.2, 7.8, 4.4)), ((2.4, 1.2, 5.1, 3.1), (1.4, -4.2, 2.0, 2.5)), ((-3.8, -0.4, 3.5, 2.6), (-3.2, -4, 1.6, 2.2))), 6.8, .33, ((-3.8, -4, 4), (4.6, -2.6, 2)), 5), **PENHASCO),
    "map_spur_a": dict(modelo=serra("relevo_pedreira", 4431, (((-2, .4, 2.6, 2.2), (.3, .2, 4.2, 2.7), (2, -.8, 2.2, 1.9)),), 4.2, .5, ((-1.6, -2, 3), (2.4, .4, 2)), 8), **ESPORAO),
    "map_spur_b": dict(modelo=serra("relevo_pedreira", 4432, (((-1.7, -.8, 3.4, 2.4), (.8, .9, 3.2, 2.4)), ((1.8, -1, 2, 1.6), (2.2, -.8, 2, 1.6))), 4.2, .5, ((.4, -2.2, 4), (-2.6, .8, 2)), 8), **ESPORAO),
    "map_downs_a": dict(modelo=lombas("relevo_lomba", 4311, ((-7, 2.6, -3.4, 3.4, 3.6, 1.7), (-.4, 1.2, 3.4, 2.4, 5., 1.9), (6.2, .4, 8, 1.2, 3., 1.5), (-5., -2.6, -1.6, -3.4, 3.2, 1.6), (3., -4., 5.4, -3.4, 2.2, 1.4)), 11.2), **LOMBA),
    "map_downs_b": dict(modelo=lombas("relevo_lomba", 4312, ((-7.2, .4, -4.4, 1.4, 4.8, 1.9), (.4, 3.8, 4.4, 3.2, 3.8, 1.7), (5.6, -.8, 7.4, -.2, 3.4, 1.6), (-1.4, -2.4, 2., -2., 3.4, 1.7), (-6., -4., -4.8, -4.2, 1.8, 1.3)), 11.2), **LOMBA),
    "map_downs_c": dict(modelo=lombas("relevo_lomba", 4313, ((-4.6, 2.8, -.6, 3.6, 4.2, 1.8), (3.4, .6, 6.8, 1.8, 4.6, 1.8), (-7.4, -1.4, -5.6, -1., 2.8, 1.5), (-1.8, -2., 1.4, -2.8, 3.6, 1.7), (5.2, -3.8, 6.2, -3.6, 1.8, 1.3)), 11.2), **LOMBA),
    "map_knoll_a": dict(modelo=lombas("relevo_outeiro", 4321, ((-2.4, .8, -.6, 1.4, 3.5, 1.4), (2.4, .2, 3.4, .4, 2.4, 1.2), (-.2, -2., .8, -2., 1.7, 1.1)), 6.6, 4, 3), **OUTEIRO),
    "map_knoll_b": dict(modelo=lombas("relevo_outeiro", 4322, ((.8, 1., 2.6, .8, 3.8, 1.5), (-3., .4, -2.2, .2, 2.4, 1.2), (-.8, -2., -.2, -2.1, 1.5, 1.)), 6.6, 4, 3), **OUTEIRO),
    "map_trees": dict(modelo=arvores_soltas, px=(192, 192), larg=7.5, base=2.4),
    "map_rocks": dict(modelo=pedras_do_campo, px=(192, 192), larg=7.5, base=2.4),
    "map_bridge_we": dict(modelo=ponte("we"), px=(384, 256), larg=15., base=4.),
    "map_bridge_ns": dict(modelo=ponte("ns"), px=(256, 384), larg=10., base=7.),
    "map_bridge_we_long": dict(modelo=ponte("we", 3), px=(896, 256), larg=35., base=4.),
    "map_bridge_ns_long": dict(modelo=ponte("ns", 3), px=(768, 896), larg=30., base=17.),
    **CASTELOS,
}
