# encosta_cobre.png

Grupo de árvores acobreadas e cipreste na encosta da cidade.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `dcdd508b5c05399c`)
- **Commit:** `5931091` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `encosta_cobre --super 1 --amostras 16 --saida PASTA`
- **Saída:** 224x224 RGBA, renderizado em 224x224 e reduzido; sombra no alfa
- **Tempo do render:** 27.1 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa
