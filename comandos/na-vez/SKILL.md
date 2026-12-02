---
name: na-vez
description: Espera a vez da máquina (sem trava de CI, com a memória livre mínima e uma vaga de compilação), roda o comando e resume só as falhas. Use antes de todo build, teste ou CI pesado, em vez de escrever um laço de espera.
---
# na-vez

```bash
bash <squad-claude>/comandos/na-vez/na-vez.sh dotnet test tests/X.Tests --filter "FullyQualifiedName~Classe"
bash <squad-claude>/comandos/na-vez/na-vez.sh --completo npm run build   # a saída inteira no fim
```
- **Rode em segundo plano** e siga trabalhando; o aviso chega quando terminar. Não confira à mão.
- Diz o que espera ("a trava do CI", "memória: 1800 MB livres"), uma vez por mudança.
- No fim: o código do comando, o caminho do log inteiro e só as linhas de falha e de total.
- A trava, a memória mínima e as vagas vêm da seção `na_vez` de `local\maquina.json` e do contexto do projeto.
- Prova: `bash teste.sh` (finge a trava, a memória e a vaga; não compila nada).
