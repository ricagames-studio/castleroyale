# galeria_real.png

Muralha com galerias de guarda em enxaimel, telha de ardósia e lanternas.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `968fae08d1b45759`)
- **Commit:** `5931091` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `galeria_real --super 1 --amostras 16 --saida PASTA`
- **Saída:** 1280x192 RGBA, renderizado em 1280x192 e reduzido; sombra no alfa
- **Tempo do render:** 24.2 s
- **Pós-processamento:** `tools/blender/montagem.py` reduz a peça a uma paleta de 256 cores RGBA
