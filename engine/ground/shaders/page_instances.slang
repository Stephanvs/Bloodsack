#include "pages.slang"

VERTEX_STORAGE(StructuredBuffer<float4>, patches, 2);

Ground page_instance_ground(uint which)
{
    which += uint(ground.patch.z);
    Ground choice = ground;
    choice.patch = patches[which * 3];
    choice.morph.xy = patches[which * 3 + 1].xy;
    float4 edges = patches[which * 3 + 2];
    if (patches[which * 3 + 1].z > 0) {
        choice.grid.zw = edges.xy;
        choice.morph.w = edges.z;
        choice.color.w = edges.w;
    }
    return choice;
}
PageField page_instance_field(uint which)
{
    which += uint(ground.patch.z);
    PageField selected = field;
    float slot = patches[which * 3 + 1].z;
    if (slot > 0) selected.range.w = -slot;
    return selected;
}

[shader("vertex")]
Seen ground_page_instances_vs(uint id : SV_VertexID, uint which : SV_InstanceID)
{
    bool open; float2 uv;
    float3 local = page_point_with(id, page_instance_ground(which), page_instance_field(which), open, uv);
    float3 world = page_move(ground.now, local), n = page_normal(raw, table, field, uv);
    Seen o;
    o.pos = open ? float4(0, 0, 0, 1) : mul(vframe.to_clip, float4(world, 1));
    o.normal = page_turn(ground.now, n);
    o.now = mul(vframe.to_clip_now, float4(world, 1)).xyw;
    o.last = mul(vframe.to_clip_last, float4(page_move(ground.last, local), 1)).xyw;
    o.grid = float4(uv, local.y, n.y);
    return o;
}

[shader("vertex")]
float4 ground_page_instances_shadow_vs(uint id : SV_VertexID, uint which : SV_InstanceID) : SV_Position
{
    bool open; float2 uv;
    float3 local = page_point_with(id, page_instance_ground(which), page_instance_field(which), open, uv);
    return open ? float4(0, 0, 0, 1) : mul(shadow_clip, float4(page_move(ground.now, local), 1));
}
