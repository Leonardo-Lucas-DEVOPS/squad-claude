"""conferir-passagem: confere uma passagem contra o git e a máquina, antes de a sessão ser arquivada.

Passagens erraram horas e estados (entregas que já estavam no GitHub, a porta errada, um ramo que não existia mais).
Este comando lê a passagem, acha o que ela afirma e confere:
  - ramos (`feature/…`, `fix/…`, `chore/…`, `ci/lote-…`): existem? estão na main? estão no GitHub (pelo último fetch)?
  - commits (hash entre crases): existem? estão na main? em que ramo?
  - worktrees (`wt-…`, `<projeto>-wt-…`): a pasta existe? em que ramo está?
  - portas (localhost:NNNN ou "porta NNNN"): estão escutando agora?
  - caminhos absolutos entre crases: existem?
  - bancos: só lista, para conferir à mão (precisa de senha; este comando não pede nenhuma).
Quando a linha da passagem diz o estado ("já na main", "sem push", "no ar", "desligada", "apagado"),
o comando compara com o real e marca DIVERGE.

Uso:
  python conferir.py <passagem.md> --repo <pasta do back> --repo <pasta do front>
  (sem --repo, usa os repositórios cujos caminhos aparecem na passagem e a pasta atual)
Saída: 0 tudo bate; 1 há DIVERGE ou NÃO ACHEI.
"""
import argparse
import os
import re
import socket
import subprocess
import sys

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

CRASE = re.compile(r"`([^`\n]+)`")
RAMO = re.compile(r"^(?:refs/heads/)?((?:feature|fix|chore|hotfix|ci|docs|refactor|test)/[\w./-]+|staging)$")
HASH = re.compile(r"^(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}$")
WT = re.compile(r"^(?:.*[\\/])?((?:[\w-]+-)?wt-[\w.-]+)[\\/]?$")
PORTA = re.compile(r"(?:localhost|127\.0\.0\.1):(\d{4,5})\b|\bporta[s]?\s+\**`?(\d{4,5})\b")
CAMINHO = re.compile(r"^[A-Za-z]:[\\/]")
BANCO = re.compile(r"^\w*(?:DB|Db|_local|_teste|_test)\w*$")

DIZ_NA_MAIN = re.compile(r"(já (está )?na main|entrou na main|mergead|na main local|merge feito)", re.I)
DIZ_FORA_MAIN = re.compile(r"(fora da main|sem merge|não (está|entrou) na main|espera o lote|esperando o lote)", re.I)
DIZ_SEM_PUSH = re.compile(r"(sem push|não subiu|só local|nunca push)", re.I)
DIZ_COM_PUSH = re.compile(r"(no github|com push|subiu para|já subiu|publicad)", re.I)
DIZ_APAGADO = re.compile(r"(apagad|removid|excluíd)", re.I)
DIZ_NO_AR = re.compile(r"(no ar|ligad|rodando|escutando|de pé|sobe na|está up)", re.I)
DIZ_FORA_AR = re.compile(r"(deslig|fora do ar|parad|derrubad|caiu)", re.I)


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def eh_repo(p):
    return os.path.isdir(p) and git(p, "rev-parse", "--git-dir")[0] == 0


def escutando(porta):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def ler_afirmacoes(texto):
    ramos, commits, wts, portas, caminhos, bancos = {}, {}, {}, {}, {}, {}
    for n, linha in enumerate(texto.splitlines(), 1):
        for m in CRASE.finditer(linha):
            tok = m.group(1).strip()
            for parte in re.split(r"\s+", tok) if " " in tok and not CAMINHO.match(tok) else [tok]:
                if RAMO.match(parte):
                    ramos.setdefault(RAMO.match(parte).group(1), []).append((n, linha))
                elif HASH.match(parte):
                    commits.setdefault(parte, []).append((n, linha))
                elif WT.match(parte):
                    wts.setdefault(WT.match(parte).group(1), []).append((n, linha))
                elif BANCO.match(parte) and len(parte) > 5:
                    bancos.setdefault(parte, []).append((n, linha))
            if CAMINHO.match(tok):
                caminhos.setdefault(tok.rstrip("\\/"), []).append((n, linha))
        for m in PORTA.finditer(linha):
            p = int(m.group(1) or m.group(2))
            if 1024 <= p <= 65535:
                portas.setdefault(p, []).append((n, linha))
    return ramos, commits, wts, portas, caminhos, bancos


