---
name: lote
description: Monta o lote de ramos sem checkout, roda o CI do projeto na vez da máquina, faz o merge --no-ff na main local e confere que a main ficou idêntica ao que passou no CI. Só quem orquestra usa.
---
# lote

O caminho inteiro está em `<squad-claude>\jeito\entrega.md`.

```bash
cd <pasta do repositório>
bash <squad-claude>/comandos/lote/lote.sh montar ci/lote-47-back feature/a fix/b
bash <squad-claude>/comandos/lote/lote.sh ci ci/lote-47-back backend        # em segundo plano
bash <squad-claude>/comandos/lote/lote.sh merge ci/lote-47-back --verde feature/a fix/b
bash <squad-claude>/comandos/lote/lote.sh conferir ci/lote-47-back
```
- `montar` não troca a pasta; conflito para tudo e lista os arquivos para devolver ao dev.
- `ci` usa o `na-vez` e só aceita o **VERDE** completo (PARCIAL e VERMELHO barram o merge). O script de CI vem da chave `lote.ci` do contexto do projeto.
- `merge` exige `--verde` (você viu o VERDE), a pasta na main e limpa; a ordem é a do lote.
- Uma migration por lote, lida linha a linha antes. O push só com o ok do dono, e não é este comando que faz.
- Prova: `bash teste.sh` (repositório de brinquedo, CI de mentira).
