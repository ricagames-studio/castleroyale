# margem_baixa.png

Alameda dos mercadores com bordas de vegetação e blocos de pedra soltos.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/cidade.py` (SHA-256 começa em `15144a0e7d9e2d02`)
- **Commit:** `7caed2a` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `margem_baixa --super 1 --amostras 16 --saida PASTA`
- **Saída:** 1152x288 RGBA, renderizado em 1152x288 e reduzido; sombra no alfa
- **Tempo do render:** 8.5 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa
