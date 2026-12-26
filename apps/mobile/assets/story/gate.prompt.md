# gate.jpg

A entrada: o Palácio do jogo inteiro no começo da noite, com as janelas acesas e braseiros no portão, no fim da estrada, com mata dos lados, a serra ao fundo e o céu azul escuro, limpo, onde ficam o logo e o título.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/historia.py` (SHA-256 começa em `ffabe0d8aa24f31a`), `CastleRoyale/tools/blender/historia_ruina.py` (SHA-256 começa em `f0e0682ecb7e7d91`), `CastleRoyale/tools/blender/atlas.py` (SHA-256 começa em `d65f1ef35418e968`), `CastleRoyale/tools/blender/mapa.py` (SHA-256 começa em `6d87075168a25a86`), `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `b48b52f24d6c5806`), `CastleRoyale/tools/blender/aliado.py` (SHA-256 começa em `6b4029c0587afdf0`), `CastleRoyale/tools/blender/castelos_mapa.py` (SHA-256 começa em `6adcf89afd32091c`), `CastleRoyale/tools/blender/tecnologias.py` (SHA-256 começa em `5dde03d0f5b6b3ca`), `CastleRoyale/tools/blender/predios/barracks.py` (SHA-256 começa em `9a0b5364108ebfc8`), `CastleRoyale/tools/blender/predios/watchtower.py` (SHA-256 começa em `1c2e561b8560b46a`)
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `historia.py -- gate --escala 1 --amostras 72 --saida PASTA`; câmera em perspectiva, 34 graus na largura
- **Tempo do render:** 145.8 s
- **Pós-processamento:** `python3 tools/blender/historia.py fechar PASTA apps/mobile/assets/story`
- **Saída:** 1640x2360, JPEG progressivo, qualidade 70
- **Uso:** fundo da entrada, em `cover`; o assunto fica nos 70% do meio
