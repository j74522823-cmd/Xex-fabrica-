// Fluxo do jogo: título, fases, vitória/derrota, HUD, som e música. Portátil: só fala com Platform.
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <string>

#include "atlas.hpp"
#include "engine.hpp"
#include "platform.hpp"
#include "render.hpp"

namespace bic {

namespace {

bool readFile(const std::string& path, std::vector<uint8_t>& out) {
    FILE* f = fopen(path.c_str(), "rb");
    if (!f) return false;
    fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
    out.resize(n > 0 ? (size_t)n : 0);
    size_t got = out.empty() ? 0 : fread(out.data(), 1, out.size(), f);
    fclose(f);
    return got == out.size();
}

const int kLevelCount = 40;
enum State { ST_TITLE, ST_SCOOPS, ST_LEVEL_SELECT, ST_SELECT, ST_PLAYING, ST_PAUSED, ST_WON, ST_LOST, ST_END };

const int kCharacterCount = 10;
const char* const kCharacterNames[kCharacterCount] = {
    "BAUNILHA", "MORANGO", "CHOCOLATE", "SORBET",
    "MENTA CHOC-CHIP", "CHICLETE", "ALCACUZ", "BACON DEFUMADO", "LARANJA", "ROXO"
};
const char* const kCharacterClasses[kCharacterCount] = {
    "PlayerVanilla", "PlayerStrawberry", "PlayerChocolate", "PlayerVanilla",
    "PlayerVanilla", "PlayerVanilla", "PlayerVanilla", "PlayerVanilla", "PlayerVanilla", "PlayerVanilla"
};
const uint32_t kCharacterTints[kCharacterCount] = {
    0xFFFFFFFF, 0xFFFFB5D2, 0xFFB98762, 0xFFFFD65A,
    0xFF83D58A, 0xFF2AA8FF, 0xFFB58BE8, 0xFFE85A62, 0xFFFF9638, 0xFF9B63E8
};

struct Game {
    Platform& pf; Options opt;
    Atlas atlas; World world; DrawList list;
    State state = ST_TITLE;
    int level = 0, stateTimer = 0, totalScore = 0;
    int unlockedLevel = 1, selectedLevel = 0, previousLevelDirection = 0;
    int scoopChoice = 1, previousScoopDirection = 0;
    bool coop = false;
    bool demoReady = false;
    bool titleLogoAvailable = false;
    int demoFrames = 0;
    bool prevStart[2] = {false, false};
    bool prevShoot[2] = {false, false};
    bool selectionCoop = false;
    int selectedCharacter[2] = {0, 1};
    bool characterConfirmed[2] = {false, false};
    int previousSelectDirection[2] = {0, 0};
    std::string music;

    Game(Platform& p, const Options& o) : pf(p), opt(o) {}

