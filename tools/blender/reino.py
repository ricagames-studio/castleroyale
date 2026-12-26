"""A ilustração da escolha do mundo: um pedaço de reino recortado, com as peças, a câmera e a luz do Atlas (atlas.py).

uso: blender -b --python-exit-code 1 -P reino.py -- --saida PASTA [--super 2] [--amostras 48] [--cpu]
     python3 reino.py fechar PASTA DESTINO        (realm.png e realm.prompt.md)

O desenho está em REINO, no formato das cenas de atlas.py. O castelo é o palácio de nível 1, com que o jogador começa.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas

REINO = dict(
    descricao="Um pedaço do reino: o primeiro castelo do jogador, de telhado azul, a estrada que cruza o rio por uma ponte até o portão, a mata e a serra ao fundo.",
    px=(1152, 720), larg=44., centro=1., semente=14, passo=.11, predio=2.45, clareira=3.6, arvore=1.15, copa=2.2, estrada=1.35, neve=5.6,
    borda=[(0, -2.5, 21.2, 17.2)],
    serras=[([(-15, 5.5), (-12.5, 8), (-10.5, 9.5)], 14., 6.4, 4), ([(-1.5, 10.8), (3, 11.3), (8, 10.8), (12, 8.8)], 21.6, 7., 4)], talude=3.,
    matas=[(-14.5, -.5, 7, 6), (17, 1, 4.5, 8)],
    rios=[([(-4, 20), (-6.5, 13), (-4.5, 8), (-6.5, 3.5), (-5.5, -1), (-8.5, -6), (-8, -11), (-3, -16), (-1, -26)], .7, 2.2)],
    estradas=[[(-26, -9.5), (-17, -9.5), (-8.7, -7.5), (-3, -8.8), (-.4, -7.3), (1.2, -5.5), (2.2, -4.5)]],
    castelos=[("inicio", 6.5, -2)],
    soltas=10, pedras=10, tufos=260)

ALFA = 4                 # abaixo disto o pixel vira transparente puro
FOLGA = .02              # margem máxima em cada lado, em parte da imagem


def montar(c, *resto):
    """A cena de atlas.montar sem o capim que só incomoda num recorte pequeno, visto de perto."""
    import numpy as np
    bpy = atlas.bpy
    sc = original(c, *resto)
    tufos = [ob for ob in bpy.data.objects if ob.type == "MESH" and ob.data.name.startswith("tufo")]
    # cada tufo cobre 3 unidades: perto da água, da estrada, do muro ou da borda, sobraria capim no ar
    x, y = np.array([ob.location[:2] for ob in tufos]).T
    g = atlas.Lugar(c).em(x, y)
    fora = (g["beira"] < 3.4) | (g["estrada"] < c["estrada"] + 1.8) | (g["borda"] > -2.6)
    for ob, sai in zip(tufos, fora):
        if sai:
            bpy.data.objects.remove(ob)
    return sc


original, atlas.montar = atlas.montar, montar


def palacio_velho():
    """O palácio de nível 1 com a pedra, a ardósia e o pano gastos do castelo do jogador no Mundo.

    Aqui ele aparece maior que no mapa: telha e fiada menores mantêm a obra na escala de gente."""
    from castelos_mapa import chao, vestir
    from predios import barracks
    telhas = atlas.castelo.MalhaGasta.telhas

    class Miuda(atlas.castelo.MalhaGasta):
        def telhas(self, mat, a, b, c, d, tw=.2, th=.26, *resto, **k):
            telhas(self, mat, a, b, c, d, tw * .62, th * .62, *resto, **k)
    original_, atlas.castelo.MalhaGasta = atlas.castelo.MalhaGasta, Miuda
    try:
        m = atlas.castelo.palacio_1()
    finally:
        atlas.castelo.MalhaGasta = original_
    antes = set(m.g)
    chao(m, -.35, 2.55, 12)
    for terra in [k for k in m.g if k not in antes and "batida" in k]:       # a mancha de terra do mapa cobriria a estrada
        del m.g[terra]
    barracks.pedra_velha("mapa_pedra", (.92, .84, .66), (.56, .46, .34), (.13, .105, .075), .40, .19)      # fiada fina; vestir mantém o que já existe
    return vestir(m, "azul")


def renderizar(a):
    import mapa
    mapa.PECAS["map_castle_inicio"] = dict(modelo=palacio_velho)
    atlas.CENAS["realm"] = REINO
    atlas.renderizar("realm", a)


def fechar(pasta, destino):
    import hashlib, json
    import numpy as np
    from PIL import Image
    from montagem import otimizar
    d, (w, h) = json.loads((pasta / "realm.json").read_text()), REINO["px"]
    v = np.array(Image.open(pasta / "realm.png").convert("RGBA").resize((w, h), Image.LANCZOS))   # o Pillow reduz com a cor pré-multiplicada
    v[v[..., 3] < ALFA] = 0
    im = Image.fromarray(v, "RGBA")
    e, t, r, b = Image.fromarray((v[..., 3] > 40).astype(np.uint8)).getbbox()
    lados = dict(esquerda=e / w, alto=t / h, direita=1 - r / w, baixo=1 - b / h)
    print({k: f"{x:.1%}" for k, x in lados.items()})
    destino.mkdir(parents=True, exist_ok=True)
    f = destino / "realm.png"
    im.save(f, optimize=True)
    otimizar(f)
    print(f.name, (w, h), round(f.stat().st_size / 1024), "KB")
    sha = {**d["sha"], "reino.py": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]}
    (destino / "realm.prompt.md").write_text("\n".join([
        "# realm.png", "", REINO["descricao"], "",
        "- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros",
        "- **Script:** " + ", ".join(f"`CastleRoyale/tools/blender/{k}` (SHA-256 começa em `{x}`)" for k, x in sha.items()),
        f"- **Blender:** {d['blender']}, Cycles na {d['aparelho']}, denoise OpenImageDenoise", f"- **Data:** {d['data']}",
        f"- **Parâmetros:** `reino.py -- --super {d['super']} --amostras {d['amostras']}{' --cpu' if d['cpu'] else ''} --saida PASTA`; semente {REINO['semente']}, {REINO['larg']:g} unidades de largura",
        f"- **Tempo do render:** {d['segundos']} s", "- **Pós-processamento:** `python3 tools/blender/reino.py fechar PASTA apps/mobile/assets/onboarding`",
        f"- **Saída:** {w}x{h} RGBA, 6 bits por canal de cor e alfa intacto (`montagem.otimizar`)", "- **Uso:** ilustração da escolha do mundo, uma só para todos os mundos"]) + "\n")
    if max(lados.values()) > FOLGA or min(lados.values()) <= 0:
        sys.exit("a cena encosta na borda ou sobra mais que a folga: ajuste larg, centro ou borda")


def main():
    if atlas.bpy is None:
        if len(sys.argv) != 4 or sys.argv[1] != "fechar":
            sys.exit(__doc__)
        return fechar(Path(sys.argv[2]), Path(sys.argv[3]))
    import argparse, os
    p = argparse.ArgumentParser()
    p.add_argument("--saida", required=True)
    p.add_argument("--super", type=int, default=2)
    p.add_argument("--amostras", type=int, default=48)
    p.add_argument("--cpu", action="store_true")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    a.saida = os.path.abspath(a.saida)
    os.makedirs(a.saida, exist_ok=True)
    renderizar(a)


if __name__ == "__main__":
    main()
