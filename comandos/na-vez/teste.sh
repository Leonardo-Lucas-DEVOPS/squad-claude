#!/bin/bash
# Prova do na-vez: `bash teste.sh`. Finge a trava, a memória e as vagas numa pasta temporária;
# não olha a trava de verdade nem compila nada.
AQUI="$(cd "$(dirname "$0")" && pwd)"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
falhas=0
confere() { if [ "$2" = "0" ]; then echo "PASSOU $1"; else echo "FALHOU $1"; falhas=$((falhas+1)); fi; }
esperar_ate() { for _ in $(seq 1 60); do eval "$1" && return 0; sleep 0.25; done; return 1; }

export NA_VEZ_TRAVAS="$T/ci/*.trava" NA_VEZ_PASTA_VAGAS="$T/vagas" NA_VEZ_INTERVALO=0.2 NA_VEZ_VAGAS=1
export NA_VEZ_LIVRE_CMD="cat $T/livre" NA_VEZ_MB=2560 NA_VEZ_LOG="$T/na-vez.log"
mkdir -p "$T/ci"; echo 4000 > "$T/livre"
COMANDO=(bash -c "touch $T/rodou; echo 'Restaurando pacotes'; echo 'warning MSB3277: conflito'; echo '  Failed App.Testes.LoginTests.Entra [12 ms]'; echo 'Total tests: 10'; exit 3")

# 1. com a trava do CI, espera e não roda
mkdir "$T/ci/backend.trava"
bash "$AQUI/na-vez.sh" "${COMANDO[@]}" > "$T/saida1" 2>&1 &
pid=$!
esperar_ate "grep -q 'a trava do CI' $T/saida1"; confere "avisa que espera a trava" $?
[ ! -e "$T/rodou" ]; confere "não roda com a trava" $?

# 2. sem a trava mas com pouca memória, continua esperando
echo 1800 > "$T/livre"; rm -rf "$T/ci/backend.trava"
esperar_ate "grep -q 'memória: 1800 MB' $T/saida1"; confere "avisa que espera memória" $?
[ ! -e "$T/rodou" ]; confere "não roda com 1,8 GB livres" $?

# 3. vaga ocupada por outro processo vivo: espera
mkdir -p "$T/vagas/vaga-1"; sleep 30 & vivo=$!; echo $vivo > "$T/vagas/vaga-1/pid"
echo 4000 > "$T/livre"
esperar_ate "grep -q 'vaga de compilação' $T/saida1"; confere "espera a vaga ocupada" $?
[ ! -e "$T/rodou" ]; confere "não roda sem vaga" $?

# 4. o dono da vaga morre: a vaga se libera, o comando roda e o resumo sai
kill $vivo 2>/dev/null; wait $vivo 2>/dev/null
wait $pid; codigo=$?
[ -e "$T/rodou" ]; confere "roda quando tudo libera" $?
[ "$codigo" = "3" ]; confere "devolve o código do comando (3)" $?
grep -q "Failed App.Testes.LoginTests.Entra" "$T/saida1"; confere "o resumo traz a falha" $?
grep -q "Total tests: 10" "$T/saida1"; confere "o resumo traz o total" $?
! sed -n "/terminou com/,\$p" "$T/saida1" | grep -q "Restaurando pacotes"; confere "o resumo não traz o ruído" $?
! sed -n "/terminou com/,\$p" "$T/saida1" | grep -q "MSB3277"; confere "o resumo tira o aviso MSB3277" $?
[ ! -d "$T/vagas/vaga-1" ]; confere "devolve a vaga no fim" $?

echo; cat "$T/saida1" | sed 's/^/    /'
echo
if [ $falhas -eq 0 ]; then echo "na-vez: tudo passou"; else echo "$falhas falha(s)"; fi
exit $falhas
