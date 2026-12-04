#!/usr/bin/env python3
"""Conta os números do Claude Wrapped a partir do histórico local do Claude Code.

Lê só os arquivos do próprio computador (~/.claude/projects/**/*.jsonl) e grava um
dados.json. Nada é enviado para fora.

Uso: python3 contar.py --saida dados.json [--ano 2026] [--pasta ~/.claude/projects]
"""
import argparse, collections, datetime as dt, glob, json, os, re, sys, unicodedata

# ---------- preços da API por milhão de tokens: entrada, saída, leitura de cache ----------
# (escrita de cache = 1,25x a entrada). Estimativa, não é cobrança real.
PRECOS = [
    ("fable-5-2", 8, 40, 0.20), ("mythos-5-2", 8, 40, 0.20),
    ("fable-5-1", 10, 50, 0.25), ("mythos-5-1", 10, 50, 0.25),
    ("fable-5", 10, 50, 1.0), ("mythos-5", 10, 50, 1.0),
    ("opus-5-5", 4, 20, 0.20),
    ("opus-5", 5, 25, 0.5), ("opus-4-8", 5, 25, 0.5), ("opus-4-7", 5, 25, 0.5),
    ("opus-4-6", 5, 25, 0.5), ("opus-4-5", 5, 25, 0.5),
    ("opus-4-1", 15, 75, 1.5), ("opus-4", 15, 75, 1.5),
    ("sonnet-5-5", 2, 10, 0.10), ("sonnet-5", 2, 10, 0.2),
    ("sonnet-4", 3, 15, 0.3), ("sonnet", 3, 15, 0.3),
    ("haiku-5-5", 0.10, 0.50, 0.01), ("haiku-4-5", 1, 5, 0.1), ("haiku", 0.8, 4, 0.08),
    ("opus", 5, 25, 0.5), ("fable", 8, 40, 0.20),
]

def preco(modelo):
    m = (modelo or "").lower()
    for chave, ent, sai, cache in PRECOS:
        if chave in m:
            return ent, sai, cache
    return 4, 20, 0.20  # desconhecido: preço do modelo padrão atual

STOP = set("""
a o e é de da do das dos que para pra pro com em no na nos nas um uma uns umas os as se eu me te tu
não nao sim isso esse essa este esta está estão estao estou estava nessa nesse neste nesta dele dela deles
delas mais mas tem têm como você voce vocês voces vc quero queria agora aqui ali aí lá pode podes poder
fazer faz feito fez ficar ficou fica fique todo toda todos todas tudo cada mesmo mesma então entao porque
porquê quando onde ainda também tambem depois antes sobre muito muita muitos muitas vamos vou vai vão seria
sendo deve pelo pela pelos pelas eles elas aquilo aquele aquela nada sempre apenas nosso nossa minha meus
minhas seus suas qual quais quem tipo coisa coisas assim dessa desse disso nisso numa num algum alguma
outro outra outros outras será teve tinha temos foram fazendo deixa deixar coloca colocar quer ser ter era
essas esses estes estas cara já ja só so tb tá ta tô to vez vezes bem bom boa ok okay blz beleza obrigado
valeu favor preciso precisa precisamos acho achei veja ver vendo olha olhar sabe saber usar usa usando
the and this that with from your have just like what will into https http www for are you can not but
was were been has had its it's they them then than there their here when where which while who why how
all any each some more most other such only own same very also would could should please make sure use
using want need get got let know think one two new now see look still yes yeah thanks thank right well
claude code
""".split())

def sem_acento(w):
    return unicodedata.normalize("NFKD", w).encode("ascii", "ignore").decode()

def limpa(txt):
    txt = re.sub(r"<([a-z_-]+)[^>]*>.*?</\1>", " ", txt, flags=re.S)   # blocos de sistema
    txt = re.sub(r"\[(Image|Pasted text|Imagem)[^\]]*\]", " ", txt, flags=re.I)
    txt = re.sub(r"<[^>]{1,200}>", " ", txt)
    return txt.strip()

