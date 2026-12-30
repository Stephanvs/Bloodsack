// The cube and the floor: one texture, one sun, and a little light from the sky.
#include "sdl.slangh"

struct Object { float4x4 to_clip; float4x4 to_world; };
VERTEX_UNIFORM(Object, object, 0);

struct Out { float4 pos : SV_Position; float3 normal : TEXCOORD0; float2 uv : TEXCOORD1; float3 at : TEXCOORD2; };

[shader("vertex")]
Out solid_vs(float3 pos : TEXCOORD0, float3 normal : TEXCOORD1, float2 uv : TEXCOORD2)
{
    Out o;
    o.pos = mul(object.to_clip, float4(pos, 1));
    o.normal = mul(object.to_world, float4(normal, 0)).xyz;
    o.at = mul(object.to_world, float4(pos, 1)).xyz;
    o.uv = uv;
    return o;
}

struct Sun { float4 toward; float4 color; float4 background; };
FRAGMENT_UNIFORM(Sun, sun, 0);
FRAGMENT_SAMPLED(Sampler2D, surface, 0);

[shader("fragment")]
float4 solid_fs(Out i) : SV_Target
{
    float3 n = normalize(i.normal);
    float3 sky = lerp(float3(0.05, 0.05, 0.08), float3(0.16, 0.2, 0.3), n.y * 0.5 + 0.5);
    float3 light = sky + sun.color.rgb * saturate(dot(n, -sun.toward.xyz));
    // The floor fades into the background with distance.
    float near = smoothstep(7.0, 2.5, length(i.at));
    return float4(lerp(sun.background.rgb, surface.Sample(i.uv).rgb * light, near), 1);
}
