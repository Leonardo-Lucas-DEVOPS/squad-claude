"""varrer: procura segredos e termos proibidos num repositório inteiro, com o histórico, antes de ele ir a público.

Olha: os arquivos de agora (guardados e novos que o git não ignora), todo arquivo de todo commit (também os que já
saíram), os nomes dos arquivos, as mensagens de commit e, se pedido, os autores.
- Segredos: padrões genéricos (chave privada, chaves de nuvem, tokens, senha escrita em configuração, .env guardado).
- Termos: uma lista local, fora do git (padrão `<repo>/local/termos-proibidos.txt`): um termo por linha, sem
  diferença de maiúscula; `re:` no começo para expressão regular; `#` é comentário. A lista nunca se imprime inteira:
  o relatório diz qual termo achou, onde, e só um trecho curto.
- Autores: com --autor (ou "varrer.autores" no local/maquina.json), todo commit tem de ser desse e-mail.

Uso:
  python varrer.py [--repo <pasta>] [--termos <arquivo>] [--autor <e-mail>]...
Saída: 0 limpo; 1 achou algo; 3 erro de uso.
"""
import argparse
import json
import os
import re
import subprocess
import sys

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

SQUAD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

# Escritos de um jeito que o próprio texto deste arquivo não casa com eles.
SEGREDOS = [
    ("chave privada", re.compile(r"-{5}BEGIN [A-Z ]*PRIVATE KEY-{5}")),
    ("chave de acesso de nuvem", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("token do GitHub", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b")),
    ("token do Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("chave de API do Google", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("chave da Anthropic ou OpenAI", re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_\-]{30,}")),
    ("token JWT", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}")),
    ("senha em configuração", re.compile(r"(?i)\b(?:password|passwd|pwd|senha|secret|api[_-]?key|token)\b[\"']?\s*[:=]\s*[\"'][^\"'\s<>{}$]{6,}[\"']")),
    ("senha em connection string", re.compile(r"(?i)\b(?:password|pwd)=(?![\s;\"'<{$])[^;\s\"']{4,}")),
    ("senha em URL", re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@\"']+:[^/\s@\"'<>{}$]{4,}@")),
]
ARQUIVO_SECRETO = re.compile(r"(^|/)(\.env(\.[\w.-]+)?|[\w.-]*\.(pfx|p12|pem|key|keystore))$", re.I)
ARQUIVO_PERMITIDO = re.compile(r"\.(example|exemplo|sample|modelo)$", re.I)


def git(repo, *args, entrada=None, binario=False):
    r = subprocess.run(["git", "-C", repo, *args], input=entrada, capture_output=True)
    return r.returncode, (r.stdout if binario else r.stdout.decode("utf-8", "replace"))


def ler_termos(caminho):
    termos = []
    if not caminho or not os.path.exists(caminho):
        return termos
    for linha in open(caminho, encoding="utf-8-sig"):
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        if linha.startswith("re:"):
            termos.append((linha, re.compile(linha[3:], re.I)))
        else:
            termos.append((linha, re.compile(re.escape(linha), re.I)))
    return termos


def trecho(texto, m):
    ini, fim = max(0, m.start() - 25), min(len(texto), m.end() + 25)
    return texto[ini:fim].replace("\n", " ").replace("\r", "")


def procurar(texto, termos):
    achados = []
    for nome, rx in SEGREDOS:
        for m in rx.finditer(texto):
            achados.append(("segredo", nome, trecho(texto, m)))
    for nome, rx in termos:
        for m in rx.finditer(texto):
            achados.append(("termo", nome, trecho(texto, m)))
    return achados


