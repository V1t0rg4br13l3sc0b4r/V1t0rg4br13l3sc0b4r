#!/usr/bin/env python3
"""Coloca o login de quem disse "oi" (issue ola-robo) no topo da lista de visitantes do README.
Só grava logins válidos do GitHub; nenhum texto livre do visitante vai para o README."""
import os
import re
import sys

MAX = 8
login = os.environ.get("VISITANTE", "")
if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", login):
    sys.exit("login inválido")
path = sys.argv[1] if len(sys.argv) > 1 else "README.md"
txt = open(path, encoding="utf-8").read()
m = re.search(r"<!-- VISITANTES:INICIO -->\n(.*?)\n<!-- VISITANTES:FIM -->", txt, re.S)
if not m:
    sys.exit("marcadores não encontrados")
atuais = re.findall(r"\[@([A-Za-z0-9-]+)\]", m.group(1))
lista = [login] + [x for x in atuais if x.lower() != login.lower()]
lista = lista[:MAX]
linha = " · ".join(f"[@{x}](https://github.com/{x})" for x in lista)
novo = txt[:m.start(1)] + linha + txt[m.end(1):]
open(path, "w", encoding="utf-8").write(novo)
print(linha)
