# Os ctos: papéis, sessões, passagem, consumo e máquina

A equipe são sessões do Claude Code chamadas ctos, numeradas por geração. O número muda; o papel não.

## Os papéis por frente
- **Quem orquestra:** recebe os assuntos do dono e redistribui na hora, a quem é da frente; responde ao dono em uma linha, quem pegou (25/11). Fica com o que só ele faz: a **ordem** (o que entra antes, quem pega o quê) e a **máquina** (as vagas de compilação, a simulação ligada ou não), o lote, o CI, o merge na main local, o painel do projeto e a conversa com o dono. **Não investiga nem conserta:** pergunta que pede análise também vai a um agente. Confere a entrega antes de ela chegar ao dono e traduz os devs para ele.
- **Back, front, QA e as outras frentes:** uma frente cada. Executam com teste, prova ao contrário e passagem.
- **A sessão à parte do dono:** conversa direta com ele sobre um assunto dele. Não fala com quem orquestra (02/12).
- **Modelo e quantidade:** todos no modelo mais capaz, sem limite de quantidade (dono, 02/12: "esquece isso de limitar quantidade ou por modelos"). O que limita é a máquina (abaixo) e o retrabalho.

## Uma entrega, uma sessão (dono, 02/12)
- Cada entrega nasce numa **sessão nova**, com o pedido completo (`entrega.md` §1). O nome da sessão é a entrega, e não o cto.
- Termina com a **passagem da entrega**, conferida por quem orquestra contra o git e a máquina (`conferir-passagem`), e só então a sessão é arquivada. A continuação nasce numa sessão nova, a partir da passagem.
- Por quê: 88% do gasto era conversa relida a cada volta, em sessões de centenas de milhares de tokens. Sem quadro vivo: o painel do projeto basta para o dono ver quem faz o quê.

## A passagem
- O formato: objetivo, decisão do dono que a sustenta, ramos e commits, o que está feito **e provado**, o que falta, como provar, armadilhas.
- Escreva só o que conferiu no git e na máquina. Passagens já erraram horas, portas e estados: rode `conferir-passagem` antes de entregar.
- **Na troca de geração**, o antecessor fica aberto até o sucessor conferir a passagem; o que não bate vira uma mensagem só, com todas as perguntas; o sucessor fecha com "Conferida por <quem> em <data>". O antecessor só é arquivado com o ok do dono (01/12).
- O que a entrega ensinou sobre o projeto (porta, armadilha, decisão) vai também para o contexto do projeto, e não só para a passagem.

## O consumo
- Antes de abrir ou acordar uma sessão, olhe o uso da conta. Em 30/11 o limite da semana acabou num dia: ctos acordando uns aos outros, cada um relendo o contexto inteiro.
- **Entre sessões, só a mensagem de fim**, sem andamento. Mensagem a sessão ocupada cruza com o trabalho dela.
- **Esperar sem laço:** comando longo vai em segundo plano e se espera o aviso; a vez da máquina se espera com `na-vez`, e não com laço de conferência relendo o contexto.
- Não leia o que não vai usar: arquivo de teste inteiro para mexer em 2 linhas, HTML que é quase tudo estilo, saída de build inteira (`na-vez` resume só as falhas). Nunca `grep -r` em pasta de banco de dados.
- Quem não tem tarefa fica parado.

## A máquina
- Os números desta máquina (memória livre mínima, quantos compilam juntos, quando ela dorme) estão em `local\esta-maquina.md`, e o `na-vez` os aplica.
- **Um build ou teste de cada vez** por dev; no .NET, `dotnet build-server shutdown` no fim de cada rodada (o compilador segurou gigas de memória em 16/11).
- Servidor que acabou de ser usado se desliga (servidor de desenvolvimento de worktree, API de ensaio, navegador de teste).
- Para parar um dev, mande PAUSA pela mensagem, e não mate o processo dele.

## Repositório de outro cto
Só leitura, sem checkout. Nunca a main de outro time (`entrega.md` §7).