def main(argv=None):
    ap = argparse.ArgumentParser(description="Procura segredos e termos proibidos no repositório e no histórico.")
    ap.add_argument("--repo", default=SQUAD)
    ap.add_argument("--termos")
    ap.add_argument("--autor", action="append", default=[])
    a = ap.parse_args(argv)
    repo = os.path.abspath(a.repo)
    if git(repo, "rev-parse", "--git-dir")[0] != 0:
        print(f"[varrer] PAREI: {repo} não é repositório git.")
        return 3
    termos_arq = a.termos or os.path.join(repo, "local", "termos-proibidos.txt")
    termos = ler_termos(termos_arq)
    autores = list(a.autor)
    if not autores:
        try:
            autores = json.load(open(os.path.join(repo, "local", "maquina.json"), encoding="utf-8-sig")).get("varrer", {}).get("autores", [])
        except (OSError, ValueError):
            autores = []
    achados = []  # (onde, tipo, o quê, trecho)

    # 1. agora: guardados e novos não ignorados
    _, saida = git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    agora = sorted(set(p for p in saida.split("\0") if p))
    for p in agora:
        if ARQUIVO_SECRETO.search(p) and not ARQUIVO_PERMITIDO.search(p):
            achados.append((f"agora: {p}", "segredo", "arquivo de segredo no repositório", p))
        for t in procurar(p, termos):
            achados.append((f"agora (nome do arquivo): {p}",) + t)
        caminho = os.path.join(repo, p)
        if os.path.isfile(caminho):
            texto = open(caminho, "rb").read().decode("utf-8", "replace")
            for t in procurar(texto, termos):
                achados.append((f"agora: {p}",) + t)

    # 2. histórico: todo arquivo de todo commit
    _, objs = git(repo, "rev-list", "--all", "--objects")
    blobs = {}
    for linha in objs.splitlines():
        partes = linha.split(" ", 1)
        if len(partes) == 2:
            blobs.setdefault(partes[0], partes[1])
    if blobs:
        _, tipos = git(repo, "cat-file", "--batch-check", entrada="\n".join(blobs).encode())
        so_blobs = [l.split()[0] for l in tipos.splitlines() if len(l.split()) >= 2 and l.split()[1] == "blob"]
        for oid in so_blobs:
            caminho = blobs[oid]
            _, dados = git(repo, "cat-file", "blob", oid, binario=True)
            texto = dados.decode("utf-8", "replace")
            ja_agora = caminho in agora and os.path.isfile(os.path.join(repo, caminho)) and \
                open(os.path.join(repo, caminho), "rb").read() == dados
            if ja_agora:
                continue
            if ARQUIVO_SECRETO.search(caminho) and not ARQUIVO_PERMITIDO.search(caminho):
                achados.append((f"histórico: {caminho}", "segredo", "arquivo de segredo num commit", caminho))
            for t in procurar(caminho, termos):
                achados.append((f"histórico (nome do arquivo): {caminho}",) + t)
            for t in procurar(texto, termos):
                achados.append((f"histórico: {caminho} (objeto {oid[:8]})",) + t)

    # 3. mensagens de commit e autores
    _, log = git(repo, "log", "--all", "--format=%H%x1f%an <%ae>%x1f%cn <%ce>%x1f%B%x1e")
    commits = [c for c in log.split("\x1e") if c.strip()]
    for c in commits:
        h, autor, quem, msg = (c.strip("\n").split("\x1f") + ["", "", "", ""])[:4]
        for t in procurar(msg, termos):
            achados.append((f"mensagem do commit {h[:8]}",) + t)
        if autores:
            for papel, pessoa in (("autor", autor), ("quem gravou", quem)):
                email = pessoa[pessoa.find("<") + 1:pessoa.rfind(">")]
                if email.lower() not in [x.lower() for x in autores]:
                    achados.append((f"commit {h[:8]}", "autor", f"{papel} com outro e-mail", email))

    print(f"[varrer] {repo}: {len(agora)} arquivos agora, {len(blobs)} objetos no histórico, {len(commits)} commits; "
          f"{len(termos)} termos da lista local{'' if termos else ' (sem lista: só segredos)'}"
          + (f"; autor esperado: {', '.join(autores)}" if autores else ""))
    vistos = set()
    for onde, tipo, oque, tr in achados:
        chave = (onde, tipo, oque)
        if chave in vistos:
            continue
        vistos.add(chave)
        print(f"  ACHEI  {tipo:<8} {oque:<34} {onde}   …{tr}…")
    print(f"[varrer] {'limpo.' if not vistos else f'{len(vistos)} achado(s): corrija antes de publicar.'}")
    return 1 if vistos else 0


if __name__ == "__main__":
    sys.exit(main())
