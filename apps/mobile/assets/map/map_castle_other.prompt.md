# map_castle_other.png

Castelo de outro governador: uma torre quadrada de topo plano, com salões de telhado vermelho no pé e muro.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/castelos_mapa.py` (SHA-256 começa em `6347324f3c1283ea`)
- **Commit:** `6bf42e0` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `map_castle_other --super 2 --amostras 24 --saida PASTA`
- **Saída:** 448x448 RGBA, renderizado em 896x896 e reduzido; sombra no alfa
- **Tempo do render:** 31.6 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa
- **Redução:** metade do lado, por `tools/blender/montagem.py mapa`
