"""Prova do registrar-decisao: `python teste.py`. Trabalha numa lista de brinquedo, numa pasta temporária.
Com LISTA_REAL=<caminho> no ambiente, também lê uma cópia da lista de verdade, só em simulação."""
import os
import shutil
import subprocess
import sys
import tempfile

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registrar.py")
falhas = []

LISTA = """# Lista do dono

Texto de topo.

## Esperando o dono

### O relatório mensal sai por e-mail (P-71)
**Aberta desde 20/11/2026.** O relatório vai por e-mail ou fica só na tela?

Recomendação: por e-mail, no primeiro dia útil.

### Onde o robô de mensagens vai rodar (P-16)
**Aberta desde 28/10/2026.** Na máquina ou num servidor?

## Respostas que mandam no trabalho

#### Como trabalhamos

### Um caminho só para entregar (P-97)
**Resposta do dono (02/12/2026):** "Aprovo o rumo" Ramo, main local, fotos, ok, envio.

#### Produto

### Um responsável por carteira (P-90, pedido 194)
**Resposta do dono (01/12/2026):** "um responsável por carteira" Cada carteira tem o seu.

Contexto curto.
"""


def rodar(lista, *args, pasta=None):
    extra = ["--lista", lista] if lista else []
    r = subprocess.run([sys.executable, SCRIPT, *extra, *args], capture_output=True, encoding="utf-8", cwd=pasta)
    return r.returncode, r.stdout + r.stderr


def confere(nome, cond, extra=""):
    print(("PASSOU " if cond else "FALHOU ") + nome + ("" if cond else f"\n{extra}"))
    if not cond:
        falhas.append(nome)


with tempfile.TemporaryDirectory() as d:
    lista = os.path.join(d, "lista.md")
    open(lista, "w", encoding="utf-8", newline="\n").write(LISTA)

    # 1. responder um item aberto: sai de "Esperando" e entra no topo do grupo pedido
    rc, out = rodar(lista, "--item", "P-71", "--frase", "por e-mail, sim", "--data", "02/12/2026",
                    "--sentido", "O relatório vai por e-mail.", "--grupo", "Produto")
    t = open(lista, encoding="utf-8").read()
    esperando, respostas = t.split("## Respostas que mandam no trabalho")
    confere("responde pelo código", rc == 0, out)
    confere("sai de Esperando o dono", "relatório mensal" not in esperando, t)
    confere("a resposta é a 1ª linha do item",
            '### O relatório mensal sai por e-mail (P-71)\n**Resposta do dono (02/12/2026):** "por e-mail, sim" O relatório vai por e-mail.' in respostas, t)
    confere("entra no topo do grupo pedido", respostas.index("relatório mensal") < respostas.index("responsável por carteira")
            and respostas.index("relatório mensal") > respostas.index("#### Produto"), t)
    confere("a pergunta vira o 2º parágrafo", "Era a pergunta, aberta desde 20/11/2026: O relatório vai por e-mail" in respostas, t)
    confere("o contexto do item fica", "Recomendação: por e-mail, no primeiro dia útil." in respostas, t)

    # 2. nova resposta para item já respondido: a velha vira "Substitui"
    rc, out = rodar(lista, "--item", "pedido 194", "--frase", "dois responsáveis quando a carteira é grande", "--data", "05/12/2026")
    t = open(lista, encoding="utf-8").read()
    confere("acha pelo segundo código (pedido 194)", rc == 0, out)
    confere("a nova resposta fica em cima e a velha em 'Substitui'",
            '(P-90, pedido 194)\n**Resposta do dono (05/12/2026):** "dois responsáveis quando a carteira é grande"\n\nSubstitui a resposta de 01/12/2026: "um responsável por carteira"' in t, t)

    # 3. pedaço do título; ambíguo; inexistente
    rc, out = rodar(lista, "--item", "robô de mensagens", "--frase", "num servidor", "--simular")
    confere("acha por pedaço do título e --simular não grava", rc == 0 and "SIMULAÇÃO" in out
            and "**Aberta desde 28/10/2026.**" in open(lista, encoding="utf-8").read(), out)
    rc, out = rodar(lista, "--item", "um", "--frase", "x")
    confere("recusa quando acha mais de um", rc == 1 and "mais de um" in out, out)
    rc, out = rodar(lista, "--item", "P-999", "--frase", "x")
    confere("recusa quando não acha e sugere --novo", rc == 1 and "--novo" in out, out)

    # 4. item novo, respondido e aberto
    rc, out = rodar(lista, "--novo", "Cor do botão de salvar", "--frase", "a mesma do resto", "--grupo", "Produto")
    confere("cria item novo com código L", rc == 0 and "### Cor do botão de salvar (L-01)" in open(lista, encoding="utf-8").read(), out)
    rc, out = rodar(lista, "--abrir", "Nome do relatório mensal", "--pergunta", "Relatório ou Resumo do mês?", "--data", "02/12/2026")
    t = open(lista, encoding="utf-8").read()
    confere("abre item novo no topo de Esperando", rc == 0 and t.index("### Nome do relatório mensal (L-02)") < t.index("robô de mensagens")
            and "**Aberta desde 02/12/2026.** Relatório ou Resumo do mês?" in t, out)
    rc, out = rodar(lista, "--item", "P-16")
    confere("recusa sem a frase do dono", rc == 3, out)

    # 5. sem --lista: acha a lista no contexto do projeto, subindo a partir da pasta atual
    proj = os.path.join(d, "projeto")
    os.makedirs(os.path.join(proj, ".claude", "contexto"))
    os.makedirs(os.path.join(proj, "src", "modulo"))
    open(os.path.join(proj, ".claude", "contexto", "lista-do-dono.md"), "w", encoding="utf-8", newline="\n").write(LISTA)
    rc, out = rodar(None, "--item", "P-16", "--frase", "num servidor", pasta=os.path.join(proj, "src", "modulo"))
    confere("sem --lista, usa a do contexto do projeto", rc == 0 and '"num servidor"' in
            open(os.path.join(proj, ".claude", "contexto", "lista-do-dono.md"), encoding="utf-8").read(), out)
    rc, out = rodar(None, "--item", "P-16", "--frase", "x", pasta=d)
    confere("fora de um projeto com contexto, pede --lista", rc == 3 and "--lista" in out, out)

    # 6. a lista de verdade (só se LISTA_REAL for dada): cópia, simulação
    real = os.environ.get("LISTA_REAL")
    if real and os.path.exists(real):
        copia = os.path.join(d, "real.md")
        shutil.copy(real, copia)
        primeiro = next(l for l in open(copia, encoding="utf-8") if l.startswith("### "))
        codigo = primeiro.rsplit("(", 1)[1].split(",")[0].strip(" )\n")
        rc, out = rodar(copia, "--item", codigo, "--frase", "teste", "--simular")
        confere(f"lê o formato da lista de verdade ({codigo}, cópia, simulação)", rc == 0 and codigo in out, out)

print(f"\n{len(falhas)} falha(s)" if falhas else "\nregistrar-decisao: tudo passou")
sys.exit(1 if falhas else 0)
