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
#include <math.h>
#include "pad.h"
#include "joy.h"
#include "math_sub_decl.h"
#include "pl_wep.h"
#include "item.h"
#include "act_btn.h"
#include "sce_at.h"
extern "C" void re4_log(const char* fmt, ...);
cEm* l360Second = 0;   // usado tambem por pl_wep.cpp (mira)
JOY l360Joy2;          // 'Joy' do segundo controle, lido pela mira do segundo Leon
static cPlayer* l360Main = 0;
static int l360Wait = 0, l360On = -1;
static int l360Respawn = 1;

// Segundo controle: copia o mapeamento do jogo para um KEY independente.
extern u32 Key_type_tbl[2][64];
KEY l360Key2 = {};
int l360SubOwner = 0;   // 0 = controle 1 manda na maleta, 2 = controle 2
// Snapshot from the host's second GameCube pad channel.
struct L360PadSnapshot {
    unsigned int on;
    int err, stickX, stickY, substickX, substickY, triggerLeft, triggerRight;
};
extern "C" void re4_pad2_snapshot(L360PadSnapshot*);
void l360ReadPad2()
{
    L360PadSnapshot pad = {};
    re4_pad2_snapshot(&pad);
    KEY& k = l360Key2;
    k.on = 0;
    bool active = pad.err == 0 && !SpfFlagChk(pG, SPF_KEY);
    if (active) {
        // Mesma conta que PadRead (pad.cpp) faz para o controle 1: gatilhos e direcoes do analogico viram bits.
        u32 on = pad.on;
        if (pad.triggerLeft > 30) on |= JOY_L;
        if (pad.triggerRight > 30) on |= JOY_R;
        {
            float x = (float) pad.stickX, y = (float) pad.stickY;
            float ang = -atan2f(x, y);
            if (x * x + y * y > 30.0f * 30.0f) {
                if (ang < 0.0f) {
                    if (ang > -DEG(70.0f)) on |= JOY_SUP;
                    if (ang < -DEG(110.0f)) on |= JOY_SDOWN;
                    if (ang < -DEG(30.0f) && ang > -DEG(150.0f)) on |= JOY_SLEFT;
                } else {
                    if (ang < DEG(70.0f)) on |= JOY_SUP;
                    if (ang > DEG(110.0f)) on |= JOY_SDOWN;
                    if (ang > DEG(30.0f) && ang < DEG(150.0f)) on |= JOY_SRIGHT;
                }
            }
        }
        if (pad.substickX < -10) on |= JOY_SSLEFT; else if (pad.substickX > 10) on |= JOY_SSRIGHT;
        if (pad.substickY < -10) on |= JOY_SSDOWN; else if (pad.substickY > 10) on |= JOY_SSUP;
        for (int i = 0; i < 64; ++i)
            if (on & Key_type_tbl[pSys->pad_type][i])
                k.on |= ((u64)1 << i);
    }
    const int pairs[][2] = {{0,1},{2,3},{24,25},{27,26},{35,34},{32,33},{14,15},{37,36}};
    for (unsigned i = 0; i < sizeof(pairs)/sizeof(pairs[0]); ++i) {
        u64 a = (u64)1 << pairs[i][0], b = (u64)1 << pairs[i][1];
        if ((k.on & a) && (k.on & b)) k.on &= ~(a | b);
    }
    k.trg = (k.old ^ k.on) & k.on;
    k.rel = (k.old ^ k.on) & k.old;
    k.old = k.on;
    k.rep = k.rep2 = 0;
    for (int i = 0; i < 64; ++i) {
        u64 bit = (u64)1 << i;
        if (k.on & bit) {
            if ((k.trg & bit) || k.rep_timer[i] <= 0) {
                k.rep |= bit; k.rep_timer[i] = 6;
            }
            if ((k.trg & bit) || k.rep2_timer[i] <= 0) {
                k.rep2 |= bit; k.rep2_timer[i] = 3;
            }
            k.rep_timer[i] -= GetSystemVcnt();
            k.rep2_timer[i] -= GetSystemVcnt();
        } else {
            k.rep_timer[i] = 24; k.rep2_timer[i] = 18;
        }
    }
    {
        u32 jon = 0;
        if (active) {
            jon = pad.on;
            if (pad.triggerLeft > 30) jon |= JOY_L;
            if (pad.triggerRight > 30) jon |= JOY_R;
            float jx = (float) pad.stickX, jy = (float) pad.stickY;
            float jang = -atan2f(jx, jy);
            if (jx * jx + jy * jy > 30.0f * 30.0f) {
                if (jang < 0.0f) {
                    if (jang > -DEG(70.0f)) jon |= JOY_SUP;
                    if (jang < -DEG(110.0f)) jon |= JOY_SDOWN;
                    if (jang < -DEG(30.0f) && jang > -DEG(150.0f)) jon |= JOY_SLEFT;
                } else {
                    if (jang < DEG(70.0f)) jon |= JOY_SUP;
                    if (jang > DEG(110.0f)) jon |= JOY_SDOWN;
                    if (jang > DEG(30.0f) && jang < DEG(150.0f)) jon |= JOY_SRIGHT;
                }
            }
            if (pad.substickX < -10) jon |= JOY_SSLEFT; else if (pad.substickX > 10) jon |= JOY_SSRIGHT;
            if (pad.substickY < -10) jon |= JOY_SSDOWN; else if (pad.substickY > 10) jon |= JOY_SSUP;
        }
        l360Joy2.old = l360Joy2.on;
        l360Joy2.on = jon;
        l360Joy2.trg = (l360Joy2.old ^ jon) & jon;
        l360Joy2.rel = (l360Joy2.old ^ jon) & l360Joy2.old;
        l360Joy2.stickX = active ? pad.stickX : 0;
        l360Joy2.stickY = active ? pad.stickY : 0;
        l360Joy2.substickX = active ? pad.substickX : 0;
        l360Joy2.substickY = active ? pad.substickY : 0;
        l360Joy2.triggerLeft = active ? pad.triggerLeft : 0;
        l360Joy2.triggerRight = active ? pad.triggerRight : 0;
    }
    k.stickX = active ? pad.stickX : 0;
    k.stickY = active ? pad.stickY : 0;
    k.substickX = active ? pad.substickX : 0;
    k.substickY = active ? pad.substickY : 0;
    k.triggerLeft = active ? pad.triggerLeft : 0;
    k.triggerRight = active ? pad.triggerRight : 0;
    k.analogA = k.analogB = 0;
    static int l360Dbg = 0;
    if ((l360Dbg++ % 120) == 0) {
        re4_log("coop-pad: pad2 err=%d btn=%x stick=%d,%d key2.on=%x | Joy0 err=%d stick=%d,%d | Key(main) stick=%d,%d",
                pad.err, pad.on, pad.stickX, pad.stickY, (unsigned) k.on, (int) Joy[0].err, (int) Joy[0].stickX,
                (int) Joy[0].stickY, (int) Key.stickX, (int) Key.stickY);
    }
}