def main(argv=None):
    ap = argparse.ArgumentParser(description="Confere a passagem contra o git e a máquina.")
    ap.add_argument("passagem")
    ap.add_argument("--repo", action="append", default=[])
    ap.add_argument("--base", default="main")
    a = ap.parse_args(argv)
    texto = open(a.passagem, encoding="utf-8-sig").read()
    ramos, commits, wts, portas, caminhos, bancos = ler_afirmacoes(texto)

    repos = [os.path.abspath(r) for r in a.repo]
    if not repos:
        candidatos = [c for c in caminhos] + [os.getcwd()]
        for c in candidatos:
            p = c
            while p and os.path.dirname(p) != p:
                if eh_repo(p) and os.path.isdir(os.path.join(p, ".git")) or os.path.isfile(os.path.join(p, ".git")):
                    break
                p = os.path.dirname(p)
            if p and eh_repo(p) and os.path.abspath(p) not in repos:
                repos.append(os.path.abspath(p))
    if not repos:
        print("[conferir-passagem] PAREI: não achei repositório; diga --repo.")
        return 1

    linhas = []  # (estado, tipo, nome, o que achei, nº da linha)

    def anota(estado, tipo, nome, achei, ref):
        linhas.append((estado, tipo, nome, achei, ref[0][0]))

    for r, refs in ramos.items():
        onde = []
        for repo in repos:
            loc = git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{r}")[0] == 0
            rem = git(repo, "rev-parse", "--verify", "-q", f"refs/remotes/origin/{r}")[0] == 0
            if loc or rem:
                na_main = git(repo, "merge-base", "--is-ancestor", f"refs/{'heads' if loc else 'remotes/origin'}/{r}", a.base)[0] == 0
                onde.append((repo, loc, rem, na_main))
        txt = " ".join(l for _, l in refs)
        if not onde:
            estado = "OK" if DIZ_APAGADO.search(txt) else "NÃO ACHEI"
            anota(estado, "ramo", r, "não existe em nenhum repositório" + (" (a passagem diz que foi apagado)" if estado == "OK" else ""), refs)
            continue
        repo, loc, rem, na_main = onde[0]
        achei = f"{os.path.basename(repo)}: {'local' if loc else 'só no origin'}, {'na main' if na_main else 'fora da main'}, {'no GitHub' if rem else 'sem push'} (pelo último fetch)"
        diverge = (DIZ_NA_MAIN.search(txt) and not na_main) or (DIZ_FORA_MAIN.search(txt) and na_main) \
            or (DIZ_SEM_PUSH.search(txt) and rem) or (DIZ_COM_PUSH.search(txt) and not rem) or (DIZ_APAGADO.search(txt) and loc)
        anota("DIVERGE" if diverge else "OK", "ramo", r, achei, refs)

    for c, refs in commits.items():
        achado = None
        for repo in repos:
            if git(repo, "cat-file", "-e", f"{c}^{{commit}}")[0] == 0:
                achado = repo
                break
        if not achado:
            anota("NÃO ACHEI", "commit", c, "não existe em nenhum repositório", refs)
            continue
        na_main = git(achado, "merge-base", "--is-ancestor", c, a.base)[0] == 0
        _, contem = git(achado, "branch", "--contains", c, "--format=%(refname:short)")
        rs = [x for x in contem.splitlines() if x][:4]
        txt = " ".join(l for _, l in refs)
        diverge = (DIZ_NA_MAIN.search(txt) and not na_main) or (DIZ_FORA_MAIN.search(txt) and na_main)
        anota("DIVERGE" if diverge else "OK", "commit", c,
              f"{os.path.basename(achado)}: {'na main' if na_main else 'fora da main'}; em {', '.join(rs) or 'nenhum ramo local'}", refs)

    todas_wts = {}
    for repo in repos:
        _, saida = git(repo, "worktree", "list", "--porcelain")
        atual = None
        for l in saida.splitlines():
            if l.startswith("worktree "):
                atual = l[9:].replace("/", "\\")
                todas_wts[os.path.basename(atual).lower()] = [atual, ""]
            elif l.startswith("branch ") and atual:
                todas_wts[os.path.basename(atual).lower()][1] = l[7:].replace("refs/heads/", "")
    for w, refs in wts.items():
        txt = " ".join(l for _, l in refs)
        if w.lower() in todas_wts:
            caminho, ramo = todas_wts[w.lower()]
            anota("DIVERGE" if DIZ_APAGADO.search(txt) else "OK", "worktree", w, f"{caminho} no ramo {ramo or '(destacada)'}", refs)
        else:
            anota("OK" if DIZ_APAGADO.search(txt) else "NÃO ACHEI", "worktree", w, "não está no git worktree list", refs)

    for p, refs in sorted(portas.items()):
        txt = " ".join(l for _, l in refs)
        aberta = escutando(p)
        diverge = (DIZ_NO_AR.search(txt) and not aberta and not DIZ_FORA_AR.search(txt)) or (DIZ_FORA_AR.search(txt) and aberta and not DIZ_NO_AR.search(txt))
        anota("DIVERGE" if diverge else "OK", "porta", str(p), "escutando agora" if aberta else "fechada agora", refs)

    for c, refs in caminhos.items():
        anota("OK" if os.path.exists(c) else "NÃO ACHEI", "caminho", c, "existe" if os.path.exists(c) else "não existe", refs)

    for b, refs in bancos.items():
        anota("À MÃO", "banco", b, "conferir à mão (precisa de senha)", refs)

    ordem = {"DIVERGE": 0, "NÃO ACHEI": 1, "À MÃO": 2, "OK": 3}
    print(f"[conferir-passagem] {os.path.basename(a.passagem)} contra {', '.join(os.path.basename(r) for r in repos)} e esta máquina:")
    for estado, tipo, nome, achei, n in sorted(linhas, key=lambda x: (ordem[x[0]], x[4])):
        print(f"  {estado:<10} {tipo:<8} {nome:<28} {achei}  (linha {n})")
    ruins = [l for l in linhas if l[0] in ("DIVERGE", "NÃO ACHEI")]
    print(f"[conferir-passagem] {len(linhas)} afirmações; {len(ruins)} para corrigir antes de arquivar." if ruins
          else f"[conferir-passagem] {len(linhas)} afirmações; tudo bate.")
    return 1 if ruins else 0


if __name__ == "__main__":
    sys.exit(main())
