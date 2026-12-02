#!/bin/bash
# na-vez: espera a vez da máquina, roda o comando e resume só as falhas.
#
# Espera, conferindo a cada NA_VEZ_INTERVALO segundos:
#   1. nenhuma trava de CI (NA_VEZ_TRAVAS, um padrão de arquivos; vazio = não confere);
#   2. memória livre (NA_VEZ_MB, em MB);
#   3. uma das NA_VEZ_VAGAS vagas de compilação da máquina.
# Depois roda o comando com a saída num log e imprime só as linhas de falha e de total.
#
# Uso (Git Bash; ponha em segundo plano e siga trabalhando):
#   bash na-vez.sh dotnet test tests/X.Tests --filter "FullyQualifiedName~Classe"
#   bash na-vez.sh --completo npm run build      # mostra a saída inteira no fim, e não só o resumo
# Saída: o código do próprio comando.
#
# Os valores vêm da seção "na_vez" de local/maquina.json e do contexto do projeto (comandos/config.py);
# o que estiver no ambiente ganha. Chaves: travas, mb, vagas, pasta_vagas, intervalo, log, livre_cmd.
eval "$(python "$(dirname "$0")/../config.py" --secao na_vez 2>/dev/null)"

COMPLETO=0
if [ "$1" = "--completo" ]; then COMPLETO=1; shift; fi
if [ $# -eq 0 ]; then echo "uso: na-vez.sh [--completo] <comando> [args...]" >&2; exit 64; fi

TRAVAS="${NA_VEZ_TRAVAS:-}"
MB="${NA_VEZ_MB:-2560}"
VAGAS="${NA_VEZ_VAGAS:-2}"
PASTA_VAGAS="${NA_VEZ_PASTA_VAGAS:-$HOME/.na-vez}"
INTERVALO="${NA_VEZ_INTERVALO:-30}"
LOG="${NA_VEZ_LOG:-${TEMP:-/tmp}/na-vez-$(date +%Y%m%d-%H%M%S)-$$.log}"

livre() {
  if [ -n "$NA_VEZ_LIVRE_CMD" ]; then bash -c "$NA_VEZ_LIVRE_CMD" | tr -dc '0-9'; return; fi
  powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)" | tr -dc '0-9'
}

travas() { [ -n "$TRAVAS" ] && compgen -G "$TRAVAS" >/dev/null 2>&1 && for t in $TRAVAS; do basename "$t"; done | tr '\n' ' '; }

# uma vaga é uma pasta com o pid de quem a segura; vaga de processo morto se libera sozinha
pegar_vaga() {
  mkdir -p "$PASTA_VAGAS"
  for i in $(seq 1 "$VAGAS"); do
    v="$PASTA_VAGAS/vaga-$i"
    if [ -d "$v" ]; then
      dono=$(cat "$v/pid" 2>/dev/null)
      if [ -n "$dono" ] && ! kill -0 "$dono" 2>/dev/null; then rm -rf "$v"; fi
    fi
    if mkdir "$v" 2>/dev/null; then echo $$ > "$v/pid"; VAGA="$v"; return 0; fi
  done
  return 1
}

ultimo=""
avisar() { [ "$1" != "$ultimo" ] && echo "[na-vez] $(date +%H:%M:%S) esperando: $1"; ultimo="$1"; }

while true; do
  t=$(travas)
  if [ -n "$t" ]; then avisar "a trava do CI ($t)"; sleep "$INTERVALO"; continue; fi
  l=$(livre); l=${l:-0}
  if [ "$l" -lt "$MB" ]; then avisar "memória: $l MB livres, precisa de $MB"; sleep "$INTERVALO"; continue; fi
  if ! pegar_vaga; then avisar "uma vaga de compilação (todas as $VAGAS ocupadas)"; sleep "$INTERVALO"; continue; fi
  # a trava pode ter aparecido enquanto pegava a vaga
  if [ -n "$(travas)" ]; then rm -rf "$VAGA"; VAGA=""; continue; fi
  break
done
trap '[ -n "$VAGA" ] && rm -rf "$VAGA"' EXIT

inicio=$(date +%s)
echo "[na-vez] $(date +%H:%M:%S) rodando ($l MB livres): $*"
"$@" > "$LOG" 2>&1
codigo=$?
dur=$(( $(date +%s) - inicio ))

echo "[na-vez] terminou com código $codigo em ${dur}s; log inteiro: $LOG"
if [ "$COMPLETO" = "1" ]; then cat "$LOG"; exit $codigo; fi
# só o que importa: falhas, erros de compilação e as linhas de total (dotnet, Karma, Playwright, ci-local)
grep -aE "(^|[^a-zA-Z])(Failed|FAILED|Falha|Com falha|falhou|FALHOU|error [A-Z]+[0-9]+|[Ee]rro:|Error:|✘|VERMELHO|VERDE|PARCIAL|Total de testes|Total tests|Aprovado!|Passed!|Executed [0-9]+ of|[0-9]+ (passed|failed|flaky)|Build succeeded|Compila..o com .xito|[0-9]+ Erro\(s\)|[0-9]+ Error\(s\))" "$LOG" \
  | grep -avE "warning|aviso|MSB3277" | sed 's/^[[:space:]]*//' | awk '!visto[$0]++' | head -40
exit $codigo
