"""Prova do medir: `python teste.py`. Monta um histórico de conversa de mentira numa pasta temporária."""
import json
import os
import subprocess
import sys
import tempfile

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "medir.py")
falhas = []


def confere(nome, cond, extra=""):
    print(("PASSOU " if cond else "FALHOU ") + nome + ("" if cond else f"\n{extra}"))
    if not cond:
        falhas.append(nome)


with tempfile.TemporaryDirectory() as d:
    alvo = os.path.join(d, "notas")
    os.makedirs(os.path.join(alvo, "jeito"))
    for n in ("jeito/lida.md", "jeito/esquecida.md", "LEIA.md"):
        open(os.path.join(alvo, n), "w", encoding="utf-8").write("# nota\n")
    proj = os.path.join(d, "projects", "C--projetos-teste")
    os.makedirs(proj)
    lida = os.path.join(alvo, "jeito", "lida.md")
    linhas = [
        {"type": "assistant", "timestamp": "2026-12-01T10:00:00Z", "message": {
            "usage": {"input_tokens": 10, "cache_read_input_tokens": 900, "cache_creation_input_tokens": 50, "output_tokens": 40},
            "content": [{"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": lida}}]}},
        {"type": "user", "timestamp": "2026-12-01T10:00:01Z", "message": {
            "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "x" * 300}]}},
        {"type": "assistant", "timestamp": "2026-12-01T10:01:00Z", "message": {
            "usage": {"input_tokens": 5, "cache_read_input_tokens": 1000, "cache_creation_input_tokens": 0, "output_tokens": 45},
            "content": [{"type": "tool_use", "id": "t2", "name": "Write", "input": {"file_path": os.path.join(alvo, "LEIA.md")}}]}},
        {"type": "assistant", "timestamp": "2026-09-01T10:00:00Z", "message": {  # antes do período: não conta
            "usage": {"input_tokens": 99999}, "content": [{"type": "tool_use", "id": "t9", "name": "Read",
                                                           "input": {"file_path": os.path.join(alvo, "jeito", "esquecida.md")}}]}},
    ]
    with open(os.path.join(proj, "sessao1.jsonl"), "w", encoding="utf-8") as fh:
        for l in linhas:
            fh.write(json.dumps(l) + "\n")
    saida = os.path.join(d, "r.json")
    r = subprocess.run([sys.executable, "-I", SCRIPT, "--projetos", os.path.join(d, "projects"), "--desde", "2026-11-01",
                        "--alvo", alvo, "--saida", saida], capture_output=True, encoding="utf-8")
    out = r.stdout + r.stderr
    print(out)
    res = json.load(open(saida, encoding="utf-8"))
    confere("roda e grava o JSON", r.returncode == 0, out)
    confere("conta a leitura da nota lida", res["mais_lidas"] and res["mais_lidas"][0][0] == "jeito/lida.md", str(res["mais_lidas"]))
    confere("lista a nota que ninguém leu no período", "jeito/esquecida.md" in res["nunca_lidas"], str(res["nunca_lidas"]))
    confere("ignora o que é de antes do período", res["tokens_por_pasta"].get("C--projetos-teste") == 2050, str(res["tokens_por_pasta"]))
    confere("mede a conversa relida (cache) como parte do gasto", res["parte_do_gasto"]["cache_lido"] > 90, str(res["parte_do_gasto"]))
    confere("acha a nota escrita e nunca lida por outra sessão", "leia.md" in res["escritas_e_nunca_lidas_por_outra_sessao"], str(res))
    confere("o texto lido conta na releitura", res["releitura_chars_por_grupo"].get("alvo", 0) == 300, str(res["releitura_chars_por_grupo"]))

print(f"\n{len(falhas)} falha(s)" if falhas else "\nmedir: tudo passou")
sys.exit(1 if falhas else 0)
