#!/usr/bin/env python3
"""Monta o vídeo Codex Wrapped a partir do JSON local de estatísticas.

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
    ano = D["period"].get("year") or dt.date.today().year; e = html.escape
    h = D["recorded_interaction_hours_estimate"]
    longa = D["longest_session_recorded_hours"]
    longa_txt = f"{round(longa)} {s(round(longa), 'hora', 'horas')}" if longa >= 1 else f"{round(longa * 60)} minutos"
    sub_horas = f"Estimativa por eventos registrados.<br>Maior sessão: <b>{longa_txt}</b>."
    sub_pico = "Horário calculado pelos prompts locais."
    seq = D["longest_streak_days"]
    sub_seq = f"Ativo em <b>{D['days_active']} dias</b> no período selecionado."
    models = D["models"]
    favorito = max(models, key=models.get) if models else "Indisponível"
    cm, ar = sum(D["tools"].values()), D["projects"]
    sub_pal = "Contagem de respostas; o texto das conversas não é exportado."
    sub_p = "O conteúdo textual permanece privado e não é analisado."
    sub_b = f"<b>{D['sessions']}</b> sessões distintas com atividade."
    sub_trab = f"<b>{mil(cm)} chamadas</b> de ferramentas.<br>{ar} projetos pelas pastas registradas."
    ano_atual = dt.date.today().year
    return [
        dict(fundo="radar", cor=LILAS, titulo=f"Seu Codex Wrapped<br>{ano} chegou.", sub=""),
        dict(fundo="lava", cor=LILAS, cor2=LIMA, topo="Se contar, ninguém acredita!", num=D["tokens"].get("total_tokens", 0), unid="tokens",
             sub=f"O Codex gerou {grande(D['tokens'].get('output_tokens', 0))} tokens de saída."),
        dict(fundo="arco", cor=CORAL, topo="Tokens de entrada", num=D["tokens"].get("input_tokens", 0), unid="tokens",
             sub="Medição local por turno, sem somar totais cumulativos."),
        dict(fundo="radar", cor=LIMA, topo="Interação registrada", num=round(h), unid="horas estimadas", sub=sub_horas),
        dict(fundo="brilho", cor=LILAS, topo="Você não largou", num=seq, unid=s(seq, "dia seguido", "dias seguidos"), sub=sub_seq),
        dict(fundo="lava", cor=AGUA, topo="Seu horário de pico", num=D["peak_hour"] or 0, pos="h", unid="", sub=sub_pico),
        dict(fundo="arco", cor=LILAS, topo="O Codex respondeu", num=D["responses"], unid="respostas", sub=sub_pal),
        dict(fundo="radar", cor=CORAL, topo="Seu modelo mais usado", palavra=favorito, sub=f"Modelo selecionado em {models.get(favorito, 0)} contextos registrados." if models else "Nenhum ID de modelo identificável neste período."),
        dict(fundo="brilho", cor=LIMA, topo="Seu ano em sessões", num=D["sessions"], unid="sessões", sub=sub_b),
        dict(fundo="lava", cor=LILAS, cor2=AGUA, topo="E o Codex trabalhou", num=cm, unid="chamadas de ferramentas", sub=sub_trab),
        dict(fundo="radar", cor=LILAS, cor2=LIMA, topo=f"Até o ano que vem, {e(nome)}", num=ano + 1, de=ano_atual, semPonto=True, unid="",
             sub=f"Mais projetos, mais ideias,<br>mais código em <b>{ano + 1}</b>.", final=True),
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
        for i, (c, t) in enumerate(zip(C, json.loads(textos.read_text(encoding="utf-8")))):
            for k in EDITAVEIS:
                # This card is data-bound: old editable copy must never replace
                # the measured model ID or its count from token usage records.
                if i == 7 and k in ("palavra", "sub"):
                    continue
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
    pagina = (MOLDE / "codex-molde.html").read_text(encoding="utf-8")
    for chave, valor in (("%%TEMA%%", json.dumps(TEMA)), ("%%CSS_TEMA%%", ""), ("%%LOGO%%", "assets/openai-logo.png"),
                         ("%%TOTAL%%", str(total)), ("%%ETAPAS%%", "<i></i>" * len(C)),
                         ("%%CARTOES%%", "\n  ".join(cartao_html(i, c) for i, c in enumerate(C))),
                         ("%%DADOS%%", json.dumps(dados_js, ensure_ascii=False))):
        pagina = pagina.replace(chave, valor)
    (out / "index.html").write_text(pagina, encoding="utf-8")
    for pasta in ("assets", "vendor"):
        shutil.copytree(MOLDE / pasta, out / pasta, dirs_exist_ok=True)
    shutil.copy2(MOLDE / "assets" / "openai-logo.png", out / "assets" / "openai-logo.png")
    (out / "hyperframes.json").write_text(json.dumps({"paths": {"assets": "assets"}}, indent=2), encoding="utf-8")
    (out / "meta.json").write_text(json.dumps({"id": "codex-wrapped", "name": "codex-wrapped"}), encoding="utf-8")
    print(f"Projeto pronto em {out} ({total} s). Textos em {textos}")

if __name__ == "__main__":
    main()
