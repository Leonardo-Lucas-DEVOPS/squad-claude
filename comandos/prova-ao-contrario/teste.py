"""Prova do prova-ao-contrario: `python teste.py`. Monta um repositório de brinquedo numa pasta temporária."""
import json
import os
import subprocess
import sys
import tempfile

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prova.py")
falhas = []


def confere(nome, cond, extra=""):
    print(("PASSOU " if cond else "FALHOU ") + nome + ("" if cond else f"\n{extra}"))
    if not cond:
        falhas.append(nome)


def sh(pasta, *args):
    return subprocess.run(args, cwd=pasta, capture_output=True, encoding="utf-8")


with tempfile.TemporaryDirectory() as d:
    sh(d, "git", "init", "-q", "-b", "main")
    sh(d, "git", "config", "user.email", "teste@local"); sh(d, "git", "config", "user.name", "teste")
    open(os.path.join(d, "conta.py"), "w", encoding="utf-8", newline="\r\n").write(
        "def soma(a, b):\n    return a + b\n\n\ndef dobro(x):\n    return x * 2\n")
    # o teste-alvo só cobre a soma: a quebra no dobro tem de sair NÃO ACUSOU
    open(os.path.join(d, "teste_conta.py"), "w", encoding="utf-8").write(
        "import conta\nassert conta.soma(2, 3) == 5, 'esperado 5'\nprint('ok')\n")
    sh(d, "git", "add", "."); sh(d, "git", "commit", "-q", "-m", "base")
    teste = f'"{sys.executable}" teste_conta.py'

    q = os.path.join(d, "quebras.json")
    json.dump([
        {"nome": "soma vira subtração", "arquivo": "conta.py", "de": "return a + b", "para": "return a - b"},
        {"nome": "dobro vira triplo", "arquivo": "conta.py", "de": "return x * 2", "para": "return x * 3"},
        {"nome": "trecho que não existe", "arquivo": "conta.py", "de": "return 42", "para": "return 0"},
    ], open(q, "w", encoding="utf-8"))
    antes = open(os.path.join(d, "conta.py"), "rb").read()
    r = subprocess.run([sys.executable, SCRIPT, "--quebras", q, "--teste", teste, "--pasta", d],
                       capture_output=True, encoding="utf-8")
    out = r.stdout + r.stderr
    print(out)
    confere("base verde antes de quebrar", "base verde" in out, out)
    confere("a quebra coberta ACUSOU", "ACUSOU             soma vira subtração" in out, out)
    confere("a quebra sem teste saiu NÃO ACUSOU (buraco)", "NÃO ACUSOU         dobro vira triplo" in out, out)
    confere("trecho inexistente aparece", "NÃO ACHEI O TRECHO" in out, out)
    confere("código de saída 1 quando há buraco", r.returncode == 1, str(r.returncode))
    confere("o arquivo voltou byte a byte (CRLF incluso)", open(os.path.join(d, "conta.py"), "rb").read() == antes)
    confere("o git está limpo", sh(d, "git", "status", "--porcelain", "--untracked-files=no").stdout.strip() == "")

    # só a quebra coberta: saída 0
    json.dump([{"nome": "soma vira subtração", "arquivo": "conta.py", "de": "return a + b", "para": "return a - b"}],
              open(q, "w", encoding="utf-8"))
    r = subprocess.run([sys.executable, SCRIPT, "--quebras", q, "--teste", teste, "--pasta", d],
                       capture_output=True, encoding="utf-8")
    confere("todas acusaram dá saída 0", r.returncode == 0, r.stdout + r.stderr)

    # arquivo sujo: recusa antes de quebrar
    open(os.path.join(d, "conta.py"), "a", encoding="utf-8").write("# mexido\n")
    r = subprocess.run([sys.executable, SCRIPT, "--quebras", q, "--teste", teste, "--pasta", d],
                       capture_output=True, encoding="utf-8")
    confere("recusa arquivo não commitado (saída 3)", r.returncode == 3 and "não está commitado" in r.stdout, r.stdout)

print(f"\n{len(falhas)} falha(s)" if falhas else "\nprova-ao-contrario: tudo passou")
sys.exit(1 if falhas else 0)