    bool loadAssets() {
        const std::string dir = pf.dataDir();
        std::vector<uint8_t> buf;
        if (!readFile(dir + "atlas.txt", buf)) { printf("falta %satlas.txt\n", dir.c_str()); return false; }
        if (!atlas.parse(std::string(buf.begin(), buf.end()))) { printf("atlas.txt inválido\n"); return false; }
        for (size_t i = 0; i < atlas.pages.size(); i++) {
            const Atlas::Page& pg = atlas.pages[i];
            if (!readFile(dir + pg.file, buf) || buf.size() != (size_t)pg.w * pg.h * 4) { printf("página %s inválida\n", pg.file.c_str()); return false; }
            // Os bytes estão em ordem A,R,G,B: monta uint32 0xAARRGGBB independente da endianness do host.
            std::vector<uint32_t> px((size_t)pg.w * pg.h);
            for (size_t k = 0; k < px.size(); k++) px[k] = (uint32_t)buf[k * 4] << 24 | (uint32_t)buf[k * 4 + 1] << 16 | (uint32_t)buf[k * 4 + 2] << 8 | buf[k * 4 + 3];
            pf.uploadPage((int)i, pg.w, pg.h, px.data());
        }
        // Piso de neve procedural: página 7, separado do fundo azul da plataforma.
        // Textura pequena e tileável para cobrir as células LandTile sem alterar colisões.
        std::vector<uint32_t> snow(36u * 36u);
        for (int y = 0; y < 36; ++y) for (int x = 0; x < 36; ++x) {
            uint32_t color = 0xFFF0F7FF;
            const int grain = (x * 17 + y * 29 + x * y * 3) % 31;
            if (grain == 0 || grain == 1) color = 0xFFFFFFFF;
            else if (grain == 2 || grain == 3) color = 0xFFDCEBFA;
            if ((x + y * 2) % 19 == 0) color = 0xFFEAF4FD;
            snow[(size_t)y * 36u + (size_t)x] = color;
        }
        pf.uploadPage(7, 36, 36, snow.data());

        // Arte extra do título: página 6, fora do atlas original.
        // Se o arquivo não existir, o menu continua funcionando com o título em texto.
        if (readFile(dir + "title_logo.argb", buf) && buf.size() == 512u * 512u * 4u) {
            std::vector<uint32_t> px(512u * 512u);
            for (size_t k = 0; k < px.size(); k++)
                px[k] = (uint32_t)buf[k * 4] << 24 | (uint32_t)buf[k * 4 + 1] << 16 |
                        (uint32_t)buf[k * 4 + 2] << 8 | buf[k * 4 + 3];
            pf.uploadPage(6, 512, 512, px.data());
            titleLogoAvailable = true;
        }
        if (readFile(dir + "snd.txt", buf)) {
            std::string txt(buf.begin(), buf.end()); size_t pos = 0;
            while (pos < txt.size()) {
                size_t e = txt.find('\n', pos); if (e == std::string::npos) e = txt.size();
                char name[64], file[128]; int frames, loop;
                if (sscanf(txt.substr(pos, e - pos).c_str(), "%63s %127s %d %d", name, file, &frames, &loop) == 4) {
                    std::vector<uint8_t> raw;
                    if (readFile(dir + file, raw)) {
                        std::vector<int16_t> pcm(raw.size() / 2);
                        for (size_t k = 0; k < pcm.size(); k++) pcm[k] = (int16_t)((raw[k * 2] << 8) | raw[k * 2 + 1]);   // s16 big-endian
                        pf.loadSound(name, pcm.data(), pcm.size(), loop != 0);
                    }
                }
                pos = e + 1;
            }
        }
        loadProgress();
        demoReady = loadTitleDemo();
        return true;
    }

    // Carrega a primeira fase como demonstração do título. A simulação usa
    // controles neutros; ao terminar ou após 20 s, reinicia sem sair do menu.
    bool loadTitleDemo() {
        std::vector<uint8_t> buf;
        LevelData lv;
        if (!readFile(pf.dataDir() + "levels/level00.xml", buf) ||
            !parseLevel(std::string(buf.begin(), buf.end()), lv) ||
            !world.load(lv, false, 0xB1C2026u)) {
            demoReady = false;
            return false;
        }
        world.stage = 0;
        demoFrames = 0;
        demoReady = true;
        return true;
    }

    void loadProgress() {
        // Save simples junto aos dados do jogo. Se o dispositivo não permitir escrita,
        // o jogo continua normalmente e o progresso fica válido durante esta sessão.
        FILE* f = fopen((pf.dataDir() + "progress.dat").c_str(), "rb");
        if (!f) return;
        char magic[8] = {};
        int unlocked = 1;
        if (fscanf(f, "%7s %d", magic, &unlocked) == 2 && strcmp(magic, "BIC1") == 0)
            unlockedLevel = std::max(1, std::min(kLevelCount, unlocked));
        fclose(f);
    }

    void saveProgress() {
        FILE* f = fopen((pf.dataDir() + "progress.dat").c_str(), "wb");
        if (!f) return;
        fprintf(f, "BIC1 %d\n", unlockedLevel);
        fflush(f);
        fclose(f);
    }

