"""medir: pelo histórico das conversas do Claude Code, mede o que é lido, o que é escrito e o que custa.

Nasceu da medição de 02/12/2026, que achou: 88% do gasto é conversa relida a cada volta, e as notas eram mais
escritas do que lidas. Serve à regra 5 do squad-claude: uma vez por mês, listar o que nenhuma sessão leu em
30 dias, para ir para o arquivo.

Uso:
  python -I medir.py                                   # o squad-claude, nos últimos 30 dias, todas as pastas
  python -I medir.py --alvo <pasta de notas> --desde 2026-10-15 --saida medicao.json
  python -I medir.py --pastas <pasta1> <pasta2> --grupo docs=/meu-projeto-docs/
  python -I medir.py --carga <pasta do projeto>     # o que carrega sozinho numa sessão desse projeto
Grupos a mais (nome=trecho do caminho) vêm de --grupo e da seção "medir.grupos" de local/maquina.json.
Não grava nada fora do --saida. Lê só os .jsonl do histórico, e pula os que não mudaram desde --desde.
"""
import argparse
import collections
import datetime
import glob
import json
import os
import re
import sys

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

CASA = os.path.expanduser("~")
PROJETOS = os.path.join(CASA, ".claude", "projects")
SQUAD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MAQUINA = os.path.join(SQUAD, "local", "maquina.json")


def norm(p):
    if not isinstance(p, str):
        return ""
    p = p.replace("\\\\", "/").replace("\\", "/").lower()
    p = re.sub(r"^/([a-z])/", r"\1:/", p)
    return re.sub(r"c:/users/[^/]*~1", CASA.replace("\\", "/").lower(), p)


SQUAD_N = norm(SQUAD).rstrip("/") + "/"
GRUPOS = []  # (nome, trecho do caminho), de --grupo e de local/maquina.json


def grupo(p, alvo):
    if alvo and p.startswith(alvo + "/"):
        return "alvo"
    for nome, trecho in GRUPOS:
        if trecho in p:
            return nome
    if p.startswith(SQUAD_N): return "squad-claude"
    if "/.claude/contexto/" in p: return "contexto do projeto"
    if "/.claude/projects/" in p and "/memory/" in p: return "memoria"
    if p.endswith("claude.md") or p.endswith("agents.md"): return "CLAUDE.md"
    if "/.claude/" in p: return ".claude (skills, ganchos)"
    if "/side-session-notes/" in p: return "notas entre sessoes"
    if "/temp/" in p or "/scratchpad/" in p: return "temporarios"
    return "codigo e outros"


def tamanho(conteudo):
    if isinstance(conteudo, str):
        return len(conteudo)
    n = 0
    for c in conteudo or []:
        if isinstance(c, dict):
            n += len(c.get("text", "")) if c.get("type") == "text" else (6000 if c.get("type") == "image" else 0)
    return n


def medir(projetos, pastas, desde, alvo):
    alvo_n = norm(alvo).rstrip("/") if alvo else ""
    leituras, chars, releitura, escritas = (collections.Counter() for _ in range(4))
    lidas, escritas_alvo = collections.Counter(), collections.Counter()
    quem_leu, quem_escreveu = collections.defaultdict(set), collections.defaultdict(set)
    ultima_leitura = {}
    tokens, sessoes, por_semana = collections.Counter(), collections.Counter(), collections.Counter()
    ref_t = {"cache_lido": 0, "cache_escrito": 0, "entrada": 0, "resposta": 0}
    corte = datetime.datetime.fromisoformat(desde).timestamp()
    arquivos = []
    for pasta in pastas:
        for f in glob.glob(os.path.join(projetos, pasta, "**", "*.jsonl"), recursive=True):
            if os.path.getmtime(f) >= corte:
                arquivos.append((pasta, f))
    for pasta, f in arquivos:
        partes = f.replace("\\", "/").split("/")
        sid = partes[-3] if "subagents" in partes else os.path.basename(f)[:-6]
        pend, eventos, turnos, teve = {}, [], 0, False
        with open(f, encoding="utf-8", errors="replace") as fh:
            for linha in fh:
                try:
                    o = json.loads(linha)
                except ValueError:
                    continue
                ts = o.get("timestamp") or ""
                if ts and ts[:10] < desde:
                    continue
                msg = o.get("message") or {}
                if o.get("type") == "assistant":
                    u = msg.get("usage") or {}
                    partes_t = (u.get("input_tokens") or 0, u.get("cache_read_input_tokens") or 0,
                                u.get("cache_creation_input_tokens") or 0, u.get("output_tokens") or 0)
                    if sum(partes_t):
                        turnos += 1; teve = True
                        tokens[pasta] += sum(partes_t)
                        for k, v in zip(("entrada", "cache_lido", "cache_escrito", "resposta"), partes_t):
                            ref_t[k] += v
                        if ts:
                            d = datetime.date.fromisoformat(ts[:10])
                            por_semana[(d - datetime.timedelta(days=d.weekday())).isoformat()] += sum(partes_t)
                    for c in msg.get("content") or []:
                        if not isinstance(c, dict) or c.get("type") != "tool_use":
                            continue
                        nome, inp = c.get("name", ""), c.get("input") or {}
                        if nome == "Read":
                            p = norm(inp.get("file_path")); g = grupo(p, alvo_n)
                            pend[c.get("id")] = (g, turnos); leituras[g] += 1
                            if g == "alvo":
                                rel = p[len(alvo_n) + 1:]
                                lidas[rel] += 1; quem_leu[rel].add(sid)
                                ultima_leitura[rel] = max(ultima_leitura.get(rel, ""), ts[:10])
                        elif nome in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
                            p = norm(inp.get("file_path")); g = grupo(p, alvo_n)
                            escritas[g] += 1
                            if g == "alvo":
                                rel = p[len(alvo_n) + 1:]
                                escritas_alvo[rel] += 1; quem_escreveu[rel].add(sid)
                elif o.get("type") == "user" and isinstance(msg.get("content"), list):
                    for c in msg["content"]:
                        if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in pend:
                            g, i = pend.pop(c["tool_use_id"])
                            n = tamanho(c.get("content")); chars[g] += n; eventos.append((i, g, n))
        if teve:
            sessoes[pasta] += 1
        for i, g, n in eventos:  # o que entrou fica no contexto e é relido a cada volta seguinte
            releitura[g] += n * max(turnos - i, 0)

    notas = []
    if alvo and os.path.isdir(alvo):
        for raiz, dirs, fs in os.walk(alvo):
            dirs[:] = [d for d in dirs if d not in (".git", ".obsidian", "node_modules")]
            notas += [os.path.relpath(os.path.join(raiz, x), alvo).replace("\\", "/").lower() for x in fs if x.endswith(".md")]
    total_t = sum(ref_t.values()) or 1
    return {
        "periodo": f"{desde} a hoje", "conversas_lidas": len(arquivos), "alvo": alvo,
        "sessoes_por_pasta": dict(sessoes.most_common()), "tokens_por_pasta": dict(tokens.most_common()),
        "tokens_por_semana": dict(sorted(por_semana.items())),
        "parte_do_gasto": {k: round(100 * v / total_t, 1) for k, v in ref_t.items()},
        "leituras_por_grupo": dict(leituras.most_common()), "chars_lidos_por_grupo": dict(chars.most_common()),
        "releitura_chars_por_grupo": dict(releitura.most_common()), "escritas_por_grupo": dict(escritas.most_common()),
        "notas_no_alvo": len(notas),
        "mais_lidas": [(r, n, len(quem_leu[r])) for r, n in lidas.most_common(25)],
        "nunca_lidas": sorted(r for r in notas if not lidas.get(r)),
        "escritas_e_nunca_lidas_por_outra_sessao": sorted(r for r, s in quem_escreveu.items() if not (quem_leu.get(r, set()) - s)),
        "ultima_leitura": ultima_leitura,
    }


