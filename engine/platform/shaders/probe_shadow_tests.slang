#include "sdl.slangh"

struct Out { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

// One triangle that covers the target, at a depth that grows from left to right.
[shader("vertex")]
Out probe_cover_vs(uint id : SV_VertexID)
{
    float2 at = float2(id == 1 ? 2 : 0, id == 2 ? 2 : 0);
    Out o;
    o.pos = float4(at.x * 2 - 1, 1 - at.y * 2, at.x, 1);
    o.uv = at;
    return o;
}

FRAGMENT_SAMPLED(Sampler2DShadow, shadow, 0);

// White where the stored depth is behind 0.5.
[shader("fragment")]
float4 probe_shadow_fs(Out i) : SV_Target { return shadow.SampleCmpLevelZero(i.uv, 0.5); }
