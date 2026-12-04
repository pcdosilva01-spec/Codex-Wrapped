#!/usr/bin/env python3
"""Monta o projeto do vídeo do Claude Wrapped a partir do dados.json.

Uso: python3 montar.py --dados dados.json --nome "Seu nome" --saida "PASTA_DO_PROJETO"

Na primeira vez grava PASTA/textos.json com os textos de cada cartão. Para mudar uma
frase, edite esse arquivo e rode o mesmo comando de novo: os textos dele são mantidos.
"""
import argparse, datetime as dt, html, json, pathlib, shutil

AQUI = pathlib.Path(__file__).resolve().parent
MOLDE = AQUI.parent / "molde"

DUR_ABRE, DUR, DUR_FIM, FIM = 3.4, 4.2, 5.2, 0.6
LILAS, LIMA, CORAL, AGUA = "#A99CFF", "#D4F55E", "#FF6F6B", "#5FE3D3"
TEMA = dict(base="#1B1A1E", grao=0.085,
            palA=["#4426F5", "#7464FF", "#9FD232", "#E8FFD0"], palB=["#1E5BFF", "#38C7F0", "#FF5450", "#FFE3DC"],
            lava=["#2C9A3C", "#FF4747", "#6E55FF", "#5FE8E0", "#E6FFFF"],
            arco=["#FF3D3D", "#2FD25A", "#2F7BFF", "#7FE7FF", "#2F7BFF"], arcoHalo="#9CF0FF",
            brilho=["rgba(176,92,255,0.95)", "rgba(92,48,236,0.75)", "rgba(60,30,180,0)", "rgba(98,64,255,0.7)", "rgba(98,64,255,0)"],
            passada="#FFFFFF", opPassada=0.6, opFutura=0.16, anel="0 0 0 1.5px rgba(20,18,24,.35)")
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()

def mil(n):
    """37109 -> '37 mil'; 980 -> '980'."""
    return f"{round(n / 1000)} mil" if n >= 10000 else f"{n:,}".replace(",", ".")

def grande(n):
    """58901304 -> '58,9 milhões'."""
    for lim, um, varios in ((1e9, "bilhão", "bilhões"), (1e6, "milhão", "milhões")):
        if n >= lim:
            v = round(n / lim, 1)
            txt = f"{v:.1f}".replace(".", ",").replace(",0", "")
            return f"{txt} {um if v < 2 else varios}"
    return mil(n)

def data(iso, hoje):
    d = dt.date.fromisoformat(iso)
    if iso == hoje:
        return "hoje"
    return f"{'1º' if d.day == 1 else d.day} de {MESES[d.month - 1]}"

def s(n, um, varios):
    return um if n == 1 else varios

