# alameda_portao.png

Largo de granito sob a entrada, com acesso lateral às duas casas vizinhas.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `6e5c5e57cb922719`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `9bb986ed59742369`)
- **Commit:** `7c8fd14` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `alameda_portao --super 1 --amostras 16 --saida PASTA`
- **Saída:** 320x320 RGBA, renderizado em 320x320 e reduzido; sombra no alfa
- **Tempo do render:** 32.8 s
- **Pós-processamento:** PNG original do render, sem quantização posterior. As saídas atingem as bordas para conectar as peças.
- **Modelo:** geometria procedural Blender 5.2.1, sem prompt de IA.
- **Comando completo:** `cd CastleRoyale && /opt/homebrew/bin/blender -b --python-exit-code 1 -P tools/blender/castelo.py -- alameda_alta alameda_baixa alameda_portao --super 1 --amostras 16 --saida ../Assets/environments/castle-avenues`