// Troca rapida de arma pelo D-pad (qualquer um dos dois controles).
// cima = pistola, direita = shotgun, baixo = rifle, esquerda = metralhadora/magnum.
// Equipa a proxima arma daquele tipo que esta na maleta (apertar de novo passa para a seguinte).
static int l360WepGroup(int no)
{
    if (no >= 1 && no <= 6) return 0;
    if (no == 7 || no == 8) return 1;
    if (no == 9 || no == 10) return 2;
    if (no == 11 || no == 12 || no == 15) return 3;
    return -1;
}

static void l360DpadEquip(int g)
{
    cItem* cand[32];
    int n = 0, cur = -1;
    for (int i = 0; i < ItemMgr.m_array_num && n < 32; i++) {
        cItem* it = ItemMgr.at(i);
        if (!it || !(it->flags & 1) || it->num == 0 || itemType(it->id) != 1) {
            continue;
        }
        int no = WeaponId2WeaponNo(it->id);
        if (no == 0xFF || l360WepGroup(no) != g) {
            continue;
        }
        if (it == ItemMgr.weapon()) {
            cur = n;
        }
        cand[n++] = it;
    }
    if (n == 0) {
        re4_log("coop: D-pad %d: nenhuma arma desse tipo na maleta", g);
        return;
    }
    cItem* pick = cand[(cur + 1) % n];
    if (pick == ItemMgr.weapon()) {
        return;
    }
    if (!ItemMgr.arm(pick)) {
        re4_log("coop: D-pad %d: arm() recusou a arma 0x%x", g, (unsigned) pick->id);
        return;
    }
    int no = WeaponId2WeaponNo(ItemMgr.weaponId());
    int type = WeaponId2WeaponType(ItemMgr.weaponId());
    re4_log("coop: D-pad %d: equipando arma id 0x%x (no %d tipo %d)", g, (unsigned) pick->id, no, type);
    pPL->weaponRelease();
    pPL->weaponLoad(no, type);
    pG->bullet_type = pick->getBulletType();
    pPL->weaponInit();
}

