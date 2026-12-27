# alpendres_da_coroa.png

Adro com galerias abertas de pedra e cobre em quatro setores, preservando as entradas.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `920a79be6187eaa3`)
- **Commit:** `5931091` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `alpendres_da_coroa --super 1 --amostras 16 --saida PASTA`
- **Saída:** 576x576 RGBA, renderizado em 576x576 e reduzido; sombra no alfa
- **Tempo do render:** 42.0 s
- **Pós-processamento:** `tools/blender/montagem.py` reduz a peça a uma paleta de 256 cores RGBA
