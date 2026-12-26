# region-detail.jpg

Uma região de perto: o rio desce da serra e passa sob a estrada que liga os três castelos.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/mapa.py` (SHA-256 começa em `6d87075168a25a86`), `CastleRoyale/tools/blender/aliado.py` (SHA-256 começa em `6b4029c0587afdf0`), `CastleRoyale/tools/blender/castelos_mapa.py` (SHA-256 começa em `6adcf89afd32091c`), `CastleRoyale/tools/blender/atlas.py` (SHA-256 começa em `d65f1ef35418e968`)
- **Commit:** `5931091` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `atlas.py -- region-detail --super 2 --amostras 32 --saida PASTA`; semente 5, 74 unidades de largura
- **Tempo do render:** 241.6 s
- **Pós-processamento:** `python3 tools/blender/atlas.py fechar PASTA apps/mobile/assets/map`
- **Saída:** 1200x1200 JPEG, qualidade 86
