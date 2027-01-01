#include "ground.slangh"

VERTEX_FRAME;
#ifdef GROUND_INLINE_PATCHES
struct InlineGround { Ground value; float4 patches[192]; };
VERTEX_UNIFORM(InlineGround, inline_ground, 1);
#define ground inline_ground.value
#else
VERTEX_UNIFORM(Ground, ground, 1);
#endif
VERTEX_UNIFORM(float4x4, shadow_clip, 2);
VERTEX_STORAGE(StructuredBuffer<float>, heights, 0);
FRAGMENT_STORAGE(StructuredBuffer<float>, history, 0);


float at(int x, int z)
{
    int n = int(ground.grid.x);
    return heights[clamp(z, 0, n) * (n + 1) + clamp(x, 0, n)];
}
float sample_height(float2 uv)
{
    uv = clamp(uv, 0, ground.grid.x);
    int2 cell = min(int2(uv), int(ground.grid.x) - 1);
    float2 f = uv - cell;
    float a = at(cell.x, cell.y), d = at(cell.x + 1, cell.y + 1);
    return f.x >= f.y ? a + (at(cell.x + 1, cell.y) - a) * f.x + (d - at(cell.x + 1, cell.y)) * f.y
                     : a + (at(cell.x, cell.y + 1) - a) * f.y + (d - at(cell.x, cell.y + 1)) * f.x;
}
float3 normal_at(int x, int z)
{
    int n = int(ground.grid.x);
    int w = max(x - 1, 0), e = min(x + 1, n), a = max(z - 1, 0), b = min(z + 1, n);
    return normalize(float3(-(at(e, z) - at(w, z)) / ((e - w) * ground.grid.y), 1,
                            -(at(x, b) - at(x, a)) / ((b - a) * ground.grid.y)));
}
float3 normal(float2 uv)
{
    int2 cell = min(int2(clamp(uv, 0, ground.grid.x)), int(ground.grid.x) - 1);
    float2 f = uv - cell;
    return normalize(lerp(lerp(normal_at(cell.x, cell.y), normal_at(cell.x + 1, cell.y), f.x),
                          lerp(normal_at(cell.x, cell.y + 1), normal_at(cell.x + 1, cell.y + 1), f.x), f.y));
}
float3 move(float4 rows[3], float3 p) { return float3(dot(rows[0], float4(p, 1)), dot(rows[1], float4(p, 1)), dot(rows[2], float4(p, 1))); }
float3 turn(float4 rows[3], float3 p) { return float3(dot(rows[0].xyz, p), dot(rows[1].xyz, p), dot(rows[2].xyz, p)); }



// The same vertex rule as worlds.Terrain.vertex: odd grid points approach the next coarser triangle.
float3 point_with(uint id, Ground choice, out bool open, out float2 uv)
{
    uint cells = uint(choice.patch.w), step = uint(choice.patch.z);
    uint quad = id / 6, corner = id % 6;
    uint2 offset = corner == 0 || corner == 3 ? uint2(0, 0) : corner == 1 || corner == 5 ? uint2(1, 1) : corner == 2 ? uint2(1, 0) : uint2(0, 1);
    uint2 base = uint2(choice.patch.xy) + uint2(quad % cells, quad / cells) * step;
    float count = heights[asuint(choice.grid.z) + (base.y / step) * uint(choice.grid.w) + base.x / step];
    open = count > 0 && count * 2 >= step * step;
    uint2 grid = base + offset * step;
    float distance = max(length(float2(grid) * choice.grid.y - choice.eye.xy), choice.morph.z);
    float k = saturate((distance - choice.morph.x) / max(choice.morph.y - choice.morph.x, 1e-8));
    uv = float2(grid) - float2((grid / step) & 1) * (step * k);
    float2 low = floor(uv / step) * step, f = (uv - low) / step;
    float a = sample_height(low), d = sample_height(low + step);
    float h = f.x >= f.y ? a + (sample_height(low + float2(step, 0)) - a) * f.x + (d - sample_height(low + float2(step, 0))) * f.y
                        : a + (sample_height(low + float2(0, step)) - a) * f.y + (d - sample_height(low + float2(0, step))) * f.x;
    return float3(uv.x * choice.grid.y, h, uv.y * choice.grid.y);
}

float3 point(uint id, out bool open, out float2 uv) { return point_with(id, ground, open, uv); }

[shader("vertex")]
Seen ground_vs(uint id : SV_VertexID)
{
    bool open; float2 uv;
    float3 local = point(id, open, uv), world = move(ground.now, local);
    Seen o;
    o.pos = open ? float4(0, 0, 0, 1) : mul(vframe.to_clip, float4(world, 1));
    o.normal = turn(ground.now, normal(uv));
    o.now = mul(vframe.to_clip_now, float4(world, 1)).xyw;
    o.last = mul(vframe.to_clip_last, float4(move(ground.last, local), 1)).xyw;
    o.grid = float4(uv, local.y, normal(uv).y);
    return o;
}

[shader("vertex")]
float4 ground_shadow_vs(uint id : SV_VertexID) : SV_Position
{
    bool open; float2 uv;
    float3 local = point(id, open, uv);
    return open ? float4(0, 0, 0, 1) : mul(shadow_clip, float4(move(ground.now, local), 1));
}

[shader("fragment")]
Out ground_fs(Seen i) { return plain(i, history); }
