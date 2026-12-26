# map_ground.jpg

Campo do Mundo visto de cima; 4 casas de lado, repete sem emenda. Alvo `map_ground` de `castelo.py`.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/mapa.py` (SHA-256 começa em `6d87075168a25a86`)
- **Commit:** `6bf42e0` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Parâmetros:** `map_forest_a --super 2 --amostras 24 --saida PASTA`
- **Data:** 2026-12-26
- **Pós-processamento:** `tools/blender/montagem.py mapa` funde a quinta casa à primeira
