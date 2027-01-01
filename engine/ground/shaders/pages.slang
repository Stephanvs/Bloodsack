#define PAGE_LAYERS
#include "ground.slangh"
#include "pages.slangh"

VERTEX_FRAME;
#ifdef GROUND_INLINE_PATCHES
struct InlineGround { Ground value; float4 patches[192]; };
VERTEX_UNIFORM(InlineGround, inline_ground, 1);
#define ground inline_ground.value
#else
VERTEX_UNIFORM(Ground, ground, 1);
#endif
VERTEX_UNIFORM(float4x4, shadow_clip, 2);
VERTEX_UNIFORM(PageField, field, 3);
VERTEX_STORAGE(StructuredBuffer<uint>, raw, 0);
VERTEX_STORAGE(StructuredBuffer<uint>, table, 1);
FRAGMENT_STORAGE(StructuredBuffer<uint>, history, 0);
FRAGMENT_UNIFORM(PageField, ffield, 2);

float3 page_move(float4 rows[3], float3 p) { return float3(dot(rows[0], float4(p, 1)), dot(rows[1], float4(p, 1)), dot(rows[2], float4(p, 1))); }
float3 page_turn(float4 rows[3], float3 p) { return float3(dot(rows[0].xyz, p), dot(rows[1].xyz, p), dot(rows[2].xyz, p)); }
WGSL_INLINE float3 page_point_with(uint id, Ground choice, PageField selected, out bool open, out float2 uv)
{
    uint cells = uint(choice.patch.w), step = uint(choice.patch.z), quad = id / 6, corner = id % 6;
    uint2 offset = corner == 0 || corner == 3 ? uint2(0, 0) : corner == 1 || corner == 5 ? uint2(1, 1) : corner == 2 ? uint2(1, 0) : uint2(0, 1);
    uint2 base = uint2(choice.patch.xy) + uint2(quad % cells, quad / cells) * step;
    open = false;
    uint2 grid = base + offset * step;
    if (selected.range.w < 0) {
        uint slot = uint(-selected.range.w), at = (slot - 1) * 46752;
        uint level = raw[at + 3], stride = 1u << level;
        uint2 page = uint2(raw[at + 4], raw[at + 5]);
        uint2 local_cell = base / stride - page * 128;
        uint cell_at = (local_cell.y + 1) * 130 + local_cell.x + 1;
        uint word = raw[at + 17177 + cell_at / 2], count = (word >> ((cell_at & 1) * 16)) & 65535;
        open = count > 0 && count * 2 >= stride * stride;
        if (grid.y == uint(choice.patch.y)) grid.x = grid.x / uint(choice.grid.z) * uint(choice.grid.z);
        if (grid.y == uint(choice.patch.y) + cells * step) grid.x = grid.x / uint(choice.grid.w) * uint(choice.grid.w);
        if (grid.x == uint(choice.patch.x)) grid.y = grid.y / uint(choice.morph.w) * uint(choice.morph.w);
        if (grid.x == uint(choice.patch.x) + cells * step) grid.y = grid.y / uint(choice.color.w) * uint(choice.color.w);
        uv = float2(grid);
        float height = page_halo(raw, slot, uv / stride - float2(page) * 128);
        return float3(uv.x * choice.grid.y, height, uv.y * choice.grid.y);
    }
    open = page_open(raw, table, selected, float2(base), step);
    float distance = max(length(float2(grid) * choice.grid.y - choice.eye.xy), choice.morph.z);
    float k = saturate((distance - choice.morph.x) / max(choice.morph.y - choice.morph.x, 1e-8));
    uv = float2(grid) - float2((grid / step) & 1) * (step * k);
    float2 low = floor(uv / step) * step, f = (uv - low) / step;
    float a = page_height(raw, table, selected, low), d = page_height(raw, table, selected, low + step);
    float h = f.x >= f.y ? a + (page_height(raw, table, selected, low + float2(step, 0)) - a) * f.x + (d - page_height(raw, table, selected, low + float2(step, 0))) * f.y
                        : a + (page_height(raw, table, selected, low + float2(0, step)) - a) * f.y + (d - page_height(raw, table, selected, low + float2(0, step))) * f.x;
    return float3(uv.x * choice.grid.y, h, uv.y * choice.grid.y);
}
float3 page_point(uint id, out bool open, out float2 uv) { return page_point_with(id, ground, field, open, uv); }

[shader("vertex")]
Seen ground_pages_vs(uint id : SV_VertexID)
{
    bool open; float2 uv; float3 local = page_point(id, open, uv), world = page_move(ground.now, local);
    float3 normal = page_normal(raw, table, field, uv);
    Seen o; o.pos = open ? float4(0, 0, 0, 1) : mul(vframe.to_clip, float4(world, 1));
    o.normal = page_turn(ground.now, normal);
    o.now = mul(vframe.to_clip_now, float4(world, 1)).xyw;
    o.last = mul(vframe.to_clip_last, float4(page_move(ground.last, local), 1)).xyw;
    o.grid = float4(uv, local.y, normal.y); return o;
}
[shader("vertex")]
float4 ground_pages_shadow_vs(uint id : SV_VertexID) : SV_Position
{
    bool open; float2 uv; float3 local = page_point(id, open, uv);
    return open ? float4(0, 0, 0, 1) : mul(shadow_clip, float4(page_move(ground.now, local), 1));
}
[shader("fragment")]
Out ground_pages_fs(Seen i)
{
    Out o; o.surface = float4(fold(normalize(i.normal)), clamp(material.eye.z, 0.045, 1), 1);
    o.albedo = float4(material.color.rgb, 0); o.glow = float4(0, 0, 0, material.eye.w);
    o.motion = page_changed(history, ffield, i.grid.xy) ? float2(8, -8) : (i.last.xy / i.last.z - i.now.xy / i.now.z) * float2(0.5, -0.5); return o;
}
