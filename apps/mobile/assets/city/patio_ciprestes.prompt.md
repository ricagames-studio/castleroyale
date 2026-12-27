# patio_ciprestes.png

Cantaria sob ciprestes com carroça e moitas floridas no alinhamento da rua.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `1dac2d5bc56fb50e`)
- **Commit:** `5931091` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `patio_ciprestes --super 1 --amostras 16 --saida PASTA`
- **Saída:** 288x288 RGBA, renderizado em 288x288 e reduzido; sombra no alfa
- **Tempo do render:** 12.0 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa
