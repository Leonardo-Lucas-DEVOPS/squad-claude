"""Prova do varrer: `python teste.py`. Repositório de brinquedo numa pasta temporária; os segredos de mentira são
montados aqui por partes, para este arquivo não ter nenhum inteiro."""
import os
import subprocess
import sys
import tempfile

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "varrer.py")
falhas = []


def sh(pasta, *args):
    return subprocess.run(args, cwd=pasta, capture_output=True, encoding="utf-8")


def rodar(*args):
    r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def confere(nome, cond, extra=""):
    print(("PASSOU " if cond else "FALHOU ") + nome + ("" if cond else f"\n{extra}"))
    if not cond:
        falhas.append(nome)


with tempfile.TemporaryDirectory() as d:
    repo = os.path.join(d, "repo")
    os.makedirs(repo)
    autor = ["-c", "user.name=Alguem", "-c", "user.email=alguem@exemplo.invalid"]
    sh(repo, "git", "init", "-q", "-b", "main")
    open(os.path.join(repo, ".gitignore"), "w").write("local/\n")
    open(os.path.join(repo, "LEIA.md"), "w", encoding="utf-8").write("# Projeto\nNada aqui.\n")
    sh(repo, "git", "add", "."); sh(repo, "git", *autor, "commit", "-qm", "base")
    termos = os.path.join(d, "termos.txt")
    open(termos, "w", encoding="utf-8").write("# termos de teste\nEmpresaSecreta\nre:\\bporta 4\\d{3}\\b\n")

    rc, out = rodar("--repo", repo, "--termos", termos, "--autor", "alguem@exemplo.invalid")
    confere("repositório limpo dá saída 0", rc == 0 and "limpo" in out, out)

    # um segredo que entra e sai: some do arquivo, mas fica no histórico
    chave = "AKIA" + "ABCDEFGHIJKLMNOP"
    open(os.path.join(repo, "config.txt"), "w").write(f"chave = {chave}\n")
    sh(repo, "git", "add", "."); sh(repo, "git", *autor, "commit", "-qm", "config")
    os.remove(os.path.join(repo, "config.txt"))
    sh(repo, "git", "add", "-A"); sh(repo, "git", *autor, "commit", "-qm", "tira a config")
    rc, out = rodar("--repo", repo, "--termos", termos)
    confere("acha o segredo que só ficou no histórico", rc == 1 and "chave de acesso de nuvem" in out and "histórico: config.txt" in out, out)

    # termo da lista num arquivo de agora, numa mensagem de commit e no nome de um arquivo
    open(os.path.join(repo, "notas.md"), "w", encoding="utf-8").write("A tela da empresasecreta sobe na porta 4321.\n")
    os.makedirs(os.path.join(repo, "EmpresaSecreta"))
    open(os.path.join(repo, "EmpresaSecreta", "x.md"), "w").write("x\n")
    sh(repo, "git", "add", "."); sh(repo, "git", *autor, "commit", "-qm", "notas da EmpresaSecreta")
    rc, out = rodar("--repo", repo, "--termos", termos)
    confere("acha o termo sem diferença de maiúscula", "termo    EmpresaSecreta" in out and "agora: notas.md" in out, out)
    confere("acha o termo por expressão regular", "re:\\bporta 4\\d{3}\\b" in out, out)
    confere("acha o termo no nome do arquivo", "nome do arquivo): EmpresaSecreta/x.md" in out, out)
    confere("acha o termo na mensagem do commit", "mensagem do commit" in out, out)

    # o que o .gitignore esconde não conta; arquivo .env guardado conta
    os.makedirs(os.path.join(repo, "local"))
    open(os.path.join(repo, "local", "segredo.txt"), "w").write("EmpresaSecreta " + chave + "\n")
    open(os.path.join(repo, ".env"), "w").write("X=1\n")
    rc, out = rodar("--repo", repo, "--termos", termos)
    confere("a pasta ignorada não entra na varredura", "local/segredo.txt" not in out, out)
    confere("arquivo .env não ignorado conta", "arquivo de segredo no repositório" in out, out)

    # autor diferente do esperado
    open(os.path.join(repo, "outro.md"), "w").write("y\n")
    sh(repo, "git", "add", "outro.md")
    sh(repo, "git", "-c", "user.name=Outro", "-c", "user.email=outro@exemplo.invalid", "commit", "-qm", "outro")
    rc, out = rodar("--repo", repo, "--termos", termos, "--autor", "alguem@exemplo.invalid")
    confere("acusa commit com outro e-mail", "autor com outro e-mail" in out and "outro@exemplo.invalid" in out, out)

print(f"\n{len(falhas)} falha(s)" if falhas else "\nvarrer: tudo passou")
sys.exit(1 if falhas else 0)
