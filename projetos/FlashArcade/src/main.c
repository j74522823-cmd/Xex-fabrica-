/* FlashArcade Xbox 360 first-stage title: controller navigation and display test.
 * This is not the Flash player. The visual cards/text will be added after the XEX runs.
 */
#include <stdint.h>
#include "xsdk/gpu.h"
#include "xsdk/kernel.h"
#include "xsdk/log.h"
#include "xsdk/present.h"
#include "xsdk/splash.h"

enum { SPLASH_MS=1000, BUFFERS=2, SWAP_INTERVAL=1, BEGIN_TIMEOUT_MS=5000 };

static const uint32_t game_ids[] = { 1, 2, 3 };
static const uint32_t colours[] = { 0xFF183060, 0xFF603018, 0xFF184830 };
static const char *names[] = { "Papas Pizzeria", "Garfield", "Flash collection" };
static int selected=0;\nstatic uint16_t previous_buttons=0;

static void run(uint32_t width, uint32_t height) {
    (void)width; (void)height;
    for (;;) {
        INPUT_STATE input={0};
        if (XamInputGetState(0,0,&input)==ERROR_SUCCESS) {
            uint16_t b=input.gamepad.buttons;
            if (b & INPUT_GAMEPAD_BACK) return;
            if (b & (INPUT_GAMEPAD_DPAD_RIGHT|INPUT_GAMEPAD_DPAD_DOWN)) {
                selected=(selected+1)%3;
                xsdk_log_write("FlashArcade: selected ID %04u - %s", (unsigned)game_ids[selected], names[selected]);
            }
            if (pressed & (INPUT_GAMEPAD_DPAD_LEFT|INPUT_GAMEPAD_DPAD_UP)) {
                selected=(selected+2)%3;
                xsdk_log_write("FlashArcade: selected ID %04u - %s", (unsigned)game_ids[selected], names[selected]);
            }
            if (pressed & INPUT_GAMEPAD_A)
                xsdk_log_write("FlashArcade: launch requested for ID %04u (player not integrated)", (unsigned)game_ids[selected]);
        }
        uint32_t address;
        NTSTATUS s=xsdk_present_begin(&address,BEGIN_TIMEOUT_MS);
        if (!NT_SUCCESS(s)) { xsdk_log_write("FlashArcade: present begin failed %08X",(unsigned)s); return; }
        xsdk_gpu_resolve(address,width,height,colours[selected]);
        xsdk_present_end();
    }
}
int main(void) {
    xsdk_log_write("FlashArcade: boot; D-pad selects; A opens stub; Back exits");
    (void)xsdk_splash_show(SPLASH_MS);
    NTSTATUS s=xsdk_gpu_open();
    if (!NT_SUCCESS(s)) { xsdk_log_write("FlashArcade: GPU init failed %08X",(unsigned)s); return 1; }
    uint32_t w=0,h=0;
    s=xsdk_present_open(XSDK_DISPLAY_720P,BUFFERS,SWAP_INTERVAL,&w,&h);
    if (!NT_SUCCESS(s)) { xsdk_log_write("FlashArcade: display init failed %08X",(unsigned)s); xsdk_gpu_close(); return 1; }
    xsdk_log_write("FlashArcade: display ready %ux%u",(unsigned)w,(unsigned)h);
    run(w,h);
    xsdk_present_close();
    s=xsdk_gpu_close();
    xsdk_log_write("FlashArcade: exit; GPU close status %08X",(unsigned)s);
    return 0;
}
