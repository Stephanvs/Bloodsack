// Casts the rays of a list and writes down all that `rays.slangh` says about each.
#define RAYS_TEXTURES 0
#define RAYS_BUFFERS 2
#define RAYS_LOST 1
#include "../../../engine/rays/shaders/rays.slangh"

struct Ask { float3 from_; float far; float3 way; uint meets; float wide; float spread; uint asks; uint steps; };
struct Answer
{
    float far; uint thing; uint tri; uint flags;    // 1: something is met, 2: its back, 4: `trace_any` says so, 8: `lost` from there on
    float3 at; uint surface;
    float3 normal; float roughness;
    float3 flat_normal; float metallic;
    float4 base;
    float3 glow; uint kind;
    float3 color; float there;
    float3 plain_glow; float unused;
};
COMPUTE_READ(StructuredBuffer<Ask>, asks, 5);
COMPUTE_WRITE(RWStructuredBuffer<Answer>, answers, 0);
struct Mine { uint count; uint a; uint b; uint c; };
COMPUTE_UNIFORM(Mine, mine, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void probe_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= mine.count) return;
    Ask q = asks[id.x];
    Ray r = ray(q.from_, q.way);
    r.far = q.far;
    r.meets = q.meets;
    r.wide = q.wide;
    r.spread = q.spread;
    r.asks = q.asks;
    r.steps = q.steps;
    Hit h = trace_closest(r);
    Answer a = (Answer)0;
    a.far = h.far;
    a.thing = h.thing;
    a.tri = h.tri;
    a.flags = (met(h) ? 1 : 0) | (h.back ? 2 : 0) | (trace_any(r) ? 4 : 0) | (h.lost << 3);
    if (met(h)) {
        Found f = surface_at(r, h);
        Plain p = plain_at(r, h);
        a.at = f.at;
        a.surface = f.surface;
        a.normal = f.normal;
        a.roughness = f.roughness;
        a.flat_normal = f.flat_normal;
        a.metallic = f.metallic;
        a.base = float4(f.base, f.alpha);
        a.glow = f.glow;
        a.kind = f.kind;
        a.color = p.color;
        a.there = p.there;
        a.plain_glow = p.glow;
    }
    answers[id.x] = a;
}
