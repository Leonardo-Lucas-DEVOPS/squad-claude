---
name: troca-texto
description: Troca um trecho num arquivo aceitando CRLF e LF, mantém o fim de linha e o BOM, e falha se não achar ou se achar mais de uma vez. Use em vez de sed, perl ou heredoc com python para mudar código ou texto.
---
# troca-texto

```bash
python <squad-claude>/comandos/troca-texto/troca.py src/x.ts --de-arquivo velho.txt --para-arquivo novo.txt
python <squad-claude>/comandos/troca-texto/troca.py src/x.ts --de "texto velho" --para "texto novo" --simular
python <squad-claude>/comandos/troca-texto/troca.py --lista trocas.json   # várias: todas ou nenhuma
```
- Trecho de várias linhas ou com barra invertida: escreva-o num arquivo e use `--de-arquivo` / `--para-arquivo` (o shell não estraga).
- Saída 1: não achou (nada gravado). Saída 2: achou mais de uma vez (aumente o trecho ou use `--todas`).
- Antes de trocar uma frase da tela, procure-a também nos testes: em 06/11, três testes de fora do ramo quebraram no CI.
- Prova: `python teste.py`.