def cartoes_padrao(D, nome):
    ano = D["ano"]; e = html.escape
    # horas conversando
    h, longa = D["horas"], D["conversa_mais_longa_h"]
    longa_txt = f"{round(longa)} {s(round(longa), 'hora', 'horas')}" if longa >= 1 else f"{round(longa * 60)} minutos"
    sub_horas = (f"Dá {round(h / 24)} dias sem parar. Uma conversa<br>sozinha durou <b>{longa_txt}</b>."
                 if h >= 48 else f"Uma conversa sozinha<br>durou <b>{longa_txt}</b>.")
    # madrugada
    mad, msgs = D["madrugada"], max(D["mensagens"], 1)
    if mad == 0:
        sub_pico = "Nenhuma mensagem de madrugada.<br>Dorme direitinho."
    elif mad / msgs < 0.05:
        sub_pico = f"Só <b>{mad} {s(mad, 'mensagem', 'mensagens')}</b> de madrugada.<br>Trabalha de dia, não vira a noite."
    else:
        sub_pico = f"<b>{mil(mad)} mensagens</b> de madrugada.<br>Coruja assumida."
    # palavras
    pv, pc = D["palavras_voce"], D["palavras_claude"]
    vezes = round(pc / pv) if pv else 0
    livros = round(pc / 80000)
    if vezes >= 2:
        sub_pal = f"Você escreveu <b>{mil(pv)}</b>. Ele, {vezes} vezes mais"
        sub_pal += f":<br>uns {livros} livros." if livros >= 2 else (":<br>um livro inteiro." if livros == 1 else ".")
    else:
        sub_pal = f"Você escreveu <b>{mil(pv)}</b>.<br>Quase o mesmo tanto que ele."
    num_pal, pos_pal = (round(pc / 1000), " mil") if pc >= 10000 else (pc, "")
    # palavra e bordão
    p1, p2 = D["palavra1"] or "claude", D["palavra2"]
    sub_p = f"<b>{D['palavra1_n']} vezes</b>." + (f" \"{e(p2.capitalize())}\" ficou em 2º, com {D['palavra2_n']}." if p2 else "")
    b = D["bordao"] or "ok"
    sub_b = (f"Em <b>{D['bordao_so']} mensagens</b>, você não escreveu<br>mais nada." if D["bordao_so"] > 1
             else "Sua frase mais repetida do ano.")
    # sequência
    seq = D["sequencia_dias"]
    sub_seq = (f"De {data(D['sequencia_inicio'], D['hoje'])} até {data(D['sequencia_fim'], D['hoje'])}.<br>"
               f"Ativo em <b>{D['dias_ativos']} de {D['dias_periodo']} dias</b>.")
    # trabalho do Claude
    cm, ar = D["comandos"], D["arquivos"]
    arq = f"{mil(ar)} {s(ar, 'arquivo criado ou editado', 'arquivos criados ou editados')}"
    sub_trab = (f"Mais <b>{mil(cm)} {s(cm, 'comando', 'comandos')}</b> e<br>{arq}." if cm else f"Em <b>{arq}</b>.")
    return [
        dict(fundo="radar", cor=LILAS, titulo=f"Seu Claude Wrapped<br>{ano} chegou.", sub=""),
        dict(fundo="lava", cor=LILAS, cor2=LIMA, topo="Se contar, ninguém acredita!", num=D["tokens_total"], unid="tokens",
             sub=f"O Claude escreveu {grande(D['tokens_claude'])} deles."),
        dict(fundo="arco", cor=CORAL, topo="Se fosse pagar pela API...", num=D["custo_usd"], pre="US$ ", unid="em tokens",
             sub="Estimativa pela tabela de preços da API."),
        dict(fundo="radar", cor=LIMA, topo="Aí sim!", num=h, unid=s(h, "hora conversando", "horas conversando"), sub=sub_horas),
        dict(fundo="brilho", cor=LILAS, topo="Você não largou", num=seq, unid=s(seq, "dia seguido", "dias seguidos"), sub=sub_seq),
        dict(fundo="lava", cor=AGUA, topo="Seu horário de pico", num=D["hora_pico"], pos="h", unid="", sub=sub_pico),
        dict(fundo="arco", cor=LILAS, topo="O Claude te respondeu", num=num_pal, pos=pos_pal, unid="palavras", sub=sub_pal),
        dict(fundo="radar", cor=CORAL, topo="Sua palavra do ano", palavra=p1, sub=sub_p),
        dict(fundo="brilho", cor=LIMA, topo="Seu bordão do ano", num=D["bordao_n"],
             unid=f"{s(D['bordao_n'], 'vez', 'vezes')} \"{b}\"", sub=sub_b),
        dict(fundo="lava", cor=LILAS, cor2=AGUA, topo="E o Claude trabalhou", num=D["linhas"], unid="linhas de código",
             sub=sub_trab),
        dict(fundo="radar", cor=LILAS, cor2=LIMA, topo=f"Até o ano que vem, {e(nome)}", num=ano + 1, de=ano, semPonto=True, unid="",
             sub=f"Mais {e(p1)}, mais {e(p2 or p1)},<br>mais \"{e(b)}\". Bora pra <b>{ano + 1}</b>.", final=True),
    ]

