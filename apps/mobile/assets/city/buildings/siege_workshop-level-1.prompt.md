# siege_workshop-level-1.png

Telheiro baixo de telha velha com forja e bancada, manganela de rodas no pátio, vigas recém-serradas e pedras brutas.

- **Origem:** modelo e materiais procedurais, sem imagem gerada por IA, sem malha nem textura de terceiros
- **Script:** `CastleRoyale/tools/blender/castelo.py` (SHA-256 começa em `8b4dc0b7457411eb`), `CastleRoyale/tools/blender/predios/siege_workshop.py` (SHA-256 começa em `754796aa6435e263`)
- **Commit:** `1c71653` mais alterações ainda não commitadas nesses scripts; vale o SHA-256
- **Blender:** 5.2.1 LTS, Cycles na GPU, denoise OpenImageDenoise
- **Data:** 2026-12-26
- **Parâmetros:** `siege_workshop-level-1 --res 512 --super 2 --amostras 24 --saida PASTA`
- **Saída:** 512x512 RGBA, renderizado em 1024x1024 e reduzido; sombra no alfa
- **Tempo do render:** 40.8 s
- **Pós-processamento:** `tools/blender/montagem.py` regrava o PNG otimizado; acima de 240 KB arredonda a cor para 6 bits por canal, sem mexer no alfa
- **Script depois do render:** o PNG foi renderizado com a versão `1ab81e6b81d79b0d` do módulo; a atual só renomeou cores e devolveu as peças usadas por `tecnologias.py` e `historia.py`. Prova em 256x256, 10 amostras, CPU: nenhum pixel diferente entre as duas
