# O contexto do projeto

**Regra do dono (02/12/2026):** "esses detalhes de cada projeto devem ser arquivos gerados e consultados dentro de cada projeto, como um contexto privado não versionado, que só existe localmente e que evolui enquanto trabalhamos".

## O que é
- Uma pasta dentro do próprio projeto: `<pasta do projeto>\.claude\contexto\`.
- É o **único lugar** do conhecimento daquele projeto: o que o dono decidiu e o que espera por ele, como o produto funciona, os princípios que são só daquele negócio, as pessoas de teste, as portas e os serviços, onde ficam os segredos (nunca o valor) e as armadilhas.
- É **privado e local:** nunca vai para o git do projeto, nem para este repositório, nem para fora da máquina. Quando a pasta está dentro de um repositório, o caminho dela entra no `.git\info\exclude` daquele repositório (o `.gitignore` do projeto não muda).
- Este repositório (`squad-claude`) é público e genérico: aqui ficam só o jeito, os comandos e os **modelos** do contexto (`modelos\contexto\`). Nenhum nome de cliente, conta, porta, caminho ou decisão de projeto entra aqui.

## Como se usa
1. **Gerar:** `python <squad-claude>\comandos\contexto-projeto\contexto.py iniciar <pasta do projeto>`. Cria o que falta a partir dos modelos e nunca sobrescreve.
2. **Ler antes de começar:** o `projeto.md` primeiro; o resto, só o arquivo que o assunto pede.
3. **Atualizar enquanto trabalha:** decisão do dono (pelo comando `registrar-decisao`, na hora), porta nova, armadilha nova, pessoa de teste nova. Com a data e quem decidiu. Regra substituída sai na hora; a troca fica anotada no histórico do próprio contexto.
4. **Conferir:** `contexto.py conferir <pasta do projeto>` lista o que há, o que falta e acusa se o git estiver vendo a pasta.

## O que mora onde
| Onde | O quê |
|---|---|
| `squad-claude\jeito\` | como o dono trabalha, em qualquer projeto |
| `squad-claude\local\` (fora do git) | o que é desta máquina: limites, caminhos, a lista de termos que não podem ir a público, as pendências da instalação |
| `<projeto>\.claude\contexto\` (fora do git) | tudo o que é daquele projeto e daquele negócio |
| a memória das sessões | rascunho: quando o dono confirma, vai para o contexto (ou para o jeito, se valer para tudo) e sai da memória |

## O gancho e os comandos
O gancho de proteção e os comandos `na-vez` e `lote` são genéricos. O que é proibido ou específico de cada projeto (pastas de segredo, domínios que não se tocam, o script de CI, o script de remover worktree) eles leem do `config.json` do contexto; o que é da máquina, do `local\maquina.json`.

## Antes de publicar este repositório
`python <squad-claude>\comandos\varrer\varrer.py` procura segredos e os termos da lista local em todo o histórico. Só o dono envia ao GitHub.
