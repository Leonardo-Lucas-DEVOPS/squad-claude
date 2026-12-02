# A pasta Validação

O dono valida olhando, e não lendo (26/11/2026). Tudo o que ele aprova vai com foto ou vídeo, no chat e na pasta.

## A pasta
- `Validação\` na Área de Trabalho do dono (o caminho exato está em `local\maquina.json`, seção `validacao`), com `pendente\`, `aprovada\` e `reprovada\` (26/11).
- **Uma subpasta por item:** `<aaaa-mm-dd> - <assunto em palavras>`. Mudança que a equipe sugere leva `(prévia)` no fim do nome (01/12). Foto velha vai para a subpasta `old\`.
- **Ao apontar, diga o caminho inteiro da subpasta**, por exemplo `Desktop\Validação\pendente\2026-12-01 - Botão de exportar a carteira` (01/12). Combine o nome com o QA antes, para o nome dito ser o que existe.
- Comando `validacao-nova "<assunto>"`: cria a subpasta e o LEIA no formato único, e diz o caminho inteiro. `validacao-nova --conferir <pasta>` diz se ela está pronta para o dono.
- **Quem move entre as pastas** é quem orquestra, depois do "aprovado" do dono, ou o próprio dono. Ao montar um lote, o que está em `aprovada` pode entrar; o que está em `reprovada` volta ao dev com o porquê.

## O LEIA.txt: um formato só
```
<assunto em palavras> (<aaaa-mm-dd>, montado por <quem>)

O QUE MUDOU: <uma ou duas linhas, em palavras de quem usa>
ONDE VER: <endereço e cliques, ex.: http://localhost:<porta> > Carteira > Exportar>
O QUE CONFERIR: <o que deve estar diferente do antes>
O CÍRCULO MARCA: <foto: o que o círculo vermelho mostra, uma linha por foto>
COMO APROVAR: mova esta pasta para "aprovada". Para reprovar, mova para "reprovada" e escreva o porquê no fim deste arquivo.
```
Os campos são os que o dono pediu em 26/11 (o que muda, onde testar, como aprovar) e em 01/12 (o que conferir, o que o círculo marca).

## A foto
- **Cada foto leva um círculo vermelho** em volta do ponto a conferir (01/12). No Playwright: uma `div` fixa com borda vermelha de 4 px e `border-radius:50%` sobre a caixa do elemento, depois de a tela assentar (animações terminadas, alvo parado). A receita pronta é `comandos\validacao-nova\circulo.ts`. Para uma foto já tirada: `validacao-nova --circular <foto> x,y,largura,altura`.
- Lista de seleção aberta com o círculo por cima: a lista e o círculo na mesma camada da página (`comListaAberta`, na mesma receita).
- **Antes e depois do caso com nomes** em que a mudança aparece, e não o estado igual ao de antes (01/12: fotos que pareciam "igual" fizeram o dono reclamar, com razão).

## A prévia antes de fazer (01/12; fluxos desde o plano de 02/12)
- Mudança de **tela ou de fluxo** que a equipe sugere vai primeiro como prévia, em `pendente\<data> - <assunto> (prévia)`: o antes e o depois do caso do exemplo, o círculo e o LEIA. Fluxo vai como a sequência de telas, uma foto por passo.
- O dev só termina (testes, prova ao contrário, lote) com o ok do dono na prévia.
- A pergunta no quadro, quando houver, vai **junto** com a prévia, e não antes.

## Só chame o dono com o material pronto (01/12)
"Como eu vou validar se o material para validar não está lá ainda?" Um item só entra no "Esperando você" depois que quem chama **abriu a pasta e viu** que as fotos mostram a diferença. Enquanto o QA monta, o item não aparece para o dono.

## No chat
O mesmo item vai com as fotos principais, o caminho inteiro da subpasta e duas ou três linhas de explicação. Nada de pedir aprovação sem a imagem (26/11).

## Trabalho em ramo, o dono não vê (13/10 e 26/11)
Ponha na simulação assim que estiver pronto, diga onde clicar e gere a captura de antes e depois na entrega. Para o que já entrou sem foto, um dev fotografa na simulação, só lendo.
