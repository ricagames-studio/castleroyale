# lumber-mill-level-2.png

Moinho comprido de tábua gasta com ala de secagem aberta cheia de tábuas, roda d'água maior, comporta, bancada de serra e seis toras.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/predios/lumber_mill.py` (SHA-256 começa em `f3ce8919cedd8d2a`)
- **Commit:** `1c71653` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na CPU, 4 threads, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `lumber-mill-level-2 --res 512 --super 2 --amostras 24 --cpu --saida PASTA`
- **Saída:** 512x512 RGBA, renderizado em 1024x1024 e reduzido; sombra no alfa
- **Tempo do render:** 131.8 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa
