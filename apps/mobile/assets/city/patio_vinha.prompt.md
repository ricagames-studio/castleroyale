# patio_vinha.png

Lote sem construção, com duas espaldeiras de videira, barris e cerca de madeira.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `b48b52f24d6c5806`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `de14bf9ca7a382f0`)
- **Commit:** `7698992` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `patio_vinha --super 1 --amostras 16 --saida PASTA`
- **Saída:** 256x256 RGBA, renderizado em 256x256 e reduzido; sombra no alfa
- **Tempo do render:** 16.3 s
- **Pós-processamento:** `tools/blender/montagem.py` reduz a peça a uma paleta de 256 cores RGBA com `paleta(im, n=256, voltas=12)` e grava o PNG com optimize=True.
