"""troca-texto: troca um trecho num arquivo sem estragar o fim de linha, e falha se não achar.

Nasceu de uma dúzia de scripts iguais e de heredocs com python que quebravam (02/12/2026).
O trecho pode vir com LF e o arquivo ter CRLF (ou o contrário): ele acerta sozinho.
O arquivo mantém o fim de linha e o BOM que tinha.

Uso:
  python troca.py <arquivo> --de-arquivo velho.txt --para-arquivo novo.txt
  python troca.py <arquivo> --de "texto velho" --para "texto novo" [--todas] [--simular]
  python troca.py --lista trocas.json [--simular]     # várias trocas: ou todas entram, ou nenhuma
      trocas.json = [{"arquivo": "...", "de": "...", "para": "...", "todas": false}, ...]

Saída: 0 trocou; 1 não achou o trecho; 2 achou mais de uma vez (use --todas); 3 erro de uso.
"""
import argparse
import difflib
import json
import sys

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

BOM = b"\xef\xbb\xbf"


class TrocaErro(Exception):
    def __init__(self, codigo, mensagem):
        super().__init__(mensagem)
        self.codigo = codigo


def ler(caminho):
    with open(caminho, "rb") as f:
        dados = f.read()
    tem_bom = dados.startswith(BOM)
    return (dados[3:] if tem_bom else dados).decode("utf-8"), tem_bom


def gravar(caminho, texto, tem_bom):
    dados = texto.encode("utf-8")
    with open(caminho, "wb") as f:
        f.write((BOM + dados) if tem_bom else dados)


def variantes(trecho):
    """O trecho como veio, só com LF e só com CRLF, sem repetir."""
    lf = trecho.replace("\r\n", "\n")
    crlf = lf.replace("\n", "\r\n")
    vistas = []
    for v in (trecho, lf, crlf):
        if v not in vistas:
            vistas.append(v)
    return vistas


def trocar_texto(texto, de, para, todas=False):
    """Devolve (texto novo, quantas trocas). Erra se não achar ou se achar mais de uma sem --todas."""
    if not de:
        raise TrocaErro(3, "o trecho a trocar está vazio")
    for v in variantes(de):
        n = texto.count(v)
        if n == 0:
            continue
        if n > 1 and not todas:
            raise TrocaErro(2, f"o trecho aparece {n} vezes; diga --todas ou aumente o trecho para ele ser único")
        # o novo trecho usa o mesmo fim de linha que casou
        novo = para.replace("\r\n", "\n")
        if "\r\n" in v:
            novo = novo.replace("\n", "\r\n")
        return (texto.replace(v, novo) if todas else texto.replace(v, novo, 1)), n
    raise TrocaErro(1, "não achei o trecho (nem com LF, nem com CRLF)")


def linhas_tocadas(antes, depois):
    a, b = antes.splitlines(), depois.splitlines()
    m = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    blocos = [(i1 + 1, i2) for tag, i1, i2, j1, j2 in m.get_opcodes() if tag != "equal"]
    return ", ".join(f"{x}" if x >= y else f"{x}-{y}" for x, y in blocos) or "nenhuma"


def diff(caminho, antes, depois):
    return "".join(difflib.unified_diff(
        antes.replace("\r\n", "\n").splitlines(True), depois.replace("\r\n", "\n").splitlines(True),
        f"{caminho} (antes)", f"{caminho} (depois)"))


def aplicar(trocas, simular=False):
    """trocas: lista de dicts {arquivo, de, para, todas}. Confere todas antes de gravar qualquer uma."""
    prontos = {}
    for t in trocas:
        arq = t["arquivo"]
        if arq not in prontos:
            texto, bom = ler(arq)
            prontos[arq] = [texto, texto, bom]
        try:
            prontos[arq][1], n = trocar_texto(prontos[arq][1], t["de"], t["para"], t.get("todas", False))
        except TrocaErro as e:
            raise TrocaErro(e.codigo, f"{arq}: {e}")
        t["_n"] = n
    for arq, (antes, depois, bom) in prontos.items():
        if simular:
            print(diff(arq, antes, depois), end="")
        else:
            gravar(arq, depois, bom)
        print(f"[troca-texto] {'simulei' if simular else 'troquei'} em {arq}: linhas {linhas_tocadas(antes, depois)}")
    return prontos


def main(argv=None):
    p = argparse.ArgumentParser(description="Troca um trecho num arquivo; falha se não achar.")
    p.add_argument("arquivo", nargs="?")
    p.add_argument("--de"); p.add_argument("--de-arquivo")
    p.add_argument("--para"); p.add_argument("--para-arquivo")
    p.add_argument("--lista", help="JSON com várias trocas (todas ou nenhuma)")
    p.add_argument("--todas", action="store_true", help="troca todas as ocorrências")
    p.add_argument("--simular", action="store_true", help="mostra a diferença e não grava")
    a = p.parse_args(argv)
    try:
        if a.lista:
            with open(a.lista, encoding="utf-8") as f:
                trocas = json.load(f)
        else:
            if not a.arquivo:
                raise TrocaErro(3, "diga o arquivo, ou use --lista")
            de = a.de if a.de is not None else (ler(a.de_arquivo)[0] if a.de_arquivo else None)
            para = a.para if a.para is not None else (ler(a.para_arquivo)[0] if a.para_arquivo else None)
            if de is None or para is None:
                raise TrocaErro(3, "diga o trecho velho (--de ou --de-arquivo) e o novo (--para ou --para-arquivo)")
            trocas = [{"arquivo": a.arquivo, "de": de, "para": para, "todas": a.todas}]
        aplicar(trocas, a.simular)
        return 0
    except TrocaErro as e:
        print(f"[troca-texto] FALHOU: {e}. Nada foi gravado.", file=sys.stderr)
        return e.codigo
    except OSError as e:
        print(f"[troca-texto] FALHOU: {e}. Nada foi gravado.", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
