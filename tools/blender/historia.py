"""As cinco cenas da introdução e da entrada, com o kit, os materiais e a paleta da Cidade e do Mundo.

uso: blender -b --python-exit-code 1 -P historia.py -- ALVO ... --saida PASTA [--escala 1] [--amostras 96] [--cpu]
     python3 historia.py fechar PASTA DESTINO     (JPEG, .prompt.md e conferência de tamanho e peso)
     python3 historia.py cortes DESTINO SAIDA     (folha com os cortes do app, para conferir)
ALVO: fallen-empire, misty-citadel, royal-guard, open-realm, gate ou tudo.

A ruína (fallen-empire) e a forja (royal-guard) estão em historia_ruina.py. O campo, o rio e a mata vêm de atlas.py; a serra, a
estrada e a flora de perto são daqui (Terreno, gastar, paisagem). A câmera é própria: em perspectiva e baixa,
para haver horizonte. A profundidade vem de neblina no material, por distância e por altura, da cor do horizonte.
"""
import argparse, datetime, hashlib, json, math, os, random, sys, time
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(AQUI))
sys.modules.setdefault("historia", sys.modules[__name__])       # historia_ruina.py importa daqui dentro das funções, sem segunda cópia
import atlas
from historia_ruina import CENAS_RUINA       # fallen-empire e royal-guard
from atlas import Carimbo, Lugar, ruido, suave, um

bpy = atlas.bpy
if bpy:
    from mathutils import Vector, noise
    import castelo
    import mapa
    import tecnologias as tec              # também carrega os módulos de predios/
    from castelo import Malha, Nos, esc
    from predios import barracks, watchtower
    castelo.COR["hist_carvao"], castelo.TIPO["hist_carvao"] = (.030, .024, .021), "madeira"
    castelo.COR.update({"hist_capim": (.125, .178, .050), "hist_capim_seco": (.158, .182, .064)})       # mais claros que os do Mundo: de lado, o capim faz sombra em si mesmo
    castelo.TIPO.update({"hist_capim": "folha", "hist_capim_seco": "folha"})

INTRO, ENTRADA = (1640, 1720), (1640, 2360)
TETO, TETO_TOTAL = 350_000, 1_600_000        # bytes, por arquivo e na soma
ALVO = 316_000                               # o JPEG procura a maior qualidade abaixo disto
FONTES = ("historia.py", "historia_ruina.py", "atlas.py", "mapa.py", "castelo.py", "aliado.py", "castelos_mapa.py", "tecnologias.py", "predios/barracks.py", "predios/watchtower.py")


# ------------------------------------------------------------------ céu, neblina e fumaça
def horizonte(N, d, c):
    """Cor do horizonte na direção d: a da neblina, puxada para o brilho do lado do sol."""
    s = Vector(c["brilho_em"]).normalized()
    g = N.conta("POWER", N.conta("MAXIMUM", N.n("VectorMath", {"operation": "DOT_PRODUCT"}, i0=d, i1=tuple(s)).outputs["Value"], 0.), c.get("brilho_foco", 9.))
    return N.mistura(N.conta("MULTIPLY", g, c.get("brilho_forca", .9)), c["horizonte"], c["brilho"])


def ceu(sc, c):
    sc.world = w = bpy.data.worlds.new("ceu_historia")
    w.use_nodes = True
    N = Nos(w)
    d = N.n("TexCoord").outputs["Generated"]
    p = N.n("SeparateXYZ", i0=d)
    z = p.outputs[2]
    base = N.mistura(N.faixa(z, 0., c.get("topo_em", .42)), horizonte(N, d, c), c["topo"])
    if "disco" in c:
        perto = N.n("VectorMath", {"operation": "DOT_PRODUCT"}, i0=d, i1=tuple(Vector(c["brilho_em"]).normalized())).outputs["Value"]
        base = N.mistura(N.faixa(perto, *c.get("disco_em", (.99940, .99972))), base, c["disco"])
    k = N.conta("ADD", N.conta("MAXIMUM", z, 0.), .16)
    q = N.n("CombineXYZ", i0=N.conta("DIVIDE", p.outputs[0], k), i1=N.conta("DIVIDE", p.outputs[1], k), i2=c.get("ceu_semente", 3.)).outputs[0]
    r = lambda e, dt, v=q: N.n("TexNoise", Vector=v, Scale=e, Detail=dt, Roughness=.56, Distortion=.35).outputs[0]
    a, b = c["nuvens"]
    corpo = r(c.get("nuvem_escala", .9), 8.)
    lado = N.n("VectorMath", {"operation": "ADD"}, i0=q, i1=tuple(Vector((c["brilho_em"][0], c["brilho_em"][1], 0)).normalized() * .22)).outputs[0]
    luz = N.faixa(N.conta("SUBTRACT", corpo, r(c.get("nuvem_escala", .9), 5., lado)), -.10, .12)        # borda acesa do lado do sol
    nuvem = N.mistura(luz, c["nuvem_sombra"], c["nuvem_luz"])
    forca = N.conta("MULTIPLY", N.faixa(corpo, a, b), N.faixa(z, .0, .10, .0, c.get("nuvem_forca", .85)))
    visto = N.n("Background", Color=N.mistura(forca, base, nuvem), Strength=1.)
    luzes = N.n("Background", Color=N.mistura(N.faixa(z, -.1, .7), c["luz_baixa"], c["luz_alta"]), Strength=c["luz"])
    mix = N.n("MixShader", i0=N.n("LightPath").outputs["Is Camera Ray"])
    N.t.links.new(luzes.outputs[0], mix.inputs[1])
    N.t.links.new(visto.outputs[0], mix.inputs[2])
    N.n("OutputWorld", i0=mix.outputs[0])


