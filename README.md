# squad-claude

O jeito de trabalhar de um dono não técnico com uma equipe de agentes do Claude Code: as regras, os comandos prontos, o gancho de proteção, a medição e o instalador. Em português. Genérico: nada de empresa, cliente ou máquina mora aqui.

## O que mora onde
| Pasta | O quê |
|---|---|
| `jeito\base.md` | as regras de toda sessão (até 40 linhas); vira o `~\.claude\CLAUDE.md` |
| `jeito\` | princípios do dono, falar com ele, a entrega, a pasta Validação, os ctos, o contexto do projeto (até 80 linhas cada) |
| `comandos\` | 10 comandos, cada um com a SKILL.md, o script e a prova (`bash comandos/testar-tudo.sh`) |
| `ganchos\` | o gancho de proteção (`protecao.js`) e o teste dele |
| `modelos\contexto\` | os modelos do contexto privado de cada projeto |
| `medir\` | mede pelo histórico das conversas o que é lido e o que custa |
| `ferramentas\` | o backup diário do código |
| `local\` | **fora do git:** o que é desta máquina (limites, caminhos, termos que não podem ir a público, pendências) |

**O conhecimento de cada projeto não mora aqui:** mora no próprio projeto, em `<projeto>\.claude\contexto\`, privado, local e fora do git. Veja `jeito\contexto.md`.

## Instalar
```powershell
powershell -ExecutionPolicy Bypass -File instalar.ps1
```
Sem nada, só mostra o que mudaria em `~\.claude` e nos projetos. Com `-Confirmar`, faz o backup e aplica. Só com o ok do dono. O que é da máquina vem de `local\maquina.json`.

## As regras deste repositório
1. **Cada regra num lugar só.** Quem precisa dela aponta para cá e não copia.
2. **Teto:** `base.md` até 40 linhas; cada página de `jeito\` até 80. Passou, enxuga antes de acrescentar.
3. **Toda regra tem data e quem decidiu.** A substituída sai na hora e vai para o `HISTORICO.md`.
4. **A memória é rascunho de regra.** O dono confirmou: entra aqui (se vale para tudo) ou no contexto do projeto, e sai da memória.
5. **O que ninguém lê sai.** Uma vez por mês, `python -I medir\medir.py` lista o que nenhuma sessão leu em 30 dias.
6. **Comando antes de regra.** O que se faz igual três vezes vira comando em `comandos\`.
7. **Mudança vai por commit**, com a mensagem do efeito. O instalar mostra o que muda antes de aplicar.
8. **Público e genérico.** Nada de empresa, cliente, conta, porta ou caminho da máquina. Antes de enviar, `python comandos\varrer\varrer.py` tem de sair limpo, histórico incluído. Só o dono envia.
