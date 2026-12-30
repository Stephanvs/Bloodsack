// One triangle over the whole picture, and the engine's passes that use it.
#include "sky.slangh"

[shader("vertex")]
Cover cover_vs(uint id : SV_VertexID)
{
    Cover o;
    o.uv = float2(id == 1 ? 2 : 0, id == 2 ? 2 : 0);
    // Depth 0 is the far plane, so a depth test leaves only what nothing solid covers.
    o.pos = float4(o.uv.x * 2 - 1, 1 - o.uv.y * 2, 0, 1);
    return o;
}

FRAGMENT_FRAME;

[shader("fragment")]
float4 sky_fs(Cover i) : SV_Target
{
    // Past the near plane the depth does not matter, only the direction.
    float3 toward = normalize(world_at(frame, i.uv, 0.5) - frame.eye.xyz);
    return float4(sky_light(frame, toward) * frame.expose.x, 1);
}