    void setMusic(const char* m) { if (music != m) { music = m; pf.playMusic(m); } }

    bool startLevel(int n) {
        char path[64]; snprintf(path, sizeof path, "levels/level%02d.xml", n);
        std::vector<uint8_t> buf; LevelData lv;
        if (!readFile(pf.dataDir() + path, buf) || !parseLevel(std::string(buf.begin(), buf.end()), lv)) return false;
        if (!world.load(lv, coop, 1234u + (uint32_t)n * 7919u)) return false;
        world.stage = n; level = n; selectedLevel = n;
        for (int i = 0; i < 2; i++) if (world.players[i].present)
            world.players[i].characterId = std::max(0, std::min(kCharacterCount - 1, selectedCharacter[i]));
        state = ST_PLAYING; stateTimer = 0;
        setMusic("music_game");
        return true;
    }

    void text(int x, int y, int scale, uint32_t argb, const std::string& s) { list.texts.push_back({x, y, scale, argb, s}); }
    void center(int y, int scale, uint32_t argb, const std::string& s) { text(std::max(0, (SCREEN - (int)s.size() * 10 * scale / 2) / 2), y, scale, argb, s); }

    void hud() {
        char b[96];
        if (state == ST_PLAYING || state == ST_PAUSED || state == ST_WON || state == ST_LOST) {
            snprintf(b, sizeof b, "FASE %d", level + 1); text(8, 4, 1, 0xFFFFFFFF, b);
            int secs = world.frameNumber / FPS; snprintf(b, sizeof b, "%d:%02d", secs / 60, secs % 60); text(SCREEN - 8 - 5 * 10, 4, 1, 0xFFFFFFFF, b);
            snprintf(b, sizeof b, "P1 %d", world.players[0].score); text(8, SCREEN - 24, 1, 0xFFFFE070, b);
            if (coop) { snprintf(b, sizeof b, "P2 %d", world.players[1].score); text(SCREEN - 8 - (int)strlen(b) * 10, SCREEN - 24, 1, 0xFFFF90B0, b); }
        }
        if (state == ST_TITLE) {
            if (titleLogoAvailable) {
                Quad q = {};
                q.x0 = 105; q.y0 = 4; q.x1 = 445; q.y1 = 344;
                q.u0 = 0; q.v0 = 0; q.u1 = 1; q.v1 = 1;
                q.r = q.g = q.b = q.a = 1; q.page = 6;
                list.quads.push_back(q);
            } else {
                // Logo tipográfica provisória: mantém o título forte mesmo quando
                // title_logo.argb ainda não foi incluído na pasta data.
                center(76, 4, 0xFF090D12, "BAD");
                center(72, 4, 0xFF7DE6F5, "BAD");
                center(158, 3, 0xFF090D12, "ICE CREAM");
                center(154, 3, 0xFFFFFFFF, "ICE CREAM");
                center(218, 1, 0xFFB8EAF2, "THE ORIGINAL ICE-CREAM PUZZLE");
            }
            // Trio decorativo do menu: reaproveita a animação original "Win"
            // dos três sabores. Os ciclos ficam defasados para não se moverem juntos.
            static const char* const menuClasses[3] = {
                "PlayerVanilla", "PlayerStrawberry", "PlayerChocolate"
            };
            const int menuX[3] = {190, 275, 360};
            for (int i = 0; i < 3; ++i) {
                const Anim* a = atlas.find(menuClasses[i], "Win");
                if (!a || a->f.empty()) a = atlas.find(menuClasses[i], "DownStand");
                if (!a || a->f.empty()) continue;
                const int frame = (stateTimer / 5 + i * 6) % (int)a->f.size();
                const Frame& f = a->f[frame];
                const Atlas::Page& pg = atlas.pages[f.page];
                Quad q = {};
                q.x0 = (float)menuX[i] - f.ox;
                q.y0 = 350.0f - f.oy;
                q.x1 = q.x0 + f.w; q.y1 = q.y0 + f.h;
                q.u0 = (float)f.x / pg.w; q.v0 = (float)f.y / pg.h;
                q.u1 = (float)(f.x + f.w) / pg.w; q.v1 = (float)(f.y + f.h) / pg.h;
                q.r = q.g = q.b = q.a = 1.f; q.page = f.page;
                list.quads.push_back(q);
            }
            center(414, 2, 0xFFFFE070, "JOGAR");
            center(458, 2, 0xFFFF90B0, "P1 START: SOLO   P2 START: CO-OP");
        } else if (state == ST_SCOOPS) {
            center(72, 2, 0xFFFFFFFF, "HOW MANY SCOOPS?");
            center(112, 1, 0xFFE6F4FF, "ESCOLHA 1 OU 2 JOGADORES");
            // Prévia animada com os sprites originais do atlas. A tela de escolha
            // fica separada do seletor de personagens, como no fluxo clássico.
            const int previewX[2] = {205, 345};
            for (int i = 0; i < 2; ++i) {
                if (i == 1 && scoopChoice == 1) continue;
                const char* cls = i == 0 ? "PlayerVanilla" : "PlayerStrawberry";
                const Anim* a = atlas.find(cls, "Win");
                if (!a || a->f.empty()) a = atlas.find(cls, "DownStand");
                if (!a || a->f.empty()) continue;
                const int frame = (stateTimer / 5 + i * 7) % (int)a->f.size();
                const Frame& f = a->f[frame];
                const Atlas::Page& pg = atlas.pages[f.page];
                Quad q = {};
                q.x0 = (float)previewX[i] - f.ox;
                q.y0 = 220.0f - f.oy;
                q.x1 = q.x0 + f.w; q.y1 = q.y0 + f.h;
                q.u0 = (float)f.x / pg.w; q.v0 = (float)f.y / pg.h;
                q.u1 = (float)(f.x + f.w) / pg.w; q.v1 = (float)(f.y + f.h) / pg.h;
                q.r = q.g = q.b = q.a = 1.f; q.page = f.page;
                list.quads.push_back(q);
            }
            text(105, 360, 2, scoopChoice == 1 ? 0xFF80FF90 : 0xFFE6F4FF, "1 JOGADOR");
            text(300, 360, 2, scoopChoice == 2 ? 0xFF80FF90 : 0xFFE6F4FF, "2 JOGADORES");
            center(438, 1, 0xFFE6F4FF, "ESQUERDA / DIREITA: ESCOLHER");
            center(474, 1, 0xFFFFE070, "A: CONFIRMAR");
        } else if (state == ST_LEVEL_SELECT) {
            center(42, 2, 0xFFFFFFFF, "ESCOLHA A FASE");
            center(82, 1, 0xFFE6F4FF, "D-PAD: NAVEGAR   A: CONFIRMAR");
            for (int n = 0; n < kLevelCount; ++n) {
                const int col = n % 5, row = n / 5;
                const int x = 38 + col * 108, y = 132 + row * 42;
                char label[16];
                if (n < unlockedLevel) snprintf(label, sizeof label, "%02d", n + 1);
                else snprintf(label, sizeof label, "--");
                const uint32_t color = n == selectedLevel ? 0xFF80FF90 : (n < unlockedLevel ? 0xFFFFE070 : 0xFF65717D);
                text(x, y, 2, color, label);
            }
            char progress[48];
            snprintf(progress, sizeof progress, "LIBERADAS: %d / %d", unlockedLevel, kLevelCount);
            center(482, 1, 0xFFE6F4FF, progress);
        } else if (state == ST_SELECT) {
            // Seletor Flavor: cartões grandes com identidade visual por sabor.
            // Usa os sprites existentes no atlas; quando só há três classes reais,
            // as demais recebem tintes enquanto assets próprios não forem recuperados.
            static const uint32_t flavorAccent[kCharacterCount] = {
                0xFFFFE6A0, 0xFFFF91B8, 0xFFB98762, 0xFFFFD34D,
                0xFF72D98A, 0xFF48BFFF, 0xFFBA83E8, 0xFFFF755F,
                0xFFFFA34A, 0xFF9C79F5
            };
            static const char* const flavorTag[kCharacterCount] = {
                "CLASSIC VANILLA", "STRAWBERRY", "CHOCOLATE", "FRUIT SORBET",
                "MINT CHIP", "BUBBLE GUM", "LICORICE", "SMOKEY BACON",
                "CITRUS", "PURPLE DREAM"
            };
            center(24, 2, 0xFFFFFFFF, selectionCoop ? "FLAVOUR SELECT - CO-OP" : "FLAVOUR SELECT");
            center(58, 1, 0xFFE6F4FF, "LEFT / RIGHT: CHANGE     A: CONFIRM");
            for (int i = 0; i < (selectionCoop ? 2 : 1); i++) {
                const int x = selectionCoop ? (i == 0 ? 150 : 400) : 275;
                const int id = std::max(0, std::min(kCharacterCount - 1, selectedCharacter[i]));
                const uint32_t accent = flavorAccent[id];
                const int panelLeft = selectionCoop ? (i == 0 ? 24 : 274) : 74;
                const int panelRight = panelLeft + 226;
                const int titleY = 104;
                // Faixas de cor e moldura em pixel-font: a identidade muda ao navegar.
                text(panelLeft, 92, 1, accent, "////////////////////////////////");
                text(panelLeft, 112, 1, accent, "////////////////////////////////");
                text(panelLeft, 410, 1, accent, "////////////////////////////////");
                text(panelLeft, 430, 1, accent, "////////////////////////////////");
                text(panelLeft + 8, titleY, 2, accent, flavorTag[id]);
                text(panelLeft + 8, titleY + 30, 1, 0xFFE6F4FF, "FLAVOUR COLLECTION");
                text(panelLeft + 8, 390, 1, characterConfirmed[i] ? 0xFF80FF90 : 0xFFFFFFFF,
                     characterConfirmed[i] ? "READY!" : (i == 0 ? "PLAYER 1" : "PLAYER 2"));
                const Anim* preview = atlas.find(kCharacterClasses[id], "DownStand");
                if (!preview || preview->f.empty()) preview = atlas.find(kCharacterClasses[id], "Win");
                if (preview && !preview->f.empty()) {
                    const int frameIndex = (stateTimer / 7 + i * 4) % (int)preview->f.size();
                    const Frame& f = preview->f[frameIndex];
                    const Atlas::Page& pg = atlas.pages[f.page];
                    Quad q = {};
                    const float scale = 2.35f;
                    q.x0 = (float)x - f.w * scale * 0.5f;
                    q.y0 = 188.0f;
                    q.x1 = q.x0 + f.w * scale;
                    q.y1 = q.y0 + f.h * scale;
                    q.u0 = (float)f.x / pg.w; q.v0 = (float)f.y / pg.h;
                    q.u1 = (float)(f.x + f.w) / pg.w; q.v1 = (float)(f.y + f.h) / pg.h;
                    q.r = ((kCharacterTints[id] >> 16) & 255) / 255.f;
                    q.g = ((kCharacterTints[id] >> 8) & 255) / 255.f;
                    q.b = (kCharacterTints[id] & 255) / 255.f;
                    q.a = 1.f; q.page = f.page;
                    list.quads.push_back(q);
                }
                char playerLabel[32];
                snprintf(playerLabel, sizeof playerLabel, "P%d", i + 1);
                text(x - 10, 462, 2, accent, playerLabel);
                text(panelLeft + 8, 484, 1, 0xFFE6F4FF,
                     characterConfirmed[i] ? "CONFIRMED" : "PRESS A TO LOCK IN");
            }
            if (selectionCoop && characterConfirmed[0] && characterConfirmed[1])
                center(520, 1, 0xFF80FF90, "STARTING...");
        }        } else if (state == ST_PAUSED) {
            center(205, 3, 0xFFFFFFFF, "PAUSADO");
            center(260, 1, 0xFFFFE070, "START: CONTINUAR");
        } else if (state == ST_WON) {
            snprintf(b, sizeof b, "FASE COMPLETA!  +%d", world.timeBonus()); center(240, 2, 0xFFFFFFFF, b);
            if (stateTimer > 60) center(280, 1, 0xFFB0D0FF, "START: proxima fase");
        } else if (state == ST_LOST) {
            center(240, 2, 0xFFFF6060, "FIM DE JOGO");
            if (stateTimer > 40) center(280, 1, 0xFFB0D0FF, "START: tentar de novo");
        } else if (state == ST_END) {
            center(200, 3, 0xFFFFFFFF, "PARABENS!");
            snprintf(b, sizeof b, "Pontuacao final: %d", totalScore); center(260, 2, 0xFFFFE070, b);
            center(320, 1, 0xFFB0D0FF, "START: voltar ao titulo");
        }
    }

