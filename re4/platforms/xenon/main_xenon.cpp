// Xbox 360 entry point for the RE4 port: brings Aurora up (GX/Vulkan, DVD image, input) and then runs the game's own
// main (src/game/main.cpp, compiled with -Dmain=re4_game_main), which boots the SDK and runs the frame loop itself.
#include <aurora/aurora.h>
#include <aurora/dvd.h>
#include <aurora/main.h>   // defines main -> aurora_main
#include <xsdk/log.h>
#include <xsdk/kernel.h>
#include <xsdk/thread.h>
#include <stdint.h>
#include <stdio.h>

// Independent file diagnostics; write both names so they are easy to find on different launch setups.
static void re4_diag_write_file(const char* path, const char* message)
{
    FILE* f = fopen(path, "ab");
    if (f) {
        fputs(message ? message : "(null)", f);
        fputc(10, f);
        fflush(f);
        fclose(f);
    }
}

extern "C" void re4_diag_write(const char* message)
{
    re4_diag_write_file("game:\\re4_boot.log", message);
}


// ---- Capturador de falhas (ideia do leon360, GPL-3.0-ou-posterior; credito: CubeEvil4 by Andiweli,
//      https://github.com/Andiweli/CubeEvil4-Android; versao adaptada/modificada pelo projeto Jojo Engine).
// RtlSetVectoredExceptionHandler (xboxkrnl, ordinal 0x36D): o kernel chama o handler na thread que falhou,
// com {record, context}. Escreve codigo, IAR, LR e registradores em xsdk_log e em re4_boot.log.
namespace {
volatile uint32_t gInFault;
uint32_t rd32(uint32_t a) { return *(volatile const uint32_t*)(uintptr_t)a; }
uint32_t gpr(uint32_t ctx, unsigned r) { return rd32(ctx + 0x18 + 8 * r + 4); }
bool faultCode(uint32_t c) {
    switch (c) {
    case 0xC0000005u: case 0xC000001Du: case 0xC0000096u: case 0x80000002u: case 0x80000001u:
    case 0xC0000094u: case 0xC0000095u: case 0xC00000FDu: case 0xC0000025u: case 0xC0000026u: return true;
    default: return c >= 0xC000008Cu && c <= 0xC0000093u;
    }
}
void faultLine(const char* fmt, unsigned a, unsigned b, unsigned c, unsigned d) {
    char buf[200];
    snprintf(buf, sizeof buf, fmt, a, b, c, d);
    xsdk_log_write("%s", buf);
    re4_diag_write(buf);
}
int32_t re4FaultHandler(uint32_t first, uint32_t, uint32_t, uint32_t) {
    const uint32_t rec = rd32(first), ctx = rd32(first + 4);
    const uint32_t code = rd32(rec), np = rd32(rec + 16);
    const uint32_t p0 = np > 0 ? rd32(rec + 20) : 0, p1 = np > 1 ? rd32(rec + 24) : 0;
    const uint32_t iar = rd32(ctx + 0x08), lr = rd32(ctx + 0x0C);
    if (!faultCode(code) || !(iar < 0x80000000u || iar >= 0x82000000u)) return 0;
    if (__atomic_exchange_n(&gInFault, 1u, __ATOMIC_ACQUIRE)) return 0;
    faultLine("FAULT: code %08X iar %08X lr %08X p0/p1 %08X", code, iar, lr, np > 1 ? p1 : p0);
    faultLine("FAULT: r1 %08X r3 %08X r4 %08X r5 %08X", gpr(ctx, 1), gpr(ctx, 3), gpr(ctx, 4), gpr(ctx, 5));
    uint32_t frame = gpr(ctx, 1);
    for (int i = 0; i < 12 && frame >= 0x00070000u && frame < 0x7FFF0000u && !(frame & 3); ++i) {
        uint32_t next = rd32(frame);
        if (next <= frame || next - frame > 0x100000u || next >= 0x7FFF0000u) break;
        faultLine("FAULT: frame %08X retorna para %08X%.0u%.0u", next, rd32(next + 4), 0, 0);
        frame = next;
    }
    xsdk_log_write("FAULT: encerrando o titulo");
    xsdk_log_close();
    XamLoaderTerminateTitle();
    return 0;
}
}  // namespace

