// Draws solid particles with the light of the scene. They write depth, so draw them with the scene.
#include "sdl.slangh"
#include "depth.slangh"
#include "show.slang"

VERTEX_UNIFORM(Show, view, 0);

struct Out { float4 pos : SV_Position; float3 at : TEXCOORD0; float3 normal : TEXCOORD1; float4 color : TEXCOORD2; float distance : TEXCOORD3; };

float3 turned(float4 q, float3 v) { return v + 2 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }

[shader("vertex")]
Out solid_vs(float3 pos : TEXCOORD0, float3 normal : TEXCOORD1, float4 place : TEXCOORD2, float4 turn : TEXCOORD3, float4 color : TEXCOORD4)
{
    Out o;
    o.at = place.xyz + turned(turn, pos) * place.w;
    o.normal = turned(turn, normal);
    o.pos = mul(view.to_clip, float4(o.at, 1));
    o.color = color;
    o.distance = dot(o.at - view.eye.xyz, view.ahead.xyz);
    return o;
}

FRAGMENT_UNIFORM(Show, show, 0);
FRAGMENT_SAMPLED(DEPTH_MAP, shadow_map, 0);
FRAGMENT_STORAGE(StructuredBuffer<uint>, lamps, 1);
#include "light.slang"

[shader("fragment")]
float4 solid_fs(Out i) : SV_Target
{
    float3 n = normalize(i.normal);
    float3 light = lerp(show.ground.rgb, show.sky.rgb, n.y * 0.5 + 0.5);
    light += show.sun_color.rgb * saturate(dot(n, show.sun.xyz)) * sun_at(i.at, 0);
    uint cell = cell_word(cell_at(i.pos.xy * show.size.zw, i.distance));
    uint count = min(lamps[cell], CELL - 1);
    for (uint k = 0; k < count; k++)
    {
        float3 way;
        float3 c = lamp_light(lamp_at(lamps[cell + 1 + k]), i.at, way);
        light += c * saturate(dot(n, way));
    }
    return float4(i.color.rgb * light, 1);
}
