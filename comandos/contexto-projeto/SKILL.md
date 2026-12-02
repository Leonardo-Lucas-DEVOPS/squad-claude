---
name: contexto-projeto
description: Gera e confere o contexto privado de um projeto (<projeto>\.claude\contexto), o único lugar do conhecimento dele, local e fora do git. Use ao começar a trabalhar num projeto sem contexto e para conferir o de um projeto antes de entregar.
---
# contexto-projeto

A regra está em `<squad-claude>\jeito\contexto.md`.

```bash
python <squad-claude>/comandos/contexto-projeto/contexto.py iniciar <pasta do projeto> --simular   # mostra o que faria
python <squad-claude>/comandos/contexto-projeto/contexto.py iniciar <pasta do projeto>
python <squad-claude>/comandos/contexto-projeto/contexto.py conferir <pasta do projeto>
```
- `iniciar` cria os arquivos que faltam a partir de `modelos\contexto\` e **nunca sobrescreve**. Se a pasta está dentro de um repositório git, põe o caminho dela no `.git\info\exclude` (o `.gitignore` do projeto não muda).
- `conferir` lista os arquivos, quantos "a preencher" restam, se o `config.json` lê, e **acusa se o git estiver vendo ou guardando** algo do contexto.
- Depois de gerar, preencha o `projeto.md` e o `config.json` (o que o gancho de proteção e os comandos precisam saber do projeto).
- Prova: `python teste.py`.
