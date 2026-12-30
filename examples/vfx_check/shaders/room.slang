// The surroundings of a preview: a sky, and a floor with thin lines a unit apart, lit by the lights
// that the particles cast. The same place as in `examples/fx_check/canvas.blood`.
#include "sdl.slangh"
#include "../../../engine/vfx/shaders/show.slang"

struct Out { float4 pos : SV_Position; };

[shader("vertex")]
Out room_vs(uint id : SV_VertexID)
{
    Out o;
    o.pos = float4(id == 1 ? 3 : -1, id == 2 ? 3 : -1, 0, 1);
    return o;
}

struct Room { float4 sky_low; float4 sky_high; float4 floor; float4 ambient; float4 pillar; };
FRAGMENT_UNIFORM(Show, show, 0);
FRAGMENT_UNIFORM(Room, room, 1);
FRAGMENT_STORAGE(StructuredBuffer<uint>, lamps, 0);

uint mixed(uint3 p) { uint h = p.x * 0x9e3779b1u ^ p.y * 0x85ebca77u ^ p.z * 0xc2b2ae3du; h ^= h >> 15; h *= 0x2c1b3c6du; h ^= h >> 12; h *= 0x297a2d39u; return h ^ (h >> 15); }
float corner(float2 c) { return float(mixed(uint3(int3(int2(c), 7))) & 0xffffff) / 16777216.0; }
float noise(float2 p)
{
    float2 c = floor(p), f = p - c;
    f = f * f * (3 - 2 * f);
    return lerp(lerp(corner(c), corner(c + float2(1, 0)), f.x), lerp(corner(c + float2(0, 1)), corner(c + 1), f.x), f.y);
}
float grain(float2 p) { return (noise(p) * 4 + noise(p * 2.03) * 2 + noise(p * 4.12)) / 7; }

struct Painted { float4 color : SV_Target; float depth : SV_Depth; };

// How much of the light from `to` a pillar of the scene lets through.
float past_pillar(float3 p, float3 to)
{
    if (room.pillar.w <= 0) return 1;
    float2 d = to.xz - p.xz, o = p.xz - room.pillar.xz;
    float t = saturate(-dot(o, d) / max(dot(d, d), 1e-6));
    return smoothstep(room.pillar.w * 0.9, room.pillar.w * 1.3, length(o + d * t));
}

[shader("fragment")]
Painted room_fs(Out i)
{
    float2 s = (i.pos.xy - show.size.xy * 0.5) * show.right.w;
    float3 d = show.up.w != 0 ? show.ahead.xyz : show.ahead.xyz + show.right.xyz * s.x - show.up.xyz * s.y;
    float h = i.pos.y * show.size.w;
    float3 color = lerp(room.sky_high.rgb, room.sky_low.rgb, h);
    Painted o;
    o.depth = 0;
    if (show.up.w == 0 && room.floor.a > 0 && d.y < -0.0001)
    {
        float t = show.eye.y / -d.y;
        float3 p = show.eye.xyz + d * t;
        float wide = 0.012 + t * 0.0012;
        float2 l = abs(p.xz - round(p.xz));
        float tone = (any(l < wide) ? 1.35 : 1.0) * (0.8 + 0.4 * grain(p.xz * 5));
        float3 e = room.ambient.rgb;
        for (uint k = 0; k < lamps[0]; k++)
        {
            uint at = LAMP_AT + k * LAMP_WORDS;
            float3 pos = asfloat(uint3(lamps[at], lamps[at + 1], lamps[at + 2]));
            float range = asfloat(lamps[at + 3]);
            float3 to = pos + float3(0, 0.25, 0) - p;
            float d2 = dot(to, to), near = max(1 - d2 / (range * range), 0.0);
            e += asfloat(uint3(lamps[at + 4], lamps[at + 5], lamps[at + 6])) * asfloat(lamps[at + 7]) * (near * near * max(to.y, 0.0) / sqrt(d2 + 0.0001) / (1 + d2 * 1.5) * past_pillar(p, pos));
        }
        color = lerp(color, e * tone * room.floor.rgb, exp(-t * t * 0.0045));
        float4 clip = mul(show.to_clip, float4(p, 1));
        o.depth = clip.z / clip.w;
    }
    o.color = float4(color, 1);
    return o;
}
