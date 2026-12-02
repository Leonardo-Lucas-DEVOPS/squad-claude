"""Prova do contexto-projeto: `python teste.py`. Projetos de brinquedo numa pasta temporária."""
import os
import subprocess
import sys
import tempfile

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "contexto.py")
falhas = []


def rodar(*args):
    r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def sh(pasta, *args):
    return subprocess.run(args, cwd=pasta, capture_output=True, encoding="utf-8")


def confere(nome, cond, extra=""):
    print(("PASSOU " if cond else "FALHOU ") + nome + ("" if cond else f"\n{extra}"))
    if not cond:
        falhas.append(nome)


with tempfile.TemporaryDirectory() as d:
    repo = os.path.join(d, "app")
    os.makedirs(repo)
    sh(repo, "git", "init", "-q", "-b", "main")
    open(os.path.join(repo, "README.md"), "w").write("app")
    sh(repo, "git", "-c", "user.email=t@l", "-c", "user.name=t", "add", ".")
    sh(repo, "git", "-c", "user.email=t@l", "-c", "user.name=t", "commit", "-qm", "base")
    ctx = os.path.join(repo, ".claude", "contexto")

    rc, out = rodar("iniciar", repo, "--simular")
    confere("simular não cria nada", rc == 0 and not os.path.exists(ctx) and "SIMULAÇÃO" in out, out)

    rc, out = rodar("iniciar", repo)
    confere("iniciar cria os arquivos dos modelos", rc == 0 and all(os.path.exists(os.path.join(ctx, f))
            for f in ("LEIA.md", "projeto.md", "lista-do-dono.md", "personas.md", "armadilhas.md", "config.json")), out)
    confere("o git não vê o contexto", sh(repo, "git", "status", "--porcelain").stdout.strip() == "", sh(repo, "git", "status").stdout)
    confere("o .gitignore do projeto não foi tocado", not os.path.exists(os.path.join(repo, ".gitignore")))

    open(os.path.join(ctx, "projeto.md"), "w", encoding="utf-8").write("# meu projeto, já preenchido\n")
    rc, out = rodar("iniciar", repo)
    exclude = open(os.path.join(repo, ".git", "info", "exclude"), encoding="utf-8").read()
    confere("iniciar de novo não sobrescreve nada", open(os.path.join(ctx, "projeto.md"), encoding="utf-8").read() == "# meu projeto, já preenchido\n", out)
    confere("e não repete a linha no exclude", exclude.count("/.claude/contexto/") == 1, exclude)

    rc, out = rodar("conferir", repo)
    confere("conferir diz pronto", rc == 0 and "pronto" in out and "a preencher" in out, out)

    open(os.path.join(ctx, "config.json"), "w", encoding="utf-8").write("{ quebrado")
    rc, out = rodar("conferir", repo)
    confere("conferir acusa config.json quebrado", rc == 1 and "config.json não lê" in out, out)

    open(os.path.join(ctx, "config.json"), "w", encoding="utf-8").write("{}")
    sh(repo, "git", "add", "-f", ".claude/contexto/LEIA.md")
    rc, out = rodar("conferir", repo)
    confere("conferir acusa arquivo do contexto guardado no git", rc == 1 and "o git guarda" in out, out)

    # pasta que não é repositório (uma área de trabalho com repositórios dentro)
    area = os.path.join(d, "area")
    os.makedirs(area)
    rc, out = rodar("iniciar", area)
    confere("fora de repositório: cria e não mexe em exclude", rc == 0 and "nada a ignorar" in out
            and os.path.exists(os.path.join(area, ".claude", "contexto", "LEIA.md")), out)

print(f"\n{len(falhas)} falha(s)" if falhas else "\ncontexto-projeto: tudo passou")
sys.exit(1 if falhas else 0)
