# Contexto privado deste projeto

Esta pasta (`.claude\contexto\`) é o **único lugar** do conhecimento deste projeto: o que o dono decidiu, como o produto funciona, as pessoas de teste, as portas, os segredos (só onde ficam) e as armadilhas. Ela é **local**: nunca vai para o git nem para fora desta máquina.

- **Quem lê:** toda sessão que trabalha neste projeto, antes de começar, a partir do `projeto.md`. Leia só o arquivo que o assunto pede.
- **Quem escreve:** os agentes, **enquanto trabalham**. Decisão do dono, armadilha nova, porta nova: grave na hora, no arquivo certo, com a data e quem decidiu. A memória da sessão é rascunho; o que vale mora aqui.
- **Cada coisa num lugar só.** Não copie para outro arquivo: aponte para o daqui.
- **Nunca uma senha, chave ou token.** Só onde fica (o arquivo, a chave do arquivo).
- **Conferir:** `python <squad-claude>\comandos\contexto-projeto\contexto.py conferir <pasta do projeto>`.

| Arquivo | O quê |
|---|---|
| `projeto.md` | o que é, onde mora, a entrega neste projeto, a máquina e os segredos |
| `lista-do-dono.md` | o que espera o dono e as respostas dele que ainda mandam (o comando `registrar-decisao` escreve aqui) |
| `principios-da-empresa.md` | os princípios do dono que são só deste negócio |
| `personas.md` | os papéis do produto e as pessoas de teste (onde fica a senha, nunca a senha) |
| `armadilhas.md` | o que já mordeu, com a data e como evitar |
| `config.json` | o que o gancho de proteção e os comandos precisam saber deste projeto |
