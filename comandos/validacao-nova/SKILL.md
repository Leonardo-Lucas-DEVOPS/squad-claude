---
name: validacao-nova
description: Cria a subpasta da pasta Validação do dono com o nome inteiro e o LEIA no formato único, confere se ela está pronta e põe o círculo vermelho numa foto. Use em toda entrega ou prévia que o dono vai aprovar olhando.
---
# validacao-nova

As regras estão em `<squad-claude>\jeito\validacao.md`.

```bash
python <squad-claude>/comandos/validacao-nova/validacao.py "Botão de exportar a carteira" --quem qa            # mudança feita
python <squad-claude>/comandos/validacao-nova/validacao.py "Seletor da carteira" --previa --quem qa             # antes de fazer
python <squad-claude>/comandos/validacao-nova/validacao.py --circular depois.png 120,340,200,48                 # x,y,largura,altura
python <squad-claude>/comandos/validacao-nova/validacao.py --conferir "<caminho da subpasta>"
```
- Diz o caminho inteiro para falar ao dono (`Desktop\Validação\pendente\2026-12-02 - Botão de exportar a carteira`).
- Recusa assunto que é só número ("P-90"): o dono quer palavras.
- `--conferir` só aprova com o LEIA preenchido e foto na pasta. Mesmo aprovado, **abra as fotos** e veja a diferença antes de chamar o dono.
- Foto no Playwright: `circulo.ts` espera a tela assentar antes de medir; `comListaAberta` mostra aberta a lista de um seletor na foto.
- A pasta Validação vem da seção `validacao` de `local\maquina.json` (sem ela, a Área de Trabalho do usuário).
- Prova: `python teste.py`.
