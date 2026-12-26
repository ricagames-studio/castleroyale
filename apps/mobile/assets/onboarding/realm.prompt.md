# realm.png

Um pedaço do reino: o primeiro castelo do jogador, de telhado azul, a estrada que cruza o rio por uma ponte até o portão, a mata e a serra ao fundo.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/mapa.py` (SHA-256 começa em `6d87075168a25a86`), `CastleRoyale/tools/blender/aliado.py` (SHA-256 começa em `6b4029c0587afdf0`), `CastleRoyale/tools/blender/castelos_mapa.py` (SHA-256 começa em `6adcf89afd32091c`), `CastleRoyale/tools/blender/atlas.py` (SHA-256 começa em `d65f1ef35418e968`), `CastleRoyale/tools/blender/reino.py` (SHA-256 começa em `eae48b2dd562cb63`)
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `reino.py -- --super 2 --amostras 48 --saida PASTA`; semente 14, 44 unidades de largura
- **Tempo do render:** 79.1 s
- **Pós-processamento:** `python3 tools/blender/reino.py fechar PASTA apps/mobile/assets/onboarding`
- **Saída:** 1152x720 RGBA, 6 bits por canal de cor e alfa intacto (`montagem.otimizar`)
- **Uso:** ilustração da escolha do mundo, uma só para todos os mundos
