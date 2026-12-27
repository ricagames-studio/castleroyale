# adro.png

Adro de granito e ardósia com oito jardineiras curvas e lanternas de bronze.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `5dd7083ca8b31cbd`)
- **Commit:** `7caed2a` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `adro --super 1 --amostras 16 --saida PASTA`
- **Saída:** 768x768 RGBA, renderizado em 768x768 e reduzido; sombra no alfa
- **Tempo do render:** 39.1 s
- **Pós-processamento:** `tools/blender/montagem.py` reduz a peça a uma paleta de 256 cores RGBA
