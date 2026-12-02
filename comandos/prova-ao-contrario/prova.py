"""prova-ao-contrario: quebra o código de propósito, roda só os testes-alvo, confere que eles acusam e desfaz.

Teste novo tem de falhar no código antigo (regra do dono, 07/10/2026). Os agentes escreviam
este ciclo à mão, um script por entrega. Este faz o ciclo inteiro e sempre desfaz, mesmo com erro.

Uso:
  python prova.py --quebras quebras.json --teste "dotnet test --filter Classe" [--pasta <repo>] [--sem-base]
      quebras.json = [{"nome": "o código vale duas vezes", "arquivo": "src/X.cs", "de": "...", "para": "..."}, ...]
  Os caminhos de "arquivo" são relativos a --pasta (padrão: a pasta atual).

O que ele faz:
  1. Confere que os arquivos estão commitados (a prova vem depois do commit; o git é a rede de segurança).
  2. Roda o teste com o código inteiro: tem de passar, senão a prova não diz nada (--sem-base pula).
  3. Para cada quebra: troca o trecho, roda o teste, anota ACUSOU (falhou) ou NÃO ACUSOU (passou: buraco),
     e devolve o arquivo original. A volta grava com a data de agora: restaurar com a data antiga faz o
     .NET testar o binário velho (achado de 23/11/2026).
  4. No fim, confere com o git que nada ficou mudado.

Saída: 0 todas acusaram; 1 alguma não acusou ou o trecho não foi achado; 3 erro (base vermelha, arquivo sujo).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "troca-texto"))
from troca import TrocaErro, ler, gravar, trocar_texto  # noqa: E402

FALHA = re.compile(r"(fail|falh|error|erro|assert|exception|expected|esperad|✘|×)", re.I)


def git(pasta, *args):
    return subprocess.run(["git", "-C", pasta, *args], capture_output=True, encoding="utf-8", errors="replace")


def rodar_teste(comando, pasta, limite):
    inicio = time.time()
    try:
        r = subprocess.run(comando, shell=True, cwd=pasta, capture_output=True, encoding="utf-8",
                           errors="replace", timeout=limite)
        saida, codigo = (r.stdout or "") + (r.stderr or ""), r.returncode
    except subprocess.TimeoutExpired:
        saida, codigo = f"(passou de {limite} s e foi parado)", 124
    linhas = [l.strip() for l in saida.splitlines() if FALHA.search(l)]
    vistas = []
    for l in linhas:
        if l and l not in vistas:
            vistas.append(l)
    return codigo, vistas[:5], time.time() - inicio


def main(argv=None):
    p = argparse.ArgumentParser(description="Quebra, testa, confere que acusa e desfaz.")
    p.add_argument("--quebras", required=True)
    p.add_argument("--teste", required=True, help="o comando que roda SÓ os testes-alvo")
    p.add_argument("--pasta", default=".")
    p.add_argument("--sem-base", action="store_true", help="não roda o teste com o código inteiro antes")
    p.add_argument("--sem-git", action="store_true", help="aceita arquivo fora do git (sem a rede de segurança)")
    p.add_argument("--limite", type=int, default=1800, help="segundos por rodada de teste")
    a = p.parse_args(argv)
    pasta = os.path.abspath(a.pasta)
    with open(a.quebras, encoding="utf-8") as f:
        quebras = json.load(f)
    arquivos = sorted({q["arquivo"] for q in quebras})

    if not a.sem_git:
        for arq in arquivos:
            r = git(pasta, "status", "--porcelain", "--", arq)
            if r.returncode != 0 or r.stdout.strip():
                print(f"[prova] PAREI: {arq} não está commitado (ou a pasta não é git). A prova vem depois do commit.")
                return 3

    if not a.sem_base:
        codigo, linhas, seg = rodar_teste(a.teste, pasta, a.limite)
        if codigo != 0:
            print(f"[prova] PAREI: com o código inteiro o teste já falha (código {codigo}, {seg:.0f} s). Conserte antes.")
            for l in linhas:
                print("        " + l)
            return 3
        print(f"[prova] base verde ({seg:.0f} s)")

    resultado = []
    for q in quebras:
        caminho = os.path.join(pasta, q["arquivo"])
        original, bom = ler(caminho)
        try:
            quebrado, _ = trocar_texto(original, q["de"], q["para"])
        except TrocaErro as e:
            resultado.append((q["nome"], "NÃO ACHEI O TRECHO", [str(e)]))
            continue
        try:
            gravar(caminho, quebrado, bom)
            codigo, linhas, seg = rodar_teste(a.teste, pasta, a.limite)
        finally:
            gravar(caminho, original, bom)  # sempre volta, com a data de agora
            agora = time.time()
            os.utime(caminho, (agora, agora))
        estado = "ACUSOU" if codigo != 0 else "NÃO ACUSOU"
        resultado.append((q["nome"], estado, linhas if codigo != 0 else ["o teste passou com o código quebrado: buraco"]))

    print("\n[prova] resultado:")
    for nome, estado, linhas in resultado:
        print(f"  {estado:<18} {nome}")
        for l in linhas[:3]:
            print(f"                     {l[:160]}")

    if not a.sem_git:
        sujos = [arq for arq in arquivos if git(pasta, "status", "--porcelain", "--", arq).stdout.strip()]
        if sujos:
            print(f"[prova] ATENÇÃO: ficou diferença do commit em {', '.join(sujos)}. Rode git checkout -- nesses arquivos.")
            return 3
        print("[prova] o código voltou igual ao commit (conferido no git)")
    ruins = [r for r in resultado if r[1] != "ACUSOU"]
    print(f"[prova] {len(resultado) - len(ruins)} de {len(resultado)} quebras acusadas")
    return 1 if ruins else 0


if __name__ == "__main__":
    sys.exit(main())
