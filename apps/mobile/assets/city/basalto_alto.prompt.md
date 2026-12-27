# basalto_alto.png

Via do palácio com mosaico de basalto gasto, reparos em arenito e guias claras.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `41de3c612c301fb3`)
- **Commit:** `5931091` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `basalto_alto --super 1 --amostras 16 --saida PASTA`
- **Saída:** 1088x272 RGBA, renderizado em 1088x272 e reduzido; sombra no alfa
- **Tempo do render:** 35.6 s
- **Pós-processamento:** `tools/blender/montagem.py` reduz a peça a uma paleta de 256 cores RGBA
