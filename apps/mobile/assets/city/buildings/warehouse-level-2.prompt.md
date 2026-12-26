# warehouse-level-2.png

Armazém de dois pisos com casa do guincho no oitão, carga suspensa, portão aberto e alpendre comprido cheio de sacas, barris e caixotes.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `f8a8404bb2a8be16`), `CastleRoyale/tools/blender/predios/warehouse.py` (SHA-256 começa em `a0c7a8873390533d`)
- **Commit:** `7c8fd14` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `warehouse-level-2 --res 512 --super 2 --amostras 24 --saida PASTA`
- **Saída:** 512x512 RGBA, renderizado em 1024x1024 e reduzido; sombra no alfa
- **Tempo do render:** 287.6 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa
