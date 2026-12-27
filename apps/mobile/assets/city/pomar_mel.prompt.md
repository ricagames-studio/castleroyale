# pomar_mel.png

Pomar de folhas cor de mel e cobre, com folhiço junto ao tronco.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `54d88cf64b702b72`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `4a137c41e4385872`)
- **Commit:** `63ac51b` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `pomar_mel --super 1 --amostras 16 --saida PASTA`
- **Saída:** 240x240 RGBA, renderizado em 240x240 e reduzido; sombra no alfa
- **Tempo do render:** 10.3 s
- **Pós-processamento:** PNG original do render, sem quantização posterior.
- **Modelo:** geometria procedural Blender 5.2.1, sem prompt de IA.
- **Comando completo:** `cd CastleRoyale && /opt/homebrew/bin/blender -b --python-exit-code 1 -P tools/blender/castelo.py -- pomar_mel pomar_flor --super 1 --amostras 16 --saida ../Assets/environments/castle-orchards`
