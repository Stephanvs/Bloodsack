// Shape-bearing parts have their own entrypoints. Ordinary models keep solid.slang's code and bindings byte for byte.
#include "solid.slang"
VERTEX_STORAGE(StructuredBuffer<float4>, shape_changes, 2);
#include "shapes.slangh"

void shape_joints(uint first, uint4 which, float4 weights, out float4 rows[3])
{
    if (dot(weights, 1) == 0) {
        rows[0] = float4(1, 0, 0, 0);
        rows[1] = float4(0, 1, 0, 0);
        rows[2] = float4(0, 0, 1, 0);
    } else blend_joints(first, which, weights, rows);
}

[shader("vertex")]
Seen shaped_vs(Corner c, uint4 which : TEXCOORD4, float4 weights : TEXCOORD5, uint2 range : TEXCOORD6, uint id : TEXCOORD7)
{
    Instance x = copy_of(id);
    float3 p = c.pos, n = unfold(c.normal), t = c.tangent.xyz, before;
    add_shapes(x.more.w, range, p, n, t, before);
    float4 now[3], last[3];
    shape_joints(x.more.x, which, weights, now);
    shape_joints(x.more.y, which, weights, last);
    return see(id, x, c, move(now, p), move(last, before), turn(now, n), turn(now, t));
}

[shader("vertex")]
Dark shaped_shadow_vs(Corner c, uint4 which : TEXCOORD4, float4 weights : TEXCOORD5, uint2 range : TEXCOORD6, uint id : TEXCOORD7)
{
    Instance x = copy_of(id);
    float3 p = c.pos, n = 0, t = 0, before;
    add_shapes(x.more.w, range, p, n, t, before);
    float4 now[3];
    shape_joints(x.more.x, which, weights, now);
    Dark o;
    o.pos = mul(map.to_clip, float4(move(x.now, move(now, p)), 1));
    o.uv = c.uv;
    return o;
}
