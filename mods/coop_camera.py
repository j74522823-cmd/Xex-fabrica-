#!/usr/bin/env python3
"""Coop: a camera fica sempre no Leon 1. Rodar depois de coop_spawn.py.

O move() do segundo Leon chamava as mesmas funcoes de camera do primeiro (ex.: setPlayerLocation),
entao a camera alternava entre os dois. Aqui essas chamadas sao puladas enquanto o segundo age.
(Jojo Engine; GPL-3.0-ou-posterior, sobre leon360/CubeEvil4 by Andiweli)
Uso: coop_camera.py <WORK/prep/tree>
"""
import re
import sys
from pathlib import Path

game = Path(sys.argv[1]) / "src" / "game"
call = re.compile(r"^([ \t]*)(CamCtrl(?:\.|Shoulder)[\w.]*\([^;]*\);)[ \t]*$", re.M)
guard = "!(l360Second && (cEm*) pPL == l360Second)"

for name, expected in (("player.cpp", 9), ("pl_knife.cpp", 2), ("pl_class.cpp", 4)):
    path = game / name
    text, n = call.subn(lambda m: f"{m[1]}{{ if ({guard}) {{ {m[2]} }} }}", path.read_text())
    if n < 1:
        sys.exit(f"coop_camera: nenhuma chamada de camera em {name}")
    lines = text.split("\n")
    last = max(i for i, l in enumerate(lines) if l.startswith("#include"))
    lines.insert(last + 1, "class cEm;\nextern cEm* l360Second;")
    path.write_text("\n".join(lines))
    print(f"coop_camera: {name}: {n} chamadas protegidas (previsto {expected})")
