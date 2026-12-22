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
#include "sce_at.h"
#include "act_btn.h"
#include "joy.h"
#include "math_sub_decl.h"
#include "pl_wep.h"
#include "item.h"
#include "puzzle.h"
#include "sscrn.h"
#include <string.h>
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
int l360ItemOwner = 0;  // 1 = o item na tela foi pego pelo controle 2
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
    // Nas telas do controle 2 o bloqueio de botoes do jogo (SPF_KEY) nao pode zerar ele.
    bool active = pad.err == 0 && (!SpfFlagChk(pG, SPF_KEY) || l360ItemOwner || l360SubOwner == 2);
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

// ---- Maleta propria do segundo Leon (copia da maleta do primeiro, criada quando ele nasce) ----
// O jogo tem um unico ItemMgr global; trocamos o conteudo dele pelo da maleta do segundo Leon enquanto
// ele age (move) e enquanto o controle 2 esta com a tela da maleta aberta.
static char l360InvBuf[sizeof(cItemMgr)] __attribute__((aligned(16)));
static int l360InvHold = 0;   // 1 = rotina de item do controle 2 em andamento: nao destrocar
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
        // Padrao: maleta unica compartilhada (estavel). RE4_COOP_INV=1 liga a maleta separada (experimental).
        l360InvOn = (v && v[0] == '1');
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
    if (l360InvReady && l360InvSwapped && !l360InvHold && !l360InvSubSwap) {
        l360InvSwap();
    }
}

// Experimento v28: nao forcar a arma da maleta inativa a acompanhar a ativa.
// O modulo de arma ainda e global; independencia completa nao garantida.
static void l360InvSyncInactive() {}

// sscrn.cpp: controle 2 abriu a maleta -> a tela usa a maleta dele.
void l360InvSubEnter()
{
    if (l360InvReady) {
        // A tela pode abrir enquanto o segundo Leon ja esta com a maleta ativa.
        // Registra a posse tambem nesse caso, sem trocar duas vezes.
        if (!l360InvSwapped) l360InvSwap();
        l360InvSubSwap = 1;
        re4_log("coop: tela da maleta usando a maleta do segundo Leon");
    }
}

// sscrn.cpp: a tela fechou (a arma ja foi recarregada com a maleta ativa) -> volta a maleta do primeiro.
void l360InvSubExit()
{
    if (l360InvSubSwap) {
        l360InvSubSwap = 0;
        l360InvSwapOut();
    }
    l360InvSyncInactive();
}

