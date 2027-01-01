#include "ground.slang"

#ifndef GROUND_INLINE_PATCHES
VERTEX_STORAGE(StructuredBuffer<float4>, patches, 1);
#endif
float4 instance_values(uint at)
{
#ifdef GROUND_INLINE_PATCHES
    return inline_ground.patches[at];
#else
    return patches[at];
#endif
}

Ground instance_ground(uint which)
{
    // SV_InstanceID is relative to the draw on every backend. The common block owns the record base.
    which += uint(ground.patch.z);
    Ground choice = ground;
    choice.patch = instance_values(which * 3);
    float4 extra = instance_values(which * 3 + 1);
    choice.morph.xy = extra.xy;
    choice.grid.zw = instance_values(which * 3 + 2).xy;
    return choice;
}

Seen instance_seen(uint id, uint which)
{
    Ground choice = instance_ground(which);
    bool open; float2 uv;
    float3 local = point_with(id, choice, open, uv), world = move(ground.now, local);
    float3 n = normal(uv);
    Seen o;
    o.pos = open ? float4(0, 0, 0, 1) : mul(vframe.to_clip, float4(world, 1));
    o.normal = turn(ground.now, n);
    o.now = mul(vframe.to_clip_now, float4(world, 1)).xyw;
    o.last = mul(vframe.to_clip_last, float4(move(ground.last, local), 1)).xyw;
    o.grid = float4(uv, local.y, n.y);
    return o;
}

float4 instance_shadow(uint id, uint which)
{
    bool open; float2 uv;
    float3 local = point_with(id, instance_ground(which), open, uv);
    return open ? float4(0, 0, 0, 1) : mul(shadow_clip, float4(move(ground.now, local), 1));
}

[shader("vertex")]
Seen ground_instances_vs(uint id : SV_VertexID, uint which : SV_InstanceID) { return instance_seen(id, which); }
[shader("vertex")]
float4 ground_instances_shadow_vs(uint id : SV_VertexID, uint which : SV_InstanceID) : SV_Position { return instance_shadow(id, which); }
