#!/usr/bin/env python3
"""Gera o painel web local e o relatório normalizado a partir das sessões Codex."""
import argparse
import datetime as dt
import json
import pathlib
import shutil
import sys

from contar import codex_home, collect, session_files, read_session


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--saida", default="codex-wrapped")
    ap.add_argument("--pasta", help="Codex home (CODEX_HOME ou ~/.codex)")
    args = ap.parse_args()
    output = pathlib.Path(args.saida).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    home = pathlib.Path(args.pasta).expanduser() if args.pasta else codex_home()
    years = [None] + sorted({when.year for f in session_files(home)
                             for _, items in [read_session(f)]
                             for when, _, _, _ in items})
    # Build each period directly from session source records; never filter an aggregate.
    stats = collect(home)
    stats["periods"] = {str(y or "all"): collect(home, year=y) if y else collect(home) for y in years}
    stats["periods"]["current"] = collect(home, year=dt.date.today().year)
    stats["generated_at"] = dt.datetime.now().astimezone().isoformat()
    if not stats["sessions_detected"]:
        sys.exit(f"Não encontrei sessões Codex em {home}.")
    saved = json.loads(json.dumps(stats, ensure_ascii=False))
    saved["top_projects"] = []
    for value in saved.get("periods", {}).values():
        value["top_projects"] = []
    (output / "dados.json").write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
    page = (pathlib.Path(__file__).resolve().parent.parent / "painel.html").read_text(encoding="utf-8")
    page = page.replace("__DATA__", json.dumps(stats, ensure_ascii=False).replace("</", "<\\/"))
    (output / "index.html").write_text(page, encoding="utf-8")
    (output / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy2(pathlib.Path(__file__).resolve().parent.parent / "assets" / "openai-logo.png",
                 output / "assets" / "openai-logo.png")
    print(f"Painel local: {output / 'index.html'}")
    print(f"JSON local: {output / 'dados.json'}")
    print(f"Sessões detectadas: {stats['sessions_detected']}; anos: {', '.join(map(str, stats['available_years'])) or 'nenhum'}")


if __name__ == "__main__":
    main()
