#!/usr/bin/env python3
"""Experimental second Xbox pad -> GameCube channel 1. Run after prepare."""
import sys
from pathlib import Path
root = Path(sys.argv[1])
def replace(s, a, b):
    if s.count(a) != 1:
        raise SystemExit("pad2: expected exactly one anchor: " + repr(a))
    return s.replace(a, b, 1)

host = Path(sys.argv[2]) / "console/xsdk/main.cpp"
s = host.read_text()
s = replace(s, 'void* controllerThread(void*)', 'extern "C" void re4_pad_live_second(const Re4CorePad*);\nvoid* controllerThread(void*)')
s = replace(s, '        re4_core_pad(&pad);', '''        // Second connected Xbox user, independent of the primary pad.
        Re4CorePad pad2 = {};
        bool secondConnected = false;
        for (int u = 0; u < 4; ++u) {
            if (u == user) continue;
            INPUT_STATE state2 = {};
            if (XamInputGetState((uint32_t)u, 0, &state2) != 0) continue;
            const INPUT_GAMEPAD& g2 = state2.gamepad;
            L360Gamepad x2 = {};
            x2.buttons = g2.buttons;
            x2.leftTrigger = g2.left_trigger;
            x2.rightTrigger = g2.right_trigger;
            x2.lx = g2.thumb_lx; x2.ly = g2.thumb_ly;
            x2.rx = g2.thumb_rx; x2.ry = g2.thumb_ry;
            l360_map_gamepad(x2, &pad2);
            secondConnected = true;
            break;
        }
        re4_pad_live_second(secondConnected ? &pad2 : nullptr);
        re4_core_pad(&pad);''')
host.write_text(s)
p = root / "port/whole/runtime/pad.cpp"
s = p.read_text()
s = replace(s, 'u32 PADRead(PADStatus* status)', '''// Independent channel 1, written by the Xbox host and sampled by PADRead.
static std::mutex g_secondLock;
static Re4CorePad g_second = {};
static bool g_secondConnected = false;
void re4_pad_live_second(const Re4CorePad* pad)
{
    std::lock_guard<std::mutex> lock(g_secondLock);
    g_secondConnected = pad != nullptr;
    if (pad) g_second = *pad;
}

u32 PADRead(PADStatus* status)''')
s = replace(s, '''    for (int i = 1; i < 4; i++) {
        status[i].err = kNoController;
    }''', '''    for (int i = 1; i < 4; i++) {
        status[i].err = kNoController;
    }
    {
        std::lock_guard<std::mutex> lock(g_secondLock);
        if (g_secondConnected) {
            status[1].err = 0;
            status[1].button = g_second.buttons;
            status[1].stickX = g_second.stickX;
            status[1].stickY = g_second.stickY;
            status[1].substickX = g_second.substickX;
            status[1].substickY = g_second.substickY;
            status[1].triggerLeft = g_second.triggerL;
            status[1].triggerRight = g_second.triggerR;
            status[1].analogA = (g_second.buttons & 0x0100) ? 255 : 0;
            status[1].analogB = (g_second.buttons & 0x0200) ? 255 : 0;
        }
    }''')
p.write_text(s)
print("pad2: Xbox second controller routed to GameCube channel 1")

# Export a stable snapshot for the game code; the original game has no global Joy.
with p.open("a") as f:
    f.write(r"""
struct L360PadSnapshot {
    unsigned int on;
    int err, stickX, stickY, substickX, substickY, triggerLeft, triggerRight;
};
extern "C" void re4_pad2_snapshot(L360PadSnapshot* out)
{
    PADStatus status[4] = {};
    PADRead(status);
    const PADStatus& p = status[1];
    out->on = p.button;
    out->err = p.err;
    out->stickX = p.stickX; out->stickY = p.stickY;
    out->substickX = p.substickX; out->substickY = p.substickY;
    out->triggerLeft = p.triggerLeft; out->triggerRight = p.triggerRight;
}
""")