def carga(projeto):
    """O que o Claude Code carrega sozinho numa sessão aberta na pasta do projeto (o que se mede em bytes)."""
    pasta_mem = re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(projeto))
    itens = [("~/.claude/CLAUDE.md", os.path.join(CASA, ".claude", "CLAUDE.md")),
             ("CLAUDE.md do projeto", os.path.join(projeto, "CLAUDE.md"))]
    for cand in (pasta_mem, pasta_mem[0].lower() + pasta_mem[1:]):
        m = os.path.join(PROJETOS, cand, "memory", "MEMORY.md")
        if os.path.exists(m):
            itens.append(("índice da memória (MEMORY.md)", m)); break
    res, tot_b, tot_l = [], 0, 0
    for nome, p in itens:
        if os.path.exists(p):
            t = open(p, encoding="utf-8", errors="replace").read()
            res.append((nome, len(t.encode("utf-8")), t.count("\n") + 1)); tot_b += res[-1][1]; tot_l += res[-1][2]
        else:
            res.append((nome, 0, 0))
    return res, tot_b, tot_l


def main(argv=None):
    ap = argparse.ArgumentParser(description="Mede o que é lido e o que custa, pelo histórico das conversas.")
    ap.add_argument("--projetos", default=PROJETOS)
    ap.add_argument("--pastas", nargs="*", help="pastas de ~/.claude/projects (padrão: todas)")
    ap.add_argument("--desde", default=(datetime.date.today() - datetime.timedelta(days=30)).isoformat())
    ap.add_argument("--alvo", default=SQUAD, help="a pasta de notas a medir (padrão: o squad-claude)")
    ap.add_argument("--saida", help="grava o resultado inteiro em JSON")
    ap.add_argument("--carga", metavar="PASTA_DO_PROJETO")
    ap.add_argument("--grupo", action="append", default=[], help="nome=trecho do caminho (repita)")
    a = ap.parse_args(argv)
    try:
        extras = json.load(open(MAQUINA, encoding="utf-8-sig")).get("medir", {}).get("grupos", {})
    except (OSError, ValueError):
        extras = {}
    for g in a.grupo:
        nome, _, trecho = g.partition("=")
        extras[nome] = trecho
    GRUPOS[:] = [(n, t.replace("\\", "/").lower()) for n, t in extras.items() if t]
    if a.carga:
        itens, b, l = carga(a.carga)
        for nome, nb, nl in itens:
            print(f"  {nome:<32} {nb / 1024:6.1f} KB  {nl:4d} linhas")
        print(f"  {'total':<32} {b / 1024:6.1f} KB  {l:4d} linhas  (sem as descrições das skills e o que os ganchos injetam)")
        return 0
    pastas = a.pastas or sorted(d for d in os.listdir(a.projetos) if os.path.isdir(os.path.join(a.projetos, d)))
    r = medir(a.projetos, pastas, a.desde, a.alvo)
    if a.saida:
        with open(a.saida, "w", encoding="utf-8") as fh:
            json.dump(r, fh, ensure_ascii=False, indent=1)
    print(f"[medir] {r['periodo']}: {r['conversas_lidas']} conversas; {sum(r['sessoes_por_pasta'].values())} sessões com resposta")
    print(f"[medir] onde vai o gasto: {r['parte_do_gasto']}  (cache_lido = conversa relida a cada volta)")
    print(f"[medir] leituras por grupo: {r['leituras_por_grupo']}")
    print(f"[medir] alvo {a.alvo}: {r['notas_no_alvo']} notas; {len(r['nunca_lidas'])} sem nenhuma leitura no período")
    for rel, n, s in r["mais_lidas"][:10]:
        print(f"    lida {n:3d} vezes em {s:2d} sessões: {rel}")
    if r["nunca_lidas"]:
        print("[medir] ninguém leu no período (candidatas ao arquivo, regra 5):")
        for rel in r["nunca_lidas"][:40]:
            print(f"    {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
