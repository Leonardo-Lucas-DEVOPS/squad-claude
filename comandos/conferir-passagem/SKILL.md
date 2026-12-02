---
name: conferir-passagem
description: Confere uma passagem contra o git e a máquina (ramos, commits, push, worktrees, portas, caminhos; bancos ficam para conferir à mão) e marca o que diverge. Use antes de entregar uma passagem e antes de arquivar uma sessão.
---
# conferir-passagem

Passagens já erraram horas e estados (entregas que já estavam no GitHub, a porta errada, um ramo que não existia mais).

```bash
python <squad-claude>/comandos/conferir-passagem/conferir.py <passagem.md> --repo <pasta do back> --repo <pasta do front>
```
- Acha o que está entre crases (`feature/…`, hashes, `wt-…`, caminhos) e as portas (`localhost:5000`, "porta 5000").
- Quando a linha diz o estado ("já na main", "sem push", "no ar", "desligada", "apagado"), compara com o real e marca **DIVERGE**.
- Passe todos os repositórios que a passagem cita (inclusive o dos documentos), senão o commit deles sai NÃO ACHEI.
- O GitHub é visto pelo último `git fetch`; banco só se lista (precisa de senha, e o comando não pede).
- Corrija a passagem até ficar sem DIVERGE e sem NÃO ACHEI, ou explique nela o porquê. Prova: `python teste.py`.
