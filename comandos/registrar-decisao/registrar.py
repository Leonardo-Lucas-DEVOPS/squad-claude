"""registrar-decisao: grava a resposta do dono no 1º parágrafo do item da lista do dono, com a frase dele e a data.

Pedido dos agentes (02/12/2026): metade da triagem de 01/12 foi descobrir o que o dono já tinha
respondido, porque a resposta ficava no meio do texto. Com este comando ela fica sempre na 1ª linha do item.

Uso:
  python registrar.py --item P-12 --frase "pode ser semanal" [--sentido "o que muda na prática"] [--data 02/12/2026]
  python registrar.py --item "relatório mensal" --frase "..."          # também acha por um pedaço do título
  python registrar.py --novo "Assunto em palavras" --frase "..." [--grupo "Produto"]
  python registrar.py --abrir "Assunto em palavras" --pergunta "A pergunta, em palavras de quem usa?"
  Sempre: [--lista <caminho>] (padrão: .claude/contexto/lista-do-dono.md do projeto, achado a partir da pasta atual) e [--simular].

O que acontece:
  - item que estava em "Esperando o dono" vai para o topo de "Respostas que mandam no trabalho" (ou do --grupo);
    a pergunta vira o 2º parágrafo ("Era a pergunta, aberta desde ...");
  - item que já tinha resposta ganha a nova no 1º parágrafo e a velha numa linha "Substitui a resposta de ...".
Saída: 0 gravou; 1 não achou o item ou achou mais de um; 3 erro de uso.
"""
import argparse
import datetime
import os
import re
import sys

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from config import achar_contexto  # noqa: E402

ESPERANDO, RESPOSTAS = "## Esperando o dono", "## Respostas que mandam no trabalho"
ABERTA = re.compile(r"^\*\*Aberta desde (\d{2}/\d{2}/\d{4})\.\*\*\s*(.*)$")
RESPOSTA = re.compile(r"^\*\*Resposta do dono \((\d{2}/\d{2}/\d{4})\):\*\*\s*(.*)$")


def codigos(titulo):
    m = re.search(r"\(([^()]*)\)\s*$", titulo)
    return [c.strip() for c in m.group(1).split(",")] if m else []


def chave(t):
    return re.sub(r"[\s\-]", "", t).casefold()


def itens(linhas):
    """[(inicio, fim, secao)] de cada '### ': o bloco vai até o próximo ###, #### ou ##."""
    res, secao = [], None
    for i, l in enumerate(linhas):
        if l.startswith("## "):
            secao = l.strip()
        if l.startswith("### "):
            fim = i + 1
            while fim < len(linhas) and not re.match(r"^#{2,4} ", linhas[fim]):
                fim += 1
            res.append((i, fim, secao))
    return res


def achar(linhas, alvo):
    todos = itens(linhas)
    exatos = [it for it in todos if any(chave(c) == chave(alvo) for c in codigos(linhas[it[0]]))]
    if exatos:
        return exatos
    return [it for it in todos if alvo.casefold() in linhas[it[0]].casefold()]


def onde_inserir(linhas, secao, grupo=None):
    try:
        i = next(k for k, l in enumerate(linhas) if l.strip() == secao)
    except StopIteration:
        raise SystemExit(f"[registrar-decisao] PAREI: a lista não tem a seção '{secao}'.")
    if grupo:
        g = [k for k in range(i + 1, len(linhas)) if linhas[k].startswith("#### ") and grupo.casefold() in linhas[k].casefold()]
        if not g:
            raise SystemExit(f"[registrar-decisao] PAREI: não achei o grupo '{grupo}' em '{secao}'.")
        i = g[0]
    i += 1
    while i < len(linhas) and not linhas[i].strip():
        i += 1
    return i


def bloco_limpo(bloco):
    while bloco and not bloco[-1].strip():
        bloco.pop()
    return bloco + [""]


def proximo_l(linhas):
    ns = [int(m.group(1)) for l in linhas if l.startswith("### ") for m in [re.search(r"\bL-(\d+)\b", l)] if m]
    return f"L-{(max(ns) + 1) if ns else 1:02d}"


def main(argv=None):
    p = argparse.ArgumentParser(description="Grava a resposta do dono no 1º parágrafo do item.")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--item", help="o código (P-12, pedido 39, L-02) ou um pedaço do título")
    g.add_argument("--novo", help="assunto de um item novo, já respondido")
    g.add_argument("--abrir", help="assunto de um item novo, esperando o dono")
    p.add_argument("--frase", help="a frase do dono, como ele escreveu")
    p.add_argument("--sentido", default="", help="o que isso quer dizer na prática, uma linha")
    p.add_argument("--pergunta", help="com --abrir: a pergunta em palavras")
    p.add_argument("--data", default=datetime.date.today().strftime("%d/%m/%Y"))
    p.add_argument("--grupo", help="o grupo (####) das respostas onde o item entra")
    p.add_argument("--lista", help="padrão: a lista-do-dono.md do contexto do projeto")
    p.add_argument("--simular", action="store_true")
    a = p.parse_args(argv)
    if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", a.data):
        print("[registrar-decisao] PAREI: a data vai como dd/mm/aaaa."); return 3
    if a.abrir and not a.pergunta:
        print("[registrar-decisao] PAREI: --abrir precisa da --pergunta."); return 3
    if not a.abrir and not (a.frase or "").strip():
        print("[registrar-decisao] PAREI: falta a frase do dono (--frase)."); return 3

    if not a.lista:
        ctx = achar_contexto()
        if not ctx:
            print("[registrar-decisao] PAREI: esta pasta não tem contexto de projeto (.claude/contexto); diga --lista."); return 3
        a.lista = os.path.join(ctx, "lista-do-dono.md")
    with open(a.lista, encoding="utf-8") as f:
        linhas = f.read().split("\n")
    frase = a.frase.strip() if a.frase else ""
    if frase and not frase.startswith('"'):
        frase = f'"{frase}"'
    primeiro = f"**Resposta do dono ({a.data}):** {frase}" + (f" {a.sentido.strip()}" if a.sentido.strip() else "")

    if a.abrir or a.novo:
        assunto = (a.abrir or a.novo).strip()
        if achar(linhas, assunto):
            print(f"[registrar-decisao] PAREI: já existe item com '{assunto}' no título. Use --item."); return 1
        titulo = f"### {assunto} ({proximo_l(linhas)})"
        if a.abrir:
            bloco = [titulo, f"**Aberta desde {a.data}.** {a.pergunta.strip()}", ""]
            pos = onde_inserir(linhas, ESPERANDO)
        else:
            bloco = [titulo, primeiro, ""]
            pos = onde_inserir(linhas, RESPOSTAS, a.grupo)
        novo = linhas[:pos] + bloco + linhas[pos:]
        acao = "abri" if a.abrir else "registrei"
    else:
        achados = achar(linhas, a.item)
        if len(achados) != 1:
            print(f"[registrar-decisao] PAREI: {'não achei' if not achados else 'achei mais de um'} item para '{a.item}'.")
            for ini, _, _ in achados[:8]:
                print(f"  - {linhas[ini][4:]}")
            if not achados:
                print("  Para um assunto novo, use --novo.")
            return 1
        ini, fim, secao = achados[0]
        bloco = linhas[ini:fim]
        j = 1  # o 1º parágrafo vai da linha 1 até a primeira linha em branco
        while j < len(bloco) and bloco[j].strip():
            j += 1
        velho, resto = " ".join(x.strip() for x in bloco[1:j]), bloco[j:]
        m_ab, m_re = ABERTA.match(velho), RESPOSTA.match(velho)
        if m_ab:
            extra = [f"Era a pergunta, aberta desde {m_ab.group(1)}: {m_ab.group(2)}", ""]
        elif m_re:
            extra = [f"Substitui a resposta de {m_re.group(1)}: {m_re.group(2)}", ""]
        else:
            extra = [velho, ""] if velho else []
        novo_bloco = bloco_limpo([bloco[0], primeiro, ""] + extra + [x for x in resto])
        if secao == ESPERANDO:
            sem = linhas[:ini] + linhas[fim:]
            pos = onde_inserir(sem, RESPOSTAS, a.grupo)
            novo = sem[:pos] + novo_bloco + sem[pos:]
        else:
            novo = linhas[:ini] + novo_bloco + linhas[fim:]
        acao = "registrei"
        bloco = novo_bloco

    texto = re.sub(r"\n{3,}", "\n\n", "\n".join(novo))
    print(f"[registrar-decisao] {'SIMULAÇÃO: ' if a.simular else ''}{acao} em {a.lista}:")
    print("\n".join("    " + l for l in bloco if l is not None).rstrip())
    if not a.simular:
        with open(a.lista, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
