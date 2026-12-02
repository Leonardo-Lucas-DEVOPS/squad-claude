#!/bin/bash
# Roda a prova de cada comando e o teste do gancho de proteção: `bash comandos/testar-tudo.sh`.
# Nada aqui toca em projeto nenhum nem no ~\.claude: cada prova usa uma pasta temporária.
R="$(cd "$(dirname "$0")/.." && pwd)"
ok=0; ruim=0
prova() {
  nome="$1"; shift
  if saida=$("$@" 2>&1); then echo "PASSOU  $nome"; ok=$((ok+1))
  else echo "FALHOU  $nome"; echo "$saida" | grep -E "FALHOU|falha" | head -5 | sed 's/^/        /'; ruim=$((ruim+1)); fi
}
prova "troca-texto"        python "$R/comandos/troca-texto/teste.py"
prova "prova-ao-contrario" python "$R/comandos/prova-ao-contrario/teste.py"
prova "na-vez"             bash   "$R/comandos/na-vez/teste.sh"
prova "worktree-nova"      powershell -NoProfile -ExecutionPolicy Bypass -File "$(cygpath -w "$R/comandos/worktree-nova/teste.ps1")"
prova "validacao-nova"     python "$R/comandos/validacao-nova/teste.py"
prova "conferir-passagem"  python "$R/comandos/conferir-passagem/teste.py"
prova "lote"               bash   "$R/comandos/lote/teste.sh"
prova "registrar-decisao"  python "$R/comandos/registrar-decisao/teste.py"
prova "contexto-projeto"   python "$R/comandos/contexto-projeto/teste.py"
prova "varrer"             python "$R/comandos/varrer/teste.py"
prova "gancho protecao.js" node   "$R/ganchos/protecao.teste.js"
prova "medir"              python "$R/medir/teste.py"
echo
echo "$ok passaram, $ruim falharam"
exit $ruim
