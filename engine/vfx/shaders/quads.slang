// Draws the quads.
#include "sdl.slangh"
#include "depth.slangh"
#include "exact.slang"
#include "show.slang"
#include "veil.slangh"

VERTEX_UNIFORM(Show, show, 0);
VERTEX_STORAGE(StructuredBuffer<Quad>, quads, 0);

struct Out
{
    float4 pos : SV_Position;
    float4 color : TEXCOORD0;
    float4 uv : TEXCOORD1;              // Across and along, how much of the next picture shows, distance.
    float3 at : TEXCOORD2;
    nointerpolation uint4 what : TEXCOORD3;     // Kind, softness, frame of an own picture, angle.
    nointerpolation uint3 light_a : TEXCOORD4;
    nointerpolation uint3 light_b : TEXCOORD5;
};

[shader("vertex")]
Out quad_vs(uint2 key : TEXCOORD0, uint id : SV_VertexID)
{
    Quad q = quads[key.y];
    float2 c = float2(id == 1 || id == 2 || id == 4 ? 1 : -1, id == 2 || id == 4 || id == 5 ? 1 : -1);
    uint kind = q.kind & 15;
    bool flat = show.up.w != 0;
    float distance = dot(q.a - show.eye.xyz, show.ahead.xyz);
    // What is thinner than a pixel is drawn a pixel wide and that much fainter.
    float pixel = show.right.w * (flat ? 1 : max(distance, 0.01));
    float least = pixel * 0.9;
    float wide = max(q.half_a, least);
    float thin = min(q.half_a / least, 1.0);
    float3 at = q.a;
    float4 color = from_half4(q.color_a);
    float2 uv = c;
    float3 to_eye = flat ? -show.ahead.xyz : normalize(show.eye.xyz - q.a);
    if (kind == CARD || kind == BALL)
    {
        float2 r = float2(cos(asfloat(q.end_a) * 2 * PI), sin(asfloat(q.end_a) * 2 * PI));
        at += (show.right.xyz * (c.x * r.x - c.y * r.y) + show.up.xyz * (c.x * r.y + c.y * r.x)) * wide;
        color.a *= thin * thin;
    }
    else if (kind == STREAK)
    {
        float3 d = q.a - asfloat(q.b);
        d -= to_eye * dot(d, to_eye);
        float n = length(d);
        float3 axis = n > 1e-6 ? d / n : show.up.xyz;
        float3 side = cross(axis, to_eye);
        at = (c.y > 0 ? q.a + axis * wide : asfloat(q.b) - axis * wide) + side * (c.x * wide);
        color.a *= thin;
    }
    else if (kind == LYING)
    {
        float4 tilt = up_to(asfloat(q.b));
        float2 r = float2(cos(asfloat(q.end_a) * 2 * PI), sin(asfloat(q.end_a) * 2 * PI));
        at += (spun(tilt, float3(1, 0, 0)) * (c.x * r.x - c.y * r.y) + spun(tilt, float3(0, 0, 1)) * (c.x * r.y + c.y * r.x)) * q.half_a;
    }
    else
    {
        bool end = c.y > 0;
        at = end ? asfloat(q.b) : q.a;
        float half_width = end ? asfloat(q.half_b) : q.half_a;
        float there = dot(at - show.eye.xyz, show.ahead.xyz);
        least = show.right.w * (flat ? 1 : max(there, 0.01)) * 0.9;
        float3 side = cross(unpack_way(end ? q.end_b : q.end_a), flat ? -show.ahead.xyz : normalize(show.eye.xyz - at));
        side /= max(length(side), 1e-4);
        at += side * (c.x * max(half_width, least));
        color = from_half4(end ? q.color_b : q.color_a);
        color.a *= min(half_width / least, 1.0);
    }
    Out o;
    o.pos = mul(show.to_clip, float4(at, 1));
    o.color = color;
    o.uv = float4(uv, f16tof32(q.parts & 0xffff), dot(at - show.eye.xyz, show.ahead.xyz));
    o.at = at;
    o.what = uint4(q.kind, q.parts >> 16, q.half_b, q.end_a);
    o.light_a = q.b;
    o.light_b = uint3(q.color_b, q.end_b);
    return o;
}

FRAGMENT_UNIFORM(Show, seen, 0);
FRAGMENT_SAMPLED(Sampler2DArray, shapes, 0);
FRAGMENT_SAMPLED(Sampler2DArray, lit_front, 1);     // Smoke lit from the right, from above and from the viewer,
FRAGMENT_SAMPLED(Sampler2DArray, lit_back, 2);      // and from the left, from below and from behind.
FRAGMENT_SAMPLED(Sampler2DArray, pictures, 3);
FRAGMENT_SAMPLED(DEPTH_MAP, scene_depth, 4);
FRAGMENT_SAMPLED(DEPTH_MAP, shadow_map, 5);
FRAGMENT_SAMPLED(Sampler3D, air, 6);
FRAGMENT_SAMPLED(Sampler2D, smoke_source, 7);
FRAGMENT_STORAGE(StructuredBuffer<uint>, lamps, 8);
#define show seen
#include "light.slang"

float distance_of(float2 pixel)
{
    if ((show.modes.x & HAS_DEPTH) == 0) return 1e9;
    float d = DEPTH_LEVEL(scene_depth, pixel * show.size.zw, 0).r;
    float x = show.depth.x * d + show.depth.y;
    return show.depth.z != 0 ? 1 / max(x, 1e-9) : x;
}

float4 picture(uint layer, float2 t, float2 dx, float2 dy, uint own)
{
    if ((layer & 0x800) == 0) return float4(1, 1, 1, shapes.SampleGrad(float3(t, layer), dx, dy).r);
    float2 grid = max(float2((own >> 12) & 1023, own >> 22), 1);
    if (own == 0) return pictures.SampleGrad(float3(t, layer & 0x7ff), dx, dy);
    uint frame = own & 4095;
    float2 cell = float2(frame % uint(grid.x), frame / uint(grid.x));
    // Half a texel away from the neighbouring frames.
    float2 inside = clamp(t, 0.004 * grid, 1 - 0.004 * grid);
    return pictures.SampleGrad(float3((cell + inside) / grid, layer & 0x7ff), dx / grid, dy / grid);
}

// The light and the cover of a pixel. The light is already multiplied by the cover.
float4 shaded(Out i)
{
    uint kind = i.what.x & 15;
#ifdef SACK_WGSL
    // Every lane computes the footprint before smoke and depth can return early.
    float2 t = float2(i.uv.x * 0.5 + 0.5, 0.5 - i.uv.y * 0.5);
    float sharp = (i.what.x & SIX) != 0 ? 1.0 : kind == STREAK ? 0.3 : 0.45;
    float2 dx = ddx(t) * sharp, dy = ddy(t) * sharp;
#endif
    float gone = 1;
    float through = 0;
    if (kind == BALL)
    {
        // How much smoke is on the way through the ball, from the camera and up to what stands in it.
        float k = 1 - dot(i.uv.xy, i.uv.xy);
        if (k <= 0) return 0;
        float half = sqrt(k), per = f16tof32(i.what.y);
        float from = clamp((show.ahead.w * 0.5 - i.uv.w) * per, -half, half), to = clamp((distance_of(i.pos.xy) - i.uv.w) * per, -half, half);
        through = max(chord(to, k) - chord(from, k), 0);
    }
    else if (kind != LYING)
    {
        float gap = (distance_of(i.pos.xy) - i.uv.w) * f16tof32(i.what.y) + 0.35;
        gone = saturate(gap);
        gone *= saturate(i.uv.w / max(show.ahead.w, 1e-4) - 0.5);
    }
    else gone = saturate((distance_of(i.pos.xy) - i.uv.w) * 20 + 1);
#ifndef SACK_WGSL
    float2 t = float2(i.uv.x * 0.5 + 0.5, 0.5 - i.uv.y * 0.5);
    // Small sparks keep their bright middle: a smaller footprint than the pixel picks a sharper mip.
    float sharp = (i.what.x & SIX) != 0 ? 1.0 : kind == STREAK ? 0.3 : 0.45;
    float2 dx = ddx(t) * sharp, dy = ddy(t) * sharp;
#endif
    if (gone <= 0) return 0;
    if (kind == BAND)
    {
        float s = 1 - i.uv.x * i.uv.x;
        float k = s * s * i.color.a * gone;
        return float4(i.color.rgb * k, k);
    }
    uint first = (i.what.x >> 8) & 0xfff, next = i.what.x >> 20;
    uint own = (first & 0x800) != 0 && kind == CARD ? i.what.z : 0;
    float4 c = picture(first, t, dx, dy, own);
    if (i.uv.z > 0)
    {
        uint frames = max(((own >> 12) & 1023) * (own >> 22), 1);
        uint then = own == 0 ? 0 : (own & 0xfffff000u) | (((own & 4095) + 1) % frames);
        c = lerp(c, picture(next, t, dx, dy, then), i.uv.z);
    }
    float k = kind == BALL ? 1 - exp(-i.color.a * through) : c.a * i.color.a * gone;
    if (k <= 0) return 0;
    float3 light = 1;
    if ((i.what.x & LIT) != 0)
    {
        if (kind == BALL) {
            float4 source = smoke_source.SampleLevel(i.pos.xy * show.size.zw, 0);
            float3 color = source.rgb / max(source.a, 1e-6);
            return float4(color * k, k);
        }
        Six s;
        if ((show.modes.x & BY_PIXEL) != 0 && kind != BALL)
        {
            float2 r = float2(cos(asfloat(i.what.w) * 2 * PI), sin(asfloat(i.what.w) * 2 * PI));
            float3 x = show.right.xyz * r.x + show.up.xyz * r.y, y = show.up.xyz * r.x - show.right.xyz * r.y;
            float turned = frac(52.9829189 * frac(dot(i.pos.xy, float2(0.06711056, 0.00583715))));
            s = light_on(i.at, i.pos.xy * show.size.zw, i.uv.w, x, y, -show.ahead.xyz, turned);
        }
        else
        {
            [unroll] for (uint n = 0; n < 3; n++) { s.c[n] = unpack_light(i.light_a[n]); s.c[n + 3] = unpack_light(i.light_b[n]); }
        }
        if ((i.what.x & SIX) != 0)
        {
            float3 f = lerp(lit_front.SampleGrad(float3(t, first - 8), dx, dy).rgb, lit_front.SampleGrad(float3(t, next - 8), dx, dy).rgb, i.uv.z) * 2;
            float3 b = lerp(lit_back.SampleGrad(float3(t, first - 8), dx, dy).rgb, lit_back.SampleGrad(float3(t, next - 8), dx, dy).rgb, i.uv.z) * 2;
            light = s.c[0] * f.r + s.c[1] * f.g + s.c[2] * f.b + s.c[3] * b.r + s.c[4] * b.g + s.c[5] * b.b;
        }
        else light = sum_of(s);
    }
    return float4(c.rgb * i.color.rgb * light * k, k);
}

// The same through the air before it. What only adds light loses some of it, and the air's own light is in the background
// already.
float4 through_air(Out i, float4 c)
{
    float4 v = veil_before(air, i.pos.xy * show.size.zw, i.uv.w);
    c.rgb = c.rgb * v.a + ((i.what.x & ADDS) != 0 ? 0 : v.rgb * c.a);
    return c;
}

// For quads from back to front. What adds light covers nothing.
[shader("fragment")]
float4 quad_fs(Out i) : SV_Target
{
    float4 c = shaded(i);
    if (c.a <= 0) discard;
    c = through_air(i, c);
    return float4(c.rgb, (i.what.x & ADDS) != 0 ? 0 : c.a);
}

struct Weighted { float4 sum : SV_Target0; float4 weight : SV_Target1; float4 cover : SV_Target2; float4 glow : SV_Target3; };

// For quads in any order. The first three targets hold the average light of what covers, weighted
// toward the viewer, and how much all of it covers. The weights are McGuire and Bavoil's (2013).
[shader("fragment")]
Weighted quad_weighted_fs(Out i)
{
    float4 c = shaded(i);
    if (c.a <= 0) discard;
    c = through_air(i, c);
    Weighted o = (Weighted)0;
    if ((i.what.x & ADDS) != 0) { o.glow = float4(c.rgb, 1); return o; }
    float z = i.uv.w;
    float w = clamp(10 / (1e-5 + pow(z / 5, 2) + pow(z / 200, 6)), 1e-2, 3e3);
    o.sum = float4(c.rgb * w, 1);
    o.weight = float4(c.a * w, 0, 0, 1);
    o.cover = float4(c.a, 0, 0, c.a);
    return o;
}
