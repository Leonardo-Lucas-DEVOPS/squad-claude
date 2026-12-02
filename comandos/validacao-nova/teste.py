"""Prova do validacao-nova: `python teste.py`. Usa uma pasta Validação de mentira, temporária."""
import os
import subprocess
import sys
import tempfile

from PIL import Image

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "validacao.py")
falhas = []


def rodar(*args):
    r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def confere(nome, cond, extra=""):
    print(("PASSOU " if cond else "FALHOU ") + nome + ("" if cond else f"  {extra}"))
    if not cond:
        falhas.append(nome)


with tempfile.TemporaryDirectory() as raiz:
    rc, out = rodar("Botão de exportar a carteira", "--previa", "--quem", "qa", "--data", "2026-12-02", "--raiz", raiz)
    pasta = os.path.join(raiz, "pendente", "2026-12-02 - Botão de exportar a carteira (prévia)")
    confere("cria a subpasta com o nome inteiro", rc == 0 and os.path.isdir(pasta), out)
    confere("diz o caminho inteiro", pasta in out, out)
    leia = open(os.path.join(pasta, "LEIA.txt"), encoding="utf-8-sig").read()
    confere("o LEIA tem os 5 campos do formato único",
            all(c in leia for c in ["O QUE MUDOU:", "ONDE VER:", "O QUE CONFERIR:", "O CÍRCULO MARCA:", "COMO APROVAR:"]), leia)

    rc, out = rodar("Botão de exportar a carteira", "--previa", "--data", "2026-12-02", "--raiz", raiz)
    confere("recusa criar a mesma pasta de novo", rc == 1 and "já existe" in out, out)
    rc, out = rodar("P-90", "--raiz", raiz)
    confere("recusa assunto que é só número", rc == 3 and "em palavras" in out, out)
    rc, out = rodar("a/b", "--raiz", raiz)
    confere("recusa caractere proibido em nome de pasta", rc == 3, out)

    rc, out = rodar("--conferir", pasta)
    confere("--conferir acusa o LEIA por preencher", rc == 1 and "<preencher>" in out, out)
    confere("--conferir acusa a falta de foto", "não tem foto" in out, out)

    # preenche o LEIA e tira uma "foto"
    leia = leia.replace("O QUE MUDOU: <preencher>", "O QUE MUDOU: a carteira sai em planilha") \
               .replace("ONDE VER: <preencher>", "ONDE VER: http://localhost:<porta> > Carteira > Exportar") \
               .replace("O QUE CONFERIR: <preencher>", "O QUE CONFERIR: a planilha traz só os clientes do filtro") \
               .replace("O CÍRCULO MARCA: <preencher>", "O CÍRCULO MARCA: depois.png: o botão novo")
    open(os.path.join(pasta, "LEIA.txt"), "w", encoding="utf-8-sig").write(leia)
    foto = os.path.join(pasta, "depois.png")
    Image.new("RGB", (400, 300), (255, 255, 255)).save(foto)
    rc, out = rodar("--circular", foto, "150,130,100,40", "--saida", foto)
    img = Image.open(foto).convert("RGB")
    # a elipse passa a 100/sqrt(2)+12 = 82,7 px do centro (200,150) na horizontal
    vermelho = [img.getpixel((x, 150)) for x in range(110, 122)]
    confere("--circular desenha o círculo vermelho na foto", rc == 0 and (255, 0, 0) in vermelho, out)
    confere("--circular não mancha o centro", img.getpixel((200, 150)) == (255, 255, 255))

    rc, out = rodar("--conferir", pasta)
    confere("--conferir aprova a pasta completa", rc == 0 and "pronta" in out, out)

print(f"\n{len(falhas)} falha(s)" if falhas else "\nvalidacao-nova: tudo passou")
sys.exit(1 if falhas else 0)
