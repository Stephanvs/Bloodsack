// Puts the result of weighted blending over the picture.
#include "sdl.slangh"

struct Out { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

[shader("vertex")]
Out over_vs(uint id : SV_VertexID)
{
    Out o;
    o.pos = float4(id == 1 ? 3 : -1, id == 2 ? 3 : -1, 0, 1);
    o.uv = float2(o.pos.x * 0.5 + 0.5, 0.5 - o.pos.y * 0.5);
    return o;
}

FRAGMENT_SAMPLED(Sampler2D, sum, 0);
FRAGMENT_SAMPLED(Sampler2D, weight, 1);
FRAGMENT_SAMPLED(Sampler2D, cover, 2);
FRAGMENT_SAMPLED(Sampler2D, glow, 3);

[shader("fragment")]
float4 over_fs(Out i) : SV_Target
{
    float a = cover.SampleLevel(i.uv, 0).r;
    float3 c = sum.SampleLevel(i.uv, 0).rgb / max(weight.SampleLevel(i.uv, 0).r, 1e-5) * a;
    return float4(c + glow.SampleLevel(i.uv, 0).rgb, a);
}
