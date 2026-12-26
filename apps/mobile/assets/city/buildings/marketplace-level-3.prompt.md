# marketplace-level-3.png

Casa de feira de enxaimel sobre esteios, com telhado de quatro águas e sineira, toldos listrados nas duas frentes, balcões de fruta e uma barraca na praça.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/predios/marketplace.py` (SHA-256 começa em `d910028167f7e253`)
- **Também usa:** materiais de `CastleRoyale/tools/blender/predios/barracks.py` (SHA-256 começa em `9a0b5364108ebfc8`), materiais e peças de `CastleRoyale/tools/blender/predios/tavern.py` (SHA-256 começa em `3882ea70cd47d5d0`) e peça de `CastleRoyale/tools/blender/predios/quarry.py` (SHA-256 começa em `5c68aa2d4549d4b9`)
- **Commit:** o que adicionou este arquivo
- **Blender:** 5.2.1 LTS, Cycles na CPU, 4 threads, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `marketplace-level-3 --res 512 --super 2 --amostras 24 --cpu --saida PASTA`
- **Saída:** 512x512 RGBA, renderizado em 1024x1024 e reduzido; sombra no alfa
- **Tempo do render:** 152.7 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa; depois, recompressão sem perda com Pillow (`compress_level=9, compress_type=1`)
