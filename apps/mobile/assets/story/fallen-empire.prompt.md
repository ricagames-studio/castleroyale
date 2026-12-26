# fallen-empire.jpg

O ocaso do velho império: o Palácio em ruína depois do incêndio, com a alvenaria grossa desabada, o miolo de cascalho à vista, as vigas em carvão, a agulha de ardósia no chão e o trono de carvalho e pano azul no barro com cinza, sob a tempestade.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/historia.py` (SHA-256 começa em `ffabe0d8aa24f31a`), `CastleRoyale/tools/blender/historia_ruina.py` (SHA-256 começa em `f0e0682ecb7e7d91`), `CastleRoyale/tools/blender/atlas.py` (SHA-256 começa em `d65f1ef35418e968`), `CastleRoyale/tools/blender/mapa.py` (SHA-256 começa em `6d87075168a25a86`), `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `b48b52f24d6c5806`), `CastleRoyale/tools/blender/aliado.py` (SHA-256 começa em `6b4029c0587afdf0`), `CastleRoyale/tools/blender/castelos_mapa.py` (SHA-256 começa em `6adcf89afd32091c`), `CastleRoyale/tools/blender/tecnologias.py` (SHA-256 começa em `5dde03d0f5b6b3ca`), `CastleRoyale/tools/blender/predios/barracks.py` (SHA-256 começa em `9a0b5364108ebfc8`), `CastleRoyale/tools/blender/predios/watchtower.py` (SHA-256 começa em `1c2e561b8560b46a`)
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `historia.py -- fallen-empire --escala 1 --amostras 72 --saida PASTA`; câmera em perspectiva, 44 graus na largura
- **Tempo do render:** 145.6 s
- **Pós-processamento:** `python3 tools/blender/historia.py fechar PASTA apps/mobile/assets/story`
- **Saída:** 1640x1720, JPEG progressivo, qualidade 76
- **Uso:** introdução, em `cover`; o assunto fica nos 70% do meio
