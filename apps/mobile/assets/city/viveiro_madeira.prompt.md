# viveiro_madeira.png

Reserva de tábuas com barris, árvore de copa alta e mudas em jardineira a leste.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `bc253e112cf343e3`)
- **Commit:** `1c71653` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `viveiro_madeira --super 1 --amostras 16 --saida PASTA`
- **Saída:** 320x320 RGBA, renderizado em 320x320 e reduzido; sombra no alfa
- **Tempo do render:** 12.4 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa
