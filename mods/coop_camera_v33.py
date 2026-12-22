#!/usr/bin/env python3
"""V33: camera compartilhada experimental; aplicada ao tree preparado."""
from pathlib import Path
import sys
p = Path(sys.argv[1]) / "src/game/camera.cpp"
s = p.read_text()
anchor = "    CamDbg.move(cam, &Joy[1], 0);"
if s.count(anchor) != 1:
    sys.exit("coop_camera: ponto de entrada inesperado")
# Nao alterar o controlador original: deslocar somente a camera renderizada.
code = r"""
    // V33: shared framing, opt-in. Never apply to scripted/scope cameras.
    {
        extern cEm* l360Second;
        const char* opt = getenv("RE4_COOP_CAM");
        if (opt && opt[0] == '1' && l360Second && pPL &&
            StaFlagChk(pG, STA_CAMERA) && !SpfFlagChk(pG, SPF_CAMERA) &&
            !StaFlagChk(pG, STA_SCOPE_CAMERA) &&
            !StaFlagChk(pG, STA_SUB_SCRN) &&
            !DbgFlagChk(pG, DBG_DBG_CAM) && !CamCtrl.m_pExtraCamera) {
            float dx = l360Second->pos.x - pPL->pos.x;
            float dz = l360Second->pos.z - pPL->pos.z;
            float d = sqrtf(dx*dx + dz*dz);
            // Evita saltos enormes em transicoes e limita deslocamento.
            if (d < 3000.0f) {
                float scale = 0.5f;
                if (d > 900.0f) scale = 450.0f / d;
                float x = dx * scale, z = dz * scale;
                cam->param.Campos.x += x;
                cam->param.Campos.z += z;
                cam->param.Target.x += x;
                cam->param.Target.z += z;
            }
        }
    }
"""
s = s.replace('#include <string.h>', '#include "em.h"\n#include "player.h"\n#include <stdlib.h>\n#include <string.h>')
s = s.replace(anchor, anchor + code)
p.write_text(s)
print("coop_camera: enquadramento compartilhado experimental")
