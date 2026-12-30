// Draws what `sparks_place.slang` kept.
#include "sdl.slangh"

struct Eye { float4x4 to_clip; float4 right; float4 up; };
VERTEX_UNIFORM(Eye, eye, 0);

struct Out { float4 pos : SV_Position; float4 color : TEXCOORD0; float2 local : TEXCOORD1; };

// `place` and `color` step once per instance.
[shader("vertex")]
Out sparks_vs(float4 place : TEXCOORD0, float4 color : TEXCOORD1, uint id : SV_VertexID)
{
    float2 corner = float2(id == 1 || id == 2 || id == 4 ? 1 : -1, id == 2 || id == 4 || id == 5 ? 1 : -1);
    Out o;
    o.pos = mul(eye.to_clip, float4(place.xyz + (eye.right.xyz * corner.x + eye.up.xyz * corner.y) * place.w * 2.5, 1));
    o.color = color;
    o.local = corner;
    return o;
}

[shader("fragment")]
float4 sparks_fs(Out i) : SV_Target
{
    float glow = saturate(1 - length(i.local));
    return float4(i.color.rgb, i.color.a * glow * glow * 0.6);
}
