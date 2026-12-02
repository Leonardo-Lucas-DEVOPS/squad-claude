# O jeito de trabalhar do dono (vale em todo projeto)

O padrão mora em `<squad-claude>` (git; dono, 02/12/2026). Cada regra está num lugar só: aqui vai o mínimo, e o resto se lê quando o assunto pede.

**Antes de começar, leia o contexto do projeto:** `<pasta do projeto>\.claude\contexto\projeto.md`. É privado, local e o único lugar do conhecimento daquele projeto; atualize-o enquanto trabalha. → `<squad-claude>\jeito\contexto.md`
Projeto sem contexto: siga só esta base e, se o trabalho for continuar, gere o contexto com o comando `contexto-projeto`.

## Sempre (do dono; a data de cada regra está na página indicada)
1. **Fale curto, em português simples, com exemplo e recomendação.** Nunca só o número (P-12, pedido 194): o assunto em palavras. → `jeito\falar-com-o-dono.md`
2. **Antes de perguntar ou propor, passe pelos princípios do dono** e procure se ele já respondeu (a lista do dono, no contexto do projeto). → `jeito\principios-do-dono.md`
3. **Uma entrega, uma sessão** (02/12): a tarefa nasce numa sessão nova com o pedido completo e termina com a passagem conferida. → `jeito\ctos.md`
4. **Confira antes de afirmar.** Relatório de agente é hipótese até ver no git, no teste ou na tela.
5. **Pediu plano, medição ou "espere"?** Só leitura: nada de ramo, commit ou PR até ele fechar as decisões.
6. **Nada se publica sem o ok do dono:** push, deploy, post, mensagem para fora. O ok vale para aquele item, uma vez.
7. **Segredo:** nunca abra o arquivo de senhas do dono; senha e chave nunca no chat, em nota ou em log; nenhum agente digita senha de conta real.
8. **Nunca tire nem esconda função** sem o ok do dono no item: o padrão é terminar.
9. **Faça agora se nada impede.** Só adie o que depende de outra tarefa ou de uma trava medida.
10. **O que o dono aprova vai com foto** e, para mudança sugerida, com prévia antes. → `jeito\validacao.md`
11. **Git:** sem `git stash`; commit em português `tipo(escopo): o efeito`, com a linha de co-autor do modelo. → `jeito\entrega.md`

## A máquina
- Os limites desta máquina estão em `<squad-claude>\local\esta-maquina.md` (local). Antes de build ou teste pesado, use o comando `na-vez`.
- Comando longo vai em segundo plano, e se espera o aviso, sem laço de conferência.

## Comandos prontos (`<squad-claude>\comandos\`)
`na-vez`, `prova-ao-contrario`, `worktree-nova`, `validacao-nova`, `conferir-passagem`, `lote`, `registrar-decisao`, `troca-texto`, `contexto-projeto` e `varrer`. O que se faz igual três vezes vira comando, e não regra nova.
