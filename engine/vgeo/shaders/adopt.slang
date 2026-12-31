// Makes instances out of the renderer's: `Instance` in `engine/render/shaders/solid.slang`. The copies of one model stand side by side
// there, so one dispatch takes all of them, and the CPU looks at none.
#include "sdl.slangh"
struct Step { uint from; uint count; uint to; uint model; uint first_root; uint roots; uint step; uint unused; };
COMPUTE_UNIFORM(Step, step, 0);
COMPUTE_READ(StructuredBuffer<float4>, things, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, instances, 0);

static const uint THING_ROWS = 10;
static const uint INSTANCE_ROWS = 12;
static const float THINNEST = 0.0001;

struct Place { float3 x; float3 y; float3 z; float3 at; float scale; float3 stretch; bool shown; };

// Takes a matrix apart that stretches along the axes of the model and then turns.
Place place_at(uint row)
{
    float4 a = things[row], b = things[row + 1], c = things[row + 2];
    Place p;
    p.x = float3(a.x, b.x, c.x);
    p.y = float3(a.y, b.y, c.y);
    p.z = float3(a.z, b.z, c.z);
    p.at = float3(a.w, b.w, c.w);
    float3 sizes = float3(length(p.x), length(p.y), length(p.z));
    p.scale = max(sizes.x, max(sizes.y, sizes.z));
    // Nothing is shown of a thing without a size, or with numbers that are none.
    p.shown = p.scale > 1e-15 && p.scale < 1e15 && all(abs(p.at) < 1e15);
    if (!p.shown) {
        p.x = float3(1, 0, 0);
        p.y = float3(0, 1, 0);
        p.z = float3(0, 0, 1);
        p.at = 0;
        p.scale = 1;
        p.stretch = 1;
        return p;
    }
    // One that is flat as paper has two axes left, and they say where the third one is.
    float least = p.scale * THINNEST;
    p.stretch = max(sizes / p.scale, THINNEST);
    p.x = sizes.x > least ? p.x / sizes.x : 0;
    p.y = sizes.y > least ? p.y / sizes.y : 0;
    p.z = sizes.z > least ? p.z / sizes.z : 0;
    if (sizes.x <= least) p.x = cross(p.y, p.z);
    if (sizes.y <= least) p.y = cross(p.z, p.x);
    if (sizes.z <= least) p.z = cross(p.x, p.y);
    // Two of them are gone, so any that stand across the last one will do.
    float3 left = p.x + p.y + p.z;
    if (dot(p.x, p.x) < 0.5 || dot(p.y, p.y) < 0.5 || dot(p.z, p.z) < 0.5) {
        float3 side = normalize(cross(left, abs(left.y) < 0.9 * length(left) ? float3(0, 1, 0) : float3(1, 0, 0)));
        float3 way = normalize(left);
        if (sizes.x > least) { p.x = way; p.y = side; p.z = cross(p.x, p.y); }
        else if (sizes.y > least) { p.y = way; p.z = side; p.x = cross(p.y, p.z); }
        else { p.z = way; p.x = side; p.y = cross(p.z, p.x); }
    }
    return p;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void adopt_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= step.count) return;
    uint from = (step.from + id.x) * THING_ROWS;
    uint to = (step.to + id.x) * INSTANCE_ROWS;
    Place now = place_at(from);
    Place then = place_at(from + 3);
    uint4 ids = asuint(things[from + 7]);
    uint4 more = asuint(things[from + 8]);
    // 1 is shown, 2 without holes, 16 new here, 32 mirrored, and from bit 8 on those from whom it is hidden.
    uint flags = (now.shown ? 1 : 0) | 2 | (((more.z & 1) != 0 || !then.shown) ? 16 : 0) | ((more.z & 2) != 0 ? 32 : 0) | (more.z & 0xFF00);
    instances[to] = float4(now.x, now.at.x);
    instances[to + 1] = float4(now.y, now.at.y);
    instances[to + 2] = float4(now.z, now.at.z);
    instances[to + 3] = float4(then.x, then.at.x);
    instances[to + 4] = float4(then.y, then.at.y);
    instances[to + 5] = float4(then.z, then.at.z);
    instances[to + 6] = float4(now.scale, then.scale, 1 / now.scale, 1 / then.scale);
    instances[to + 7] = asfloat(uint4(step.model, 0xFFFFFFFF, ids.z, ids.w));
    instances[to + 8] = asfloat(uint4(step.step, flags, step.from + id.x, step.first_root + id.x * step.roots));
    instances[to + 9] = things[from + 9];
    instances[to + 10] = float4(now.stretch, 0);
    instances[to + 11] = float4(1 / now.stretch, 0);
}
