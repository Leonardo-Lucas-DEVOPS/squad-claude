# A entrega: do ramo ao ar

**Um caminho só (dono, 02/12/2026):** ramo → lote com CI VERDE → main local → ambiente de simulação com fotos na pasta Validação → ok do dono no chat → push na main → homologação. Sem ramo intermediário de "staging" nos projetos do dono. Os comandos de cada projeto (build, testes, CI, portas) estão no contexto dele.

## 1. O pedido (antes de qualquer código)
Chega completo (plano de 02/12), senão a sessão pergunta antes de começar:
- **pronto quando…:** o critério que se confere;
- **a decisão do dono** que sustenta o pedido, já conferida contra as outras na lista do dono;
- **o ramo-base**;
- **para QA:** o que deve ficar diferente do antes, e o que pode gravar ou apagar.
As 1 a 3 decisões que mudam o desenho fecham antes (`principios-do-dono.md`).

## 2. O ramo e o commit (o dev)
- Um ramo por assunto, `feature/…`, `fix/…` ou `chore/…`, com o **mesmo nome no back e no front** quando a mudança atravessa os dois. Nunca direto na `main`. Cada ramo tem a sua worktree: comando `worktree-nova`.
- Commit em português, `tipo(escopo): o efeito`, onde o efeito é o que muda para quem usa. Termina com a linha `Co-Authored-By` do modelo. Build e testes verdes **em cada commit**.
- **Sem `git stash`:** o stash é um só para todas as worktrees; em 21/10 um agente puxou o de outro. Trabalho pela metade vai num commit "wip" do próprio ramo ou num patch no scratchpad (28/10).
- **A prova ao contrário:** teste novo tem de falhar no código antigo, por comportamento e não por não compilar (07/10). Faça depois do commit e confira que o arquivo voltou: comando `prova-ao-contrario`. Restaurar o arquivo com a data antiga faz o .NET testar o binário velho (23/11).
- Anote os números de testes antes e depois: só podem subir ou ficar iguais.
- **A migration** se lê linha a linha e vai no mesmo commit da entidade. Para mover dado, a cópia se escreve à mão antes do drop, e o `Down` devolve o dado.

## 3. O lote e o CI (quem orquestra)
- Os ramos prontos se juntam num `ci/lote-<N>-back` ou `-front`, montado **sem checkout**: comando `lote`. Roda **um** CI por vez, em segundo plano, na vez da máquina (`na-vez`).
- Só o **VERDE completo** vale. O filtro parcial dá PARCIAL, que serve só para o dev conferir.
- VERMELHO volta ao dev, com o log, e o lote roda de novo. Defeito de teste também volta. Antes de culpar o código, olhe a duração: CI muito mais lento que o normal é carga da máquina.

## 4. O merge na main local (só quem orquestra)
- `git merge --no-ff refs/heads/<ramo> -m "Merge branch '<ramo>'"`, na ordem do lote; depois a main tem de ser **idêntica** ao que passou no CI (`lote conferir`). **A main local é a verdade** (06/10). Nenhum dev faz merge.
- O que é grande e ainda não está pronto para todos entra na main **desligado por chave** (por cliente), e não num ramo à parte (02/12).

## 5. A validação com o dono
Depois do merge, a simulação sobe com a main nova, o QA tira as fotos e quem orquestra confere a pasta antes de chamar o dono: `validacao.md`. Trabalho em ramo o dono não vê (13/10).

## 6. O push e o ar
- **Push, para qualquer remoto, só com o ok do dono no item** (a validação com fotos é esse ok), de novo a cada vez (23/10, 02/12).
- O gancho de proteção barra o push na main feito por agente; quem envia é o dono, com o comando que quem orquestra prepara. Ninguém mexe no gancho sem ele.
- A homologação (e a produção) se confere **só lendo**, depois do deploy.

## 7. Projetos de outros times (dono, 02/12)
O mesmo teste e as mesmas fotos, mas o código vai para o `staging` deles ou para **um ramo novo só do dono**, **nunca para a main deles** (a main de outro time pode publicar sozinha em produção).

## 8. A passagem
Toda entrega termina com a passagem na pasta de passagens do projeto (o contexto diz qual): o objetivo, a decisão, os ramos e commits, o que está feito e provado, o que falta, como provar e as armadilhas. Quem orquestra confere contra o git e a máquina (comando `conferir-passagem`) antes de arquivar a sessão (02/12).
