#!/usr/bin/env python3
"""Uso: python aplicar_v28.py caminho/para/mods/coop_spawn.py"""
from pathlib import Path
import sys
if len(sys.argv) != 2:
    raise SystemExit(__doc__)
p = Path(sys.argv[1])
s = p.read_text(encoding='utf-8')
# These are literal C++ lines inside the generator's Python string.
old = r'Key = l360Key2;\n            pEm->move();\n'
new = (r'Key = l360Key2;\n            JOY l360SavedJoy = Joy[0];\n'
       r'            Joy[0] = l360Joy2;\n            pEm->move();\n'
       r'            l360Joy2 = Joy[0];\n            Joy[0] = l360SavedJoy;\n')
if s.count(old) != 1:
    raise SystemExit('Gerador diferente do esperado; nenhum arquivo alterado.')
s = s.replace(old, new, 1)
compile(s, str(p), 'exec')
p.write_text(s, encoding='utf-8')
print('Gerador alterado. Recompile o XEX; teste no console pendente.')
