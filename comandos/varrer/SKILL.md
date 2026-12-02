---
name: varrer
description: Procura segredos e termos proibidos num repositório inteiro, com todo o histórico, nomes de arquivo, mensagens de commit e autores. Use antes de tornar um repositório público ou de enviá-lo para fora pela primeira vez.
---
# varrer

```bash
python <squad-claude>/comandos/varrer/varrer.py                                   # este repositório
python <squad-claude>/comandos/varrer/varrer.py --repo <pasta> --termos <lista> --autor <e-mail>
```
- **Segredos:** chave privada, chaves de nuvem, tokens, senha escrita em configuração ou em URL, `.env` e certificado guardados.
- **Termos:** a lista local `local\termos-proibidos.txt` (fora do git): um termo por linha, sem diferença de maiúscula, `re:` para expressão regular. Ponha nela os nomes da empresa, dos clientes, das contas, os caminhos e as portas da máquina.
- **Histórico inteiro:** um segredo que entrou num commit e saiu no seguinte continua público; o comando acha. A saída é reescrever o histórico antes do primeiro envio.
- **Autores:** com `--autor` (ou `varrer.autores` no `local\maquina.json`), todo commit tem de ser desse e-mail.
- Só o dono envia ao GitHub, depois da varredura limpa. Prova: `python teste.py`.