EDITAVEIS = ("titulo", "topo", "unid", "palavra", "sub")

def cartao_html(i, c):
    a = f'<div id="c{i}" class="clip cartao" data-start="{c["ini"]}" data-duration="{c["dur"]}" data-track-index="{2 + i % 2}" style="--c:{c["cor"]};">'
    a += '<div class="miolo">'
    if "titulo" in c:
        a += f'<div class="titulo">{c["titulo"]}</div>'
    else:
        a += f'<div class="topo">{c["topo"]}</div>'
        if "palavra" in c:
            a += f'<div class="num palavra">{html.escape(c["palavra"])}</div>'
        elif "de" in c:
            a += f'<div class="num"><span id="n{i}" style="display:inline-block">0</span></div>'
        else:
            a += f'<div class="num" id="n{i}">0</div>'
        if c.get("unid"):
            a += f'<div class="unid">{html.escape(c["unid"])}</div>'
    if c.get("sub"):
        a += f'<div class="sub">{c["sub"]}</div>'
    return a + "</div></div>"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dados", required=True)
    ap.add_argument("--nome", required=True)
    ap.add_argument("--saida", required=True)
    a = ap.parse_args()

    D = json.loads(pathlib.Path(a.dados).read_text(encoding="utf-8"))
    out = pathlib.Path(a.saida).expanduser(); out.mkdir(parents=True, exist_ok=True)
    C = cartoes_padrao(D, a.nome)

    textos = out / "textos.json"
    if textos.exists():                       # frases editadas à mão têm prioridade
        for c, t in zip(C, json.loads(textos.read_text(encoding="utf-8"))):
            for k in EDITAVEIS:
                if k in t and k in c:
                    c[k] = t[k]
    else:
        textos.write_text(json.dumps([{k: c[k] for k in EDITAVEIS if k in c} for c in C],
                                     ensure_ascii=False, indent=2), encoding="utf-8")

    t = 0.0
    for i, c in enumerate(C):
        c["ini"] = round(t, 3)
        c["dur"] = DUR_ABRE if i == 0 else (DUR_FIM if c.get("final") else DUR)
        t += c["dur"]
    total = round(t + FIM, 3)
    C[-1]["dur"] = round(C[-1]["dur"] + FIM, 3)

    dados_js = [{k: c.get(k) for k in ("fundo", "cor", "cor2", "ini", "dur", "num", "pre", "pos", "titulo",
                                        "palavra", "de", "semPonto", "final")} for c in C]
    pagina = (MOLDE / "molde.html").read_text(encoding="utf-8")
    for chave, valor in (("%%TEMA%%", json.dumps(TEMA)), ("%%CSS_TEMA%%", ""), ("%%LOGO%%", "assets/claude-lilas.svg"),
                         ("%%TOTAL%%", str(total)), ("%%ETAPAS%%", "<i></i>" * len(C)),
                         ("%%CARTOES%%", "\n  ".join(cartao_html(i, c) for i, c in enumerate(C))),
                         ("%%DADOS%%", json.dumps(dados_js, ensure_ascii=False))):
        pagina = pagina.replace(chave, valor)
    (out / "index.html").write_text(pagina, encoding="utf-8")
    for pasta in ("assets", "vendor"):
        shutil.copytree(MOLDE / pasta, out / pasta, dirs_exist_ok=True)
    (out / "hyperframes.json").write_text(json.dumps({"paths": {"assets": "assets"}}, indent=2), encoding="utf-8")
    (out / "meta.json").write_text(json.dumps({"id": "claude-wrapped", "name": "claude-wrapped"}), encoding="utf-8")
    print(f"Projeto pronto em {out} ({total} s). Textos em {textos}")

if __name__ == "__main__":
    main()
