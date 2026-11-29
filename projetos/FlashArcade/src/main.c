/* FlashArcade first native Xbox 360 XEX test.
 * Uses the same xsdk APIs as the upstream working template.
 * This is a launcher prototype only: no SWF runtime is integrated yet.
 */
#include <stdint.h>
#include "xsdk/gpu.h"
#include "xsdk/kernel.h"
#include "xsdk/log.h"
#include "xsdk/present.h"
#include "xsdk/splash.h"

enum {
    SPLASH_MS = 1200,
    BUFFERS = 2,
    SWAP_INTERVAL = 1,
    BEGIN_TIMEOUT_MS = 5000
};

static const uint32_t ids[] = { 1, 2, 3 };
static const uint32_t colours[] = { 0xFF183060, 0xFF603018, 0xFF184830 };
static const char *names[] = { "Papa's Pizzeria", "Garfield", "Flash collection" };
static int selected = 0;

static void run(uint32_t width, uint32_t height) {
    uint16_t previous = 0;
    for (;;) {
        INPUT_STATE input = { 0 };
        if (XamInputGetState(0, 0, &input) == ERROR_SUCCESS) {
            const uint16_t buttons = input.gamepad.buttons;
            const uint16_t pressed = buttons & (uint16_t)~previous;
            previous = buttons;

            if (pressed & INPUT_GAMEPAD_BACK)
                return;
            if (pressed & (INPUT_GAMEPAD_DPAD_RIGHT | INPUT_GAMEPAD_DPAD_DOWN)) {
                selected = (selected + 1) % 3;
                xsdk_log_write("FlashArcade: selected ID %04u - %s",
                    (unsigned)ids[selected], names[selected]);
            }
            if (pressed & (INPUT_GAMEPAD_DPAD_LEFT | INPUT_GAMEPAD_DPAD_UP)) {
                selected = (selected + 2) % 3;
                xsdk_log_write("FlashArcade: selected ID %04u - %s",
                    (unsigned)ids[selected], names[selected]);
            }
            if (pressed & INPUT_GAMEPAD_A) {
                xsdk_log_write("FlashArcade: launch requested ID %04u (%s); SWF runtime not yet linked",
                    (unsigned)ids[selected], names[selected]);
            }
        } else {
            previous = 0;
        }

        uint32_t address = 0;
        const NTSTATUS status = xsdk_present_begin(&address, BEGIN_TIMEOUT_MS);
        if (!NT_SUCCESS(status)) {
            xsdk_log_write("FlashArcade: xsdk_present_begin failed 0x%08X", (unsigned)status);
            return;
        }
        xsdk_gpu_resolve(address, width, height, colours[selected]);
        xsdk_present_end();
    }
}

int main(void) {
    xsdk_log_write("FlashArcade: boot; D-pad selects, A launches stub, Back exits");
    const NTSTATUS splash = xsdk_splash_show(SPLASH_MS);
    if (!NT_SUCCESS(splash))
        xsdk_log_write("FlashArcade: splash failed 0x%08X", (unsigned)splash);

    NTSTATUS status = xsdk_gpu_open();
    if (!NT_SUCCESS(status)) {
        xsdk_log_write("FlashArcade: GPU init failed 0x%08X", (unsigned)status);
        return 1;
    }

    uint32_t width = 0, height = 0;
    status = xsdk_present_open(XSDK_DISPLAY_720P, BUFFERS, SWAP_INTERVAL, &width, &height);
    if (!NT_SUCCESS(status)) {
        xsdk_log_write("FlashArcade: display init failed 0x%08X", (unsigned)status);
        (void)xsdk_gpu_close();
        return 1;
    }
    xsdk_log_write("FlashArcade: display ready %ux%u", (unsigned)width, (unsigned)height);
    run(width, height);
    xsdk_present_close();
    status = xsdk_gpu_close();
    xsdk_log_write("FlashArcade: exit; GPU close status 0x%08X", (unsigned)status);
    return 0;
}
