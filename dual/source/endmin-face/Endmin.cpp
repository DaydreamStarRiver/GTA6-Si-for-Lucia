#define NOMINMAX
#include "nativecaller.h"
#include <cstdio>
#include <cmath>
#include "indices.h"
#include <algorithm>

constexpr uint64_t Jason = 0xFBF1DAE41545B75Dull;
static bool exists(Entity a) { return a.valid() && vh::invoke<BOOL>(0xD1F0E9882BD42914ull, a); }
static uint64_t model(Entity a) { return vh::invoke<uint64_t>(0x6DEF2C9A2589560Cull, a); }
static Vector3 pos(Entity a, int i) { return vh::invoke<Vector3>(0xCB97E35A7D305AF1ull, a, i); }

struct Pick { Entity id; uint64_t key; };
using Face = unsigned(__cdecl *)(
    float, float, float, float, float, float, float, float,
    float, float, float, float, float, float, float, float);
static Face sendFace = nullptr;
static void reset() {
    if (sendFace) sendFace(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
}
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
    auto send = (Face)GetProcAddress(GetModuleHandleW(nullptr), "lab_male16");
    if (!send) { for (;;) WAIT(10000); }
    sendFace = send;

    // Diagnostics are strictly opt-in via ENDMIN_FACE_LOG_CSV. Normal play opens no files.
    FILE* f = nullptr;
    wchar_t path[1000] = {};
    auto n = GetEnvironmentVariableW(L"ENDMIN_FACE_LOG_CSV", path, 950);
    if (n && n < 950) {
        f = _wfopen(path, L"wb");
        if (f) {
            fprintf(f, "ms,visible,angle,blink,A,I,U,E,O,mask,us,peers,dist,qalt,hx,hy,gaze,lid,brow,corner,shut,lift,tilt,lookSpeed,scans,poolCount,eyeSpan,eyeDepth,eyeDot\n");
            fflush(f);
        }
    }

    LARGE_INTEGER freq, begin, end;
    QueryPerformanceFrequency(&freq);
    auto sub = [](Vector3 a, Vector3 b) { a.x -= b.x; a.y -= b.y; a.z -= b.z; return a; };
    auto dot = [](Vector3 a, Vector3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; };
    auto len = [&](Vector3 a) { return sqrtf(dot(a, a)); };
    auto ease = [](float a) { a = std::clamp(a, 0.f, 1.f); return a * a * (3 - 2 * a); };
    float articulation=0, prev = 0, weights[5] = {};
    ULONGLONG then = 0;
    float hx = 0, hy = 0, envelope = 0, accent = 0;
    auto norm = [&](Vector3 p) {
        float l = std::max(.00001f, len(p));
        return Vector3{ p.x / l, p.y / l, p.z / l };
    };
    auto cross = [](Vector3 a, Vector3 b) {
        return Vector3{ a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x };
    };
    int eye[4] = { -1, -1, -1, -1 };
    Entity last{};
    ULONGLONG recheck = 0;
    float lookV = 0, lookSpeed = 0, tilt = 0, smile = 0, hold = 0;
    float peak = 1.67f;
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
        if (exists(a) && model(a) == Jason) peers[m++] = { a, Jason };
    };

    for (;;) {
        WAIT(0);
        QueryPerformanceCounter(&begin);
        auto now = GetTickCount64() - start;
        if (f && now > 600000) { fclose(f); f = nullptr; }
        if (now >= next && head >= count) {
            int kept = 0;
            for (int i = 0; i < m; i++)
                if (exists(peers[i].id) && model(peers[i].id) == Jason) peers[kept++] = peers[i];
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
        if (!tracking && enumeratePeds && now < meshUntil && now >= lostAt + 290) {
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

        float dbgSpan=0, dbgDepth=0, dbgDot=0, pitch = 0, angle = 0, dist = 0, alt = 0, gx = 0, gy = 0;
        int valid = 0, vis = 0;
        for (int j = 0; j < m; j++) {
            auto a = peers[j].id;
            if (!exists(a) || model(a) != Jason) continue;

            auto jaw = pos(a, 246), u = sub(pos(a, 247), jaw), root = pos(a, 245), v = sub(pos(a, 274), root);
            dist = len(sub(pos(a, 248), jaw));
            if (len(u) < .001f || len(v) < .001f) continue;
            auto dirAngle = [&](Vector3 x, Vector3 y) {
                return acosf(std::clamp(dot(x, y) / std::max(.0000001f, len(x) * len(y)), -1.f, 1.f)) * 57.29578f;
            };
            alt = dirAngle(sub(pos(a, 248), jaw), v);
            angle = dirAngle(u, v);
            vis = vh::invoke<BOOL>(0x805BFB3500369134ull, a) & 1;
            if (!vis) continue;
            if (!(a == last) || now >= recheck) {
                last = a;
                recheck = now + 800;
                constexpr int keys[] = {15,16,19,20};
                for(int i=0;i<4;i++) eye[i]=vh::invoke<int>(0x41A551CEC0BD72F7ull,a,hashes[keys[i]]);
            }
            if (std::all_of(eye, eye + 4, [](int i) { return i > 0 && i < 900; })) {
                // Male bind pose: local +X up, +Y anatomical left, -Z forward.
                // Use the eye baseline and head origin; undo the sockets' upward
                // offset (54.58 mm up, 68.75 mm forward) before measuring gaze.
                auto leftEye = pos(a, eye[0]), rightEye = pos(a, eye[2]);
                auto baseline = sub(leftEye, rightEye);
                const float span = dbgSpan = len(baseline);
                if (span < .035f || span > .095f) break;
                auto right = norm(sub(rightEye, leftEye));
                auto delta = sub(Vector3{(leftEye.x+rightEye.x)*.5f,
                    (leftEye.y+rightEye.y)*.5f, (leftEye.z+rightEye.z)*.5f}, root);
                auto diag = norm(sub(delta, Vector3{right.x*dot(delta,right),
                    right.y*dot(delta,right), right.z*dot(delta,right)}));
                auto ortho = norm(cross(right,diag));
                auto front = norm(Vector3{diag.x*.6875f-ortho.x*.5458f,
                    diag.y*.6875f-ortho.y*.5458f,diag.z*.6875f-ortho.z*.5458f});
                auto up = norm(cross(right,front));
                pitch = std::clamp(front.z, -.8f, .8f);
                for (int k : { 0, 2 }) {
                    auto ray = sub(pos(a, eye[k + 1]), pos(a, eye[k])); dbgDepth=len(ray); auto dir = norm(ray); dbgDot=dot(dir,front);
                    if (dbgDepth > .005f && dbgDepth < .025f && dbgDot > .4f) {
                        gx += dot(dir, right);
                        gy += dot(dir, up);
                        ++valid;
                    }
                }
            }
            break;
        }

        if (tracking && !vis) { poolHead = poolCount; lostAt = now; rescanAfter = now; tries = 0; }
        tracking = (vis != 0);
        float t = now * .001f, dt = std::clamp((now - then) * .001f, .005f, .10f);
        then = now;
        while (t > peak + .22f) peak += gaps[cycle++ % 9];
        float blink = ease((t - peak + .078f) / .078f) * ease((peak + .158f - t) / .123f);
        float x = (vis && dist > .088f && dist < .112f && angle < 60.f) ? std::clamp((angle - 32.59f) / 7.8f, 0.f, 1.f) : 0.f;
        float flow = std::clamp((x - prev) / dt * .080f, -1.f, 1.f);
        prev = x;
        envelope += (1 - expf(-dt / (x > envelope ? .095f : .29f))) * (x - envelope);
        accent += (1 - expf(-dt / .145f)) * (std::max(0.f, flow) - accent);
        float blend = 1 - expf(-dt / (flow > 0 ? .040f : .057f));
        // Low openings need enough time on I and U before the handoff to E and O.
        articulation += (1-expf(-dt/.052f))*(flow-articulation);
        float mid = ease((x-.018f) / .285f) * (1 - ease((x - .48f) / .42f));
        float spread = ease(.518f + .48f * articulation);
        float wide = ease((x - .32f) / .62f);
        float small = 1 - ease((x - .235f) / .27f);
        float goal[] = {
            wide * (.68f + .31f * spread),
            mid * spread * small,
            mid * (1 - spread) * small * 1.12f,
            mid * spread * (1 - small),
            mid * (1 - spread) * (1 - small) + wide * (.35f - .35f * spread)
        };
        float sum = 0;
        for (float a : goal) sum += a;
        float open = 0;
        for (int i = 0; i < 5; i++) {
            weights[i] += blend * (goal[i] / std::max(1.f, sum) - weights[i]);
            if (weights[i] < .005f) weights[i] = 0;
            open += weights[i];
        }

        // Independent response times keep the eyelids slightly behind the iris.
        const float oldX = hx, oldY = hy;
        auto chase = [&](float& z, float value, float tau) { z += (1 - expf(-dt / tau)) * (value - z); };
        chase(hx, valid ? std::clamp(gx / valid * 1.90f, -.84f, .84f) : 0.f, .054f);
        chase(hy, valid ? std::clamp(gy / valid * 1.72f, -.76f, .76f) : 0.f, .056f);
        chase(lookV, hy, .057f);
        chase(tilt, pitch, .16f);
        const float speed = std::hypot(hx - oldX, hy - oldY) / dt;
        chase(lookSpeed, valid ? ease((speed - .55f) / 3.85f) : 0.f, .115f);
        const float rest = 1 - ease(open / .52f), energy = ease(envelope / .55f);
        const float down = ease((-lookV - .04f) / .65f);
        const float up = ease((lookV + .02f) / .50f);
        const float focus = std::clamp(.44f * down + .38f * energy + .18f * ease((-tilt - .03f) / .4f), 0.f, 1.f);
        chase(hold, focus, focus > hold ? .12f : .32f);
        chase(smile, vis ? (.38f - .31f * hold) * (.55f + .45f * rest) * (1 - .78f * energy) : 0.f, .135f);
        const float lid = (1 - blink) * std::clamp(.22f + .56f * down - .19f * up - .09f * energy - .055f * lookSpeed, .0f, .76f);
        const float gentle = .062f * (1 - blink) * (1 - energy) * (.55f + smile);
        const float brow = .035f + .38f * hold;
        const float lift = .035f + .17f * up + .235f * accent + .115f * lookSpeed;
        const float corner = smile * (1 - .78f * open);
        const float shut = 0.f;
        auto mask = send(
            blink, weights[0], weights[1], weights[2], weights[3], weights[4],
            0.f, lid, 0.f, brow, lift, corner, .23f * hold * rest, gentle,
            hx * (1 - blink), hy * (1 - blink));
        if (mask & 255u) meshUntil = now + 200;
        if (f) {
            QueryPerformanceCounter(&end);
            fprintf(f, "%llu,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%u,%lld,%d,%.5f,%.3f,%.4f,%.4f,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%d,%d,%.5f,%.5f,%.4f\n",
                now, vis, angle, blink, weights[0], weights[1], weights[2], weights[3], weights[4],
                mask, (end.QuadPart - begin.QuadPart) * 1000000 / freq.QuadPart, m, dist, alt,
                hx, hy, valid, lid, brow, corner, shut, lift, tilt, lookSpeed, scans, poolCount, dbgSpan, dbgDepth, dbgDot);
        }
    }
}

BOOL APIENTRY DllMain(HMODULE h, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        scriptRegister(h, sample);
        unloadHandlerRegister(h, reset);
    } else if (reason == DLL_PROCESS_DETACH) {
        scriptUnregister(h);
    }
    return TRUE;
}
