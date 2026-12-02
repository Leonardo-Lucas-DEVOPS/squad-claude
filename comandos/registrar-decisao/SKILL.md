---
name: registrar-decisao
description: Grava a resposta do dono no 1º parágrafo do item da lista do dono (no contexto do projeto), com a frase dele e a data, e move o item de "Esperando o dono" para as respostas. Use na hora em que o dono responde qualquer pergunta.
---
# registrar-decisao

A lista mora no contexto privado do projeto: `<projeto>\.claude\contexto\lista-do-dono.md`. Rode de dentro do projeto.

```bash
python <squad-claude>/comandos/registrar-decisao/registrar.py --item P-12 --frase "pode ser semanal" --sentido "o relatório sai toda segunda"
python <squad-claude>/comandos/registrar-decisao/registrar.py --abrir "Nome do relatório mensal" --pergunta "Relatório ou Resumo do mês?"
python <squad-claude>/comandos/registrar-decisao/registrar.py --novo "Cor do botão de salvar" --frase "a mesma do resto" --grupo "Produto"
```
- Acha o item pelo código (`P-12`, `pedido 39`, `L-02`) ou por um pedaço do título; recusa se achar mais de um.
- A frase é a do dono, como ele escreveu, com a data (padrão: hoje). A resposta velha vira "Substitui a resposta de …".
- `--simular` mostra o item como ficaria; `--lista <caminho>` usa outra lista.
- Prova: `python teste.py` (lista de brinquedo; com `LISTA_REAL=<caminho>`, também lê uma cópia da de verdade, só em simulação).
