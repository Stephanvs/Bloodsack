// Draws the built-in pictures into textures, once, and lights the smoke from six sides. The shapes are
// those of `sprite_cover` in `engine/fx/sprite.blood`.
#include "sdl.slangh"
#include "exact.slang"

struct Out { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

[shader("vertex")]
Out sprite_vs(uint id : SV_VertexID)
{
    Out o;
    o.pos = float4(id == 1 ? 3 : -1, id == 2 ? 3 : -1, 0, 1);
    o.uv = o.pos.xy;
    return o;
}

struct Which { uint sprite; uint frame; float size; uint unused; };
FRAGMENT_UNIFORM(Which, which, 0);

float soft(float r) { float e = max(1 - r * r, 0.0); return e * e * e; }
float ease(float a, float b, float x) { float t = saturate((x - a) / (b - a)); return t * t * (3 - 2 * t); }

float corner(float3 c, uint3 o, uint seed)
{
    uint3 i = uint3(c + 65536.0) + o;
    return unit(scramble(i.x ^ (seed << 24), i.y, i.z).x);
}

float lattice(float3 p, uint seed)
{
    float3 c = floor(p), f = p - c;
    f = f * f * (3 - 2 * f);
    float4 a = float4(corner(c, uint3(0, 0, 0), seed), corner(c, uint3(0, 1, 0), seed), corner(c, uint3(0, 0, 1), seed), corner(c, uint3(0, 1, 1), seed));
    float4 b = float4(corner(c, uint3(1, 0, 0), seed), corner(c, uint3(1, 1, 0), seed), corner(c, uint3(1, 0, 1), seed), corner(c, uint3(1, 1, 1), seed));
    float4 x = lerp(a, b, f.x);
    float2 y = lerp(x.xz, x.yw, f.y);
    return lerp(y.x, y.y, f.z);
}

float cloud(float3 p, uint octaves)
{
    float sum = 0, part = 0.5, total = 0;
    for (uint o = 0; o < octaves; o++)
    {
        sum += lattice(p, o) * part;
        total += part;
        part *= 0.5;
        p *= 2.03;
    }
    return sum / total;
}

float cover(uint sprite, float u, float v, float frame)
{
    float r = sqrt(u * u + v * v), edge = max(1 - r, 0.0);
    if (sprite == 1) return min(0.12 * soft(r) + 0.25 * soft(r * 2.2) + ease(0.32, 0.12, r), 1.0);
    if (sprite == 2) return ease(0.92, 0.72, r);
    if (sprite == 3)
    {
        float lumps = cloud(float3(u * 1.7 + frame * 7.3, v * 1.7, frame * 0.37), 4);
        return ease(0.1, 0.75, edge * 1.35 + (lumps - 0.5) * 1.1) * ease(0.0, 0.2, edge);
    }
    if (sprite == 4) return min(ease(0.13, 0.0, abs(r - 0.84)) + 0.18 * soft(r) * ease(0.5, 0.85, r), 1.0);
    if (sprite == 5)
    {
        float a = abs(u) * 7 + 0.12, b = abs(v) * 7 + 0.12;
        return min((0.10 / (a * a) * soft(abs(v) + abs(u) * 0.3) + 0.10 / (b * b) * soft(abs(u) + abs(v) * 0.3)) * 1.3 + soft(r * 3.2), 1.0);
    }
    if (sprite == 6)
    {
        float six = atan2(v, u) * 3 / 3.14159265;
        float off = abs(six - round(six)) * 3.14159265 / 3;
        float away = r * sin(off), reach = r * cos(off);
        float twig = min(abs(away - (reach - 0.42) * 1.2), abs(away - (reach - 0.62) * 1.2));
        float twigs = away < 0.2 ? ease(0.07, 0.02, twig) : 0;
        return min((ease(0.08, 0.02, away) + twigs) * ease(0.96, 0.86, reach) + 0.35 * soft(r * 1.4), 1.0);
    }
    if (sprite == 7)
    {
        float h = (v + 0.92) / 1.75;
        if (h <= 0 || h >= 1) return 0;
        float wave = (cloud(float3(u * 1.6 + frame * 5.1, v * 1.5 - frame * 0.3, frame * 3.7), 3) - 0.5) * (0.35 + h * 0.5);
        float half_width = 0.86 * sqrt(h * 4) * (1 - h) * (1 - h * 0.35);
        float in_it = 1 - abs(u + wave) / max(half_width, 0.001);
        return ease(0.0, 0.75, in_it) * ease(0.0, 0.16, h) * ease(1.0, 0.8, abs(u));
    }
    return soft(r);
}

[shader("fragment")]
float4 sprite_fs(Out i) : SV_Target
{
    float sum = 0;
    float step = 2 / which.size / 4;
    for (uint y = 0; y < 4; y++) for (uint x = 0; x < 4; x++)
        sum += cover(which.sprite, i.uv.x + (float(x) - 1.5) * step, i.uv.y + (float(y) - 1.5) * step, float(which.frame));
    return sum / 16;
}

// The puff as a ball of smoke. In the middle plane it is the same as the flat picture.
float puff(float3 p)
{
    float edge = max(1 - length(p), 0.0);
    if (edge <= 0) return 0;
    float frame = float(which.frame);
    float lumps = cloud(float3(p.x * 1.7 + frame * 7.3, p.y * 1.7, p.z * 1.7 + frame * 0.37), 4);
    return ease(0.1, 0.75, edge * 1.35 + (lumps - 0.5) * 1.1) * ease(0.0, 0.2, edge);
}

// How much light reaches `p` from the direction `way`. Light that is scattered more than once goes
// deeper, which the second, weaker term stands for.
float reaches(float3 p, float3 way)
{
    float thick = 0;
    [loop] for (uint i = 0; i < 6; i++) thick += puff(p + way * (float(i) + 0.5) * 0.17) * 0.17;
    return 0.65 * exp(-3.2 * thick) + 0.35 * exp(-0.9 * thick);
}

struct Sides { float4 front : SV_Target0; float4 back : SV_Target1; };

[shader("fragment")]
Sides puff_light_fs(Out i)
{
    float3 f = 0, b = 0;
    float clear = 1, sum = 0;
    [loop] for (uint k = 0; k < 14; k++)
    {
        float3 p = float3(i.uv, 1 - (float(k) + 0.5) / 7.0);
        float d = puff(p);
        // A thin veil everywhere gives the empty corners the light of their surroundings.
        float shown = (1 - exp(-(d * 4 + 0.02) / 7.0)) * clear;
        clear *= exp(-(d * 4 + 0.02) / 7.0);
        sum += shown;
        f += shown * float3(reaches(p, float3(1, 0, 0)), reaches(p, float3(0, 1, 0)), reaches(p, float3(0, 0, 1)));
        b += shown * float3(reaches(p, float3(-1, 0, 0)), reaches(p, float3(0, -1, 0)), reaches(p, float3(0, 0, -1)));
    }
    Sides o;
    // Stored at half its size, so a bright side can go to 2. The average over a puff is near 1.
    o.front = float4(f / sum * 0.95, 1);
    o.back = float4(b / sum * 0.95, 1);
    return o;
}
