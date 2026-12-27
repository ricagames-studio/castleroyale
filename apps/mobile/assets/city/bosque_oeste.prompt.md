# bosque_oeste.png

Freixo de copa aberta, ciprestes e alvenaria de contenção à esquerda das ruas.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `53bee4ef433f5383`)
- **Commit:** `1c71653` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `bosque_oeste --super 1 --amostras 16 --saida PASTA`
- **Saída:** 176x352 RGBA, renderizado em 176x352 e reduzido; sombra no alfa
- **Tempo do render:** 4.4 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa
