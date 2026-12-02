"""config: junta a configuração da máquina e a do projeto para os comandos do squad-claude.

- A da máquina fica em `<squad-claude>/local/maquina.json` (fora do git).
- A do projeto fica no contexto privado dele, `<projeto>/.claude/contexto/config.json`, achado subindo a partir
  da pasta atual (ou de --pasta). O projeto ganha da máquina na mesma chave.
Nada aqui é do projeto: os valores moram nesses dois arquivos.

Uso nos scripts de shell (o que já estiver no ambiente ganha da configuração):
  eval "$(python config.py --secao na_vez)"      # imprime  : "${NA_VEZ_TRAVAS:=...}"  para cada chave
Uso em Python:
  from config import ler, achar_contexto
"""
import argparse
import json
import os
import sys

SQUAD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MAQUINA = os.environ.get("SQUAD_MAQUINA") or os.path.join(SQUAD, "local", "maquina.json")


def achar_contexto(pasta=None):
    """A pasta `.claude/contexto` do projeto, subindo a partir de `pasta`; None se não houver."""
    p = os.path.abspath(pasta or os.getcwd())
    while True:
        c = os.path.join(p, ".claude", "contexto")
        if os.path.isdir(c):
            return c
        pai = os.path.dirname(p)
        if pai == p:
            return None
        p = pai


def _json(caminho):
    try:
        with open(caminho, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ler(pasta=None):
    dados = _json(MAQUINA)
    ctx = achar_contexto(pasta)
    for secao, valores in (_json(os.path.join(ctx, "config.json")) if ctx else {}).items():
        if isinstance(valores, dict) and isinstance(dados.get(secao), dict):
            dados[secao] = {**dados[secao], **valores}
        else:
            dados[secao] = valores
    return dados


def main(argv=None):
    p = argparse.ArgumentParser(description="Imprime a configuração de uma seção como variáveis de shell.")
    p.add_argument("--secao", required=True)
    p.add_argument("--pasta")
    a = p.parse_args(argv)
    for chave, valor in (ler(a.pasta).get(a.secao) or {}).items():
        if isinstance(valor, (dict, list)) or chave.startswith("_"):
            continue
        nome = f"{a.secao}_{chave}".upper()
        texto = str(valor).lower() if isinstance(valor, bool) else str(valor)
        if "}" in texto:
            print(f"# {nome} ignorado: o valor não pode ter }}", file=sys.stderr)
            continue
        for c in ("\\", '"', "$", "`"):
            texto = texto.replace(c, "\\" + c)
        print(f': "${{{nome}:={texto}}}"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
