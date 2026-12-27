#define NOMINMAX
#include "nativecaller.h"
#include <cstdio>
#include <cmath>

using Update = unsigned(__cdecl *)(unsigned);
static Update fp = nullptr;
static void reset() { if (fp) fp(0); }

static void step() {
    fp = (Update)GetProcAddress(GetModuleHandleW(nullptr), "lab_fp_v2");
    if (!fp) { for (;;) WAIT(10000); }

    FILE* f = nullptr;
    wchar_t path[1000] = {};
    auto n = GetEnvironmentVariableW(L"ENDMIN_FP_LOG_CSV", path, 950);
    if (n && n < 950) {
        f = _wfopen(path, L"wb");
    }

    unsigned last = 0, prev = 0, t = 0;
    for (;;) {
        WAIT(0);
        unsigned actor = 0;
        float dist = 100.f;
        auto a = vh::invoke<Entity>(0x6471F11FF69D8A77ull);
        if (a.valid() && vh::invoke<BOOL>(0xD1F0E9882BD42914ull, a)) {
            auto key = vh::invoke<uint64_t>(0x6DEF2C9A2589560Cull, a);
            actor = key == 0xFBF1DAE41545B75Dull ? 2u : key == 0x6B13B6B43F959856ull ? 1u : 0u;
            if (actor) {
                auto h = vh::invoke<Vector3>(0xCB97E35A7D305AF1ull, a, actor == 1 ? 217 : 218);
                auto c = vh::invoke<Vector3>(0x13D4BE90ACAD1FDAull);
                float x = h.x - c.x, y = h.y - c.y, z = h.z - c.z;
                if (h.x != 0 || h.y != 0) dist = sqrtf(x * x + y * y + z * z);
            }
        }
        unsigned selector = dist < .315f ? actor : 0u;
        unsigned mask = fp(selector);
        if (f && (!(++t % 30) || mask != last || prev != selector)) {
            fprintf(f, "%u,%u,%.4f,%u,%x\n", t, actor, dist, selector, mask);
            fflush(f);
        }
        last = mask;
        prev = selector;
    }
}

BOOL APIENTRY DllMain(HMODULE h, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        scriptRegister(h, step);
        unloadHandlerRegister(h, reset);
    } else if (reason == DLL_PROCESS_DETACH) {
        scriptUnregister(h);
    }
    return TRUE;
}