    // Um quadro lógico (1/FPS s).
    void tick(PadState pads[2]) {
        bool st[2], confirm[2];
        for (int i = 0; i < 2; i++) {
            st[i] = pads[i].start && !prevStart[i]; prevStart[i] = pads[i].start;
            confirm[i] = pads[i].shoot && !prevShoot[i]; prevShoot[i] = pads[i].shoot;
        }
        stateTimer++;
        switch (state) {
            case ST_TITLE:
                setMusic("music_menu");
                if (demoReady) {
                    PadState idle[2] = {};
                    world.update(idle);
                    world.clearSounds(); // a demonstração não dispara áudio de jogo
                    if (world.phase != PHASE_PLAYING || ++demoFrames > FPS * 20)
                        loadTitleDemo();
                }
                if (opt.skipTitle) { coop = opt.coop == 1; startLevel(opt.startLevel); break; }
                if (st[0] || st[1]) {
                    scoopChoice = ((st[1] && pads[1].connected) || opt.coop == 1) && opt.coop != 0 ? 2 : 1;
                    previousScoopDirection = 0;
                    pf.playSound("select"); totalScore = 0;
                    state = ST_SCOOPS; stateTimer = 0;
                }
                break;
            case ST_SCOOPS: {
                int step = (pads[0].right || pads[0].down) ? 1 : (pads[0].left || pads[0].up) ? -1 : 0;
                if (step && step != previousScoopDirection)
                    scoopChoice = scoopChoice == 1 ? 2 : 1;
                previousScoopDirection = step;
                if (confirm[0] || (scoopChoice == 2 && st[1] && pads[1].connected)) {
                    selectionCoop = scoopChoice == 2;
                    coop = selectionCoop;
                    selectedCharacter[0] = 0; selectedCharacter[1] = 1;
                    characterConfirmed[0] = characterConfirmed[1] = false;
                    previousSelectDirection[0] = previousSelectDirection[1] = 0;
                    selectedLevel = std::min(unlockedLevel - 1, std::max(0, opt.startLevel));
                    previousLevelDirection = 0;
                    state = ST_LEVEL_SELECT; stateTimer = 0;
                    pf.playSound("select");
                }
                break;
            }
            case ST_LEVEL_SELECT: {
                int step = (pads[0].right || pads[0].down) ? 1 : (pads[0].left || pads[0].up) ? -1 : 0;
                if (pads[0].up && !pads[0].down) step = -5;
                else if (pads[0].down && !pads[0].up) step = 5;
                if (step && step != previousLevelDirection) {
                    const int next = selectedLevel + step;
                    if (next >= 0 && next < unlockedLevel) selectedLevel = next;
                }
                previousLevelDirection = step;
                if (confirm[0]) {
                    selectedCharacter[0] = 0; selectedCharacter[1] = 1;
                    characterConfirmed[0] = characterConfirmed[1] = false;
                    previousSelectDirection[0] = previousSelectDirection[1] = 0;
                    state = ST_SELECT; stateTimer = 0;
                    pf.playSound("select");
                }
                break;
            }
            case ST_SELECT:
                for (int i = 0; i < (selectionCoop ? 2 : 1); i++) {
                    if (characterConfirmed[i]) continue;
                    int step = (pads[i].right || pads[i].down) ? 1 : (pads[i].left || pads[i].up) ? -1 : 0;
                    if (step && step != previousSelectDirection[i])
                        selectedCharacter[i] = (selectedCharacter[i] + step + kCharacterCount) % kCharacterCount;
                    previousSelectDirection[i] = step;
                    if (confirm[i]) {
                        characterConfirmed[i] = true;
                        pf.playSound("select");
                    }
                }
                if (characterConfirmed[0] && (!selectionCoop || characterConfirmed[1])) {
                    coop = selectionCoop;
                    if (!startLevel(selectedLevel)) {
                        printf("falha ao carregar a fase\n");
                        state = ST_TITLE;
                    }
                }
                break;
            case ST_PLAYING:
                // START pausa somente durante uma partida ativa. Não atualiza o
                // mundo neste quadro: inimigos, jogadores e relógio ficam congelados.
                if (st[0] || st[1]) {
                    state = ST_PAUSED;
                    stateTimer = 0;
                    break;
                }
                world.update(pads);
                for (const char* s : world.sounds) pf.playSound(s);
                world.clearSounds();
                if (world.phase == PHASE_WON) {
                    state = ST_WON; stateTimer = 0; totalScore += world.levelScore;
                    unlockedLevel = std::max(unlockedLevel, std::min(kLevelCount, level + 2));
                    saveProgress();
                    setMusic("music_win");
                }
                else if (world.phase == PHASE_LOST) { state = ST_LOST; stateTimer = 0; setMusic("music_lose"); }
                break;
            case ST_PAUSED:
                // O mundo não recebe update enquanto pausado; START retoma.
                if (st[0] || st[1]) {
                    state = ST_PLAYING;
                    stateTimer = 0;
                }
                break;
            case ST_WON:
                world.frameNumber++;   // mantém as animações andando
                if (st[0] || st[1] || stateTimer > 250) {
                    if (level + 1 >= kLevelCount) { state = ST_END; stateTimer = 0; setMusic("music_menu"); }
                    else if (!startLevel(level + 1)) state = ST_TITLE;
                }
                break;
            case ST_LOST:
                world.frameNumber++;
                for (Player& p : world.players) if (p.present && p.dead) p.deadFrames++;
                if (stateTimer > 40 && (st[0] || st[1])) startLevel(level);
                break;
            case ST_END:
                if (st[0] || st[1]) { state = ST_TITLE; stateTimer = 0; }
                break;
        }
        if (state == ST_PLAYING || state == ST_PAUSED || state == ST_WON || state == ST_LOST ||
            (state == ST_TITLE && demoReady))
            buildScene(world, atlas, list);
        else { list.clear(); }
        hud();
    }
};

}  // namespace

int runGame(Platform& pf, const Options& opt) {
    Game g(pf, opt);
    if (!pf.init()) return 1;
    if (!g.loadAssets()) { pf.shutdown(); return 2; }
    const double dt = 1.0 / FPS;
    double last = pf.now(), acc = dt;   // acc = dt: o primeiro quadro lógico sai logo
    PadState pads[2];
    for (;;) {
        if (!pf.pump(pads)) break;
        if (pads[0].back) break;
        double t = pf.now(); acc += t - last; last = t;
        if (acc > dt * 4) acc = dt * 4;   // não tenta recuperar mais de 4 quadros
        bool ticked = false;
        while (acc >= dt) {
            g.list.texts.clear();
            PadState p2[2] = {pads[0], pads[1]};
            g.tick(p2); acc -= dt; ticked = true;
        }
        (void)ticked;
        pf.present(g.list);
    }
    pf.shutdown();
    return 0;
}

}  // namespace bic
