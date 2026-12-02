"""validacao-nova: cria a subpasta da Validação com o nome inteiro e o LEIA no formato único,
confere se ela está pronta para o dono e põe o círculo vermelho numa foto já tirada.

Regras do dono de 26/11 e 01/12/2026 (jeito\\validacao.md).

Uso:
  python validacao.py "Botão de exportar a carteira" [--previa] [--quem qa] [--data 2026-12-02] [--raiz <pasta Validação>]
  python validacao.py --conferir "<caminho da subpasta>"
  python validacao.py --circular foto.png 120,340,200,48 [--saida foto-circulo.png]
      (x,y,largura,altura da caixa do que o dono tem de olhar, em pixels da foto)

Saída: 0 ok; 1 a pasta não está pronta (ou já existe); 3 erro de uso.
"""
import argparse
import datetime
import math
import os
import re
import sys

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from config import ler  # noqa: E402

RAIZ_PADRAO = (ler().get("validacao") or {}).get("raiz") or os.path.join(os.path.expanduser("~"), "Desktop", "Validação")
PREENCHER = "<preencher>"
CAMPOS = ["O QUE MUDOU", "ONDE VER", "O QUE CONFERIR", "O CÍRCULO MARCA", "COMO APROVAR"]
IMAGENS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".webm")
PROIBIDO = re.compile(r'[<>:"/\\|?*]')
SO_CODIGO = re.compile(r"^\s*(#?\d+|[A-Z]{1,3}-?\d+|pedido \d+|issue #?\d+)\s*$", re.I)

MODELO = """{assunto} ({data}, montado por {quem})

O QUE MUDOU: {p}
ONDE VER: {p}
O QUE CONFERIR: {p}
O CÍRCULO MARCA: {p}
COMO APROVAR: mova esta pasta para "aprovada". Para reprovar, mova para "reprovada" e escreva o porquê no fim deste arquivo.
"""


def criar(a):
    assunto = a.assunto.strip()
    if not assunto or PROIBIDO.search(assunto):
        print(f'[validacao-nova] PAREI: o assunto vira nome de pasta e não pode ter < > : " / \\ | ? * ({assunto!r}).')
        return 3
    if SO_CODIGO.match(assunto):
        print(f"[validacao-nova] PAREI: '{assunto}' é só um número. O dono quer o assunto em palavras (ex.: 'Botão de exportar a carteira').")
        return 3
    data = a.data or datetime.date.today().isoformat()
    nome = f"{data} - {assunto}" + (" (prévia)" if a.previa else "")
    pasta = os.path.join(a.raiz, "pendente", nome)
    for estado in ("pendente", "aprovada", "reprovada"):
        if os.path.exists(os.path.join(a.raiz, estado, nome)):
            print(f"[validacao-nova] PAREI: já existe {os.path.join(a.raiz, estado, nome)}")
            return 1
    if a.simular:
        print(f"[validacao-nova] SIMULAÇÃO: criaria {pasta}")
        return 0
    os.makedirs(pasta)
    with open(os.path.join(pasta, "LEIA.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(MODELO.format(assunto=assunto, data=data, quem=a.quem, p=PREENCHER))
    curto = "Desktop\\Validação\\pendente\\" + nome if os.path.normcase(a.raiz) == os.path.normcase(RAIZ_PADRAO) else pasta
    print(f"[validacao-nova] criada: {pasta}")
    print(f"[validacao-nova] para o dono, diga o caminho inteiro: {curto}")
    print("[validacao-nova] falta: as fotos com círculo e os campos do LEIA.txt; depois rode --conferir.")
    return 0


def conferir(pasta):
    faltas = []
    leia = os.path.join(pasta, "LEIA.txt")
    if not os.path.isdir(pasta):
        print(f"[validacao-nova] não achei a pasta {pasta}")
        return 1
    if not os.path.exists(leia):
        faltas.append("não tem LEIA.txt")
    else:
        texto = open(leia, encoding="utf-8-sig").read()
        if PREENCHER in texto:
            faltas.append("o LEIA.txt ainda tem <preencher>")
        for campo in CAMPOS:
            m = re.search(rf"^{campo}:[ \t]*(.*)$", texto, re.M)
            if not m or not m.group(1).strip():
                faltas.append(f"o LEIA.txt está sem '{campo}'")
    fotos = [f for f in os.listdir(pasta) if f.lower().endswith(IMAGENS)]
    if not fotos:
        faltas.append("não tem foto nem vídeo (o dono valida olhando)")
    nome = os.path.basename(os.path.normpath(pasta))
    if not re.match(r"^\d{4}-\d{2}-\d{2} - .+", nome):
        faltas.append("o nome não segue '<aaaa-mm-dd> - <assunto em palavras>'")
    if faltas:
        print(f"[validacao-nova] NÃO ESTÁ PRONTA para o dono: {nome}")
        for f in faltas:
            print(f"  - {f}")
        return 1
    print(f"[validacao-nova] pronta, com {len(fotos)} foto(s). Abra as fotos e veja a diferença antes de chamar o dono.")
    return 0


def circular(foto, caixa, saida):
    from PIL import Image, ImageDraw
    x, y, w, h = [float(v) for v in caixa.split(",")]
    # a mesma conta do circulo.ts: uma elipse que passa pelos cantos da caixa, com folga de 12 px
    rx, ry = w / math.sqrt(2) + 12, h / math.sqrt(2) + 12
    cx, cy = x + w / 2, y + h / 2
    img = Image.open(foto).convert("RGB")
    d = ImageDraw.Draw(img)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=(255, 0, 0), width=4)
    if not saida:
        base, ext = os.path.splitext(foto)
        saida = f"{base}-circulo{ext}"
    img.save(saida)
    print(f"[validacao-nova] círculo posto: {saida}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="A pasta Validação do dono.")
    p.add_argument("assunto", nargs="?")
    p.add_argument("--previa", action="store_true", help="mudança sugerida pela equipe, antes de fazer")
    p.add_argument("--quem", default="a equipe")
    p.add_argument("--data", help="AAAA-MM-DD (padrão: hoje)")
    p.add_argument("--raiz", default=RAIZ_PADRAO)
    p.add_argument("--simular", action="store_true")
    p.add_argument("--conferir", metavar="PASTA")
    p.add_argument("--circular", nargs=2, metavar=("FOTO", "X,Y,L,A"))
    p.add_argument("--saida")
    a = p.parse_args(argv)
    if a.conferir:
        return conferir(a.conferir)
    if a.circular:
        return circular(a.circular[0], a.circular[1], a.saida)
    if not a.assunto:
        p.print_help()
        return 3
    return criar(a)


if __name__ == "__main__":
    sys.exit(main())
