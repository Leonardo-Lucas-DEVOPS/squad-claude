"""Prova do conferir-passagem: `python teste.py`. Repositório e "GitHub" de brinquedo numa pasta temporária,
e uma porta aberta por este próprio teste."""
import os
import socket
import subprocess
import sys
import tempfile

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "conferir.py")
falhas = []


def sh(pasta, *args):
    return subprocess.run(args, cwd=pasta, capture_output=True, encoding="utf-8").stdout.strip()


def confere(nome, cond, extra=""):
    print(("PASSOU " if cond else "FALHOU ") + nome + ("" if cond else f"\n{extra}"))
    if not cond:
        falhas.append(nome)


with tempfile.TemporaryDirectory() as d:
    remoto, repo = os.path.join(d, "remoto.git"), os.path.join(d, "app-backend")
    sh(d, "git", "init", "-q", "--bare", "-b", "main", remoto)
    os.makedirs(repo)
    for c in (["git", "init", "-q", "-b", "main"], ["git", "config", "user.email", "t@l"], ["git", "config", "user.name", "t"],
              ["git", "remote", "add", "origin", remoto]):
        sh(repo, *c)
    open(os.path.join(repo, "a.txt"), "w").write("a")
    sh(repo, "git", "add", "."); sh(repo, "git", "commit", "-qm", "base")
    sh(repo, "git", "checkout", "-qb", "feature/entrou"); open(os.path.join(repo, "b.txt"), "w").write("b")
    sh(repo, "git", "add", "."); sh(repo, "git", "commit", "-qm", "b"); hash_b = sh(repo, "git", "rev-parse", "--short=8", "HEAD")
    sh(repo, "git", "checkout", "-q", "main"); sh(repo, "git", "merge", "-q", "--no-ff", "feature/entrou", "-m", "Merge")
    sh(repo, "git", "checkout", "-qb", "feature/entrega-05"); open(os.path.join(repo, "c.txt"), "w").write("c")
    sh(repo, "git", "add", "."); sh(repo, "git", "commit", "-qm", "c"); hash_c = sh(repo, "git", "rev-parse", "--short=8", "HEAD")
    sh(repo, "git", "push", "-q", "origin", "feature/entrega-05")  # a passagem vai dizer "sem push": erro de passagem que já aconteceu
    sh(repo, "git", "checkout", "-q", "main")

    aberta = socket.socket(); aberta.bind(("127.0.0.1", 0)); aberta.listen(1)
    porta_aberta = aberta.getsockname()[1]
    s = socket.socket(); s.bind(("127.0.0.1", 0)); porta_fechada = s.getsockname()[1]; s.close()

    passagem = os.path.join(d, "passagem.md")
    open(passagem, "w", encoding="utf-8").write(f"""# Passagem de brinquedo
- `feature/entrou` já na main, commit `{hash_b}`.
- `feature/entrega-05`, sem push, commit `{hash_c}` fora da main.
- `feature/fantasma` espera o lote.
- O commit `deadbeef1` corrige o login.
- A API de ensaio na porta {porta_aberta} está no ar.
- A simulação (localhost:{porta_fechada}) está no ar.
- O banco `AppDB_local` tem as pessoas de exemplo.
- A pasta `{d}` e a pasta `C:\\nao\\existe\\mesmo`.
""")
    r = subprocess.run([sys.executable, SCRIPT, passagem, "--repo", repo], capture_output=True, encoding="utf-8")
    out = r.stdout + r.stderr
    print(out)
    aberta.close()

    def linha(nome):
        return next((l for l in out.splitlines() if nome in l and "linha" in l), "")

    confere("ramo na main, como a passagem diz: OK", linha("feature/entrou").strip().startswith("OK"), out)
    confere("ramo 'sem push' que está no GitHub: DIVERGE", linha("feature/entrega-05").strip().startswith("DIVERGE"), out)
    confere("ramo que não existe: NÃO ACHEI", linha("feature/fantasma").strip().startswith("NÃO ACHEI"), out)
    confere("commit que existe, fora da main: OK", linha(hash_c).strip().startswith("OK") and "fora da main" in linha(hash_c), out)
    confere("commit que não existe: NÃO ACHEI", linha("deadbeef1").strip().startswith("NÃO ACHEI"), out)
    confere("porta dita no ar e aberta: OK", linha(str(porta_aberta)).strip().startswith("OK"), out)
    confere("porta dita no ar e fechada: DIVERGE", linha(str(porta_fechada)).strip().startswith("DIVERGE"), out)
    confere("banco vai para conferir à mão, sem senha", linha("AppDB_local").strip().startswith("À MÃO"), out)
    confere("caminho que não existe: NÃO ACHEI", linha("nao\\existe").strip().startswith("NÃO ACHEI"), out)
    confere("saída 1 quando há o que corrigir", r.returncode == 1, str(r.returncode))

print(f"\n{len(falhas)} falha(s)" if falhas else "\nconferir-passagem: tudo passou")
sys.exit(1 if falhas else 0)