def enevoar(c):
    """Neblina no fim de cada material: cresce com a distância e é mais densa perto do chão. Só a câmera a vê."""
    longe, baixo, alto, inicio = c["nevoa"]         # densidade geral, densidade rente ao chão, altura em que ela cai a 1/e, distância livre
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.get("sem_nevoa"):
            continue
        mat.cycles.emission_sampling = "NONE"       # o fogo ilumina pelas lâmpadas da cena
        t = mat.node_tree
        saida = next((n for n in t.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if saida is None or not saida.inputs[0].links:
            continue
        N = Nos.__new__(Nos)
        N.t = t
        alvo = saida.inputs[0]
        if alvo.links[0].from_node.type == "MIX_SHADER":     # base que se desfaz na grama: a neblina entra só na parte opaca
            alvo = alvo.links[0].from_node.inputs[1]
        luz = alvo.links[0].from_socket
        geo = N.n("NewGeometry")
        d = N.conta("MAXIMUM", N.conta("SUBTRACT", N.n("CameraData").outputs["View Distance"], inicio), 0.)
        z = N.conta("MAXIMUM", N.n("SeparateXYZ", i0=geo.outputs["Position"]).outputs[2], 0.)
        r = N.faixa(N.n("TexNoise", Vector=geo.outputs["Position"], Scale=c.get("nevoa_escala", .05), Detail=3.).outputs[0], .32, .68, .45, 1.5)
        dens = N.conta("ADD", longe, N.conta("MULTIPLY", N.conta("MULTIPLY", N.conta("EXPONENT", N.conta("MULTIPLY", z, -1 / alto)), baixo), r))
        f = N.conta("SUBTRACT", 1., N.conta("EXPONENT", N.conta("MULTIPLY", N.conta("MULTIPLY", d, dens), -1.)))
        f = N.conta("MULTIPLY", f, N.n("LightPath").outputs["Is Camera Ray"])
        dir_ = N.n("VectorMath", {"operation": "SCALE"}, i0=geo.outputs["Incoming"], Scale=-1.).outputs[0]
        mix = N.n("MixShader", i0=f)
        t.links.new(luz, mix.inputs[1])
        t.links.new(N.n("Emission", Color=horizonte(N, dir_, c), Strength=1.).outputs[0], mix.inputs[2])
        t.links.new(mix.outputs[0], alvo)


def fumaca(sc, x, y, z, larg, alt, cor, forca, semente, vento=.25, base=.10, faixa=False, escala=3.4):
    """Plano virado para a câmera. Coluna que sobe, abre e se inclina com o vento; faixa=True é um banco de névoa deitado."""
    mat = bpy.data.materials.new(f"fumaca{semente}")
    mat.use_nodes = True
    mat["sem_nevoa"] = 1
    mat.cycles.emission_sampling = "NONE"
    N = Nos(mat)
    s = N.n("SeparateXYZ", i0=N.n("UVMap").outputs[0])
    u, v = s.outputs[0], s.outputs[1]
    p = N.n("CombineXYZ", i0=N.conta("MULTIPLY", u, escala * larg / alt), i1=N.conta("MULTIPLY", v, escala * (1. if faixa else .8)), i2=float(semente)).outputs[0]
    r = N.n("TexNoise", Vector=p, Scale=1., Detail=7., Roughness=.58, Distortion=.7).outputs[0]
    if faixa:
        lado = N.conta("MULTIPLY", N.faixa(N.conta("ABSOLUTE", N.conta("SUBTRACT", u, .5)), .5, .2), N.faixa(N.conta("ABSOLUTE", N.conta("SUBTRACT", v, .5)), .5, .05))
        a = N.conta("MULTIPLY", N.faixa(r, .30, .72), lado)
    else:
        ginga = N.conta("MULTIPLY", N.conta("SUBTRACT", N.n("TexNoise", Vector=N.n("CombineXYZ", i0=float(semente), i1=N.conta("MULTIPLY", v, 4.)).outputs[0], Scale=1., Detail=2.).outputs[0], .5), .22)
        eixo = N.conta("ADD", N.conta("ADD", .32 if vento > 0 else .68, ginga), N.conta("MULTIPLY", N.conta("POWER", v, 1.4), vento * 1.5))
        abre = N.conta("ADD", base, N.conta("MULTIPLY", v, .30))
        lado = N.faixa(N.conta("DIVIDE", N.conta("ABSOLUTE", N.conta("SUBTRACT", u, eixo)), abre), 1.15, .0)
        a = N.conta("MULTIPLY", N.faixa(N.conta("ADD", r, N.conta("MULTIPLY", lado, .62)), .66, .96), N.conta("MULTIPLY", N.faixa(lado, 0., .3), N.faixa(v, 1., .35)))
        a = N.conta("MULTIPLY", a, N.faixa(v, 0., .07))
    claro = N.mistura(N.faixa(r, .35, .70), cor[0], cor[1])
    if len(cor) > 2:                                 # o pé da coluna recebe a luz do fogo
        claro = N.mistura(N.faixa(v, .20, .02), claro, cor[2])
    mix = N.n("MixShader", i0=N.conta("MULTIPLY", a, forca))
    N.t.links.new(N.n("BsdfTransparent").outputs[0], mix.inputs[1])
    N.t.links.new(N.n("Emission", Color=claro, Strength=1.).outputs[0], mix.inputs[2])
    N.n("OutputMaterial", i0=mix.outputs[0])
    me = bpy.data.meshes.new(mat.name)
    b = 0 if not faixa else -alt / 2
    me.from_pydata([(-larg / 2, 0, b), (larg / 2, 0, b), (larg / 2, 0, b + alt), (-larg / 2, 0, b + alt)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    me.materials.append(mat)
    ob = bpy.data.objects.new(mat.name, me)
    ob.location = (x, y, z)
    d = Vector((x, y, 0)) - Vector((*sc.camera.location.xy, 0))
    ob.rotation_euler.z = math.atan2(d.y, d.x) - math.pi / 2
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    sc.collection.objects.link(ob)


def chao(c, x, y):
    return float(c["lugar"].em(np.array([float(x)]), np.array([float(y)]))["z"][0])


def liso(k, graus=34):
    """Alisa o que é redondo e mantém viva a quina."""
    k.me.shade_smooth()
    k.me.set_sharp_from_angle(angle=math.radians(graus))
    return k


def lampada(sc, x, y, z, watts, cor=(1., .38, .09), raio=.5):
    ob = bpy.data.objects.new("lampada", bpy.data.lights.new("lampada", "POINT"))
    ob.data.energy, ob.data.color, ob.data.shadow_soft_size, ob.location = watts, cor, raio, (x, y, z)
    sc.collection.objects.link(ob)


# ------------------------------------------------------------------ cena
def montar(c, escala, amostras, cpu):
    w, h = (round(q * escala) for q in c["px"])
    sc = castelo.cena(w, h, 10., 0., amostras, cpu)
    sc.render.film_transparent = False
    sc.render.image_settings.color_mode = "RGB"
    sc.cycles.transparent_max_bounces = 16
    sc.view_settings.exposure = c.get("exposicao", .12)
    cam, sol = sc.camera, bpy.data.objects["sol"]
    cam.data.type, cam.data.angle = "PERSP", math.radians(c["fov"])
    cam.data.clip_end = 3000
    cam.location = c["camera"]
    cam.rotation_euler = (Vector(c["alvo"]) - Vector(c["camera"])).to_track_quat("-Z", "Y").to_euler()
    sol.rotation_euler = (-Vector(c["sol"])).to_track_quat("-Z", "Y").to_euler()
    sol.data.energy, sol.data.color, sol.data.angle = c["sol_forca"], c["sol_cor"], math.radians(c.get("sol_mole", 2.5))
    ceu(sc, c)
    if "terreno" in c:
        paisagem(c)
    c["faz"](sc, c)
    enevoar(c)
    return sc


def manchar(x, y, raio, cor, forca=1., solto=.5):
    """Mancha irregular no chão: cinza do incêndio ou terra pisada."""
    mat = bpy.data.materials["relevo_atlas"]
    N = Nos.__new__(Nos)
    N.t = mat.node_tree
    alvo = next(n for n in N.t.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    pos = N.n("NewGeometry").outputs["Position"]
    r = lambda e: N.n("TexNoise", Vector=pos, Scale=e, Detail=5., Roughness=.62).outputs[0]
    d = N.n("VectorMath", {"operation": "DISTANCE"}, i0=N.n("VectorMath", {"operation": "MULTIPLY"}, i0=pos, i1=(1., 1., 0.)).outputs[0], i1=(x, y, 0.)).outputs["Value"]
    f = N.conta("ADD", N.conta("DIVIDE", d, raio), N.conta("MULTIPLY", N.conta("SUBTRACT", N.conta("ADD", r(.16), N.conta("MULTIPLY", r(1.1), .5)), .75), solto * 2))
    tom = N.mistura(N.faixa(r(.9), .35, .65), esc(cor, .65), esc(cor, 1.3))
    N.t.links.new(N.mistura(N.faixa(f, 1.12, .82, 0., forca), alvo.links[0].from_socket, tom), alvo)


class Terreno:
    """O lugar de atlas.py com a serra refeita: picos largos gastos por chuva simulada, bancos de rocha e sulco de carroça na estrada."""

    def __init__(self, L0, n=470):
        self.L, self.L0 = Lugar({k: v for k, v in L0.items() if k != "serras"}), L0      # colina, rio e campo continuam de atlas.py
        self.estradas, self.rios, self.picos = self.L.estradas, self.L.rios, []
        R = random.Random(L0["semente"])
        for p, altura, base, q in L0.get("serras", ()):
            c = atlas.curva(p)
            for i in range(q):
                t = (i + R.uniform(.25, .75)) / q
                x, y = c[int(t * (len(c) - 1))]
                a = altura * (.62 + .38 * math.sin(math.pi * t)) * R.uniform(.62, 1.)
                self.picos.append((x + R.gauss(0, base * .2), y + R.gauss(0, base * .24), a, max(a * L0.get("talude", .98), base * (.55 + .45 * a / altura))))
        if not self.picos:
            return
        P = np.array(self.picos)
        self.s = P[:, 2].max() / 11.         # a chuva de mapa.py foi acertada para montanhas de uns 11 de altura
        m = P[:, 3].max() * 1.3
        self.x0, self.y0 = P[:, 0].min() - m, P[:, 1].min() - m
        lado = max(P[:, 0].max() + m - self.x0, P[:, 1].max() + m - self.y0)
        self.d = lado / (n - 1)
        x, y = np.meshgrid(self.x0 + np.arange(n) * self.d, self.y0 + np.arange(n) * self.d)
        k, sem = 1 / (self.s * 6), L0["semente"]
        dx, dy = (e + self.s * 1.9 * atlas.fractal(x * k, y * k, sem + q, 4) for e, q in ((x, 12), (y, 13)))
        Z = np.zeros(x.shape)
        for a, b, alt, base in self.picos:
            q = np.clip(1 - np.hypot(dx - a, dy - b) / (base * 1.24), 0, 1)
            Z = np.maximum(Z, alt * 1.06 * q ** 1.22)
        Z = Z * (.74 + .62 * atlas.arestas(x * k * 1.3, y * k * 1.3, sem + 20, 4)) / self.s
        Z, self.agua = mapa._erodir(Z, self.d / self.s, 14, .036, .04)
        t = (Z + .012 * (x + .6 * y) / self.s * 6 + .8 * atlas.fractal(x * k * .8, y * k * .8, sem + 31, 3)) / 1.05
        r = t - np.floor(t)
        self.Z = np.maximum(0, Z + .42 * (np.clip((r - .5) / .3, 0, 1) - r) * np.clip(Z - .5, 0, 1)) * self.s

    def em(self, x, y):
        G, e = self.L.em(x, y), self.L0["estrada"]
        G["trilho"] = np.minimum(np.min([np.full(x.shape, 1e3)] + [atlas.distancia(x, y, q)[0] for q in self.estradas], 0) / e, 9)
        seco = suave(G["rio"], -.2, .8)
        G["z"] = G["z"] - seco * (.07 * np.exp(-((G["trilho"] - .5) / .17) ** 2) + .05 * (1 - suave(G["trilho"], .8, 1.2)))
        G["agua"] = np.zeros(x.shape)
        if self.picos:
            n = len(self.Z)
            u, v = np.clip((x - self.x0) / self.d, 0, n - 1.001), np.clip((y - self.y0) / self.d, 0, n - 1.001)
            i, j = u.astype(int), v.astype(int)
            u, v = u - i, v - j
            le = lambda A: (A[j, i] * (1 - u) + A[j, i + 1] * u) * (1 - v) + (A[j + 1, i] * (1 - u) + A[j + 1, i + 1] * u) * v
            z, G["agua"] = le(self.Z), le(self.agua)
            k = 1 / self.s
            z = z + self.s * (.34 * atlas.fractal(x * k * 1.3, y * k * 1.3, 5, 5) + .34 * (atlas.arestas(x * k * 1.5, y * k * 1.5, 8, 4) - .3)) * np.clip(z * k, 0, 1)
            G["serra"] = np.clip(z / (self.s * 11), 0, 1) ** .8
            G["z"] = G["z"] * (1 - suave(z, 0, self.s)) + z
        return G


def gastar(L0, s):
    """O que falta ao chão de atlas.py visto de perto: capim de umidade desigual, rocha em camadas e estrada com sulcos."""
    mat = bpy.data.materials["relevo_atlas"]
    N = Nos.__new__(Nos)
    N.t = mat.node_tree
    b = next(n for n in N.t.nodes if n.type == "BSDF_PRINCIPLED")
    velha = b.inputs["Base Color"].links[0].from_socket
    geo = N.n("NewGeometry")
    pos = geo.outputs["Position"]
    at = lambda nome: N.n("Attribute", {"attribute_name": nome}).outputs["Fac"]
    r = lambda e, d=5., v=pos: N.n("TexNoise", Vector=v, Scale=e, Detail=d, Roughness=.62).outputs[0]
    esticar = lambda v, *k: N.n("Mapping", i0=v, Scale=k).outputs[0]
    vezes, mais = lambda a, b_: N.conta("MULTIPLY", a, b_), lambda a, b_: N.conta("ADD", a, b_)
    meio = lambda v, k: vezes(N.conta("SUBTRACT", v, .5), k)

    # campo: manchas largas de seca, baixadas úmidas, fios de capim e falhas de terra
    fio = N.n("TexNoise", Vector=esticar(pos, 6., 2., 1.), Scale=1.2, Detail=5., Roughness=.7).outputs[0]
    g = N.mistura(N.faixa(r(.05, 4.), .40, .64, .06, .52), velha, N.mistura(N.faixa(r(.7), .4, .65), (.112, .108, .036), (.190, .165, .072)))
    g = N.mistura(N.faixa(r(.24, 5.), .50, .68, 0, .55), g, (.056, .080, .026))
    g = N.mistura(N.faixa(fio, .52, .74, 0, .55), g, (.205, .195, .085))
    g = N.mistura(N.faixa(fio, .46, .28, 0, .5), g, (.046, .060, .021))
    terra = N.mistura(N.faixa(r(4.6), .38, .64), (.092, .064, .039), (.205, .152, .098))
    g = N.mistura(vezes(N.faixa(r(.19), .575, .66), N.faixa(r(2.7), .36, .56, 0, .6)), g, terra)
    c = N.mistura(N.conta("MAXIMUM", at("rocha"), at("areia")), g, velha)

    # serra: camadas inclinadas, fendas, cascalho nos sulcos, capim onde é manso e neve em línguas
    v = N.n("VectorMath", {"operation": "SCALE"}, i0=pos, Scale=1. / s).outputs[0]
    z = N.n("SeparateXYZ", i0=v).outputs[2]
    nx, _, nz = N.n("SeparateXYZ", i0=geo.outputs["Normal"]).outputs
    agua = at("agua")
    camada = N.n("TexNoise", Vector=esticar(v, .16, .20, 2.3), Scale=1.25, Detail=5., Roughness=.7, Distortion=.35).outputs[0]
    fenda = N.n("TexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=esticar(v, 1.6, 1.6, .6), Scale=1.1, Randomness=1.).outputs[0]
    p = N.mistura(N.faixa(camada, .36, .62), (.062, .061, .062), (.225, .207, .182))
    p = N.mistura(N.faixa(camada, .60, .68, 0, .7), p, (.165, .122, .082))
    p = N.mistura(N.faixa(r(.6, 4., v), .45, .7, 0, .5), p, (.130, .133, .138))
    p = N.mistura(N.faixa(r(4., 6., v), .50, .70, 0, .6), p, (.046, .043, .040))
    p = N.mistura(N.faixa(fenda, .05, .0, 0, .5), p, (.030, .025, .021))
    solto = vezes(N.faixa(agua, .42, .66), N.faixa(nz, .42, .62))
    p = N.mistura(solto, p, N.mistura(N.faixa(r(7., 4., v), .4, .62), (.125, .112, .093), (.270, .243, .200)))
    manso = mais(nz, meio(r(1.3, 5., v), .42))
    alto = mais(z, meio(r(.8, 5., v), 3.4))
    relva = N.mistura(N.faixa(r(1.1, 5., v), .4, .66), (.045, .058, .020), (.120, .112, .045))
    p = N.mistura(vezes(N.faixa(manso, .55, .74), N.faixa(alto, 5.2, 2.2)), p, relva)
    frio = mais(mais(z, meio(r(1., 5., v), 3.6)), mais(vezes(agua, 3.2), vezes(nx, 1.2)))
    q = L0["neve"] / s
    p = N.mistura(vezes(N.faixa(frio, q + 1.4, q + 2.4), N.faixa(manso, .36, .56)), p, L0.get("neve_cor", (.74, .77, .82)))
    c = N.mistura(at("rocha"), c, p)

    # estrada: dois sulcos úmidos, o meio com capim e a beira comida pelo campo
    t = mais(at("trilho"), mais(meio(r(.55, 3.), .55), meio(r(3.4), .42)))
    barro = N.mistura(N.faixa(r(1.1), .34, .66), (.160, .115, .072), (.310, .236, .152))
    barro = N.mistura(N.faixa(r(6.5, 6.), .50, .72, 0, .6), barro, (.110, .080, .052))
    cel = N.n("TexVoronoi", Vector=pos, Scale=2.6, Randomness=1.)
    seixo = vezes(N.faixa(N.n("SeparateColor", i0=cel.outputs["Color"]).outputs[0], .74, .78), N.faixa(cel.outputs[0], .20, .13))
    barro = N.mistura(vezes(seixo, .85), barro, (.270, .245, .205))
    s_ = vezes(N.faixa(N.conta("ABSOLUTE", N.conta("SUBTRACT", mais(at("trilho"), meio(r(.8, 3.), .18)), .5)), .20, .07), N.faixa(r(.45, 3.), .32, .60, .15, .85))
    barro = N.mistura(s_, barro, (.088, .063, .041))
    barro = N.mistura(vezes(N.faixa(t, .26, .04), N.faixa(r(1.5), .42, .56, 0, .8)), barro, g)
    pista = N.faixa(t, 1.16, .90)
    c = N.mistura(pista, c, barro)
    N.t.links.new(c, b.inputs["Base Color"])

    h = mais(vezes(camada, 1.2), mais(vezes(N.faixa(fenda, 0., .12), .3), vezes(r(3.4, 6., v), .8)))
    antes = b.inputs["Normal"].links[0].from_socket
    baixo = N.n("Bump", Strength=.7, Distance=.16, Height=mais(vezes(fio, .8), mais(vezes(seixo, .5), r(2.2, 6.))), Normal=antes).outputs[0]
    N.t.links.new(N.n("Bump", Strength=N.faixa(at("rocha"), 0., 1., 0., .85), Distance=.24 * s, Height=h, Normal=baixo).outputs[0], b.inputs["Normal"])


def pintar_rio():
    """Água com fundo: areia à vista na beira, verde-escura no meio, e o céu refletido em pequenas ondas da corrente."""
    N = barracks.novo("agua_historia")
    if not N:
        return
    pos = N.n("NewGeometry").outputs["Position"]
    r = lambda e, d=4.: barracks.ruido(N, e, d, pos)
    f = N.conta("ADD", N.n("Attribute", {"attribute_name": "fundo"}).outputs["Fac"], N.conta("MULTIPLY", N.conta("SUBTRACT", r(.35), .5), .35))
    c = N.mistura(N.faixa(f, .02, .34), (.110, .088, .050), (.030, .062, .052))
    c = N.mistura(N.faixa(f, .30, .85), c, (.008, .028, .032))
    onda = N.conta("ADD", r(1.3, 5.), N.conta("MULTIPLY", r(.35, 2.), .8))
    espuma = N.conta("MULTIPLY", N.faixa(f, .16, .02), N.faixa(r(2.2, 6.), .56, .70, 0, .45))
    c = N.mistura(espuma, c, (.45, .44, .38))
    N.n("OutputMaterial", i0=N.n("BsdfPrincipled", Base_Color=c, Roughness=.10, IOR=1.33, Normal=N.n("Bump", Strength=.22, Distance=.22, Height=onda).outputs[0]).outputs[0])


def copada(m, h, r, mat):
    """Árvore larga vista de perto: ramos à mostra e muitos punhados pequenos de folha, com vãos por onde passa o céu."""
    R = m.r
    m.viga("mapa_tronco", (0, 0, -.15), (.04 * h, 0, h * .34), .15 * r + .05)
    for i in range(24):
        a, k, t = i * 2.4 + R.uniform(-.5, .5), R.uniform(.15, 1.) ** .6, R.uniform(0, 1)
        larga = r * math.sin(math.pi * (.16 + .74 * t)) ** .7
        q = r * R.uniform(.19, .33)
        c = (.04 * h + (larga - q * .7) * k * math.cos(a), (larga - q * .7) * k * math.sin(a), h * (.36 + .58 * t) + R.uniform(-.05, .05) * h)
        if i % 3 == 0:
            m.viga("mapa_tronco", (.04 * h, 0, h * R.uniform(.26, .40)), c, .04 * r + .015)
        mapa._lobo(m, c, (q * 1.15, q * 1.15, q * .72), 110, .10 + .035 * r, mat, .16 * t - .04)


def desbotar(nome, sat, valor=1.):
    """Tira a cor de fábrica de um material sem mexer no desenho dele."""
    mat = bpy.data.materials.get(nome)
    if not mat:
        return
    N = Nos.__new__(Nos)
    N.t = mat.node_tree
    alvo = next(n for n in N.t.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    if alvo.links:
        N.t.links.new(N.n("HueSaturation", Saturation=float(sat), Value=valor, Color=alvo.links[0].from_socket).outputs[0], alvo)


class ObraMiuda(castelo.MalhaGasta if bpy else object):
    """O kit do castelo do Mundo com telha e pedra no tamanho certo para uma vista de perto; a silhueta é a mesma."""

    def telhas(self, mat, p0, p1, p2, p3, tw=.2, th=.26, esp=.045, forro="madeira", solto=.012):
        super().telhas(mat, p0, p1, p2, p3, tw * .58, th * .58, esp * .72, forro, .022)

    def saltos(self, w, z0, z1, mat="bloco", dens=1.2, livre=None):
        R = self.r
        for _ in range(int(w * (z1 - z0) * dens * 1.5)):
            l = R.uniform(.12, .26)
            x, z = R.uniform(-w / 2 + l / 2, w / 2 - l / 2), z0 + .105 * R.randrange(max(1, int((z1 - z0) / .105)))
            if not (livre and livre(x, z)):
                self.caixa(mat, (x, 0, z), (l, R.uniform(.02, .055), .098), .014)


def castelo_de_perto(tipo):
    """O castelo do Mundo com fiadas e telhas menores: nas do mapa, feitas para 110 px, cada bloco teria mais de um metro."""
    import aliado, castelos_mapa
    barracks.pedra_velha("mapa_pedra", (.86, .76, .59), (.50, .415, .305), (.135, .108, .078), .30, .135)
    barracks.pedra_velha("mapa_pe", (.40, .35, .28), (.225, .195, .155), (.072, .060, .046), .34, .15)
    antes = castelos_mapa.MalhaGasta, aliado.MalhaGasta
    castelos_mapa.MalhaGasta = aliado.MalhaGasta = ObraMiuda
    try:
        return mapa.PECAS[f"map_castle_{tipo}"]["modelo"]()
    finally:
        castelos_mapa.MalhaGasta, aliado.MalhaGasta = antes


def paisagem(c):
    """Terreno, água, castelos, mata e capim no campo de visão, com a malha mais fina perto da câmera."""
    L0 = dict(copa=2., predio=1., estrada=1.2, neve=99, castelos=[], semente=5) | c["terreno"]
    L, (cx, cy, _) = Terreno(L0), c["camera"]
    abre = math.tan(math.radians(c["fov"] / 2)) * 1.25
    perto, longe = c["alcance"]
    d = np.geomspace(perto, longe, 860)[:, None]
    u = np.linspace(-1, 1, 760)[None]
    x, y = cx + u * (d * abre + 5), cy + d + 0 * u
    G = L.em(x, y)
    atlas.pintar_chao(False)
    e = L0["estrada"]
    gastar(L0, getattr(L, "s", 1.))
    longe_ = np.zeros(x.shape)
    campos = {"colina": suave(G["colina"], -.06, .14), "mata": suave(G["mata"], -.08, .1), "rocha": suave(G["serra"], .015, .09), "neve": longe_, "estrada": longe_,
              "areia": 1 - suave(G["beira"], .25, 1.9), "trilho": np.where(G["rio"] > .2, G["trilho"], 9), "agua": G["agua"]}
    for q in L0.get("manchas", ()):
        manchar(*q)
    atlas.grade("chao", "relevo_atlas", x, y, G["z"], campos)
    if L0.get("rios"):
        pintar_rio()
        atlas.grade("agua", "agua_historia", x, y, np.full(x.shape, atlas.NIVEL), {"fundo": suave(-G["rio"], .0, 2.4)})
    feitos = {}
    for (tipo, a, b), giro in zip(L0["castelos"], L0.get("giros", [-45] * 9)):
        if tipo in ("clareira",):
            continue
        if tipo not in feitos:
            feitos[tipo] = Carimbo(castelo_de_perto(tipo), tipo)
        feitos[tipo].em(a, b, .16, giro, L0["predio"] * L0.get("porte", {}).get(tipo, 1.))
    for q in ("mapa_telha_azul", "mapa_cume_azul", "mapa_pano_azul"):          # de perto e ao sol, o azul do mapa volta a parecer de fábrica
        desbotar(q, c.get("azul", .62))
    vaos = atlas.pontes(L0, L, mapa)

    # mata: as árvores do Mundo, em alturas e larguras desiguais
    k, S, R = L0.get("arvore", 1.), np.random.default_rng(L0["semente"]), random.Random(L0["semente"])
    pinhos = [um(lambda m: mapa.conifera(m, 0, 0, h_, r_), 50 + i, f"pinho{i}") for i, (h_, r_) in enumerate(((3.5, 1.), (4.4, 1.15), (5.4, 1.25), (4.0, 1.1), (6.1, 1.3), (4.8, 1.)))]
    copas = [um(lambda m: copada(m, h_, r_, mat), 60 + i, f"copa{i}") for i, (h_, r_, mat) in enumerate(((2.7, 1.2, "mapa_copa_verde"), (3.1, 1.4, "mapa_copa_oliva"), (3.7, 1.5, "mapa_copa_salgueiro"), (2.8, 1.45, "mapa_copa_oliva"), (3.3, 1.2, "mapa_copa_clara"), (4., 1.6, "mapa_copa_verde")))]
    secas = [um(lambda m: mapa.tronco_seco(m, 0, 0, h_), 65 + i, f"seca{i}") for i, h_ in enumerate((3.4, 2.6))]
    moitas = [um(lambda m: mapa.arbusto(m, 0, 0, .5), 70 + i, f"moita{i}") for i in range(5)]
    pedra = [liso(um(lambda m: mapa._pedras(m, 6, .1, 1.1, (.2, 1.)), 80 + i, f"pedra{i}"), 50) for i in range(5)]

    def touceiras(m):
        for _ in range(9):
            x, y, alto = m.r.gauss(0, .55), m.r.gauss(0, .55), m.r.uniform(.12, .34)
            seco = m.r.random() < .45
            for _ in range(m.r.randint(9, 18)):
                a, h, u, v = m.r.gauss(-.3, 1.1), alto * m.r.uniform(.5, 1.2), x + m.r.gauss(0, .10), y + m.r.gauss(0, .10)
                dx, dy = math.cos(a), math.sin(a)
                m.faces("hist_capim_seco" if seco else "hist_capim", [(u - dy * .016, v + dx * .016, 0), (u + dy * .016, v - dx * .016, 0), (u + dx * h * .22, v + dy * h * .22, h * .65), (u + dx * h * .6, v + dy * h * .6, h)], [(0, 1, 2), (2, 1, 3)])
    tufos = [um(touceiras, 90 + i, f"tufo{i}") for i in range(7)]
    torta = lambda q: (q * R.uniform(.82, 1.15), q * R.uniform(.82, 1.15), q * R.uniform(.82, 1.25))
    fundo = L0.get("mata_ate", 220)
    p = L0["copa"] * .80
    meia = abre * fundo + 8
    gx, gy = np.meshgrid(np.arange(cx - meia, cx + meia, p), np.arange(cy + perto, cy + fundo, p * 1.08))
    gx, gy = (gx + S.uniform(-.48, .48, gx.shape) * p).ravel(), (gy + S.uniform(-.48, .48, gy.shape) * p).ravel()
    ve = np.abs(gx - cx) < (gy - cy) * abre + 6
    gx, gy = gx[ve], gy[ve]
    fora = lambda a, b: np.min([np.full(a.shape, 99.)] + [np.hypot(a - i, b - j) for i, j in vaos], 0) > 5.5 * e
    livre = lambda g: (g["beira"] > .9) & (g["estrada"] > e + .9 * k) & (g["castelo"] > L0.get("clareira", 4.1)) & (g["z"] > -.1)
    g = L.em(gx, gy)
    tipo = ruido(gx * .09, gy * .09, L0["semente"] + 60) + 1.6 * suave(g["serra"], 0, .2) + L0.get("pinhal", 0.)
    clarao = ruido(gx * .12, gy * .12, L0["semente"] + 61) < .34          # a mata tem falhas
    pe = (g["serra"] > .03) & (g["serra"] < L0.get("subida", .36)) & (S.random(gx.shape) < .62 * (1 - g["serra"] / L0.get("subida", .36)) + .1)
    cheio = livre(g) & fora(gx, gy) & (((g["mata"] > 0) & (g["serra"] < .3) & clarao) | pe)
    for a, b, zz, q in zip(gx[cheio], gy[cheio], g["z"][cheio] - 1.1 * suave(g["serra"][cheio], .05, .3), tipo[cheio]):      # na encosta o tronco entra na rocha
        (R.choice(secas) if R.random() < .025 else R.choice(pinhos) if q + R.gauss(0, .16) > .12 else R.choice(copas)).em(a, b, zz - .15, R.uniform(0, 360), torta(k * R.uniform(.62, 1.24)))

    def espalhar(n, ate, grupo, onde, faz, solto=1.5):
        b = cy + perto + (ate - perto) * S.uniform(0, 1, n) ** .6
        a = cx + S.uniform(-1, 1, n) * ((b - cy) * abre + 3)
        a, b = np.repeat(a, grupo) + S.normal(0, solto, n * grupo), np.repeat(b, grupo) + S.normal(0, solto, n * grupo)
        q = L.em(a, b) | {"x": a, "y": b}
        for i in np.flatnonzero(livre(q) & fora(a, b) & onde(q)):
            faz(a[i], b[i], q["z"][i])
    aberto = lambda q: (q["mata"] < -.02) & (q["serra"] < .02)
    espalhar(L0.get("soltas", 60), fundo, 2, aberto, lambda a, b, zz: R.choice(pinhos if L0.get("pinhal", 0) > .3 else copas + copas + pinhos[:1]).em(a, b, zz - .1, R.uniform(0, 360), torta(k * R.uniform(.6, 1.))))
    espalhar(L0.get("moitas", 70), fundo * .6, 3, lambda q: q["serra"] < .05, lambda a, b, zz: R.choice(moitas).em(a, b, zz - .05, R.uniform(0, 360), torta(k * R.uniform(.5, 1.3))))
    if L0.get("moitas", 70):                 # a mata termina em moita, não em parede de troncos
        espalhar(900, fundo * .7, 1, lambda q: np.abs(q["mata"]) < .12, lambda a, b, zz: R.choice(moitas).em(a, b, zz - .08, R.uniform(0, 360), torta(k * R.uniform(.8, 1.8))))
    espalhar(L0.get("pedras", 50), fundo * .5, 1, lambda q: q["serra"] < .3, lambda a, b, zz: R.choice(pedra).em(a, b, zz - .1, R.uniform(0, 360), torta(k * R.uniform(.35, .95))))
    ate = L0.get("capim_ate", 70)
    pisado = [(q[0], q[1], q[2] * .82) for q in L0.get("manchas", ()) if q[2] < 12]
    inteiro = lambda q: np.min([np.full(q["x"].shape, 9.)] + [np.hypot(q["x"] - a, q["y"] - b) - r_ for a, b, r_ in pisado], 0) > 0
    espalhar(int(L0.get("tufos", 2600) * 1.5), ate, 2, lambda q: (q["serra"] < .1) & (q["beira"] > 1.6) & (q["estrada"] > e * 1.02) & inteiro(q), lambda a, b, zz: R.choice(tufos).em(a, b, zz - .02, R.uniform(0, 360), torta(R.uniform(.55, 1.15))), .8)
    c["lugar"] = L
    print(f"arvores={int(cheio.sum())} objetos={len(bpy.data.objects)}", flush=True)


# ------------------------------------------------------------------ a paliçada na névoa
def _la(nome, cor, trama=70., desgaste=.55):
    """Lã, couro ou pele de perto: desbota nas dobras altas, suja embaixo, sem a sombra larga dos prédios."""
    N = barracks.novo(nome)
    if not N:
        return
    p = N.n("TexCoord").outputs["Object"]
    r = lambda e, d=4.: barracks.ruido(N, e, d, p)
    c = N.mistura(N.faixa(r(5.), .36, .66), esc(cor, .62), esc(cor, 1.32))
    c = N.mistura(N.faixa(r(13., 5.), .52, .70, 0, desgaste), c, esc(cor, .48))
    c = N.mistura(N.faixa(N.n("SeparateXYZ", i0=p).outputs[2], .55, .05, 0, desgaste), c, (.075, .055, .038))
    N.n("OutputMaterial", i0=N.n("BsdfPrincipled", Base_Color=c, Roughness=.95, Normal=N.n("Bump", Strength=.3, Distance=.01, Height=r(trama, 2.)).outputs[0]).outputs[0])


def _materiais_do_acampamento():
    """Tora com casca, tábua cinza de chuva, colmo com musgo e lona encardida, no lugar das cores de fábrica do kit."""
    barracks.envelhecer()
    barracks.pano_velho("azul", (.030, .075, .21))
    barracks.pano_velho("ouro_pano", (.46, .31, .10))
    barracks.madeira_velha("tabua", (.155, .092, .050), (.215, .190, .155))
    barracks.madeira_velha("hist_tora", (.150, .092, .052), (.200, .178, .145))
    barracks.madeira_velha("hist_lavrada", (.285, .190, .105), (.250, .220, .172))
    for nome, cor in (("hist_la_crua", (.32, .27, .195)), ("hist_la_parda", (.150, .098, .060)), ("hist_la_azul", (.072, .092, .120)), ("hist_la_ruiva", (.165, .066, .042)),
                      ("hist_la_verde", (.092, .096, .056)), ("hist_la_escura", (.060, .050, .043)), ("hist_bota", (.055, .034, .021)), ("hist_cabelo", (.050, .030, .018)), ("hist_grisalho", (.23, .21, .185))):
        _la(nome, cor)
    _la("palha", (.27, .215, .125), 40.)
    _la("hist_corda", (.150, .108, .064), 30.)
    _la("hist_remendo", (.250, .195, .125))
    _la("hist_pele", (.43, .255, .170), 30., .12)

    N = barracks.novo("hist_casca")              # casca fendida, lascas claras onde caiu, musgo do lado da sombra
    if N:
        pos, tom = N.n("NewGeometry").outputs["Position"], N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"]
        r = lambda e, d=5.: barracks.ruido(N, e, d)
        fenda = barracks.ruido(N, 1.5, 5., N.n("Mapping", i0=pos, Scale=(5.5, 5.5, .8)).outputs[0])
        c = N.mistura(tom, (.118, .080, .052), (.265, .198, .134))
        c = N.mistura(N.faixa(r(.9), .42, .66, 0, .65), c, (.190, .172, .145))
        c = N.mistura(N.faixa(fenda, .50, .60, 0, .85), c, (.030, .021, .015))
        c = N.mistura(N.conta("MULTIPLY", N.faixa(r(1.3), .585, .63), N.faixa(tom, .35, .75)), c, (.270, .185, .108))
        pe = N.conta("ADD", N.faixa(barracks.altura(N), 1.5, .1, 0., .30), r(1.7))
        c = N.mistura(N.faixa(pe, .60, .78, 0, .8), c, (.062, .075, .026))
        barracks.fechar(N, c, .92, N.conta("SUBTRACT", r(9.), N.faixa(fenda, .48, .60)), .8)
    N = barracks.novo("colmo")
    if N:
        fio = N.n("TexNoise", Vector=N.n("Mapping", i0=N.n("UVMap").outputs[0], Scale=(26., 2.5, 1.)).outputs[0], Scale=1.6, Detail=3.).outputs[0]
        r = lambda e, d=4.: barracks.ruido(N, e, d)
        c = N.mistura(N.n("Attribute", {"attribute_name": "tom"}).outputs["Fac"], (.120, .094, .062), (.330, .262, .168))
        c = N.mistura(N.faixa(r(.55), .38, .64, 0, .8), c, (.200, .180, .148))
        c = N.mistura(N.faixa(fio, .45, .65, 0, .6), c, (.075, .056, .036))
        c = N.mistura(N.faixa(barracks.escorrido(N, 2.4, .4), .50, .68, 0, .6), c, (.085, .070, .050))
        c = N.mistura(N.conta("MULTIPLY", N.faixa(r(.7, 5.), .52, .64), N.faixa(r(4.), .40, .60, 0, .9)), c, (.072, .090, .026))
        barracks.fechar(N, c, .95, fio, .6)
    N = barracks.novo("hist_lona")
    if N:
        p = N.n("TexCoord").outputs["Object"]
        r = lambda e, d=5.: barracks.ruido(N, e, d, p)
        c = N.mistura(N.faixa(r(1.6), .36, .66), (.300, .238, .155), (.470, .392, .275))
        c = N.mistura(N.faixa(r(3.4), .54, .66, 0, .55), c, (.190, .145, .092))
        c = N.mistura(N.faixa(barracks.escorrido(N, 5., .5, p), .50, .68, 0, .6), c, (.165, .132, .090))
        barro = N.conta("ADD", N.faixa(N.n("SeparateXYZ", i0=p).outputs[2], .55, .0, 0., .5), N.conta("MULTIPLY", r(4.), .6))
        c = N.mistura(N.faixa(barro, .42, .72, 0, .9), c, (.105, .078, .050))
        N.n("OutputMaterial", i0=N.n("BsdfPrincipled", Base_Color=c, Roughness=.95, Normal=N.n("Bump", Strength=.35, Distance=.03, Height=r(9.)).outputs[0]).outputs[0])


def casca(m, mat, A, n=14, amassa=0., pregas=0, funda=.085, tom=.5, em_pe=False):
    """Superfície por anéis. A = (centro, raio x, raio y); os anéis seguem o eixo da peça, ou ficam deitados se em_pe."""
    C = [Vector(a[0]) for a in A]
    fase, V = m.r.uniform(0, 99), []
    for i, (c, (_, rx, ry)) in enumerate(zip(C, A)):
        if em_pe:
            u, v = Vector((1, 0, 0)), Vector((0, 1, 0))
        else:
            t = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized()
            u = Vector((0, 1, 0)).cross(t)
            u = u.normalized() if u.length > .05 else Vector((1, 0, 0))
            v = t.cross(u)
        for j in range(n):
            a = 2 * math.pi * j / n
            k = 1 + amassa * noise.noise(Vector((math.cos(a) * 1.6 + fase, math.sin(a) * 1.6, i * .8)))
            k += pregas and funda * i / len(A) * math.sin(pregas * a + fase + .4 * i)
            V.append(tuple(c + u * rx * k * math.cos(a) + v * ry * k * math.sin(a)))
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(A) - 1) for j in range(n)]
    m.faces(mat, V, F + [tuple(range(n - 1, -1, -1)), tuple((len(A) - 1) * n + j for j in range(n))], tom=tom)


def rolico(m, mat, a, b, r, r2=None, n=10, torto=.35):
    """Pau roliço, com nós e barriga, entre dois pontos."""
    a, b, r2, R = Vector(a), Vector(b), r2 or r * .86, m.r
    k = max(3, round((b - a).length / .5))
    P = [(a.lerp(b, i / k) + Vector([R.uniform(-1, 1) * r * torto * (0 < i < k) for _ in range(3)]), *[(r + (r2 - r) * i / k) * R.uniform(.92, 1.08)] * 2) for i in range(k + 1)]
    casca(m, mat, P, n, .22, tom=R.random())


def estaca(m, x, y, h, r, cai=(0, 0)):
    """Tora da paliçada: fora de prumo, com casca e a ponta aberta a machado."""
    R = m.r
    t = (x + cai[0], y + cai[1], h)
    rolico(m, "hist_casca", (x, y, -.15), t, r, r * .9, 10)
    n, g, f = 6, R.uniform(0, 1), r * .93
    alto = r * R.uniform(1.7, 3.)
    V = [(t[0] + f * math.cos(6.283 * (i + g) / n), t[1] + f * math.sin(6.283 * (i + g) / n), h - R.uniform(0, .10)) for i in range(n)]
    m.faces("hist_lavrada", V + [(t[0] + R.uniform(-.4, .4) * r, t[1] + R.uniform(-.4, .4) * r, h + alto)], [(i, (i + 1) % n, n) for i in range(n)], tom=R.random())


def amarra(m, x, y, z, r, voltas=3):
    """Corda em volta de um pau."""
    for i in range(voltas):
        casca(m, "hist_corda", [((x + r * math.cos(a), y + r * math.sin(a), z + i * .045 + .02 * math.sin(a)), .024, .024) for a in np.linspace(0, 6.283, 13)], 5, tom=.4)


def cabana(m, L, D, H, RH, porta=0, janelas=(), luz=True):
    """Cabana de toras com telhado de colmo; a porta fica na frente (-Y)."""
    n = round(H / .23)
    for i in range(n):
        z, R = .11 + i * .23, m.r
        for s in (-1, 1):
            rolico(m, "hist_casca" if R.random() < .6 else "hist_tora", (-L / 2 - R.uniform(.12, .30), s * D / 2, z), (L / 2 + R.uniform(.12, .30), s * D / 2, z), R.uniform(.115, .145), n=9, torto=.2)
            rolico(m, "hist_casca" if R.random() < .6 else "hist_tora", (s * L / 2, -D / 2 - R.uniform(.12, .30), z + .1), (s * L / 2, D / 2 + R.uniform(.12, .30), z + .1), R.uniform(.11, .135), n=9, torto=.2)
    m.casa(L - .1, D - .1, H - .05, RH, "madeira", "palha", .38, .34, oitao="tabua")
    with m.em(porta, -D / 2 - .14):
        m.caixa("madeira", (0, 0, 0), (.80, .12, 1.16), .02)
        for i in range(4):
            m.caixa("tabua", (-.21 + i * .14, -.06, .03), (.13, .06, 1.02 + m.r.uniform(-.03, .03)), .012, tom=m.r.random())
        for z in (.25, .8):
            m.caixa("hist_tora", (0, -.10, z), (.56, .035, .09), .01)
    for x in janelas:
        with m.em(x, -D / 2 - .14, .55):
            m.janela_q(.34, .34, veneziana="madeira", acesa=luz)


def barraca(m, L=1.9, W=1.6, H=1.25):
    """Tenda de lona velha: a cumeeira cede, o pano enruga entre as estacas e a barra arrasta no barro."""
    R, f = m.r, m.r.uniform(0, 9)
    nu, nv = 26, 16

    def pano(s, u, v):
        x = (u - .5) * L * (1 + .05 * v)
        cume = H - .10 * math.sin(math.pi * u) - .03 * math.sin(3 * math.pi * u + f)
        bojo = .13 * math.sin(math.pi * v) * (.6 + .4 * math.sin(math.pi * u))
        ruga = .035 * math.sin(16 * u + 5 * v + f) * v + .05 * noise.noise(Vector((x * 2.2 + f, v * 3.4, s)))
        y = s * (W / 2 * v ** 1.04 - bojo * .75 + ruga)
        return x, y, cume * (1 - v) - bojo * .35 + ruga * .5 + v ** 6 * .09 * abs(math.sin(3 * math.pi * u + f))
    for s in (-1, 1):
        V = [pano(s, i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
        q = nu + 1
        F = [(j * q + i, j * q + i + 1, j * q + q + i + 1, j * q + q + i) for j in range(nv) for i in range(nu)]
        m.faces("hist_lona", V, F if s > 0 else [t[::-1] for t in F], tom=.6)
        for _ in range(1):                       # remendo
            u, v, e = R.uniform(.15, .8), R.uniform(.25, .7), R.uniform(.06, .11)
            m.faces("hist_remendo", [tuple(Vector(pano(s, u + a * e, v + b * e * 1.2)) + Vector((0, s * .012, .012))) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], tom=R.random())
        for u in (0, .34, .67, 1):               # espias e estacas
            p = Vector(pano(s, u, .97))
            e = Vector((p.x * 1.12, p.y + s * .30, 0))
            m.viga("hist_corda", p, e + Vector((0, 0, .08)), .014)
            m.viga("hist_lavrada", e + Vector((0, 0, -.08)), e + Vector((0, s * .05, .15)), .04)
    for x in (-L / 2 - .02, L / 2 + .02):
        for s in (-1, 1):
            rolico(m, "hist_tora", (x, s * W * .54, -.05), (x, -s * .09, H + R.uniform(.12, .26)), .038, n=7)
        amarra(m, x, 0, H - .03, .06, 2)
    rolico(m, "hist_tora", (-L / 2 - .2, 0, H - .02), (L / 2 + .2, 0, H - .02), .034, n=7)
    for x, dobra in ((-L / 2 + .03, .55), (L / 2 - .03, .0)):      # frente com uma aba aberta; fundo fechado
        m.faces("escuro", [(x + (.5 if dobra else -.02), -W / 2 + .12, .0), (x + (.5 if dobra else -.02), W / 2 - .12, .0), (x + (.5 if dobra else -.02), 0, H - .2)], [(0, 1, 2)])
        for s in (-1, 1):
            d = dobra if s < 0 else dobra * .25
            m.faces("hist_lona", [(x, 0, H - .10), (x, s * W * .47, .03), (x - d * .3, s * (W * .47 * d + .02), .02), (x + .05, s * W * .30 * max(d, .4), H * .45)], [(0, 1, 2, 3)] if s > 0 else [(3, 2, 1, 0)], tom=.4)


def torre_de_toras(m, h=4.2, l=.75):
    canto = lambda sx, sy, z: (sx * l * (1 - .16 * z / (h + 1.35)), sy * l * (1 - .16 * z / (h + 1.35)), z)
    for sx in (-1, 1):
        for sy in (-1, 1):
            rolico(m, "hist_casca", canto(sx, sy, -.1), canto(sx, sy, h + 1.35), .115, .085)
    for z in (.5, 2.2):
        for s in (-1, 1):
            for a, b in (((-1, s), (1, s)), ((s, 1), (s, -1))):
                rolico(m, "hist_tora", canto(*a, z), canto(*b, z + 1.45), .055, n=8)
                rolico(m, "hist_tora", canto(*b, z + 1.5), canto(*a, z + 1.5), .055, n=8)
                amarra(m, *canto(*a, z), .12, 2)
    for i in range(9):
        m.caixa("tabua", (-.92 + i * .23, m.r.uniform(-.04, .04), h), (.215, 2.0 + m.r.uniform(-.1, .14), .07), .015, torto=1.5)
    for rot in range(0, 360, 90):
        with m.em(rot=rot):
            for i in range(9):
                if m.r.random() > .06:
                    m.caixa("tabua", (-.88 + i * .22, -.95, h + .02 - m.r.uniform(0, .10)), (.2, .055, .66 + m.r.uniform(-.09, .09)), .012, torto=1.4)
            rolico(m, "hist_tora", (-1.05, -.97, h + .52), (1.05, -.97, h + .52), .05, n=8)
    with m.em(z=h + 1.35):
        m.casa(1.5, 1.5, .02, .95, "madeira", "palha", .42, .3, oitao="tabua")
        with m.em(z=1.15):
            m.flamula(.95, 1.35, .55)


def pessoa(m, esc_=1., tunica="hist_la_parda", calca="hist_la_escura", manto=None, saia=False, capuz=False, cabelo="hist_cabelo", chapeu=False,
           passo=0., curva=.0, bracos="anda", fardo=False, cajado=False):
    """Gente de 1,78 com 7 cabeças e meia, de frente para -Y, em roupa de lã e couro.

    passo = abertura das pernas; curva = quanto o tronco vai à frente."""
    with m.em(esc=esc_):
        tr = lambda x, y, z: (x, y - curva * max(0, z - .9) / .6, z)
        for s in (-1, 1):
            q = (s * .092, 0, .93)
            f = s * passo * .34
            t = (s * .098, -f, .10 + max(0, -f) * .22)
            j = (s * .100, -f * .5 - .045 * bool(passo), .51)
            if not saia:
                casca(m, calca, [(q, .098, .105), (Vector(q).lerp(Vector(j), .5), .083, .088), (j, .062, .066)], 10, .10)
            meio = Vector(j).lerp(Vector(t), .35)
            casca(m, calca if not saia else "hist_la_crua", [(j, .061, .066), (meio, .063, .070)], 10, .08)
            casca(m, "hist_bota", [(meio, .070, .077), (Vector(j).lerp(Vector(t), .75), .054, .060), (t, .046, .055), ((t[0], t[1] - .01, t[2] - .07), .046, .062)], 10, .08)
            pe = 16 if t[2] > .12 else 0
            with tec.pose(m, t[0], t[1] - .065, t[2] - .062, rx=pe):
                m.bola("hist_bota", (0, 0, 0), (.049, .135, .044), 12, .5)
        if saia:
            barra = [((0, .02, .05), .285, .27), ((0, .01, .35), .235, .215), ((0, 0, .75), .185, .165)]
        else:
            barra = [((0, .01, .60), .205, .175), ((0, 0, .80), .180, .150)]
        casca(m, tunica, [*barra, (tr(0, 0, 1.06), .140, .108), (tr(0, 0, 1.20), .158, .115), (tr(0, 0, 1.36), .182, .118), (tr(0, .005, 1.46), .150, .092), (tr(0, .005, 1.51), .068, .064)], 20, .10, 9 if saia else 7, em_pe=True)
        casca(m, "hist_bota", [(tr(0, 0, 1.045), .150, .117), (tr(0, 0, 1.095), .148, .115)], 18, em_pe=True)
        P = {"anda": lambda s: ((s * .245, .03 + s * passo * .05, 1.17), (s * .235, -.09 + s * passo * .20, .93)),
             "aquece": lambda s: ((s * .235, -.10, 1.18), (s * .13, -.36, 1.15)), "leva": lambda s: ((s * .24, -.06, 1.16), (s * .10, -.27, 1.12))}[bracos]
        for s in (-1, 1):
            co, pu = P(s)
            if s > 0 and cajado:
                co, pu = (.26, -.10, 1.18), (.27, -.32, 1.16)
            co, pu, om = Vector(tr(*co)), Vector(tr(*pu)), Vector(tr(s * .170, .005, 1.425))
            casca(m, tunica, [(om, .062, .062), (om.lerp(co, .5), .056, .058), (co, .049, .050), (co.lerp(pu, .6), .044, .045), (pu, .043, .044)], 10, .14)
            m.bola("hist_pele", tuple(pu + (pu - co).normalized() * .055), (.036, .036, .050), 10, .5)
            if s > 0 and cajado:
                x, y = pu.x, pu.y - .02
                rolico(m, "hist_tora", (x + .02, y - .03, .0), (x, y + .04, 1.72), .019, n=7)
        casca(m, "hist_pele", [(tr(0, 0, 1.48), .056, .058), (tr(0, -.012, 1.60), .050, .054)], 12)
        cz = Vector(tr(0, -.022, 1.655))
        with m.em(*cz):
            m.bola("hist_pele", (0, 0, .005), (.074, .092, .118), 16, .5)
            m.bola("hist_pele", (0, -.092, -.012), (.013, .020, .022), 8, .5)
            if capuz:
                casca(m, manto or tunica, [((0, .055, -.20), .150, .125), ((0, .045, -.12), .108, .112), ((0, .030, .0), .103, .112), ((0, .030, .085), .090, .102), ((0, .040, .122), .060, .070), ((0, .048, .138), .018, .022)], 16, .10, em_pe=True)
            else:
                m.bola(cabelo, (0, .020, .028), (.083, .097, .106), 14, .5)
                if cabelo == "hist_grisalho":
                    m.bola(cabelo, (0, -.058, -.082), (.050, .046, .062), 12, .5)
            if chapeu:
                casca(m, "hist_la_escura", [((0, .01, .055), .185, .190), ((0, .01, .068), .178, .182)], 20, .16, em_pe=True)
                casca(m, "hist_la_escura", [((0, .01, .06), .096, .108), ((0, .012, .13), .088, .098), ((0, .02, .165), .060, .066)], 16, .12, em_pe=True)
        if manto:
            vento = m.r.uniform(-.07, .07)
            casca(m, manto, [(tr(0, .012, 1.52), .080, .080), (tr(0, .02, 1.465), .170, .120), (tr(0, .035, 1.36), .225, .160), (tr(vento * .2, .07, 1.05), .235, .185), ((vento * .6, .11, .70), .275, .225), ((vento, .16, .30), .335, .270)], 40, .18, 8, .17, em_pe=True)
        if fardo:
            y0 = -curva * .7
            casca(m, "hist_lona" if fardo == "lona" else "hist_la_parda", [((0, .20 + y0, .98), .10, .07), ((0, .235 + y0, 1.06), .175, .125), ((0, .235 + y0, 1.25), .185, .135), ((0, .20 + y0, 1.42), .135, .10), ((0, .17 + y0, 1.49), .05, .05)], 16, .22, em_pe=True)
            casca(m, "hist_la_ruiva" if fardo == "lona" else "hist_la_crua", [((-.21, .20 + y0, 1.435), .060, .058), ((-.19, .20 + y0, 1.44), .078, .075), ((0, .21 + y0, 1.425), .080, .078), ((.19, .20 + y0, 1.44), .076, .075), ((.21, .20 + y0, 1.435), .058, .058)], 12, .2)
            for s in (-1, 1):
                m.viga("hist_bota", (s * .10, .19 + y0, 1.47), (s * .115, -.095 + y0, 1.36), .03)


def palicada():
    """Primeira paliçada: roda de toras apontadas, portão entre dois pilares, torre de vigia, cabanas de colmo e a fogueira."""
    m, R0, n = Malha(808), 5.6, 14
    R = m.r
    P = [(R0 * math.cos(math.radians(-90 + 360 * (i + .5) / n)), R0 * .86 * math.sin(math.radians(-90 + 360 * (i + .5) / n))) for i in range(n)]
    for a, b in zip(P, P[1:]):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        L, x = (b - a).length, .12
        fora = (b - a).normalized().cross(Vector((0, 0, 1)))
        while x < L:
            r = R.uniform(.105, .165)
            x += r
            p = a.lerp(b, x / L) + fora * R.uniform(-.04, .04)
            estaca(m, p.x, p.y, 1.72 * R.uniform(.86, 1.13), r, (R.gauss(0, .035), R.gauss(0, .035)))
            if R.random() < .30:
                with m.em(*(p + fora * (r + .10)).xy):
                    mapa._touceira(m, 0, 0, .07, 9, R.uniform(.14, .30), R.choice(("mapa_capim", "mapa_capim_seco")))
            if R.random() < .16:
                mapa._rocha(m, *(p + fora * (r + R.uniform(.05, .3))).xy, -.02, R.uniform(.12, .30))
            x += r * .96
        for z, lado in ((1.12, 1), (.55, -1), (1.25, -1)):
            rolico(m, "hist_tora", a + fora * .17 * lado + Vector((0, 0, z)), b + fora * .17 * lado + Vector((0, 0, z + R.uniform(-.06, .06))), .055, n=8)
        for t in (.12, .5, .88):
            p = a.lerp(b, t)
            amarra(m, p.x, p.y, 1.07, .20, 3)
    for q in (P[0], P[-1]):                                            # pilares do portão
        with m.em(*q):
            rolico(m, "hist_casca", (0, 0, -.1), (R.uniform(-.04, .04), 0, 3.0), .25, .21, 14, .2)
            casca(m, "hist_lavrada", [((0, 0, 2.95), .20, .20), ((0, 0, 3.12), .15, .15), ((.02, 0, 3.32), .02, .02)], 8)
            for _ in range(5):
                mapa._rocha(m, R.uniform(-.4, .4), R.uniform(-.4, .3), -.02, R.uniform(.2, .36))
    y = P[0][1]
    rolico(m, "hist_casca", (P[-1][0] - .45, y, 2.66), (P[0][0] + .5, y, 2.70), .145, .125, 12, .2)
    rolico(m, "hist_tora", (P[-1][0] - .3, y, 2.18), (P[0][0] + .3, y, 2.16), .085, .08, 10, .2)
    for q in (P[0], P[-1]):
        amarra(m, *q, 2.56, .27, 4)
        amarra(m, *q, 2.10, .27, 3)
    with m.em(0, y - .16, 0):
        m.estandarte(.46, 1.0, 2.5)
    for q, rot in ((P[0], -62), (P[-1], 242)):                          # folhas abertas
        with m.em(*q, 0, rot):
            for i in range(5):
                m.caixa("tabua", (.16 + i * .205, 0, .05 + R.uniform(0, .05)), (.19, .085, 1.78 + R.uniform(-.09, .09)), .02, tom=R.random(), torto=1.5)
            for z in (.45, 1.4):
                rolico(m, "hist_tora", (.02, -.09, z), (1.12, -.09, z), .05, n=8)
            rolico(m, "hist_tora", (.06, -.11, .5), (1.06, -.11, 1.36), .045, n=8)
    with m.em(-3.3, 2.0, 0, 38):
        torre_de_toras(m)
    with m.em(-2.55, -1.2, 0, 32):
        cabana(m, 2.3, 1.8, 1.25, 1.15, .45, (-.5,))
    with m.em(2.65, -.7, 0, -30):
        cabana(m, 2.4, 1.8, 1.25, 1.15, -.45, (.5,))
    with m.em(.55, 2.3, 0, -6):                                        # casa comum, a maior
        cabana(m, 3.6, 2.3, 1.7, 1.6, 0, (-1.1, 1.1))
    m.carroca(-1.2, -3.0, 160)
    watchtower.lenha(m, 2.4, -2.9, 20)
    m.barril(1.3, 1.0, 0, .2, .5)
    m.barril(-1.3, .95, 0, .2, .5)
    m.fardo(3.2, 1.4, 0, 20)
    return m


def fogueira(m, e=1.):
    for i in range(11):
        a = 6.283 * i / 11
        mapa._rocha(m, .60 * e * math.cos(a), .60 * e * math.sin(a), -.03, m.r.uniform(.24, .38) * e)
    for i in range(7):
        a = 6.283 * i / 7 + m.r.uniform(-.3, .3)
        rolico(m, "hist_carvao" if i % 2 else "hist_casca", (.46 * e * math.cos(a), .46 * e * math.sin(a), .02), (-.05 * math.cos(a), -.05 * math.sin(a), m.r.uniform(.42, .62) * e), .055 * e, n=7)
    m.cil("watchtower_brasa", (0, 0, .02), .34 * e, .26 * e, .06, 12)
    m.cil("hist_carvao", (0, 0, .0), .52 * e, .40 * e, .05, 14)
    for x, y, r, h, v in ((0, 0, .17, 1.05, .2), (.15, -.05, .11, .72, -.25), (-.15, .02, .12, .62, .2), (.02, -.15, .10, .5, .1), (.08, .12, .09, .85, -.15)):
        watchtower.lingua(m, x * e, y * e, .10, r * e, h * e, v, x * 9)


def faz_citadela(sc, c):
    watchtower._materiais()
    _materiais_do_acampamento()
    k = c["terreno"]["predio"]
    liso(um(lambda m: m.g.update(palicada().g), 1, "palicada"), 40).em(0, 0, .08, 0, k)
    fogo = liso(um(fogueira, 4, "fogueira"), 40)
    fogo.em(0, -.4 * k, .1, 0, 1.35)
    lampada(sc, 0, -1.4, 2.0, 520, raio=.4)
    for i, (x, y, g) in enumerate(((-7.8, -13.2, 60), (8.4, -13.4, 118), (11.4, -10.4, 130))):
        liso(um(barraca, 6 + i, f"barraca{i}"), 50).em(x, y, chao(c, x, y) - .03, g, 1.75)
    fogo.em(5.0, -15.2, chao(c, 5, -15.2), 0, .85)
    lampada(sc, 5.0, -15.5, 1.5, 190, raio=.3)
    um(lambda m: m.carroca(0, 0, 0), 7, "carroca").em(-3.7, -15.2, chao(c, -3.7, -15.2), 205, 1.7)

    def toco(m):
        casca(m, "hist_casca", [((0, 0, -.1), .44, .42), ((0, 0, .08), .34, .33), ((0, 0, .34), .29, .30)], 14, .25, em_pe=True)
        casca(m, "hist_lavrada", [((0, 0, .33), .275, .285), ((.01, 0, .36), .27, .28)], 14, .25, em_pe=True)
    tocos = [liso(um(toco, 8 + i, f"toco{i}"), 40) for i in range(3)]
    for i, (x, y) in enumerate(((-10.2, -17.5), (-13, -11), (12.8, -16.5), (3.2, -20), (-6.2, -20.5), (15, -9.5))):
        tocos[i % 3].em(x, y, chao(c, x, y), x * 31, R_(i, .95, 1.4))
    um(lambda m: rolico(m, "hist_casca", (-1.1, 0, .16), (1.1, 0, .2), .20, .17, 12), 12, "tronco").em(6.5, -16.9, chao(c, 6.5, -16.9), 35, 1.)
    gente = (                                    # os que chegam sobem para o portão, de costas para a câmera; giro 180
        (.55, -12.6, 176, 1.08, dict(tunica="hist_la_parda", passo=.85, curva=.07, fardo="lona")),
        (-.75, -14.6, 188, 1.02, dict(tunica="hist_la_azul", manto=None, saia=True, capuz=True, passo=.5, bracos="leva", fardo="la")),
        (1.0, -16.4, 183, 1.1, dict(tunica="hist_la_crua", passo=.9, curva=.05, chapeu=True, cajado=True, fardo="la")),
        (-.5, -19.2, 178, 1.08, dict(tunica="hist_la_escura", manto="hist_la_ruiva", passo=.8, curva=.04, cabelo="hist_cabelo")),
        (3.35, -14.6, 70, 1.08, dict(tunica="hist_la_verde", bracos="aquece", cabelo="hist_grisalho", curva=.05)),
        (6.55, -14.3, -62, 1.04, dict(tunica="hist_la_ruiva", manto="hist_la_parda", saia=True, bracos="aquece")))
    for i, (x, y, g, e, k) in enumerate(gente):
        liso(um(lambda m: pessoa(m, **k), 200 + i, f"gente{i}"), 60).em(x, y, chao(c, x, y) - .01, g, e)
    B = ((.50, .55, .60), (.80, .82, .83))
    for i, (x, y, z, w, h, f) in enumerate(((-24, 20, 3.2, 62, 9, .65), (26, 26, 4.2, 66, 11, .7), (0, 46, 6, 120, 16, .75), (-10, 74, 11, 170, 24, .7), (31, -5, 1.4, 30, 5, .4), (-30, -6, 1.4, 30, 5, .4))):
        fumaca(sc, x, y, z, w, h, B, f, 30 + i, faixa=True, escala=2.2)
    fumaca(sc, .5, 1.0, 2.6, 7, 13, ((.42, .44, .47), (.66, .67, .69)), .55, 41, .2, escala=2.6)


def R_(i, a, b):
    """Sorteio fixo entre a e b para o item i."""
    return random.Random(i * 7 + 3).uniform(a, b)


# ------------------------------------------------------------------ o reino aberto e o Palácio
def faz_reino(sc, c):
    B = ((.78, .54, .40), (1.0, .76, .54))
    for i, (x, y, z, w, h, f) in enumerate(((-50, 135, 4, 170, 13, .42), (60, 185, 7, 240, 22, .5))):
        fumaca(sc, x, y, z, w, h, B, f, 50 + i, faixa=True, escala=1.8)


def faz_entrada(sc, c):
    """Janelas acesas, braseiros no portão e o último claro do dia só sobre o castelo: a serra e o céu ficam escuros."""
    watchtower._materiais()
    mat = bpy.data.materials["mapa_vidro"]       # umas janelas mais acesas que outras: há gente em parte dos cômodos
    N = Nos.__new__(Nos)
    N.t = mat.node_tree
    no = next(n for n in N.t.nodes if n.type == "BSDF_PRINCIPLED")
    quarto = N.n("TexNoise", Vector=N.n("NewGeometry").outputs["Position"], Scale=.42, Detail=0.).outputs[0]
    no.inputs["Emission Color"].default_value = (1., .34, .055, 1)
    N.t.links.new(N.faixa(quarto, .36, .58, .5, 2.7), no.inputs["Emission Strength"])
    k, g = c["terreno"]["predio"], math.radians(c["terreno"]["giros"][0])
    lugar = lambda x, y: (k * (x * math.cos(g) - y * math.sin(g)), k * (x * math.sin(g) + y * math.cos(g)))
    fogo = um(lambda m: watchtower.braseiro(m, .8, 1.7), 10, "braseiro")
    for s_ in (-1, 1):
        x, y = lugar(s_ * 1.05, -3.75)
        fogo.em(x, y, chao(c, x, y), 0, 1.15)
        lampada(sc, x, y - .2, 3.2, 1500, (1., .46, .14), .5)
    for (x, y, z, w) in ((*lugar(0, -4.6), 9, 900), (*lugar(4.6, 0), 7, 700), (-3.6, -22, 8, 1100), (1.5, -36, 10, 900)):      # as duas últimas acompanham o começo da estrada
        lampada(sc, x, y, z, w, (1., .62, .30), 1.5)
    for (x, y, z), w, cor in (((-46, -58, 30), 50000, (1., .70, .44)), ((52, -50, 34), 38000, (.46, .62, 1.))):
        ob = bpy.data.objects.new("claro", bpy.data.lights.new("claro", "SPOT"))
        ob.data.energy, ob.data.color, ob.data.shadow_soft_size = w, cor, 2.
        ob.data.spot_size, ob.data.spot_blend, ob.location = math.radians(34), 1., (x, y, z)
        ob.rotation_euler = (Vector((0, 0, 8.5)) - ob.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(ob)


CENAS = {
    "fallen-empire": CENAS_RUINA["fallen-empire"],
    "misty-citadel": dict(
        descricao="A cidadela na névoa: a primeira paliçada de toras num desfiladeiro, com cabanas de colmo, torre de vigia, fogueira e as tendas dos refugiados, entre pinheiros e montanhas, de manhã cedo.",
        px=INTRO, camera=(0, -44, 15.5), alvo=(0, 4, 5.2), fov=44, alcance=(12, 420), faz=faz_citadela, exposicao=.32,
        sol=(-.80, -.26, .46), sol_forca=6.2, sol_cor=(1., .78, .52), sol_mole=6,
        horizonte=(.58, .63, .67), brilho=(1.0, .82, .60), brilho_em=(-.55, 1, .15), brilho_foco=7, topo=(.30, .42, .56), topo_em=.5,
        nuvens=(.50, .74), nuvem_sombra=(.48, .54, .60), nuvem_luz=(.92, .86, .78), nuvem_forca=.6,
        luz_baixa=(.62, .62, .62), luz_alta=(.55, .68, .90), luz=.62, nevoa=(.0044, .0125, 5., 36),
        terreno=dict(semente=12, predio=1.75, castelos=[("clareira", 0, 0)], clareira=5.6, estrada=1.4, neve=30, mata_ate=190, soltas=50, moitas=60, pedras=70, tufos=2200, copa=2.2, arvore=1.25,
                     serras=[([(-70, 20), (-52, 55), (-38, 95), (-30, 135)], 50, 30, 9), ([(74, 26), (56, 60), (42, 100), (34, 140)], 54, 30, 9), ([(-50, 215), (0, 235), (50, 215)], 70, 50, 5)],
                     matas=[(-30, 10, 15, 26), (31, 12, 15, 26), (0, 42, 34, 20), (-27, -20, 10, 9), (28, -22, 10, 9)], estradas=[[(1.5, -46), (.6, -30), (0, -18), (0, -9), (0, 2)]], pinhal=1.2, subida=.55, manchas=[(0, -1, 9.5, (.20, .150, .088), .9, .3), (4.5, -14, 4.5, (.20, .150, .088), .7, .6), (-6, -14, 3.6, (.20, .150, .088), .6, .6)])),
    "royal-guard": CENAS_RUINA["royal-guard"],
    "open-realm": dict(
        descricao="A conquista do mundo: o castelo azul em primeiro plano ao nascer do sol, com o rio, as estradas, as matas e os castelos rivais, verde e vermelho, até a serra no horizonte.",
        px=INTRO, camera=(2, -60, 26), alvo=(2, 8, 9.2), fov=46, alcance=(18, 620), faz=faz_reino, exposicao=.50, disco=(4.2, 2.9, 1.6), disco_em=(.99978, .99994),
        sol=(-.90, .20, .40), sol_forca=9.8, sol_cor=(1., .74, .45), sol_mole=2,
        horizonte=(.80, .52, .40), brilho=(1.8, .92, .36), brilho_em=(-.157, 1, .035), brilho_foco=22, topo=(.13, .29, .60), topo_em=.30,
        nuvens=(.50, .72), nuvem_sombra=(.52, .44, .50), nuvem_luz=(1.15, .80, .58), nuvem_forca=.75,
        luz_baixa=(.82, .60, .44), luz_alta=(.62, .62, .74), luz=1.05, nevoa=(.0021, .0014, 9., 70), nevoa_escala=.02,
        terreno=dict(semente=9, predio=2.35, castelos=[("player", 0, 0), ("other", 34, 52), ("ally", -31, 74)], giros=[-32, -50, -20], clareira=4.2, estrada=1.5, neve=24, mata_ate=330, soltas=260, moitas=130, pedras=60, tufos=2400, copa=2.3, arvore=1.1, capim_ate=95,
                     serras=[([(-190, 210), (-130, 250), (-70, 275), (-20, 300)], 62, 52, 9), ([(30, 300), (90, 270), (150, 235), (200, 200)], 68, 56, 9)],
                     matas=[(-34, 12, 13, 17), (-2, 112, 20, 13), (58, 34, 13, 17), (-78, 92, 24, 26), (70, 150, 34, 22), (30, -16, 9, 9), (-20, 160, 36, 16)],
                     rios=[([(40, 300), (22, 190), (4, 140), (-14, 92), (11, 60), (15, 34), (27, 12), (21.5, -14), (28, -40), (27, -80)], 2.6, 4.6)],
                     estradas=[[(-60, -26), (-34, -22), (-14, -17), (-6.4, -10.5), (-4, -6.5)], [(-14, -17), (-18, 2), (-17, 24), (-21, 42), (-29, 58), (-31, 67)], [(-17, 24), (0, 30), (17, 35), (28, 41), (32, 46)]])),
    "gate": dict(
        descricao="A entrada: o Palácio do jogo inteiro no começo da noite, com as janelas acesas e braseiros no portão, no fim da estrada, com mata dos lados, a serra ao fundo e o céu azul escuro, limpo, onde ficam o logo e o título.",
        px=ENTRADA, camera=(0, -74, 10.5), alvo=(0, 0, 5.6), fov=34, alcance=(14, 520), faz=faz_entrada, exposicao=.12, azul=1.15, ceu_escuro=(.45, .08),
        sol=(-.70, -.50, .60), sol_forca=.85, sol_cor=(.56, .70, 1.), sol_mole=4,
        horizonte=(.016, .032, .085), brilho=(.18, .070, .031), brilho_em=(.12, 1, -.02), brilho_foco=30, brilho_forca=.8, topo=(.0040, .011, .040), topo_em=.26,
        nuvens=(.50, .76), nuvem_sombra=(.006, .012, .034), nuvem_luz=(.012, .020, .046), nuvem_forca=.3, nuvem_escala=.8,
        luz_baixa=(.30, .30, .42), luz_alta=(.22, .34, .72), luz=.30, nevoa=(.0060, .004, 7., 84),
        terreno=dict(semente=15, talude=1.9, predio=2.37, castelos=[("player", 0, 0)], giros=[-24], clareira=5.4, estrada=1.7, neve=19, neve_cor=(.37, .41, .49), mata_ate=230, soltas=0, moitas=90, pedras=40, tufos=3000, copa=2.3, arvore=1.35,
                     serras=[([(-120, 150), (-75, 175), (-30, 200)], 34, 42, 7), ([(20, 205), (60, 180), (110, 150)], 38, 46, 7)],
                     matas=[(-27, 8, 12, 26), (28, 10, 12, 26), (0, 46, 44, 18), (-22, -30, 8, 12), (23, -28, 8, 12)],
                     estradas=[[(9, -84), (6, -62), (3, -44), (-3.5, -26), (-4.6, -14), (-2.7, -6.2)]])),
}

def renderizar(nome, a):
    t = time.time()
    c = dict(CENAS[nome])
    sc = montar(c, a.escala, a.amostras, a.cpu)
    sc.render.filepath = os.path.join(a.saida, nome + ".png")
    bpy.ops.render.render(write_still=True)
    dados = {"blender": bpy.app.version_string, "aparelho": "CPU, 4 threads" if a.cpu else "GPU", "data": datetime.date.today().isoformat(), "escala": a.escala, "amostras": a.amostras,
             "cpu": a.cpu, "segundos": round(time.time() - t, 1), "sha": {f: hashlib.sha256((AQUI / f).read_bytes()).hexdigest()[:16] for f in FONTES}}
    Path(a.saida, nome + ".json").write_text(json.dumps(dados, indent=2) + "\n")
    print(f"PRONTO {nome} tempo={time.time() - t:.0f}s", flush=True)


# ------------------------------------------------------------------ arquivo final
def fechar(pasta, destino):
    import io
    from PIL import Image
    destino.mkdir(parents=True, exist_ok=True)
    for nome, c in CENAS.items():
        if not (pasta / f"{nome}.png").exists():
            continue
        im, d = Image.open(pasta / f"{nome}.png").convert("RGB"), json.loads((pasta / f"{nome}.json").read_text())
        if im.size != c["px"]:
            im = im.resize(c["px"], Image.LANCZOS)
        for q in range(92, 59, -2):
            b = io.BytesIO()
            im.save(b, "JPEG", quality=q, optimize=True, progressive=True)
            if b.tell() <= ALVO:
                break
        (destino / f"{nome}.jpg").write_bytes(b.getvalue())
        sha = ", ".join(f"`CastleRoyale/tools/blender/{k}` (SHA-256 começa em `{v}`)" for k, v in d["sha"].items())
        (destino / f"{nome}.prompt.md").write_text("\n".join([
            f"# {nome}.jpg", "", c["descricao"], "",
            "- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros",
            f"- **Script:** {sha}", f"- **Blender:** {d['blender']}, Cycles na {d['aparelho']}, denoise OpenImageDenoise", f"- **Data:** {d['data']}",
            f"- **Parâmetros:** `historia.py -- {nome} --escala {d['escala']:g} --amostras {d['amostras']}{' --cpu' if d['cpu'] else ''} --saida PASTA`; câmera em perspectiva, {c['fov']} graus na largura",
            f"- **Tempo do render:** {d['segundos']} s", "- **Pós-processamento:** `python3 tools/blender/historia.py fechar PASTA apps/mobile/assets/story`",
            f"- **Saída:** {c['px'][0]}x{c['px'][1]}, JPEG progressivo, qualidade {q}",
            f"- **Uso:** {'fundo da entrada' if nome == 'gate' else 'introdução'}, em `cover`; o assunto fica nos 70% do meio"]) + "\n")
        print(f"{nome}.jpg", c["px"], f"q{q}", round(b.tell() / 1000), "KB")
    conferir(destino)


def conferir(destino):
    from PIL import Image
    erros, total = [], 0
    for nome, c in CENAS.items():
        f = destino / f"{nome}.jpg"
        if not f.exists() or not f.with_suffix(".prompt.md").exists():
            erros.append(f"{nome}: falta o .jpg ou o .prompt.md")
            continue
        n = f.stat().st_size
        total += n
        if Image.open(f).size != c["px"]:
            erros.append(f"{nome}: tamanho {Image.open(f).size}, esperado {c['px']}")
        if "ceu_escuro" in c:                # o título claro fica direto sobre o céu
            parte, limite = c["ceu_escuro"]
            v = np.asarray(Image.open(f).convert("RGB"), float) / 255
            v = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4) @ (.2126, .7152, .0722)
            h, w = v.shape
            ceu_ = v[:int(h * parte)].copy()
            ceu_[int(h * .27):, int(w * .37):int(w * .63)] = 0      # a torre e a bandeira
            ceu_[int(h * .42):, int(w * .32):int(w * .67)] = 0      # os remates das torres dos lados
            print(f"{nome}: luminância do céu até {ceu_.max():.3f}, p99,9 {np.quantile(ceu_, .999):.3f}")
            if ceu_.max() > limite:
                erros.append(f"{nome}: céu com luminância {ceu_.max():.3f}, limite {limite}")
        if n > TETO:
            erros.append(f"{nome}: {n} bytes, limite {TETO}")
    if total > TETO_TOTAL:
        erros.append(f"soma de {total} bytes, limite {TETO_TOTAL}")
    print("total", round(total / 1000), "KB")
    if erros:
        sys.exit("\n".join(erros))


def cortes(destino, saida):
    """Uma linha por cena: a imagem, os cortes de tela do app e a miniatura de 128 px."""
    from PIL import Image, ImageOps
    linhas = []
    for nome, c in CENAS.items():
        im = Image.open(destino / f"{nome}.jpg")
        telas = ((360, 800), (820, 1180)) if nome == "gate" else ((360, 345), (820, 860), (800, 360))
        P = [ImageOps.fit(im, t, Image.LANCZOS) for t in telas]
        P = [p if p.height <= 480 else p.resize((round(p.width * 480 / p.height), 480), Image.LANCZOS) for p in P]
        mini = im.copy()
        mini.thumbnail((128, 128), Image.LANCZOS)
        linhas.append([*P, mini])
    L = max(sum(p.width + 12 for p in l) for l in linhas)
    A = [max(p.height for p in l) + 12 for l in linhas]
    folha, y = Image.new("RGB", (L, sum(A)), (110, 110, 110)), 0
    for l, a in zip(linhas, A):
        x = 0
        for p in l:
            folha.paste(p, (x, y))
            x += p.width + 12
        y += a
    folha.save(saida)


def main():
    if bpy is None:
        if len(sys.argv) != 4 or sys.argv[1] not in ("fechar", "cortes"):
            sys.exit(__doc__)
        return {"fechar": fechar, "cortes": cortes}[sys.argv[1]](Path(sys.argv[2]), Path(sys.argv[3]))
    p = argparse.ArgumentParser()
    p.add_argument("alvos", nargs="+", choices=[*CENAS, "tudo"])
    p.add_argument("--saida", required=True)
    p.add_argument("--escala", type=float, default=1.)
    p.add_argument("--amostras", type=int, default=96)
    p.add_argument("--cpu", action="store_true")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    a.saida = os.path.abspath(a.saida)
    os.makedirs(a.saida, exist_ok=True)
    for nome in CENAS if "tudo" in a.alvos else a.alvos:
        renderizar(nome, a)


if __name__ == "__main__":
    main()