static void l360DpadTick()
{
    if (!pPL || pG->pl_type == 1 || StaFlagChk(pG, STA_DIEDEMO) || SpfFlagChk(pG, SPF_SCE_AT) || ActBtn.isActive()) {
        return;
    }
    unsigned t = (unsigned) (Key.trg | l360Key2.trg);
    if (t & JOY_UP) l360DpadEquip(0);
    else if (t & JOY_RIGHT) l360DpadEquip(1);
    else if (t & JOY_DOWN) l360DpadEquip(2);
    else if (t & JOY_LEFT) l360DpadEquip(3);
}

// Chamada uma vez por quadro (cEmMgr::move). Cria o segundo Leon depois que o primeiro existe ha ~3 s.
static void l360CoopTick()
{
    if (l360On < 0) {
        const char* s = getenv("RE4_COOP");
        l360On = (s && s[0] == '1') ? 1 : 0;
        const char* r = getenv("RE4_COOP_RESPAWN");
        l360Respawn = !(r && r[0] == '0');
        re4_log("coop: %s (RE4_COOP)", l360On ? "ligado" : "desligado");
    }
    if (!l360On) {
        return;
    }
    l360DpadTick();
    if (pPL != l360Main) {  // sala nova: o grupo de personagens foi refeito
        l360Main = pPL;
        l360Second = 0;
        l360Wait = 0;
    }
    if (pPL && l360Second && !l360Second->isAlive()) {  // o segundo Leon morreu ou foi removido
        re4_log("coop: segundo Leon morreu/sumiu (principal em %d,%d); respawn %s", (int) pPL->pos.x, (int) pPL->pos.z,
                l360Respawn ? "em ~5 s" : "desligado (modo realista)");
        l360Second = 0;
        l360Wait = l360Respawn ? 90 - 150 : -1000000;
    }
    if (pPL && l360Second) {
        // Arma: o jogo recarrega o modulo da arma so para o Leon principal (maleta, continue...).
        // O segundo Leon ficaria com a tabela de movimentos do modulo antigo; entao refazemos a dele.
        static void (*l360LastFn)(cModel*) = 0;
        static int l360LastNo = -1, l360LastType = -1;
        if (WeaponInitFunc && (WeaponInitFunc != l360LastFn || pG->weapon_no != l360LastNo || pG->weapon_type != l360LastType)) {
            re4_log("coop: arma mudou (no %d tipo %d, antes %d/%d); segundo Leon refaz a tabela da arma", (int) pG->weapon_no,
                    (int) pG->weapon_type, l360LastNo, l360LastType);
            if (l360LastFn && WeaponInitFunc != l360LastFn) {
                ((cPlayer*) l360Second)->weaponInit();
                re4_log("coop: weaponInit do segundo Leon ok");
            }
            l360LastFn = WeaponInitFunc;
            l360LastNo = pG->weapon_no;
            l360LastType = pG->weapon_type;
        }
    }
    if (!pPL || l360Second) {
        return;
    }
    {
        static int l360PosDbg = 0;
        if (l360Second && (l360PosDbg++ % 120) == 0) {
            re4_log("coop-pos: main %d,%d  second %d,%d", (int) l360Main->pos.x, (int) l360Main->pos.z,
                    (int) l360Second->pos.x, (int) l360Second->pos.z);
        }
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

// Chamada por PadRead (pad.cpp) uma vez por quadro, depois que o Key do controle 1 foi montado.
void l360PadHook()
{
    if (!l360Second) {
        l360SubOwner = 0;
        return;
    }
    l360ReadPad2();
    if (l360SubOwner == 2) {
        Key = l360Key2;   // maleta aberta pelo controle 2: ele navega
    }
}

// Chamada por SubScreenCall (sscrn.cpp) quando a maleta/mapa pode abrir: se o controle 2 apertou Y/mapa e o 1 nao,
// emprestamos o botao ao Key global neste quadro e o controle 2 vira dono da tela.
void l360SubClaim()
{
    if (!l360Second || (Key.trg & 0x300000)) {
        return;
    }
    if (l360Key2.trg & 0x300000) {
        Key.trg |= (l360Key2.trg & 0x300000);
        l360SubOwner = 2;
        re4_log("coop: controle 2 abriu a maleta/mapa");
    }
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
     "            pPL = (cPlayer*) pEm;\n            KEY l360SavedKey = Key;\n            Key = l360Key2;\n            pEm->move();\n            l360Key2 = Key;\n            Key = l360SavedKey;\n            pPL = l360Sv;\n        } else {\n"
     "            pEm->move();\n        }\n"),
]
for old, new in rules:
    if text.count(old) != 1:
        sys.exit(f"coop_spawn: trecho esperado nao achado exatamente uma vez: {old!r} ({text.count(old)})")
    text = text.replace(old, new)
em.write_text(text)
(tree / "src" / "game" / "l360_coop.h").write_text(HEADER)

JOY2 = r'''// Jojo Engine: mira do segundo Leon (modificacao do leon360/CubeEvil4; GPL-3.0-ou-posterior)
#pragma once
#include "joy.h"
extern cEm* l360Second;
extern JOY l360Joy2;
static inline JOY* l360AimJoy()
{
    return (l360Second && (cEm*) pPL == l360Second) ? &l360Joy2 : &Joy[0];
}
'''
(tree / "src" / "game" / "l360_joy2.h").write_text(JOY2)
wep = tree / "src" / "game" / "pl_wep.cpp"
wt = wep.read_text()
wl = wt.split("\n")
last = max(i for i, l in enumerate(wl) if l.startswith("#include"))
wl.insert(last + 1, '#include "l360_joy2.h"')
wt = "\n".join(wl)
start = wt.index("void PlWepLockCtrl(cModel* plm)")
end = wt.index("\n}\n", start)
body = wt[start:end].replace("Joy[0]", "(*l360AimJoy())")
wt = wt[:start] + body + wt[end:]
lm = "    if (Joy[0].on & 0xF0000) {\n        m_LockTime = 0;"
if wt.count(lm) != 1:
    sys.exit("coop_spawn: lockMove nao achado")
wt = wt.replace(lm, "    if ((*l360AimJoy()).on & 0xF0000) {\n        m_LockTime = 0;")
wep.write_text(wt)
print("coop_spawn: mira do segundo Leon le o segundo controle")

(tree / "src" / "game" / "l360_decl.h").write_text(
    "// Jojo Engine (GPL-3.0-ou-posterior; modificacao do leon360/CubeEvil4)\n#pragma once\n"
    "void l360PadHook();\nvoid l360SubClaim();\nextern int l360SubOwner;\n")


def patch_file(name, rules):
    path = tree / "src" / "game" / name
    t = path.read_text()
    ls = t.split("\n")
    last = max(i for i, l in enumerate(ls) if l.startswith("#include"))
    ls.insert(last + 1, '#include "l360_decl.h"')
    t = "\n".join(ls)
    for old, new in rules:
        if t.count(old) != 1:
            sys.exit(f"coop_spawn: {name}: trecho nao achado exatamente uma vez: {old!r} ({t.count(old)})")
        t = t.replace(old, new)
    path.write_text(t)


patch_file("pad.cpp", [("    Pad_test();\n", "    l360PadHook();\n    Pad_test();\n")])
patch_file("sscrn.cpp", [
    ("    if (pPL->subScrCheck() == 1) {\n        wk->wait_cnt--;",
     "    l360SubOwner = 0;\n    if (pPL->subScrCheck() == 1) {\n        wk->wait_cnt--;"),
    ("        wk->wait_cnt = 0;\n        if (Key.trg & 0x100000) {", "        wk->wait_cnt = 0;\n        l360SubClaim();\n        if (Key.trg & 0x100000) {"),
])
print("coop_spawn: maleta/mapa podem ser abertas pelo controle 2")
print("coop_spawn: segundo Leon ligado ao laco de personagens (RE4_COOP=1)")
