# baluarte.png

Porta da cidade com torreões de ardósia, contrafortes, seteiras e ciprestes.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `2d58b435c527ace7`)
- **Commit:** `1c71653` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `baluarte --super 1 --amostras 16 --saida PASTA`
- **Saída:** 1440x216 RGBA, renderizado em 1440x216 e reduzido; sombra no alfa
- **Tempo do render:** 8.3 s
- **Pós-processamento:** `tools/blender/montagem.py` reduz a peça a uma paleta de 256 cores RGBA
