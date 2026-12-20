#!/usr/bin/env python3
"""Muda a cor da mira laser do RE4 (linha + ponto) na arvore preparada pelo leon360.

Versao modificada do leon360 (GPL-3.0-ou-posterior), que e baseado no CubeEvil4 by Andiweli
(https://github.com/Andiweli/CubeEvil4-Android). Este script e mudanca do projeto Jojo Engine; nao e o
CubeEvil4 nem o leon360 originais.

Uso: laser_color.py <WORK/prep/tree>
Padrao: verde (00FF00). No console, leon360.env pode ter RE4_LASER_COLOR=RRGGBB (ou "off" para a cor original).
"""
import sys
from pathlib import Path

tree = Path(sys.argv[1])
game = tree / "src" / "game"

HEADER = '''// Jojo Engine: cor da mira laser (modificacao do leon360/CubeEvil4; GPL-3.0-ou-posterior)
#pragma once
#include <stdlib.h>
#include <string.h>
static inline void l360LaserTint(cEsp* esp)
{
    static int init = 0, on = 1;
    static float r = 0.0f, g = 255.0f, b = 0.0f;
    if (!init) {
        init = 1;
        const char* s = getenv("RE4_LASER_COLOR");
        if (s && !strcmp(s, "off")) {
            on = 0;
        } else if (s && strlen(s) == 6) {
            unsigned v = (unsigned) strtoul(s, 0, 16);
            r = (float) ((v >> 16) & 255); g = (float) ((v >> 8) & 255); b = (float) (v & 255);
        }
    }
    if (on) {
        esp->m_Col_r = r;
        esp->m_Col_g = g;
        esp->m_Col_b = b;
    }
}
'''


def edit(path, rules):
    text = path.read_text()
    for old, new in rules:
        if text.count(old) != 1:
            sys.exit(f"laser_color: {path.name}: trecho esperado nao achado exatamente uma vez: {old!r} ({text.count(old)})")
        text = text.replace(old, new)
    path.write_text(text)


(game / "l360_laser_color.h").write_text(HEADER)
edit(game / "esp_app.cpp", [
    ('#include "espgen.h"\n', '#include "espgen.h"\n#include "l360_laser_color.h"\n'),
    ("    e = (cEsp19*) esp;\n    w = &e->m_Free;\n    e->m_Pos = lpos;\n    w->Vec0 = lcross;\n",
     "    e = (cEsp19*) esp;\n    w = &e->m_Free;\n    l360LaserTint(esp);\n    e->m_Pos = lpos;\n    w->Vec0 = lcross;\n"),
])
objwep = game / "objWep.cpp"
text = objwep.read_text()
# primeiro include do arquivo: o auxiliar entra depois do ultimo #include do cabecalho
lines = text.split("\n")
last = max(i for i, l in enumerate(lines) if l.startswith("#include"))
lines.insert(last + 1, '#include "l360_laser_color.h"')
objwep.write_text("\n".join(lines))
edit(objwep, [
    ("    if (EspEstSetSelect(EFF_CORE, 0x50, 0, &esp, 1) != 1) {\n        return;\n    }\n",
     "    if (EspEstSetSelect(EFF_CORE, 0x50, 0, &esp, 1) != 1) {\n        return;\n    }\n    l360LaserTint(esp);\n"),
])
print("laser_color: linha e ponto da mira ligados (padrao verde)")
