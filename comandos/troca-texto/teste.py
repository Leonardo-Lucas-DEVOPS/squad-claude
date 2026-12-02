"""Prova do troca-texto: `python teste.py` (de qualquer pasta). Usa só uma pasta temporária."""
import json
import os
import subprocess
import sys
import tempfile

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, "troca.py")
falhas = []


def rodar(*args):
    r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def confere(nome, cond, extra=""):
    print(("PASSOU " if cond else "FALHOU ") + nome + ("" if cond else f"  {extra}"))
    if not cond:
        falhas.append(nome)


with tempfile.TemporaryDirectory() as d:
    arq = os.path.join(d, "tela.ts")
    with open(arq, "wb") as f:  # arquivo com BOM e CRLF, como muitos do front
        f.write(b"\xef\xbb\xbfconst a = 1;\r\nif (x) {\r\n  fazer();\r\n}\r\nconst b = 2;\r\n")

    # 1. trecho com LF num arquivo CRLF
    rc, out = rodar(arq, "--de", "if (x) {\n  fazer();\n}", "--para", "if (x && y) {\n  fazer();\n  mais();\n}")
    dados = open(arq, "rb").read()
    confere("troca trecho LF em arquivo CRLF", rc == 0 and b"if (x && y) {\r\n  fazer();\r\n  mais();\r\n}" in dados, out)
    confere("mantém o BOM", dados.startswith(b"\xef\xbb\xbf"))
    confere("não deixa LF solto", b"\n" not in dados.replace(b"\r\n", b""))

    # 2. não achou: código 1 e nada muda
    antes = open(arq, "rb").read()
    rc, out = rodar(arq, "--de", "nao existe", "--para", "x")
    confere("não achou dá código 1", rc == 1, out)
    confere("não achou não grava", open(arq, "rb").read() == antes)

    # 3. achou duas vezes: código 2; com --todas troca as duas
    rc, out = rodar(arq, "--de", "const", "--para", "let")
    confere("achou mais de uma vez dá código 2", rc == 2, out)
    rc, out = rodar(arq, "--de", "const", "--para", "let", "--todas")
    confere("--todas troca as duas", rc == 0 and open(arq, "rb").read().count(b"let ") == 2, out)

    # 4. --simular mostra e não grava
    antes = open(arq, "rb").read()
    rc, out = rodar(arq, "--de", "mais();", "--para", "menos();", "--simular")
    confere("--simular mostra a diferença", rc == 0 and "+  menos();" in out, out)
    confere("--simular não grava", open(arq, "rb").read() == antes)

    # 5. trecho vindo de arquivo (o jeito sem heredoc)
    velho, novo = os.path.join(d, "velho.txt"), os.path.join(d, "novo.txt")
    open(velho, "w", encoding="utf-8").write("let b = 2;")
    open(novo, "w", encoding="utf-8").write("let b = 3;")
    rc, out = rodar(arq, "--de-arquivo", velho, "--para-arquivo", novo)
    confere("trecho por arquivo", rc == 0 and b"let b = 3;" in open(arq, "rb").read(), out)

    # 6. lista: se uma falha, nenhuma entra
    outro = os.path.join(d, "outro.txt")
    open(outro, "w", encoding="utf-8", newline="\n").write("alfa\nbeta\n")
    lista = os.path.join(d, "trocas.json")
    json.dump([{"arquivo": outro, "de": "alfa", "para": "ALFA"},
               {"arquivo": outro, "de": "gama", "para": "GAMA"}], open(lista, "w", encoding="utf-8"))
    rc, out = rodar("--lista", lista)
    confere("lista com uma falha dá código 1", rc == 1, out)
    confere("lista com uma falha não grava nenhuma", open(outro, encoding="utf-8").read() == "alfa\nbeta\n")
    json.dump([{"arquivo": outro, "de": "alfa", "para": "ALFA"},
               {"arquivo": outro, "de": "beta", "para": "BETA"}], open(lista, "w", encoding="utf-8"))
    rc, out = rodar("--lista", lista)
    confere("lista inteira certa grava as duas", rc == 0 and open(outro, encoding="utf-8").read() == "ALFA\nBETA\n", out)

print(f"\n{len(falhas)} falha(s)" if falhas else "\ntroca-texto: tudo passou")
sys.exit(1 if falhas else 0)
