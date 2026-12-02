"""contexto-projeto: gera e mantém o contexto privado de um projeto, `<projeto>/.claude/contexto/`.

O contexto é o único lugar do conhecimento do projeto (decisões do dono, produto, pessoas de teste, portas,
armadilhas). Fica só nesta máquina: nunca vai para o git. Regra do dono de 02/12/2026.

Uso:
  python contexto.py iniciar <pasta do projeto> [--simular]
      cria a pasta com os modelos que faltam (nunca sobrescreve) e, se ela estiver dentro de um repositório git,
      põe o caminho dela no .git/info/exclude desse repositório (o git não a vê, e ninguém precisa mudar o .gitignore)
  python contexto.py conferir <pasta do projeto>
      lista os arquivos, o que falta dos modelos, quantos "a preencher" restam, se o config.json lê, e se o git
      ignora a pasta (e não tem nada dela guardado)
Saída: 0 ok; 1 algo para corrigir (o contexto aparece no git, config.json quebrado); 3 erro de uso.
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

MODELOS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "modelos", "contexto"))


def git(pasta, *args):
    r = subprocess.run(["git", "-C", pasta, *args], capture_output=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def repositorio(pasta):
    """(raiz do repositório, arquivo exclude) se `pasta` está dentro de um repositório git; senão (None, None)."""
    alvo = pasta
    while not os.path.isdir(alvo):
        alvo = os.path.dirname(alvo)
    rc, raiz = git(alvo, "rev-parse", "--show-toplevel")
    if rc != 0:
        return None, None
    _, comum = git(alvo, "rev-parse", "--git-common-dir")
    comum = comum if os.path.isabs(comum) else os.path.join(alvo, comum)
    return os.path.realpath(raiz), os.path.join(os.path.realpath(comum), "info", "exclude")


def iniciar(projeto, simular):
    ctx = os.path.join(projeto, ".claude", "contexto")
    faltam = [m for m in sorted(os.listdir(MODELOS)) if not os.path.exists(os.path.join(ctx, m))]
    print(f"[contexto] {ctx}")
    for m in faltam:
        print(f"  {'criaria' if simular else 'criei'}: {m} (do modelo)")
    if not faltam:
        print("  nada a criar: todos os arquivos dos modelos já existem (nenhum foi tocado)")
    raiz, exclude = repositorio(ctx)
    linha = None
    if raiz:
        rel = os.path.relpath(os.path.realpath(ctx), raiz).replace("\\", "/") + "/"
        linha = "/" + rel
        atual = open(exclude, encoding="utf-8").read() if os.path.exists(exclude) else ""
        if linha in atual.splitlines() or rel in atual.splitlines():
            print(f"  o git já ignora: {linha} ({exclude})")
            linha = None
        else:
            print(f"  {'poria' if simular else 'pus'} {linha} em {exclude}")
    else:
        print("  a pasta não está dentro de um repositório git: nada a ignorar")
    if simular:
        print("[contexto] SIMULAÇÃO: nada foi gravado.")
        return 0
    os.makedirs(ctx, exist_ok=True)
    for m in faltam:
        shutil.copy(os.path.join(MODELOS, m), os.path.join(ctx, m))
    if linha:
        os.makedirs(os.path.dirname(exclude), exist_ok=True)
        with open(exclude, "a", encoding="utf-8", newline="\n") as f:
            f.write(f"\n# contexto privado do projeto (squad-claude, {datetime.date.today():%d/%m/%Y}): local, nunca versionado\n{linha}\n")
    return conferir(projeto)


def conferir(projeto):
    ctx = os.path.join(projeto, ".claude", "contexto")
    if not os.path.isdir(ctx):
        print(f"[contexto] não existe {ctx}. Rode: contexto.py iniciar {projeto}")
        return 1
    problemas = []
    print(f"[contexto] {ctx}")
    for raiz, _, arqs in os.walk(ctx):
        for a in sorted(arqs):
            p = os.path.join(raiz, a)
            rel = os.path.relpath(p, ctx)
            quando = datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%d/%m/%Y")
            if a.endswith((".md", ".json", ".txt")):
                texto = open(p, encoding="utf-8-sig", errors="replace").read()
                falta = texto.lower().count("a preencher")
                print(f"  {rel:<40} {texto.count(chr(10)) + 1:5d} linhas  mudou em {quando}" + (f"  ({falta} a preencher)" if falta else ""))
                if a == "config.json":
                    try:
                        json.loads(texto)
                    except ValueError as e:
                        problemas.append(f"config.json não lê: {e}")
    faltam = [m for m in sorted(os.listdir(MODELOS)) if not os.path.exists(os.path.join(ctx, m))]
    if faltam:
        print(f"  faltam, dos modelos: {', '.join(faltam)} (contexto.py iniciar cria sem tocar no resto)")
    raiz, _ = repositorio(ctx)
    if raiz:
        ctx_real = os.path.realpath(ctx)
        _, guardados = git(raiz, "ls-files", "--", os.path.relpath(ctx_real, raiz).replace("\\", "/"))
        if guardados:
            problemas.append(f"o git guarda arquivos do contexto: {guardados.splitlines()[:5]} (tire com git rm --cached)")
        if git(raiz, "check-ignore", "-q", os.path.relpath(os.path.join(ctx_real, "LEIA.md"), raiz))[0] != 0:
            problemas.append("o git não ignora a pasta do contexto (rode contexto.py iniciar)")
        else:
            print(f"  o git do repositório {raiz} ignora o contexto")
    else:
        print("  fora de repositório git: nada a ignorar")
    for p in problemas:
        print(f"  PROBLEMA: {p}")
    print("[contexto] " + ("pronto." if not problemas else f"{len(problemas)} problema(s)."))
    return 1 if problemas else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Gera e confere o contexto privado de um projeto.")
    ap.add_argument("acao", choices=["iniciar", "conferir"])
    ap.add_argument("projeto")
    ap.add_argument("--simular", action="store_true")
    a = ap.parse_args(argv)
    projeto = os.path.abspath(a.projeto)
    if not os.path.isdir(projeto):
        print(f"[contexto] PAREI: {projeto} não é uma pasta.")
        return 3
    return iniciar(projeto, a.simular) if a.acao == "iniciar" else conferir(projeto)


if __name__ == "__main__":
    sys.exit(main())
