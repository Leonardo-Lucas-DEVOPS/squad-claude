#!/bin/bash
# lote: monta o lote de ramos sem checkout, roda o CI na vez da máquina, faz o merge e confere a main contra o lote.
# Só quem orquestra usa.
#
# Uso, de dentro do repositório (Git Bash):
#   bash lote.sh montar ci/lote-47-back feature/a fix/b     # sem checkout; a partir da main
#   bash lote.sh ci ci/lote-47-back backend                  # o CI do projeto, na vez da máquina (na-vez)
#   bash lote.sh merge ci/lote-47-back --verde feature/a fix/b   # só depois do VERDE completo; na main
#   bash lote.sh conferir ci/lote-47-back                    # a main tem de ser idêntica ao lote
# O CI e a base vêm da seção "lote" do contexto do projeto (chaves: ci, base); o ambiente ganha.
# O script de CI recebe <tipo> <lote> e tem de imprimir VERDE, VERMELHO ou PARCIAL.
# Saída: 0 ok; 1 conflito, diferença ou CI que não deu VERDE; 2 erro de uso.
eval "$(python "$(dirname "$0")/../config.py" --secao lote 2>/dev/null)"

BASE="${LOTE_BASE:-main}"
CI="${LOTE_CI:-}"
AQUI="$(cd "$(dirname "$0")" && pwd)"
diga() { echo "[lote] $*"; }
pare() { echo "[lote] PAREI: $*"; exit "${2:-1}"; }
existe() { git rev-parse --verify -q "refs/heads/$1" >/dev/null; }

acao="$1"; lote="$2"; shift 2 2>/dev/null
[ -z "$acao" ] || [ -z "$lote" ] && { sed -n '5,9p' "$0"; exit 2; }
git rev-parse --git-dir >/dev/null 2>&1 || pare "aqui não é um repositório git." 2

case "$acao" in
  montar)
    [ $# -gt 0 ] || pare "diga os ramos do lote." 2
    existe "$BASE" || pare "a base $BASE não existe." 2
    c=$(git rev-parse "refs/heads/$BASE")
    for r in "$@"; do
      existe "$r" || pare "o ramo $r não existe (procurei refs/heads/$r)."
      if git merge-base --is-ancestor "refs/heads/$r" "$c"; then diga "aviso: $r já está na $BASE; entra sem mudar nada."; fi
      if ! t=$(git merge-tree --write-tree --name-only "$c" "refs/heads/$r"); then
        diga "CONFLITO ao juntar $r. Arquivos:"; echo "$t" | tail -n +2 | sed '/^$/,$d' | sed 's/^/        /'
        pare "o lote não foi criado. Devolva $r ao dev com esta lista."
      fi
      c=$(git commit-tree "$t" -p "$c" -p "$(git rev-parse "refs/heads/$r")" -m "Merge branch '$r' into $lote")
      diga "entrou: $r"
    done
    git branch -f "$lote" "$c" >/dev/null || pare "não consegui gravar o ramo $lote."
    diga "lote $lote = ${c:0:8}, com $# ramo(s), a partir da $BASE $(git rev-parse --short=8 "refs/heads/$BASE"). Nada foi trocado na pasta."
    ;;
  ci)
    tipo="$1"; [ "$tipo" = backend ] || [ "$tipo" = frontend ] || pare "diga backend ou frontend." 2
    existe "$lote" || pare "o lote $lote não existe."
    [ -n "$CI" ] || pare "o projeto não diz qual é o CI (chave lote.ci no contexto do projeto)."
    [ -f "$CI" ] || pare "não achei o CI em $CI."
    diga "rodando $(basename "$CI") $tipo $lote na vez da máquina (ponha este comando em segundo plano)."
    ( cd "$(dirname "$CI")" && bash "$AQUI/../na-vez/na-vez.sh" --completo bash "$CI" "$tipo" "$lote" ) > "${LOTE_LOG:-${TEMP:-/tmp}/lote-ci-$$.log}" 2>&1
    codigo=$?
    log="${LOTE_LOG:-${TEMP:-/tmp}/lote-ci-$$.log}"
    veredito=$(grep -aoE "PARCIAL (OK|FALHOU)|VERMELHO|VERDE" "$log" | tail -1)
    diga "CI terminou com código $codigo: ${veredito:-sem veredito}. Log: $log"
    [ "$veredito" = "VERDE" ] && [ $codigo -eq 0 ] || pare "só o VERDE completo vale para merge."
    ;;
  merge)
    [ "$1" = "--verde" ] || pare "o merge só vem depois do CI VERDE completo do lote. Diga --verde para confirmar que viu o VERDE." 2
    shift; [ $# -gt 0 ] || pare "diga os ramos, na ordem do lote." 2
    [ "$(git symbolic-ref --short -q HEAD)" = "$BASE" ] || pare "a pasta não está na $BASE."
    [ -z "$(git status --porcelain --untracked-files=no)" ] || pare "a $BASE tem mudança sem commit."
    for r in "$@"; do
      existe "$r" || pare "o ramo $r não existe."
      if ! git merge --no-ff -q "refs/heads/$r" -m "Merge branch '$r'"; then
        git merge --abort; pare "o merge de $r deu conflito e foi desfeito. Ele estava no lote? Confira a ordem."
      fi
      diga "merge: $r"
    done
    exec bash "$0" conferir "$lote"
    ;;
  conferir)
    existe "$lote" || pare "o lote $lote não existe."
    if git diff --quiet "refs/heads/$BASE" "refs/heads/$lote"; then
      diga "a $BASE é idêntica ao lote $lote: o que entrou é o que passou no CI."
    else
      diga "DIFERENTE: a $BASE não é o que passou no CI. Arquivos:"; git diff --stat "refs/heads/$BASE" "refs/heads/$lote" | sed 's/^/        /'
      exit 1
    fi
    ;;
  *) pare "ação desconhecida: $acao (montar, ci, merge, conferir)." 2 ;;
esac
