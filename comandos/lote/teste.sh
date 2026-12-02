#!/bin/bash
# Prova do lote: `bash teste.sh`. Repositório de brinquedo numa pasta temporária; o CI é de mentira.
AQUI="$(cd "$(dirname "$0")" && pwd)"
L="$AQUI/lote.sh"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
falhas=0
confere() { if [ "$2" = "0" ]; then echo "PASSOU $1"; else echo "FALHOU $1"; falhas=$((falhas+1)); fi; }

cd "$T" && git init -q -b main && git config user.email t@l && git config user.name t
echo base > a.txt && git add . && git commit -qm base
git checkout -qb feature/x && echo x > x.txt && echo "linha do x" > b.txt && git add . && git commit -qm x
git checkout -q main && git checkout -qb feature/y && echo y > y.txt && git add . && git commit -qm y
git checkout -q main && git checkout -qb feature/z && echo "linha do z" > b.txt && git add . && git commit -qm z
git checkout -q main
antes=$(git rev-parse HEAD)

# 1. montar sem checkout
bash "$L" montar ci/lote-1 feature/x feature/y > saida 2>&1; rc=$?
[ $rc -eq 0 ] && git rev-parse -q --verify refs/heads/ci/lote-1 >/dev/null; confere "monta o lote com x e y" $?
[ "$(git rev-parse HEAD)" = "$antes" ] && [ "$(git symbolic-ref --short HEAD)" = main ]; confere "não troca a pasta nem a main" $?
[ "$(git show ci/lote-1:x.txt)" = x ] && [ "$(git show ci/lote-1:y.txt)" = y ]; confere "o lote tem os dois ramos" $?

# 2. conflito: não cria o lote e diz o arquivo
bash "$L" montar ci/lote-2 feature/x feature/z > saida 2>&1; rc=$?
[ $rc -eq 1 ] && grep -q "CONFLITO ao juntar feature/z" saida && grep -q "b.txt" saida; confere "acusa o conflito com o arquivo" $?
! git rev-parse -q --verify refs/heads/ci/lote-2 >/dev/null; confere "com conflito, o lote não nasce" $?

# 3. o CI na vez (CI e máquina de mentira)
printf '#!/bin/bash\necho "rodando $1 $2"\necho "Resultado: VERDE"\n' > ci-falso.sh
LOTE_CI="$T/ci-falso.sh" LOTE_LOG="$T/ci.log" NA_VEZ_TRAVAS="$T/nada/*.trava" NA_VEZ_LIVRE_CMD="echo 9999" NA_VEZ_PASTA_VAGAS="$T/vagas" \
  bash "$L" ci ci/lote-1 backend > saida 2>&1; rc=$?
[ $rc -eq 0 ] && grep -q "VERDE" saida; confere "o CI na vez devolve o VERDE" $?
printf '#!/bin/bash\necho "Resultado: VERMELHO"\nexit 1\n' > ci-falso.sh
LOTE_CI="$T/ci-falso.sh" LOTE_LOG="$T/ci.log" NA_VEZ_TRAVAS="$T/nada/*.trava" NA_VEZ_LIVRE_CMD="echo 9999" NA_VEZ_PASTA_VAGAS="$T/vagas" \
  bash "$L" ci ci/lote-1 backend > saida 2>&1; rc=$?
[ $rc -eq 1 ] && grep -q "só o VERDE completo vale" saida; confere "o CI VERMELHO barra o merge" $?

# 4. merge: sem --verde recusa; com --verde faz e confere
bash "$L" merge ci/lote-1 feature/x feature/y > saida 2>&1; rc=$?
[ $rc -eq 2 ] && [ "$(git rev-parse HEAD)" = "$antes" ]; confere "merge sem --verde é recusado" $?
bash "$L" merge ci/lote-1 --verde feature/x feature/y > saida 2>&1; rc=$?
[ $rc -eq 0 ] && grep -q "idêntica ao lote" saida; confere "merge com --verde e a main igual ao lote" $?
[ "$(git log -1 --format=%s)" = "Merge branch 'feature/y'" ] && [ "$(git rev-list --count --merges main)" = 2 ]; confere "dois merges --no-ff com a mensagem certa" $?

# 5. conferir pega a main diferente do lote
echo "mexido" >> a.txt && git commit -qam "mexida fora do lote"
bash "$L" conferir ci/lote-1 > saida 2>&1; rc=$?
[ $rc -eq 1 ] && grep -q "DIFERENTE" saida && grep -q "a.txt" saida; confere "conferir acusa a main diferente do lote" $?

echo
if [ $falhas -eq 0 ]; then echo "lote: tudo passou"; else echo "$falhas falha(s)"; fi
exit $falhas
