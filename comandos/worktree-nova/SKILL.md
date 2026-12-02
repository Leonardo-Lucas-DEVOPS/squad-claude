---
name: worktree-nova
description: Cria a worktree de um assunto com a junction do node_modules (front) e a cópia do appsettings e do .env.local sem abrir (back), tudo conferido. Use sempre que for abrir um ramo novo num projeto com worktrees.
---
# worktree-nova

```powershell
powershell -ExecutionPolicy Bypass -File <squad-claude>\comandos\worktree-nova\worktree-nova.ps1 -Repo <pasta do repositório> -Assunto carteira
```
- Padrões: ramo `feature/<assunto>`, base `main`, pasta `wt-<assunto>-front|back` ao lado do repositório. Mude com `-Ramo`, `-Base`, `-Destino` e `-NodeModules <subpasta>\node_modules` (o contexto do projeto diz a convenção dele).
- `-Simular` mostra o que faria. Recusa pasta ou ramo que já existem (`-RamoExiste` abre a worktree num ramo que já existe).
- Cria a junction aqui no PowerShell, confere `LinkType = Junction` e o real intacto, e avisa se houver pasta de nome estranho.
- Copia o `appsettings.json` e o `.env.local` sem abrir, e só se estiverem fora do git (sem eles, a API da worktree responde 401).
- **Para remover** worktree de front, nunca `git worktree remove` direto: use o script de remover do projeto, uma por vez.
- Prova: `powershell -ExecutionPolicy Bypass -File teste.ps1` (front e back de brinquedo).
