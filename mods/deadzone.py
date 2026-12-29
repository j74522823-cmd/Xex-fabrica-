#!/usr/bin/env python3
"""Zona morta maior nos dois controles. Rodar depois de pad2.py.

RE4_DEADZONE=0..60 no leon360.env (padrao 25; analogico vai ate ~100 na esquerda e ~90 na direita).
Uso: deadzone.py <pasta do leon360>
"""
import sys
from pathlib import Path

host = Path(sys.argv[1]) / "console/xsdk/main.cpp"
s = host.read_text()
anchor = "        re4_pad_live_second(secondConnected ? &pad2 : nullptr);\n"
if s.count(anchor) != 1:
    sys.exit("deadzone: ponto de entrada nao achado")
code = """        {
            const char* v = getenv("RE4_DEADZONE");
            int dz = v ? atoi(v) : 25;
            dz = dz < 0 ? 0 : dz > 60 ? 60 : dz;
            auto cut = [dz](auto& x, auto& y) {
                if ((int) x * x + (int) y * y < dz * dz) { x = 0; y = 0; }
            };
            cut(pad.stickX, pad.stickY);
            cut(pad.substickX, pad.substickY);
            cut(pad2.stickX, pad2.stickY);
            cut(pad2.substickX, pad2.substickY);
        }
"""
s = s.replace(anchor, code + anchor)
if "#include <stdlib.h>" not in s:
    s = "#include <stdlib.h>\n" + s
host.write_text(s)
print("deadzone: zona morta aplicada aos dois controles")
