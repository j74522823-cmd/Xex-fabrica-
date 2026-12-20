#!/usr/bin/env python3
"""Coop, degrau 1 (experimental): um segundo Leon aparece ao lado do primeiro.

Versao modificada do leon360 (GPL-3.0-ou-posterior), baseado no CubeEvil4 by Andiweli
(https://github.com/Andiweli/CubeEvil4-Android). Mudanca do projeto Jojo Engine; nao e o CubeEvil4 nem o
leon360 originais.

So liga com RE4_COOP=1 no leon360.env (sem isso o jogo e igual ao normal).
Uso: coop_spawn.py <WORK/prep/tree>
"""
import sys
from pathlib import Path

tree = Path(sys.argv[1])
em = tree / "src" / "game" / "em.cpp"

HEADER = r'''// Jojo Engine: coop degrau 1 (modificacao do leon360/CubeEvil4; GPL-3.0-ou-posterior)
#pragma once
#include <stdlib.h>
extern "C" void re4_log(const char* fmt, ...);
static cEm* l360Second = 0;
static cPlayer* l360Main = 0;
static int l360Wait = 0, l360On = -1;

// Chamada uma vez por quadro (cEmMgr::move). Cria o segundo Leon depois que o primeiro existe ha ~3 s.
static void l360CoopTick()
{
    if (l360On < 0) {
        const char* s = getenv("RE4_COOP");
        l360On = (s && s[0] == '1') ? 1 : 0;
        re4_log("coop: %s (RE4_COOP)", l360On ? "ligado" : "desligado");
    }
    if (!l360On) {
        return;
    }
    if (pPL != l360Main) {  // sala nova: o grupo de personagens foi refeito
        l360Main = pPL;
        l360Second = 0;
        l360Wait = 0;
    }
    if (!pPL || l360Second) {
        return;
    }
    if (++l360Wait < 90) {
        return;
    }
    cPlayer* mainPl = pPL;
    cEm* e = EmMgr.create(0);   // o construtor do jogador marca pPL = ele mesmo...
    pPL = mainPl;               // ...entao devolvemos a marca ao Leon original
    if (!e) {
        re4_log("coop: sem espaco para o segundo Leon");
        l360Wait = -100000;
        return;
    }
    l360Second = e;
    e->setPos(mainPl->pos.x + 250.0f, mainPl->pos.y, mainPl->pos.z);
    re4_log("coop: segundo Leon criado (%p), Leon principal %p", (void*) e, (void*) mainPl);
}
'''

text = em.read_text()
lines = text.split("\n")
last = max(i for i, l in enumerate(lines) if l.startswith("#include"))
lines.insert(last + 1, '#include "l360_coop.h"')
text = "\n".join(lines)

rules = [
    ("    dieCheck();\n    RouteCk();\n", "    l360CoopTick();\n    dieCheck();\n    RouteCk();\n"),
    ("        re4_quiet_shot_listen(pEm, 1);\n        pEm->move();\n",
     "        re4_quiet_shot_listen(pEm, 1);\n        if (pEm == l360Second) {\n            cPlayer* l360Sv = pPL;\n"
     "            pPL = (cPlayer*) pEm;\n            pEm->move();\n            pPL = l360Sv;\n        } else {\n"
     "            pEm->move();\n        }\n"),
]
for old, new in rules:
    if text.count(old) != 1:
        sys.exit(f"coop_spawn: trecho esperado nao achado exatamente uma vez: {old!r} ({text.count(old)})")
    text = text.replace(old, new)
em.write_text(text)
(tree / "src" / "game" / "l360_coop.h").write_text(HEADER)
print("coop_spawn: segundo Leon ligado ao laco de personagens (RE4_COOP=1)")