// Quando o modulo da arma e trocado (carregado sobre o mesmo endereco), os objetos da arma do segundo
// Leon passam a apontar para dados de outra arma ("MotionMoveCore(): Invalid parts 255" e crash).
// O jogo so destroi os do Leon principal (weaponRelease); aqui destruimos os do segundo.
static void l360SecondWepDrop()
{
    if (!l360Second) {
        return;
    }
    cPlayer* s2 = (cPlayer*) l360Second;
    if (!s2->Wep) {
        return;
    }
    if (s2->Wep->m_pWep) {
        ObjMgr.destroyNow((cObj*) s2->Wep->m_pWep);
        s2->Wep->m_pWep = 0;
    }
    if (s2->Wep->m_pWepHand) {
        ObjMgr.destroyNow((cObj*) s2->Wep->m_pWepHand);
        s2->Wep->m_pWepHand = 0;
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
    l360SecondWepDrop();   // antes do modulo novo ser carregado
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
    static int dp2 = -1;   // D-pad do controle 2 trocando arma: experimental, RE4_COOP_DPAD2=1
    if (dp2 < 0) {
        const char* v = getenv("RE4_COOP_DPAD2");
        dp2 = (v && v[0] == '1');
    }
    unsigned t = (unsigned) (dp2 ? (Key.trg | l360Key2.trg) : Key.trg);
    int g = (t & JOY_UP) ? 0 : (t & JOY_RIGHT) ? 1 : (t & JOY_DOWN) ? 2 : (t & JOY_LEFT) ? 3 : -1;
    if (g < 0) {
        return;
    }
    bool doSegundo = l360Second && !(Key.trg & (JOY_UP | JOY_RIGHT | JOY_DOWN | JOY_LEFT));
    if (doSegundo) l360InvSwapIn();    // controle 2 escolhe na maleta dele
    l360DpadEquip(g);
    if (doSegundo) l360InvSwapOut();
}

// RE4_GIVE=2C,2F,35 (ids em hexadecimal): coloca essas armas na maleta do Leon 1 uma vez, uns 5 s depois
// do jogo comecar, junto com municao. Armas que ja estao na maleta sao puladas.
static void l360GiveTick()
{
    static int state = 0;   // 0 = nao lido, 1 = esperando, 2 = terminou
    static u16 ids[16];
    static int n = 0, wait = 0;
    if (state == 2) {
        return;
    }
    if (state == 0) {
        const char* v = getenv("RE4_GIVE");
        while (v && *v && n < 16) {
            char* end = 0;
            unsigned long x = strtoul(v, &end, 16);
            if (end != v) {
                ids[n++] = (u16) x;
            }
            v = (end && *end) ? end + 1 : 0;
        }
        state = n ? 1 : 2;
        if (n) {
            re4_log("coop: RE4_GIVE com %d itens", n);
        }
        return;
    }
    if (!pPL || pG->pl_type == 1 || StaFlagChk(pG, STA_DIEDEMO) || SpfFlagChk(pG, SPF_SCE_AT) || ItemMgr.m_array_num <= 0 || !ItemMgr.m_pItem) {
        wait = 0;
        return;
    }
    if (++wait < 150) {
        return;
    }
    for (int i = 0; i < n; i++) {
        if (itemType(ids[i]) != 1) {
            re4_log("coop: RE4_GIVE: 0x%x nao e arma, ignorado", (unsigned) ids[i]);
            continue;
        }
        if (ItemMgr.search(ids[i])) {
            continue;
        }
        re4_log("coop: RE4_GIVE: colocando 0x%x...", (unsigned) ids[i]);
        int ok = PutInCase(ids[i], 1, (s8) SubScreenWk.board_size);   // mesmo tamanho que o jogo usa ao pegar item
        re4_log("coop: RE4_GIVE: arma 0x%x %s (maleta tamanho %d)", (unsigned) ids[i], ok ? "colocada" : "sem espaco na maleta", (int) SubScreenWk.board_size);
        u16 ammo = WeaponId2BulletId(ids[i], 0);
        if (ok && ammo != 0 && ammo != 0xFF && ammo != ids[i] && itemType(ammo) == 5) {
            int q = itemMaxNum(ammo) < 60 ? itemMaxNum(ammo) : 60;
            PutInCase(ammo, (u16) q, (s8) SubScreenWk.board_size);
        }
    }
    state = 2;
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
    l360GiveTick();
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
        l360InvEnsure();
        // Arma: o jogo recarrega o modulo da arma so para o Leon principal (maleta, continue...).
        // O segundo Leon ficaria com a tabela de movimentos do modulo antigo; entao refazemos a dele.
        static void (*l360LastFn)(cModel*) = 0;
        static int l360LastNo = -1, l360LastType = -1;
        if (WeaponInitFunc && (WeaponInitFunc != l360LastFn || pG->weapon_no != l360LastNo || pG->weapon_type != l360LastType)) {
            re4_log("coop: arma mudou (no %d tipo %d, antes %d/%d); segundo Leon refaz a tabela da arma", (int) pG->weapon_no,
                    (int) pG->weapon_type, l360LastNo, l360LastType);
            if (l360LastFn) {   // qualquer troca de arma: a tabela de movimentos do Leon 2 fica velha
                l360SecondWepDrop();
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

// Coop: o segundo Leon tambem pega itens e usa o botao de acao (portas, itens, etc.).
// Roda DEPOIS do move() dele, com pPL e Key trocados. So se o Leon 1 nao tem prompt ativo neste quadro
// (o botao de acao e um so no jogo). mainAct = STA_PL_ACTION do Leon 1, restaurado no fim.
static int l360PickWin = 0;     // quadros desde o A do controle 2 em que um item dele ainda pode abrir
void l360SecondActions(cEm* e, int mainAct)
{
    if (!ActBtn.isActive() && !SpfFlagChk(pG, SPF_SCE_AT) && !StaFlagChk(pG, STA_DIEDEMO)) {
        sceAtCheck_main(e, 1);   // areas de cena/itens contra o segundo Leon (mesmo teste que o Leon 1 faz)
        ActBtn.move();           // mostra o aviso e executa se o controle 2 apertou A
    }
    if (mainAct) {
        StaFlagOn(pG, STA_PL_ACTION);
    } else {
        StaFlagOff(pG, STA_PL_ACTION);
    }
}

// sce_at.cpp: comeco e fim da rotina que entrega um item. Se quem apertou A por ultimo foi o
// controle 2, o item vai para a maleta do segundo Leon e ele responde as telas.
void l360ItemBegin()
{
    if (!l360Second || l360PickWin <= 0) {
        return;
    }
    l360ItemOwner = 1;
    l360InvSwapIn();
    l360InvHold = l360InvSwapped;
    re4_log("coop: item do controle 2; vai para a maleta dele");
}

void l360ItemEnd()
{
    if (!l360ItemOwner) {
        return;
    }
    l360ItemOwner = 0;
    l360PickWin = 0;
    if (l360InvHold) {
        l360InvHold = 0;
        l360InvSwapOut();
        l360InvSyncInactive();
    }
}

// Chamada por PadRead (pad.cpp) uma vez por quadro, depois que o Key do controle 1 foi montado.
void l360PadHook()
{
    if (!l360Second) {
        l360SubOwner = 0;
        l360PickWin = l360ItemOwner = 0;
        if (l360InvHold) {   // sala trocada no meio de um item
            l360InvHold = 0;
            l360InvSwapOut();
        }
        return;
    }
    l360ReadPad2();
    // Quem apertou A por ultimo (0x100 = botao A do GameCube) e o dono do proximo item.
    if (Joy[0].trg & 0x100) {
        l360PickWin = 0;
    }
    if (l360Joy2.trg & 0x100) {
        l360PickWin = 150;   // ~5 s: tempo da animacao ate a tela do item abrir
    }
    if (l360PickWin > 0 && !l360ItemOwner) {
        --l360PickWin;
    }
    if (l360ItemOwner && !Key.on) {   // o controle 1 continua tendo prioridade
        Key = l360Key2;
        // A maleta le B (0x200) e Z (0x10) direto de Joy[0].
        Joy[0].on |= l360Joy2.on & 0x210;
        Joy[0].trg |= l360Joy2.trg & 0x210;
        return;
    }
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
     "            pPL = (cPlayer*) pEm;\n            int l360MainAct = StaFlagChk(pG, STA_PL_ACTION) ? 1 : 0;\n            KEY l360SavedKey = Key;\n            Key = l360Key2;\n            l360InvSwapIn();\n            pEm->move();\n            l360SecondActions(pEm, l360MainAct);\n            l360InvSwapOut();\n            l360Key2 = Key;\n            Key = l360SavedKey;\n            pPL = l360Sv;\n        } else {\n"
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
    "void l360PadHook();\nvoid l360SubClaim();\nvoid l360InvSubExit();\nvoid l360ItemBegin();\nvoid l360ItemEnd();\nextern int l360SubOwner;\n")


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
    ("            TaskSignal(0);\n            SndSubScreenExit();\n", "            l360InvSubExit();\n            TaskSignal(0);\n            SndSubScreenExit();\n"),
    ("        wk->wait_cnt = 0;\n        if (Key.trg & 0x100000) {", "        wk->wait_cnt = 0;\n        l360SubClaim();\n        if (Key.trg & 0x100000) {"),
])
print("coop_spawn: maleta/mapa podem ser abertas pelo controle 2")
for nome in ("sceAtGetItem", "sceAtGetItem_NoModel"):
    patch_file("sce_at.cpp", [(f"void {nome}(SCE_AT_ITEM* w)\n{{", f"static void l360Orig_{nome}(SCE_AT_ITEM* w)\n{{")])
    with (tree / "src" / "game" / "sce_at.cpp").open("a") as f:
        f.write(f"\nvoid {nome}(SCE_AT_ITEM* w)\n{{\n    l360ItemBegin();\n    l360Orig_{nome}(w);\n    l360ItemEnd();\n}}\n")
print("coop_spawn: item pego pelo controle 2 vai para a maleta dele")
print("coop_spawn: segundo Leon ligado ao laco de personagens (RE4_COOP=1)")