def texto_usuario(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
            return None
        return " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--ano", type=int, default=dt.date.today().year)
    ap.add_argument("--pasta", default=os.path.join(os.path.expanduser("~"), ".claude", "projects"))
    a = ap.parse_args()

    arquivos = glob.glob(os.path.join(a.pasta, "**", "*.jsonl"), recursive=True)
    if not arquivos:
        sys.exit(f"Não achei conversas do Claude Code em {a.pasta}")

    vistos = set(); tok = collections.Counter(); custo = 0.0
    tempos = collections.defaultdict(list)
    msgs = []                      # (datetime, texto) das mensagens da pessoa
    palavras_claude = 0
    linhas = 0; comandos = 0; arq_editados = set()

    for f in arquivos:
        sub = "subagents" in f.replace("\\", "/").split("/")
        try:
            fh = open(f, encoding="utf-8", errors="ignore")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"timestamp"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                tipo, ts = d.get("type"), d.get("timestamp")
                if tipo not in ("user", "assistant") or not ts:
                    continue
                try:
                    T = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
                except ValueError:
                    continue
                if T.year != a.ano:
                    continue
                m = d.get("message") or {}
                c = m.get("content")
                if tipo == "assistant":
                    if isinstance(c, list):
                        for x in c:
                            if not isinstance(x, dict):
                                continue
                            if x.get("type") == "tool_use":
                                nome = x.get("name", ""); inp = x.get("input") or {}
                                if nome == "Bash":
                                    comandos += 1
                                elif nome == "Write":
                                    linhas += str(inp.get("content", "")).count("\n") + 1
                                    arq_editados.add(inp.get("file_path"))
                                elif nome == "Edit":
                                    linhas += str(inp.get("new_string", "")).count("\n") + 1
                                    arq_editados.add(inp.get("file_path"))
                                elif nome == "MultiEdit":
                                    for e in inp.get("edits") or []:
                                        linhas += str(e.get("new_string", "")).count("\n") + 1
                                    arq_editados.add(inp.get("file_path"))
                            elif x.get("type") == "text" and not sub:
                                palavras_claude += len(x.get("text", "").split())
                    chave = (m.get("id"), d.get("requestId"))
                    if chave in vistos:
                        continue
                    vistos.add(chave)
                    u = m.get("usage") or {}
                    modelo = m.get("model", "")
                    if u and modelo != "<synthetic>":
                        e, s_, cr = preco(modelo)
                        i, o = u.get("input_tokens", 0) or 0, u.get("output_tokens", 0) or 0
                        r, w = u.get("cache_read_input_tokens", 0) or 0, u.get("cache_creation_input_tokens", 0) or 0
                        tok["entrada"] += i; tok["saida"] += o; tok["cache_leitura"] += r; tok["cache_escrita"] += w
                        custo += (i * e + o * s_ + r * cr + w * e * 1.25) / 1e6
                    if not sub:
                        tempos[d.get("sessionId")].append(T)
                else:
                    if sub or d.get("isMeta") or d.get("isCompactSummary") or d.get("isSidechain"):
                        continue
                    txt = texto_usuario(c)
                    if not txt:
                        continue
                    tempos[d.get("sessionId")].append(T)
                    if txt.lstrip().startswith(("<", "[", "Caveat:", "This session is being continued",
                                                "Base directory")) or re.search(r"<(artifact|task-notification|system-reminder)", txt):
                        continue      # mensagens automáticas do app, não da pessoa
                    txt = limpa(txt)
                    if txt:
                        msgs.append((T, txt))

    if not msgs:
        sys.exit(f"Não achei mensagens suas em {a.ano}.")

    # horas conversando: soma das lacunas de até 15 min dentro de cada conversa
    segs = 0; maior = 0
    for ts in tempos.values():
        ts.sort(); s = sum(g for g in ((b - x).total_seconds() for x, b in zip(ts, ts[1:])) if g <= 900)
        segs += s; maior = max(maior, s)

    # dias, sequência, horário
    dias = collections.Counter(T.date() for T, _ in msgs)
    horas = collections.Counter(T.hour for T, _ in msgs)
    ds = sorted(dias)
    melhor = atual = 1; ini_m = fim_m = ini = ds[0]
    for x, b in zip(ds, ds[1:]):
        if (b - x).days == 1:
            atual += 1
            if atual > melhor:
                melhor, ini_m, fim_m = atual, ini, b
        else:
            atual, ini = 1, b
    madrugada = sum(horas[h] for h in range(0, 5))

    # palavras da pessoa e palavra do ano
    palavras_voce = sum(len(re.findall(r"[a-zA-ZÀ-ÿ]+", t)) for _, t in msgs if len(t) <= 3000)
    cont = collections.Counter(); grafia = collections.defaultdict(collections.Counter)
    for _, t in msgs:
        if len(t) > 3000:          # texto colado não conta
            continue
        t = re.sub(r"\S*[/\\]\S*|\S+\.\w{2,4}\b", " ", t.lower())   # caminhos, links e arquivos
        for w in re.findall(r"[a-zà-ÿ]{4,}", t):
            k = sem_acento(w)
            if w not in STOP and k not in STOP:
                cont[k] += 1; grafia[k][w] += 1
    # "vídeo" e "video" contam juntos; aparece a grafia mais usada
    top = [(grafia[k].most_common(1)[0][0], n) for k, n in cont.most_common(2)] + [("", 0), ("", 0)]

    # bordão: a mensagem curta que mais se repete
    curtas = collections.Counter()
    for _, t in msgs:
        n = re.sub(r"[\s.!?,;:]+$", "", t.lower().strip())
        if 2 <= len(n) <= 24 and not n.startswith("/") and not n.isdigit():
            curtas[n] += 1
    bord = curtas.most_common(2) + [("", 0), ("", 0)]
    bordao, so_bordao = bord[0]
    com_bordao = sum(1 for _, t in msgs if bordao and re.search(r"(?<![a-zà-ÿ])" + re.escape(bordao) + r"(?![a-zà-ÿ])", t.lower()))

    dados = dict(
        ano=a.ano, hoje=dt.date.today().isoformat(),
        mensagens=len(msgs), conversas=len(tempos),
        tokens_total=sum(tok.values()), tokens_claude=tok["saida"], tokens=dict(tok),
        custo_usd=round(custo),
        horas=round(segs / 3600), conversa_mais_longa_h=round(maior / 3600, 1),
        sequencia_dias=melhor, sequencia_inicio=ini_m.isoformat(), sequencia_fim=fim_m.isoformat(),
        dias_ativos=len(ds), dias_periodo=(ds[-1] - ds[0]).days + 1, primeiro_dia=ds[0].isoformat(),
        hora_pico=horas.most_common(1)[0][0], madrugada=madrugada,
        palavras_voce=palavras_voce, palavras_claude=palavras_claude,
        palavra1=top[0][0], palavra1_n=top[0][1], palavra2=top[1][0], palavra2_n=top[1][1],
        bordao=bordao, bordao_n=max(com_bordao, so_bordao), bordao_so=so_bordao,
        bordao2=bord[1][0], bordao2_n=bord[1][1],
        linhas=linhas, comandos=comandos, arquivos=len([x for x in arq_editados if x]),
    )
    with open(a.saida, "w", encoding="utf-8") as fo:
        json.dump(dados, fo, ensure_ascii=False, indent=2)
    print(json.dumps(dados, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
