#include "render.hpp"

#include <algorithm>
#include <cmath>

namespace bic {

namespace {
const char* const kDir[5] = {"Down", "Left", "Right", "Up", "Down"};
const char* const kFruit[13] = {"", "", "", "Bananas", "Lemon", "Orange", "Grapes", "Watermelon", "Kiwi", "Strawberry", "Pear", "Pineapple", "Cherries"};

struct Item { int key, ord; Quad q; };

struct Ctx {
    const Atlas& atlas; const World& w; std::vector<Item>& items; std::vector<Quad>& floor;
    float camX, camY;
};

const Frame* pick(const Anim* a, int idx, bool loop) {
    if (!a || a->f.empty()) return nullptr;
    int n = (int)a->f.size();
    if (idx < 0) idx = 0;
    return &a->f[loop ? idx % n : std::min(idx, n - 1)];
}

// Desenha o quadro com (px,py) = canto superior esquerdo da célula, em coordenadas do mundo.
bool makeQuad(const Ctx& c, const Frame* f, float px, float py, float alpha, Quad& q) {
    if (!f) return false;
    float x0 = px - f->ox - c.camX, y0 = py - f->oy - c.camY;
    if (x0 > SCREEN_W || y0 > SCREEN_H || x0 + f->w < 0 || y0 + f->h < 0) return false;
    const Atlas::Page& pg = c.atlas.pages[f->page];
    q.x0 = x0; q.y0 = y0; q.x1 = x0 + f->w; q.y1 = y0 + f->h;
    q.u0 = (float)f->x / pg.w; q.v0 = (float)f->y / pg.h; q.u1 = (float)(f->x + f->w) / pg.w; q.v1 = (float)(f->y + f->h) / pg.h;
    q.r = q.g = q.b = 1; q.a = alpha; q.page = f->page;
    return true;
}
void addItem(Ctx& c, const std::string& cls, const std::string& anim, int idx, bool loop, float px, float py, int key, int ord, float alpha = 1.f) {
    Quad q;
    if (makeQuad(c, pick(c.atlas.find(cls, anim), idx, loop), px, py, alpha, q)) c.items.push_back({key, ord, q});
}
void addFloor(Ctx& c, const std::string& cls, const std::string& anim, int idx, bool loop, float px, float py) {
    Quad q;
    if (makeQuad(c, pick(c.atlas.find(cls, anim), idx, loop), px, py, 1.f, q)) c.floor.push_back(q);
}
}  // namespace

void buildScene(const World& w, const Atlas& atlas, DrawList& out) {
    out.clear();
    std::vector<Item> items; std::vector<Quad> floor;
    items.reserve(1024); floor.reserve(1024);
    Ctx c{atlas, w, items, floor, w.cameraX, w.cameraY};
    const float T = TILE_SIZE;
    static const Frame snowFloor{7, 0, 0, TILE_SIZE, TILE_SIZE, 0, 0};

    // ---- tiles
    int x0 = std::max(0, (int)(c.camX / T) - 1), x1 = std::min(w.w, (int)((c.camX + SCREEN_W) / T) + 2);
    int y0 = std::max(0, (int)(c.camY / T) - 1), y1 = std::min(w.h, (int)((c.camY + SCREEN_H) / T) + 4);
    for (int y = y0; y < y1; y++)
        for (int x = x0; x < x1; x++) {
            int id = w.tileId[y * w.w + x];
            if (id < FIRST_TILE_TYPE) continue;
            int k = id - FIRST_TILE_TYPE;
            if (k >= kTileNameCount) continue;
            const TileInfo& ti = kTileInfo[k];
            if (ti.free) {
                // LandTile é transparente no atlas original: agora recebe neve
                // própria; os demais elementos livres continuam usando seus sprites.
                if (id == FIRST_TILE_TYPE + 1) {
                    Quad q;
                    if (makeQuad(c, &snowFloor, x * T, y * T, 1.f, q)) c.floor.push_back(q);
                } else addFloor(c, kTileNames[k], "_", 0, false, x * T, y * T);
            } else addItem(c, kTileNames[k], "_", 0, false, x * T, y * T, (y + ti.fh - 1) * TILE_SIZE, 0);
        }
    // ---- objetos de chão
    for (const Obj& o : w.objs) {
        float px = o.x * T, py = o.y * T;
        if (o.type >= ITEM_ARROW_LEFT && o.type <= ITEM_ARROW_DOWN) {
            static const char* const nm[4] = {"ArrowTileLeft", "ArrowTileRight", "ArrowTileUp", "ArrowTileDown"};
            addFloor(c, nm[o.type - ITEM_ARROW_LEFT], "_", w.frameNumber, true, px, py);
        } else if (o.type == ITEM_FLAMEPAD) addFloor(c, "FlamePad", "_", w.frameNumber, true, px, py);
        else if (o.type == ITEM_CAMPFIRE) {
            addFloor(c, "CampfireBack", "_", 0, false, px, py);
            const char* an = o.state == CAMP_LIT ? "Lit" : o.state == CAMP_UNLIT ? "Unlit" : "Lighting";
            addItem(c, "Campfire", an, o.state == CAMP_LIT ? w.frameNumber : o.timer, o.state == CAMP_LIT, px, py, o.y * TILE_SIZE, 1);
        }
    }
    // ---- gelo
    for (const Ice& ic : w.ices) {
        const char* an = "Static"; int idx = ic.timer; bool loop = false;
        switch (ic.state) {
            case ICE_ADD: an = "Add"; break;
            case ICE_BREAK: an = "Break"; break;
            case ICE_QUICKBREAK: an = "QuickBreak"; break;
            case ICE_MELT: an = "Melt"; break;
            default: an = "Static"; idx = 0; break;
        }
        bool fruitInside = false;
        for (const Fruit& f : w.fruits) if (f.visible && !f.collected && f.tx == ic.x && f.ty == ic.y) fruitInside = true;
        if (fruitInside && ic.state == ICE_STATIC) an = "ItemInside";
        addItem(c, "IceTile", an, idx, loop, ic.x * T, ic.y * T, ic.y * TILE_SIZE, 2);
    }
    // ---- indicação visual de frutas presas no gelo
    // A fruta aparece como uma silhueta azulada e translúcida sobre o bloco.
    // Isso é somente desenho: não altera colisão, movimento, gelo ou dificuldade.
    for (const Fruit& f : w.fruits) {
        if (!f.visible || f.collected || f.appearing || f.tpState != 0 || w.iceAt(f.tx, f.ty) < 0) continue;
        const std::string cls = std::string("Collectible") + kFruit[f.itemType];
        Quad q;
        if (makeQuad(c, pick(c.atlas.find(cls, "Normal"), f.animFrame, true), f.tx * T, f.ty * T, 0.62f, q)) {
            q.r = 0.72f; q.g = 0.90f; q.b = 1.0f;
            items.push_back({f.ty * TILE_SIZE + 1, 3, q});
        }
    }

    // ---- frutas
    for (const Fruit& f : w.fruits) {
        if (!f.visible || w.iceAt(f.tx, f.ty) >= 0) continue;
        std::string cls = std::string("Collectible") + kFruit[f.itemType];
        const char* an = "Normal"; int idx = f.animFrame;
        if (f.collected) { an = "Collect"; idx = f.collectTimer; }
        else if (f.appearing) { an = "Appear"; idx = f.appearTimer; }
        else if (f.itemType == ITEM_CHERRIES && f.tpState == 1) { an = "TeleportOut"; idx = f.tpTimer; }
        else if (f.itemType == ITEM_CHERRIES && f.tpState == 2) { an = "TeleportIn"; idx = f.tpTimer; }
        if (!f.collected && !f.appearing && f.tpState == 0) addItem(c, cls, "Shadow", 0, false, f.x, f.y, (int)f.y, 3);
        addItem(c, cls, an, idx, !f.collected && !f.appearing && an[0] == 'N', f.x, f.y, (int)f.y + 1, 3);
    }
    // ---- inimigos
    for (const Enemy& e : w.enemies) {
        const char* d = kDir[e.lastDir ? e.lastDir : DIR_DOWN];
        std::string cls, an; int idx = e.animFrame;
        switch (e.itemType) {
            case ITEM_SIMPLE1: case ITEM_SIMPLE2: case ITEM_SIMPLE3: case ITEM_SIMPLE4:
                cls = "SimpleEnemy" + std::to_string(e.itemType - ITEM_SIMPLE1 + 1); an = std::string(d) + "Walk"; break;
            case ITEM_BREAKER_BLUE: case ITEM_BREAKER_GREEN: case ITEM_BREAKER_YELLOW: {
                static const char* const nm[3] = {"BlueBreakerEnemy", "GreenBreakerEnemy", "YellowBreakerEnemy"};
                cls = nm[e.itemType - ITEM_BREAKER_BLUE];
                if (e.breaking) { an = std::string(d) + "Break"; idx = e.breakFrame; } else an = std::string(d) + "Walk";
                break;
            }
            case ITEM_FLYING: cls = "FlyingEnemy"; if (e.flying) { an = std::string(d) + "Fly"; idx = e.jumpFrame; } else an = std::string(d) + "Walk"; break;
            case ITEM_LOG_ENEMY:
                cls = "LogEnemy";
                if (e.rolling) an = std::string(d) + "Roll";
                else if (e.trans > 0) { an = std::string(d) + (e.transStart ? "StartRoll" : "EndRoll"); idx = 18 - e.trans; }
                else an = std::string(d) + "Walk";
                break;
            case ITEM_TOWER:
                cls = "TowerEnemy";
                if (e.tpState == 1) { an = "TeleportOut"; idx = e.tpTimer; } else if (e.tpState == 2) { an = "TeleportIn"; idx = e.tpTimer; } else an = std::string(d) + "Walk";
                break;
            default: {   // Chaser
                cls = "ChaserEnemy";
                if (e.chState == 1) { an = std::string("Retract1") + d; idx = e.chTimer; }
                else if (e.chState == 3) { an = std::string("Popup1") + d; idx = e.chTimer; }
                else an = std::string(e.chState == 2 ? "Walk1" : "Walk0") + d;
                break;
            }
        }
        addItem(c, cls, an, idx, true, e.x, e.y, (int)e.y + 1, 4);
    }
    // ---- jogadores
    for (int i = 0; i < 2; i++) {
        const Player& p = w.players[i];
        if (!p.present) continue;
        static const char* const playerClasses[10] = {
            "PlayerVanilla", "PlayerStrawberry", "PlayerChocolate", "PlayerVanilla",
            "PlayerVanilla", "PlayerVanilla", "PlayerVanilla", "PlayerVanilla", "PlayerVanilla", "PlayerVanilla"
        };
        static const float playerTint[10][3] = {
            {1.00f, 1.00f, 1.00f}, {1.00f, 0.71f, 0.82f},
            {0.73f, 0.53f, 0.37f}, {1.00f, 0.84f, 0.35f},
            {0.51f, 0.84f, 0.54f}, {0.16f, 0.66f, 1.00f},
            {0.71f, 0.55f, 0.91f}, {0.91f, 0.35f, 0.39f}, {1.00f, 0.59f, 0.22f},
            {0.61f, 0.39f, 0.91f}
        };
        const int character = std::max(0, std::min(9, p.characterId));
        const char* cls = playerClasses[character];
        const char* d = kDir[p.lastDir ? p.lastDir : DIR_DOWN];
        std::string an; int idx = p.animFrame; bool loop = true;
        if (p.dead) { an = "Die"; idx = p.deadFrames; loop = false; }
        else if (w.phase == PHASE_WON || w.finishTimer > 0) { an = "Win"; idx = w.frameNumber; loop = true; }
        else if (p.shootTimer > 0) { an = std::string(d) + (p.shootBreak ? "Break" : "Shoot"); idx = p.shootTimer - 1; loop = false; }
        else if (p.moveDir) an = std::string(d) + "Walk";
        else an = std::string(d) + "Stand";
        Quad playerQuad;
        if (makeQuad(c, pick(atlas.find(cls, an), idx, loop), p.x, p.y, 1.f, playerQuad)) {
            playerQuad.r = playerTint[character][0];
            playerQuad.g = playerTint[character][1];
            playerQuad.b = playerTint[character][2];
            items.push_back({(int)p.y + 2, 5, playerQuad});
        }
    }

    std::stable_sort(items.begin(), items.end(), [](const Item& a, const Item& b) { return a.key != b.key ? a.key < b.key : a.ord < b.ord; });
    out.quads = floor;
    for (const Item& it : items) out.quads.push_back(it.q);

    // Neve em queda: partículas em coordenadas da tela, independentes da câmera.
    // Usa o pixel claro da textura procedural da página 7, já carregada pelo jogo.
    // O padrão é determinístico para evitar cintilação entre quadros.
    for (int i = 0; i < SCREEN_W * 72 / SCREEN; ++i) {
        const int speed = 2 + (i % 3);
        const int y = (i * 67 + (w.frameNumber * speed) / 2) % (SCREEN_H + 12) - 6;
        const int wind = ((w.frameNumber / 6) * ((i % 5) - 2));
        const int x = (i * 97 + wind + SCREEN_W * 8) % SCREEN_W;
        const float size = (i % 9 == 0) ? 3.0f : ((i % 3 == 0) ? 2.0f : 1.25f);
        Quad flake = {};
        flake.x0 = (float)x; flake.y0 = (float)y;
        flake.x1 = flake.x0 + size; flake.y1 = flake.y0 + size;
        flake.u0 = 0.5f / 36.0f; flake.v0 = 0.5f / 36.0f;
        flake.u1 = 1.5f / 36.0f; flake.v1 = 1.5f / 36.0f;
        flake.r = flake.g = flake.b = 1.0f; flake.a = 0.72f; flake.page = 7;
        out.quads.push_back(flake);
    }
}

}  // namespace bic
