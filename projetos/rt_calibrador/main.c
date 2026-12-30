#include <stdint.h>
#include "xsdk/gpu.h"
#include "xsdk/kernel.h"
#include "xsdk/log.h"
#include "xsdk/present.h"

/* RT calibration prototype. Local filter only; does not change system input. */
static unsigned filter_rt(unsigned raw, unsigned dead)
{
    if (raw <= dead) return 0;
    return (raw - dead) * 255u / (255u - dead);
}

int main(void)
{
    uint32_t width = 0, height = 0;
    unsigned dead = 90, last_raw = 256, last_dead = 256;
    int stick_latched = 0;
    if (!NT_SUCCESS(xsdk_gpu_open())) return 1;
    if (!NT_SUCCESS(xsdk_present_open(XSDK_DISPLAY_720P, 2, 1, &width, &height))) {
        xsdk_gpu_close();
        return 1;
    }
    for (;;) {
        INPUT_STATE input = {0};
        uint32_t address;
        if (XamInputGetState(0, 0, &input) != ERROR_SUCCESS) {
            input = (INPUT_STATE){0};
            stick_latched = 0;
        }
        if (input.gamepad.buttons & INPUT_GAMEPAD_BACK) break;
        int x = input.gamepad.thumb_lx;
        if (x > 18000 && !stick_latched) {
            if (dead < 250) dead += 5;
            stick_latched = 1;
        } else if (x < -18000 && !stick_latched) {
            if (dead >= 5) dead -= 5;
            stick_latched = 1;
        }
        if (x > -8000 && x < 8000) stick_latched = 0;
        unsigned raw = input.gamepad.right_trigger;
        unsigned filtered = filter_rt(raw, dead);
        if (raw != last_raw || dead != last_dead) {
            xsdk_log_write("RT raw=%u filtered=%u dead=%u", raw, filtered, dead);
            last_raw = raw;
            last_dead = dead;
        }
        if (!NT_SUCCESS(xsdk_present_begin(&address, 5000))) break;
        /* Red = raw; green = filtered; blue = deadzone setting. */
        xsdk_gpu_resolve(address, width, height,
            0xFF000000u | (raw << 16) | (filtered << 8) | dead);
        xsdk_present_end();
    }
    xsdk_present_close();
    xsdk_gpu_close();
    return 0;
}
