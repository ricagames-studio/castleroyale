# crown-level-3.png

Palácio com torres de flanco, nervuras douradas no telhado e panos de armas.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `b48b52f24d6c5806`)
- **Commit:** `5931091` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `crown-level-3 --res 512 --super 1 --amostras 32 --saida PASTA`
- **Saída:** 512x512 RGBA, renderizado em 512x512 e reduzido; sombra no alfa
- **Tempo do render:** 25.8 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa
