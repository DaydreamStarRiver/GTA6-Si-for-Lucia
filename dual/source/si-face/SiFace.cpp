#define NOMINMAX
#include "nativecaller.h"
#include <cstdio>
#include <cmath>
#include <algorithm>

constexpr uint64_t Lucia = 0x6B13B6B43F959856ull;
static bool exists(Entity a) { return a.valid() && vh::invoke<BOOL>(0xD1F0E9882BD42914ull, a); }
static uint64_t model(Entity a) { return vh::invoke<uint64_t>(0x6DEF2C9A2589560Cull, a); }
static Vector3 pos(Entity a, int i) { return vh::invoke<Vector3>(0xCB97E35A7D305AF1ull, a, i); }

struct Pick { Entity id; uint64_t key; };
using Face = unsigned (__cdecl *)(float, float, float, float);
static Face sendFace = nullptr;
static void reset() { if (sendFace) sendFace(0, 0, 0, 0); }

static SRWLOCK guard = SRWLOCK_INIT;
static Entity ring[128];
static unsigned cursor = 0;

static void see(uint64_t, const uint64_t* a, int n, const uint64_t*) {
    if (!a || n < 2 || (!a[0] && !a[1])) return;
    if (TryAcquireSRWLockExclusive(&guard)) {
        ring[cursor++ % 128] = { a[0], a[1] };
        ReleaseSRWLockExclusive(&guard);
    }
}