static void re4_install_fault_handler()
{
    HANDLE kernel = 0;
    void* set = 0;
    if (XexGetModuleHandle("xboxkrnl.exe", &kernel) != 0 || XexGetProcedureAddress(kernel, 0x36D, &set) < 0 || !set) {
        re4_diag_write("FAULT: sem RtlSetVectoredExceptionHandler; falhas ficam silenciosas");
        return;
    }
    typedef uint32_t (*SetHandler)(uint32_t first, uint32_t handler);
    const uint32_t h = (uint32_t)(uintptr_t)re4FaultHandler;
    ((SetHandler)set)(h, h);
    re4_diag_write("FAULT: capturador instalado");
}

// Construtor estático: roda antes do main(), junto com os inicializadores globais.
struct RE4EarlyBootMark {
    RE4EarlyBootMark() { re4_diag_write("STATIC: construtores globais rodando"); }
};
static RE4EarlyBootMark g_re4EarlyBootMark;

// Marcador de prioridade maxima: roda antes de qualquer construtor C++ normal (confirma que a partida chegou aqui).
__attribute__((constructor(101))) static void re4_ctor_first() { re4_diag_write("CTOR101: primeiro de todos"); re4_install_fault_handler(); }

extern int re4_game_main();

// One call per presented frame (VISetNextFrameBuffer in os_compat.cpp).
void re4_frame_boundary()
{
    aurora_end_frame();
    aurora_update();
    aurora_begin_frame();
}

static void LogCb(AuroraLogLevel level, const char* module, const char* message, unsigned int)
{
    xsdk_log_write("[aurora %d] %s: %s", (int)level, module, message);
}

// Where the debug disc image (disc 1) has to be on the console / HDD.
#ifndef RE4_DISC_PATH
#define RE4_DISC_PATH "game:\\re4.iso"
#endif

int main(int argc, char* argv[])
{
    // First instruction-level diagnostic in the Xenon/Aurora entry point.
    re4_diag_write("MAIN_XENON: entry point reached");
    xsdk_log_write("re4: started");
    re4_diag_write("MAIN_XENON: before aurora_initialize");
    xsdk_log_write("re4: before aurora_initialize");

    AuroraConfig cfg = {};
    cfg.appName = "RE4";
    cfg.desiredBackend = BACKEND_VULKAN;
    cfg.msaa = 1;
    cfg.vsync = true;
    cfg.maxTextureAnisotropy = 1;
    cfg.logCallback = LogCb;
    cfg.logLevel = LOG_INFO;
    cfg.mem1Size = MEM1_DEFAULT_SIZE;
    cfg.mem2Size = ARAM_DEFAULT_SIZE;
    aurora_initialize(argc, argv, &cfg);
    re4_diag_write("AURORA: initialize returned");
    xsdk_log_write("re4: aurora up");

    re4_diag_write("DVD: before aurora_dvd_open");
    xsdk_log_write("re4: before aurora_dvd_open");
    if (!aurora_dvd_open(RE4_DISC_PATH)) {
        re4_diag_write("DVD: open failed");
        xsdk_log_write("re4: cannot open disc image " RE4_DISC_PATH);
    } else {
        re4_diag_write("DVD: image opened");
        xsdk_log_write("re4: disc image opened");
    }

    re4_diag_write("VIDEO: before first aurora_begin_frame");
    xsdk_log_write("re4: before first aurora_begin_frame");
    aurora_begin_frame();
    re4_diag_write("GAME_MAIN: immediately before re4_game_main call");
    xsdk_log_write("re4: before re4_game_main");
    int r = re4_game_main();
    re4_diag_write("GAME_MAIN: re4_game_main returned");
    xsdk_log_write("re4: re4_game_main returned");
    aurora_shutdown();
    return r;
}
