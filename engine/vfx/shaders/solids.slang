#include "words.slang"
// Lists the particles that are solid models, by model.
#include "sdl.slangh"
#include "exact.slang"
#include "show.slang"

struct Particle
{
    float3 pos; float age;
    float3 vel; float life;
    uint id; uint slot; uint trail; uint note;
    float3 was; uint spare;
};
struct Solid { float4 place; float4 turn; float4 color; };

COMPUTE_UNIFORM(Show, show, 0);
COMPUTE_UNIFORM(uint4, room, 1);        // Models, and solids there is room for in each.
COMPUTE_READ(StructuredBuffer<uint>, book, 0);
COMPUTE_READ(StructuredBuffer<uint>, looks, 1);
COMPUTE_READ(StructuredBuffer<Particle>, pool, 2);
COMPUTE_WRITE(RWStructuredBuffer<Solid>, solids, 0);
COMPUTE_WRITE(RWStructuredBuffer<ATOMIC_UINT>, args, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, work, 2);

float book_f(uint at) { return asfloat(book[at]); }
float look_f(uint slot, uint word) { return asfloat(looks[slot * 32 + word]); }
float4 four(uint at) { return asfloat(uint4(book[at], book[at + 1], book[at + 2], book[at + 3])); }

[shader("compute")]
[numthreads(64, 1, 1)]
void solids_cs(uint3 thread : SV_DispatchThreadID)
{
    if (thread.x >= work[0]) return;
    Particle p = pool[thread.x];
    if (p.slot == NONE || looks[p.slot * 32] == 0) return;
    uint slot = p.slot, row = looks[slot * 32 + 1], flat = looks[slot * 32 + 2];
    if (book[row] != 4 || p.age < show.eye.w * STEP) return;
    uint model = uint(book_f(row + 48));
    if (model >= room.x) return;
    float age = max(p.age - show.eye.w * STEP, 0.0), t = saturate(age / p.life) * 63, scale = look_f(slot, 11);
    uint key = looks[slot * 32 + 3], i = min(uint(t), 62);
    float grown = 1;
    float4 c = 1;
    if (book[row + 46] != NONE) { uint o = flat + book[flat + 12] + book[row + 46] + i; grown = lerp(book_f(o), book_f(o + 1), t - float(i)); }
    if (book[row + 47] != NONE) { uint o = flat + book[flat + 12] + book[row + 47] + i * 4; c = lerp(four(o), four(o + 4), t - float(i)); }
    float tint = (book[row + 2] & 16) != 0 ? unit(scramble(looks[slot * 32 + 4], p.id & 255, FOR_TINT).x) : unit(scramble(key, p.id, FOR_TINT).x);
    c *= lerp(four(row + 52), four(row + 56), tint) * float4(look_f(slot, 16), look_f(slot, 17), look_f(slot, 18), look_f(slot, 19));
    float size = lerp(book_f(row + 40), book_f(row + 41), roll(key, p.id, FOR_START).z) * grown * look_f(slot, 20) * scale;
    float3 turned = roll(key, p.id, FOR_TURN), spread = roll(key, p.id, FOR_SPREAD);
    float angle = lerp(book_f(row + 42), book_f(row + 43), turned.x) + lerp(book_f(row + 44), book_f(row + 45), turned.y) * age;
    // The axis it tumbles around, as in `Run.draw` of `engine/fx`.
    float2 around = turn(spread.x);
    float h = 2 * spread.y - 1, w = sqrt(max(1 - h * h, 0.0));
    float3 at = lerp(p.pos, p.was, show.eye.w) * scale;
    if ((book[row + 2] & 2) != 0) at = spun(float4(look_f(slot, 12), look_f(slot, 13), look_f(slot, 14), look_f(slot, 15)), at) + float3(look_f(slot, 8), look_f(slot, 9), look_f(slot, 10));
    // Outside of the view, with room for a model that is a unit wide.
    [unroll] for (uint k = 0; k < 5; k++) if (dot(show.planes[k].xyz, at) + show.planes[k].w < -size) return;
    uint n;
    VFX_ADD_OLD(args[model * 5 + 1], 1, n);
    if (n >= room.y) { ATOMIC_ADD(args[model * 5 + 1], uint(-1)); return; }
    Solid s;
    s.place = float4(at, size);
    float half_angle = angle * PI;
    s.turn = float4(float3(w * around.x, h, w * around.y) * sin(half_angle), cos(half_angle));
    s.color = float4(c.rgb * book_f(row + 60) * look_f(slot, 21), c.a);
    solids[model * room.y + n] = s;
}
