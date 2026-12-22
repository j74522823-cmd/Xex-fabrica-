#!/usr/bin/env python3
"""V33: desfaz troca de maleta se a tarefa de tela nao iniciar."""
from pathlib import Path
import sys
p = Path(sys.argv[1]) / "src/game/sscrn.cpp"
s = p.read_text()
a = "void SubScreenMiss()\n{\n"
if s.count(a) != 1:
    sys.exit("coop_inventory_guard: ponto de entrada inesperado")
# A falha de TaskExec tambem chama SubScreenMiss; sem isto a maleta
# P2 pode ficar ativa depois de uma tentativa de abrir a tela.
s = s.replace(a, a + "    if (l360SubOwner == 2) {\n        l360InvSubExit();\n        l360SubOwner = 0;\n    }\n")
p.write_text(s)
print("coop_inventory_guard: rollback na falha de abertura")
