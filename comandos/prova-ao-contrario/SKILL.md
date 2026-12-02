---
name: prova-ao-contrario
description: Quebra o código de propósito, roda só os testes-alvo, confere que eles acusam e desfaz, gravando com a data nova. Use em toda entrega com teste novo, depois do commit e antes de mandar para o lote.
---
# prova-ao-contrario

Regra do dono (07/10/2026): teste novo tem de falhar no código antigo, por comportamento.

1. Escreva as quebras num JSON (com a ferramenta de escrever arquivo, sem heredoc):
```json
[{"nome": "o código vale duas vezes", "arquivo": "src/Dominio/Codigo.cs",
  "de": "c.UsadoEm == null && c.ExpiraEm > agora", "para": "c.ExpiraEm > agora"}]
```
2. Rode, na vez da máquina e em segundo plano:
```bash
bash <squad-claude>/comandos/na-vez/na-vez.sh --completo python <squad-claude>/comandos/prova-ao-contrario/prova.py --quebras quebras.json --teste "dotnet test tests/X.Tests --filter Classe" --pasta .
```
- Para cada quebra: **ACUSOU** (bom), **NÃO ACUSOU** (buraco: falta teste) ou **NÃO ACHEI O TRECHO**.
- Recusa arquivo não commitado; roda antes o teste com o código inteiro (tem de passar); sempre devolve o arquivo e confere no git.
- Devolve com a data de agora: restaurar com a data antiga faz o .NET testar o binário velho (23/11).
- No Playwright, `toHaveCount(0)` tenta de novo e não pega o que pisca: prefira uma conferência que falhe de uma vez.
- Ponha o resultado na passagem. Prova: `python teste.py`.
