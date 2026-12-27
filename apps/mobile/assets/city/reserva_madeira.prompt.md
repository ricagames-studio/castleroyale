# reserva_madeira.png

Lote demarcado com pranchas empilhadas, barris, caixote e vegetação baixa.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `54d88cf64b702b72`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `e1ce79ad0ac3570e`)
- **Commit:** `c872615` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `reserva_madeira --super 1 --amostras 16 --saida PASTA`
- **Saída:** 352x352 RGBA, renderizado em 352x352 e reduzido; sombra no alfa
- **Tempo do render:** 73.9 s
- **Pós-processamento:** PNG original do render, sem quantização posterior.
- **Modelo:** geometria procedural Blender 5.2.1, sem prompt de IA.
- **Comando completo:** `cd CastleRoyale && nice -n 10 /opt/homebrew/bin/blender -b --python-exit-code 1 -P tools/blender/castelo.py -- reserva_pedra reserva_madeira --super 1 --amostras 16 --saida ../Assets/environments/castle-yards`
