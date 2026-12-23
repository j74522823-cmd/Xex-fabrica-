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
#include <string.h>
#include "pl_wep.h"
#include "item.h"
#include "read.h"
#include "obj.h"
#include <string.h>
#include <stdint.h>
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
    if (pad.err == 0) {
        // Mesma "zona morta" do controle 1: o jogo passa o controle 1 por PADClamp (zona morta 15, limite 72/59,
        // octogono, gatilhos 30..180). O controle 2 vem cru do host, entao passamos por ele tambem.
        PADStatus st[4];
        memset(st, 0, sizeof(st));
        for (int i = 1; i < 4; ++i) st[i].err = PAD_ERR_NO_CONTROLLER;
        st[0].err = PAD_ERR_NONE;
        st[0].stickX = (s8) pad.stickX;
        st[0].stickY = (s8) pad.stickY;
        st[0].substickX = (s8) pad.substickX;
        st[0].substickY = (s8) pad.substickY;
        st[0].triggerLeft = (u8) pad.triggerLeft;
        st[0].triggerRight = (u8) pad.triggerRight;
        PADClamp(st);
        pad.stickX = st[0].stickX;
        pad.stickY = st[0].stickY;
        pad.substickX = st[0].substickX;
        pad.substickY = st[0].substickY;
        pad.triggerLeft = st[0].triggerLeft;
        pad.triggerRight = st[0].triggerRight;
    }
    KEY& k = l360Key2;
    k.on = 0;
    bool active = pad.err == 0 && !SpfFlagChk(pG, SPF_KEY);
    if (active) {
        // Mesma conta que PadRead (pad.cpp) faz para o controle 1: gatilhos e direcoes do analogico viram bits.
        u32 on = pad.on;
        if (pad.triggerLeft > 0) on |= JOY_L;
        if (pad.triggerRight > 0) on |= JOY_R;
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
            if (pad.triggerLeft > 0) jon |= JOY_L;
            if (pad.triggerRight > 0) jon |= JOY_R;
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

// ---- Segundo modulo de arma: cada Leon pode ter a sua propria arma na mao (experimento) ----
// O jogo mantem UM modulo de arma ligado: o buffer (WEP_DATA_ADDR), o registro WepReadModule, os ponteiros que o
// modulo registra (WeaponInitFunc, WeaponMoveFunc, ObjInitFunc) e pG->pWep. O segundo Leon ganha uma "foto" propria
// de tudo isso, com buffer proprio, e trocamos as fotos enquanto ele age. So vira "proprio" depois que o controle 2
// troca de arma na maleta; antes disso ele segue a arma do primeiro como antes.
extern MODULE_DAT WepReadModule;
extern u8 oldWepId;
extern void* l360WepBuf;                    // read.cpp: onde ReadWepData escreve (0 = enderezo normal)
extern void (*WeaponMoveFunc)(cPlayer*);
extern void (*ObjInitFunc[0x40])(cObj*);
void ReleaseWepData();

struct L360WepState {
    char mod[sizeof(MODULE_DAT)];
    u8 oldId, noOld, no, type, lv, lp, ls, lr, lb;
    PlArc* pWep;
    void (*initFn)(cModel*);
    void (*moveFn)(cPlayer*);
    void (*objInit[0x40])(cObj*);
    void* buf;
};
static L360WepState l360S2;
static void* l360WepOwnBuf = 0;
static int l360WepOn = -1, l360WepSwapped = 0, l360Own = 0;

static void l360WepGet(L360WepState* s)
{
    memcpy(s->mod, (void*) &WepReadModule, sizeof(MODULE_DAT));
    s->oldId = oldWepId;
    s->noOld = pG->weapon_no_old;
    s->no = pG->weapon_no;
    s->type = pG->weapon_type;
    s->lv = pG->bullet_type;
    s->lp = pG->weapon_lv_power;
    s->ls = pG->weapon_lv_speed;
    s->lr = pG->weapon_lv_reload;
    s->lb = pG->weapon_lv_blt;
    s->pWep = pG->pWep;
    s->initFn = WeaponInitFunc;
    s->moveFn = WeaponMoveFunc;
    memcpy(s->objInit, (void*) ObjInitFunc, sizeof(s->objInit));
    s->buf = l360WepBuf;
}

static void l360WepPut(const L360WepState* s)
{
    memcpy((void*) &WepReadModule, s->mod, sizeof(MODULE_DAT));
    oldWepId = s->oldId;
    pG->weapon_no_old = s->noOld;
    pG->weapon_no = s->no;
    pG->weapon_type = s->type;
    pG->bullet_type = s->lv;
    pG->weapon_lv_power = s->lp;
    pG->weapon_lv_speed = s->ls;
    pG->weapon_lv_reload = s->lr;
    pG->weapon_lv_blt = s->lb;
    pG->pWep = s->pWep;
    WeaponInitFunc = s->initFn;
    WeaponMoveFunc = s->moveFn;
    memcpy((void*) ObjInitFunc, s->objInit, sizeof(s->objInit));
    l360WepBuf = s->buf;
}

static void l360WepSwap()
{
    L360WepState cur;
    l360WepGet(&cur);
    l360WepPut(&l360S2);
    l360S2 = cur;
    l360WepSwapped ^= 1;
}

static int l360WepEnabled()
{
    if (l360WepOn < 0) {
        const char* v = getenv("RE4_COOP_2ARMAS");
        l360WepOn = !(v && v[0] == '0');
        if (l360WepOn) {
            char* raw = (char*) malloc(0x70000 + 64);
            if (!raw) {
                re4_log("coop: sem memoria para o segundo modulo de arma");
                l360WepOn = 0;
            } else {
                l360WepOwnBuf = (void*) (((uintptr_t) raw + 31) & ~(uintptr_t) 31);
                re4_log("coop: segundo modulo de arma reservado (%p)", l360WepOwnBuf);
            }
        }
    }
    return l360WepOn;
}

// Libera o modulo proprio do segundo Leon (ele morreu / sala nova).
static void l360WepReset()
{
    if (!l360Own) {
        return;
    }
    if (!l360WepSwapped) {
        l360WepSwap();
        ReleaseWepData();
        l360WepSwap();
    }
    l360Own = 0;
    re4_log("coop: modulo de arma proprio do segundo Leon liberado");
}

// O controle 2 abriu a maleta: a tela passa a usar o estado de arma do segundo Leon.
static void l360WepEnter()
{
    if (!l360WepEnabled() || l360WepSwapped) {
        return;
    }
    if (!l360Own) {
        // ainda segue a arma do primeiro: comeca de uma copia do estado atual, mas com registro/buffer vazios
        // para que uma troca de arma carregue o modulo no buffer proprio sem descarregar o do primeiro.
        l360WepGet(&l360S2);
        memset(l360S2.mod, 0, sizeof(l360S2.mod));
        l360S2.oldId = 0xFF;
        l360S2.noOld = 0xFF;
        l360S2.buf = l360WepOwnBuf;
    }
    l360WepSwap();
    re4_log("coop: tela da maleta com o estado de arma do segundo Leon (proprio=%d)", l360Own);
}

static void l360WepIn()
{
    if (l360Own && !l360WepSwapped) {
        l360WepSwap();
    }
}

static void l360WepOut()
{
    if (l360Own && l360WepSwapped) {
        l360WepSwap();
    }
}

static void l360WepLeave()
{
    if (l360WepSwapped) {
        l360WepSwap();
    }
}

// ---- Maleta propria do segundo Leon (copia da maleta do primeiro, criada quando ele nasce) ----
// O jogo tem um unico ItemMgr global; trocamos o conteudo dele pelo da maleta do segundo Leon enquanto
// ele age (move) e enquanto o controle 2 esta com a tela da maleta aberta.
static char l360InvBuf[sizeof(cItemMgr)] __attribute__((aligned(16)));
static int l360InvReady = 0, l360InvSwapped = 0, l360InvSubSwap = 0, l360InvOn = -1;

static void l360InvSwap()
{
    char tmp[sizeof(cItemMgr)] __attribute__((aligned(16)));
    memcpy(tmp, &ItemMgr, sizeof(cItemMgr));
    memcpy((void*) &ItemMgr, l360InvBuf, sizeof(cItemMgr));
    memcpy(l360InvBuf, tmp, sizeof(cItemMgr));
    l360InvSwapped ^= 1;
}

static void l360InvEnsure()
{
    if (l360InvOn < 0) {
        const char* v = getenv("RE4_COOP_INV");
        l360InvOn = !(v && v[0] == '0');
    }
    if (!l360InvOn || l360InvReady || l360InvSwapped || ItemMgr.m_array_num <= 0 || !ItemMgr.m_pItem) {
        return;
    }
    int n = ItemMgr.m_array_num;
    int idx = ItemMgr.searchAt(ItemMgr.weapon());
    cItem* arr = (cItem*) malloc(n * sizeof(cItem));
    if (!arr) {
        re4_log("coop: sem memoria para a maleta do segundo Leon");
        l360InvOn = 0;
        return;
    }
    memcpy(arr, ItemMgr.m_pItem, n * sizeof(cItem));
    memcpy(l360InvBuf, (void*) &ItemMgr, sizeof(cItemMgr));
    cItemMgr* c = (cItemMgr*) l360InvBuf;
    c->m_pItem = arr;
    c->m_pNew = 0;
    l360InvReady = 1;
    l360InvSwap();  // maleta do segundo Leon ativa
    ItemMgr.arm(idx >= 0 ? ItemMgr.at(idx) : 0);
    l360InvSwap();
    re4_log("coop: maleta propria do segundo Leon criada (%d espacos, arma no indice %d)", n, idx);
}

static void l360InvSwapIn()
{
    if (l360InvReady && !l360InvSwapped) {
        l360InvSwap();
    }
}

static void l360InvSwapOut()
{
    if (l360InvReady && l360InvSwapped) {
        l360InvSwap();
    }
}

// A arma na mao e uma so para os dois (um modulo carregado). A maleta que nao esta ativa passa a ter
// armada a arma igual a carregada; se nao tiver, fica de maos vazias.
static void l360InvSyncInactive()
{
    if (!l360InvReady || l360InvSwapped) {
        return;
    }
    u8 lp = pG->weapon_lv_power, ls = pG->weapon_lv_speed, lr = pG->weapon_lv_reload, lb = pG->weapon_lv_blt;
    l360InvSwap();
    cItem* pick = 0;
    for (int i = 0; i < ItemMgr.m_array_num; i++) {
        cItem* it = ItemMgr.at(i);
        if (!it || !(it->flags & 1) || it->num == 0 || itemType(it->id) != 1) {
            continue;
        }
        if (WeaponId2WeaponNo(it->id) == pG->weapon_no && WeaponId2WeaponType(it->id) == pG->weapon_type) {
            pick = it;
            break;
        }
    }
    if (ItemMgr.weapon() != pick) {
        ItemMgr.arm(pick);
        re4_log("coop: maleta inativa acompanhou a arma (%s)", pick ? "achou igual" : "maos vazias");
    }
    l360InvSwap();
    pG->weapon_lv_power = lp;
    pG->weapon_lv_speed = ls;
    pG->weapon_lv_reload = lr;
    pG->weapon_lv_blt = lb;
}

// sscrn.cpp: controle 2 abriu a maleta -> a tela usa a maleta dele.
void l360InvSubEnter()
{
    if (l360InvReady && !l360InvSwapped) {
        l360InvSwap();
        l360InvSubSwap = 1;
        re4_log("coop: tela da maleta usando a maleta do segundo Leon");
        l360WepEnter();
    }
}

// sscrn.cpp: a tela fechou (a arma ja foi recarregada com a maleta ativa) -> volta a maleta do primeiro.
void l360InvSubExit()
{
    if (l360InvSubSwap) {
        l360InvSubSwap = 0;
        l360WepLeave();
        l360InvSwapOut();
    }
    if (!l360Own) {
        l360InvSyncInactive();
    }
}

// sscrn.cpp (SubScreenExit): quem recebe a recarga da arma. Maleta aberta pelo controle 2 = segundo Leon.
cPlayer* l360WepTarget()
{
    if (l360InvSubSwap && l360WepSwapped && l360Second) {
        return (cPlayer*) l360Second;
    }
    return pPL;
}

void l360WepAfterReload()
{
    if (l360InvSubSwap && l360WepSwapped) {
        l360Own = 1;
        re4_log("coop: segundo Leon agora tem arma propria (no %d tipo %d)", (int) pG->weapon_no, (int) pG->weapon_type);
    }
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
    if (pPL != l360Main) {  // sala nova: o grupo de personagens foi refeito
        l360Main = pPL;
        l360WepReset();
        l360Second = 0;
        l360Wait = 0;
    }
    if (pPL && l360Second && !l360Second->isAlive()) {  // o segundo Leon morreu ou foi removido
        re4_log("coop: segundo Leon morreu/sumiu (principal em %d,%d); respawn %s", (int) pPL->pos.x, (int) pPL->pos.z,
                l360Respawn ? "em ~5 s" : "desligado (modo realista)");
        l360WepReset();
        l360Second = 0;
        l360Wait = l360Respawn ? 90 - 150 : -1000000;
    }
    if (pPL && l360Second) {
        // Arma: o jogo recarrega o modulo da arma so para o Leon principal (maleta, continue...).
        // O segundo Leon ficaria com a tabela de movimentos do modulo antigo; entao refazemos a dele.
        l360InvEnsure();
        static void (*l360LastFn)(cModel*) = 0;
        static int l360LastNo = -1, l360LastType = -1;
        if (!l360Own && WeaponInitFunc && (WeaponInitFunc != l360LastFn || pG->weapon_no != l360LastNo || pG->weapon_type != l360LastType)) {
            re4_log("coop: arma mudou (no %d tipo %d, antes %d/%d); segundo Leon refaz a tabela da arma", (int) pG->weapon_no,
                    (int) pG->weapon_type, l360LastNo, l360LastType);
            if (l360LastFn && WeaponInitFunc != l360LastFn) {
                ((cPlayer*) l360Second)->weaponInit();
                re4_log("coop: weaponInit do segundo Leon ok");
            }
            l360LastFn = WeaponInitFunc;
            l360InvSyncInactive();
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
        l360InvSubEnter();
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
     "            pPL = (cPlayer*) pEm;\n            KEY l360SavedKey = Key;\nKey = l360Key2;\n            l360InvSwapIn();\n            l360WepIn();\n            pEm->move();\n            l360WepOut();\n            l360InvSwapOut();\n            l360Key2 = Key;\n            Key = l360SavedKey;\n            pPL = l360Sv;\n        } else {\n"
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
    "void l360PadHook();\nvoid l360SubClaim();\nvoid l360InvSubExit();\nclass cPlayer* l360WepTarget();\nvoid l360WepAfterReload();\nextern int l360SubOwner;\n")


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
    ("                pl = pPL;\n                SndBlkStop(2);\n", "                pl = l360WepTarget();\n                SndBlkStop(2);\n"),
    ("                pl->weaponInit();\n                wk->scope_flag = 0;\n", "                pl->weaponInit();\n                l360WepAfterReload();\n                wk->scope_flag = 0;\n"),
    ("            TaskSignal(0);\n            SndSubScreenExit();\n", "            l360InvSubExit();\n            TaskSignal(0);\n            SndSubScreenExit();\n"),
])
print("coop_spawn: maleta/mapa podem ser abertas pelo controle 2")
patch_file("read.cpp", [
    ("u8 oldWepId;\n", "u8 oldWepId;\nvoid* l360WepBuf = 0;\n"),
    ("        data = (u8*) WEP_DATA_ADDR;\n", "        data = (u8*) (l360WepBuf ? l360WepBuf : WEP_DATA_ADDR);\n"),
])
print("coop_spawn: segundo Leon ligado ao laco de personagens (RE4_COOP=1)")