static void sample() {
    auto send = (Face)GetProcAddress(GetModuleHandleW(nullptr), "si_face_v4");
    if (!send) { for (;;) WAIT(10000); }
    sendFace = send;

    // Optional diagnostic CSV logging only when SI_FACE_LOG_CSV is explicitly set.
    FILE* f = nullptr;
    wchar_t logPath[1000] = {};
    auto n = GetEnvironmentVariableW(L"SI_FACE_LOG_CSV", logPath, 950);
    if (n && n < 950) {
        f = _wfopen(logPath, L"wb");
        if (f) { fprintf(f, "ms,visible,angle,blink,wide,round,open,mask,us,candidates,scans,poolCount\n"); fflush(f); }
    }

    LARGE_INTEGER freq, begin, end;
    QueryPerformanceFrequency(&freq);
    auto sub = [](Vector3 a, Vector3 b) { a.x -= b.x; a.y -= b.y; a.z -= b.z; return a; };
    auto dot = [](Vector3 a, Vector3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; };
    auto len = [&](Vector3 a) { return sqrtf(dot(a, a)); };
    auto ease = [](float a) { a = std::clamp(a, 0.f, 1.f); return a * a * (3 - 2 * a); };

    float prev = 0, w = 0, r = 0, o = 0;
    ULONGLONG then = 0;
    float peak = 2.55f;
    int cycle = 0;
    const float gaps[] = { 3.6f, 2.37f, 4.25f, 2.8f, 3.96f, 2.10f, 2.85f, 3.35f, 1.97f };

    WAIT(0);
    nativeWatch(0xD1F0E9882BD42914ull, see);
    // The script can swap a hidden player for a cutscene double without
    // calling DOES_ENTITY_EXIST on the latter. Read the pool only on loss.
    auto enumeratePeds = reinterpret_cast<decltype(&worldGetAll)>(
        GetProcAddress(GetModuleHandleW(L"ViceHook.dll"), "worldGetAll"));
    static Entity pool[1024];
    int poolHead = 0, poolCount = 0, scans = 0;
    ULONGLONG rescanAfter = 0;
    bool tracking = false;
    ULONGLONG lostAt = 0, meshUntil = 0;
    int lastPeers = 0, tries = 0;
    static Entity all[128];
    Pick peers[12] = {};
    int m = 0, count = 0, head = 0;
    ULONGLONG start = GetTickCount64(), next = 0, flush = 0;

    auto remember = [&](Entity a) {
        if (!a.valid() || m >= 12) return;
        for (int j = 0; j < m; j++) if (a == peers[j].id) return;
        if (exists(a) && model(a) == Lucia) peers[m++] = { a, Lucia };
    };

    for (;;) {
        WAIT(0);
        QueryPerformanceCounter(&begin);
        auto now = GetTickCount64() - start;
        if (f && now > 600000) { fclose(f); f = nullptr; }

        if (now >= next && head >= count) {
            int kept = 0;
            for (int i = 0; i < m; i++)
                if (exists(peers[i].id) && model(peers[i].id) == Lucia) peers[kept++] = peers[i];
            m = kept;
            remember(vh::invoke<Entity>(0x6471F11FF69D8A77ull));
            count = 0;
            head = 0;
            if (TryAcquireSRWLockExclusive(&guard)) {
                count = (int)std::min(128u, cursor);
                memcpy(all, ring, count * sizeof(Entity));
                cursor = 0;
                ReleaseSRWLockExclusive(&guard);
            }
            next = now + (m ? 800 : 225);
        }

        for (int i = 0; head < count && i < 24; i++) {
            if (std::find(all, all + head, all[head]) == all + head) remember(all[head]);
            head++;
        }
        if (m < lastPeers) { rescanAfter = now; tries = 0; }
        lastPeers = m;
        // Let script events find new peds first. Only scan a resident character.
        // Do not poll hidden stand-ins at frame rate, or scan both pools in sync.
        if (!tracking && enumeratePeds && now < meshUntil && now >= lostAt + 505) {
            if (poolHead >= poolCount && now >= rescanAfter) {
                poolHead = 0;
                poolCount = std::clamp(enumeratePeds(VH_WORLD_PEDS, pool, 1024), 0, 1024);
                ++scans;
                ++tries;
                rescanAfter = now + (m >= 2 ? 12000 : (tries == 1 ? 1450 : tries == 2 ? 3900 : 9500));
            }
            for (int i=0; i<16 && poolHead<poolCount; ++i) remember(pool[poolHead++]);
        }
        if (f && now >= flush) { fflush(f); flush = now + 500; }

        float angle = 0;
        int vis = 0;
        for (int j = 0; j < m; j++) {
            auto a = peers[j].id;
            if (!exists(a) || model(a) != Lucia) continue;
            auto jaw = pos(a, 249), u = sub(pos(a, 250), jaw), v = sub(pos(a, 283), pos(a, 248));
            if (std::abs(len(sub(pos(a, 251), jaw)) - .1055f) > .0025f || len(u) < .001f || len(v) < .001f) continue;
            float q = acosf(std::clamp(dot(u, v) / (len(u) * len(v)), -1.f, 1.f)) * 57.29578f;
            if (!(q > 21 && q < 65)) continue;
            angle = q;
            vis = vh::invoke<BOOL>(0x805BFB3500369134ull, a) & 1;
            if (vis) break;
        }

        if (tracking && !vis) { poolHead = poolCount; lostAt = now; rescanAfter = now; tries = 0; }
        tracking = (vis != 0);
        float t = now * .001f;
        float dt = std::clamp((now - then) * .001f, .005f, .10f);
        then = now;
        while (t > peak + .22f) peak += gaps[cycle++ % 9];
        float blink = ease((t - peak + .105f) / .105f) * ease((peak + .218f - t) / .154f);

        float x = std::clamp((angle - 30.5f) / 13.f, 0.f, 1.f);
        float flow = std::clamp((x - prev) / dt * .11f, -1.f, 1.f);
        prev = x;
        float blend = 1 - expf(-dt / .042f);
        float mid = ease(x / .32f) * (1 - ease((x - .38f) / .45f));
        float spread = ease(.52f + .52f * flow);
        w += blend * (mid * spread * .94f - w);
        r += blend * (mid * (1 - spread) * .97f - r);
        o += blend * (ease((x - .33f) / .62f) * .85f - o);
        if (w < .01f) w = 0;
        if (r < .01f) r = 0;
        if (o < .01f) o = 0;

        auto mask = send(blink, w, r, o);
        if (mask & 255u) meshUntil = now + 200;
        if (f) {
            QueryPerformanceCounter(&end);
            fprintf(f, "%llu,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%u,%lld,%d,%d,%d\n",
                now, vis, angle, blink, w, r, o, mask,
                (end.QuadPart - begin.QuadPart) * 1000000 / freq.QuadPart, count, scans, poolCount);
        }
    }
}

BOOL APIENTRY DllMain(HMODULE h, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) { scriptRegister(h, sample); unloadHandlerRegister(h, reset); }
    else if (reason == DLL_PROCESS_DETACH) { scriptUnregister(h); }
    return TRUE;
}
