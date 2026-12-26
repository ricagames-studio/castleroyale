"""Castelo de aliado do Mundo e do Atlas: duas torres altas nas pontas e o salão baixo entre elas.

A silhueta é a diferença: o Palácio do jogador tem uma ponta no meio, o castelo de outro governador tem uma torre
quadrada no meio, e este tem o meio baixo. As peças e os materiais são de castelos_mapa.py.
"""
import math

from castelo import MalhaGasta
from castelos_mapa import chao, muro, portaria, torre, vestir


def castelo_aliado():
    """Castelo de aliado: duas torres redondas de telhado verde, com o salão baixo entre elas."""
    m = MalhaGasta(5902)
    a = 2.45                                 # muro de oito lados: distância do centro a cada lado
    R = a / math.cos(math.pi / 8)
    P = [(R * math.cos(math.radians(45 * i - 112.5)), R * math.sin(math.radians(45 * i - 112.5))) for i in range(8)]
    chao(m, 0., 2.6)
    for i in range(8):
        muro(m, P[i], P[(i + 1) % 8], .74 if i < 4 else .92)    # mais baixo na frente: aparece o salão
    for i in (1, 2):                         # torreões baixos nas quinas da frente
        with m.em(*P[i]):
            torre(m, .34, 1.0, n=20)
    portaria(m, 0, -a + .05, 1.2, 1.3)
    with m.em(a, 0, 0, 90):
        for x in (-.55, .55):
            with m.em(x, -.2):
                m.estandarte(.24, .52, .68)

    # salão de través, da torre esquerda à direita da tela
    with m.em(0, 0, 0, 45):
        L, D, H = 3.2, 1.8, 1.55
        m.casa(L, D, H, 1.25, "pedra", "ardosia", .2, 0, tw=.18, th=.21, viga="bloco")
        for x in (-.75, 0, .75):
            with m.em(x, -D / 2, .5):
                m.janela(.3, .72)

    e = 2.12                                 # distância das torres ao centro; a da direita é um pouco mais baixa
    for lado, r, h, t in ((-1, .92, 4.05, 2.75), (1, .88, 3.8, 2.6)):
        with m.em(lado * e * math.sqrt(.5), lado * e * math.sqrt(.5)):
            torre(m, r, h, t, .27, ((-20, 1.7), (20, 2.9), (75, 2.9)))
            for g in (-25, 20, 65, 110):
                with m.em(rot=g):
                    with m.em(0, -r * .96, h - .85):
                        m.janela(.2, .46)
            if lado < 0:
                with m.em(rot=-10):
                    with m.em(0, -r - .02):
                        m.hera(.8, 2.4, 420)
            with m.em(z=h + t + .3):
                m.flamula(.6, 1.05, .46)
    return vestir(m, "verde")
