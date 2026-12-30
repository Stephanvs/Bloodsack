// Lights the fog grid of a preview and puts it over the picture. In a game the package `air` does
// this. The sun, the sky and the lights of particles shine into the smoke.
#include "sdl.slangh"
#include "../../../engine/vfx/shaders/show.slang"

struct Out { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

[shader("vertex")]
Out air_vs(uint id : SV_VertexID)
{
    Out o;
    o.pos = float4(id == 1 ? 3 : -1, id == 2 ? 3 : -1, 0, 1);
    o.uv = float2(o.pos.x * 0.5 + 0.5, 0.5 - o.pos.y * 0.5);
    return o;
}

struct Air { float4 slices; float4 cells; };
FRAGMENT_UNIFORM(Show, show, 0);
FRAGMENT_UNIFORM(Air, air, 1);
FRAGMENT_SAMPLED(Sampler3D, media, 0);
FRAGMENT_SAMPLED(Sampler3D, glow, 1);
FRAGMENT_SAMPLED(Sampler2D, depth, 2);
FRAGMENT_STORAGE(StructuredBuffer<uint>, lamps, 3);

float far_at(float s) { return air.slices.x * (exp(air.slices.y * s) - air.slices.z); }

[shader("fragment")]
float4 air_fs(Out i) : SV_Target
{
    float d = depth.SampleLevel(i.uv, 0).r;
    float x = show.depth.x * d + show.depth.y;
    float wall = 1 / max(x, 1e-9);
    float2 s = (i.pos.xy - show.size.xy * 0.5) * show.right.w;
    float3 ray = show.ahead.xyz + show.right.xyz * s.x - show.up.xyz * s.y;
    float longer = air.cells.w != 0 ? length(ray) : 1;
    float3 sum = 0;
    float clear = 1;
    uint n = uint(air.cells.z) * 2;
    float jitter = frac(52.9829189 * frac(dot(i.pos.xy, float2(0.06711056, 0.00583715))));
    float from = 0;
    for (uint k = 0; k < n && clear > 0.005; k++)
    {
        float to = min(far_at(float(k + 1) / n) / longer, wall);
        float at = (float(k) + jitter) / n;
        if (to <= from) break;
        float4 m = media.SampleLevel(float3(i.uv, at), 0);
        float4 g = glow.SampleLevel(float3(i.uv, at), 0);
        if (m.a > 0 || any(g.rgb > 0))
        {
            float3 p = show.eye.xyz + ray * (from + to) * 0.5;
            float3 light = lerp(show.ground.rgb, show.sky.rgb, 0.5) + show.sun_color.rgb * 0.6 * g.a;
            for (uint l = 0; l < lamps[0]; l++)
            {
                uint o = LAMP_AT + l * LAMP_WORDS;
                Lamp lamp;
                lamp.pos = asfloat(uint3(lamps[o], lamps[o + 1], lamps[o + 2])); lamp.range = asfloat(lamps[o + 3]);
                lamp.color = asfloat(uint3(lamps[o + 4], lamps[o + 5], lamps[o + 6])); lamp.power = asfloat(lamps[o + 7]);
                lamp.way = float3(0, -1, 0); lamp.outer = -2; lamp.inner = -2; lamp.kind = 0; lamp.shadow = 0; lamp.flags = 0;
                float3 way;
                light += lamp_light(lamp, p, way) * 0.6;
            }
            float ds = (to - from) * length(ray);
            float through = exp(-m.a * ds);
            float3 source = m.rgb * light + g.rgb;
            sum += clear * (m.a > 1e-5 ? source * (1 - through) / m.a : source * ds);
            clear *= through;
        }
        from = to;
    }
    return float4(sum, 1 - clear);
}
