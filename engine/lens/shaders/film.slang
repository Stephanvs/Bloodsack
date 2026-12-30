// The last pass of the 3D picture: sharpness, glow, exposure, the film, and what a lens and a film add.
#include "pass.slangh"
#include "color.slangh"
#include "film.slangh"
FRAGMENT_FRAME;
struct Mine
{
    float4 lens;    // the share of glow, sharpness, vignette, colour fringe
    float4 grain;   // strength, its frame, 0, 0
};
FRAGMENT_UNIFORM(Mine, mine, 1);
FRAGMENT_SAMPLED(Sampler2D, light, 0);
FRAGMENT_SAMPLED(Sampler2D, glow, 1);
FRAGMENT_SAMPLED(Sampler3D, film, 2);
FRAGMENT_STORAGE(StructuredBuffer<float4>, meter, 3);

float3 texel(float2 uv) { return light.SampleLevel(uv, 0).rgb; }

// Sharpens as far as it can without leaving the range of the four neighbours. After RCAS of AMD's FidelityFX
// Super Resolution 1 (MIT licence), written from its description.
float3 sharpened(float2 uv, float2 one, float k, float amount)
{
    float3 e = squeeze(texel(uv), k);
    if (amount <= 0) return e;
    float3 b = squeeze(texel(uv - float2(0, one.y)), k), h = squeeze(texel(uv + float2(0, one.y)), k);
    float3 d = squeeze(texel(uv - float2(one.x, 0)), k), f = squeeze(texel(uv + float2(one.x, 0)), k);
    float3 low = min(min(b, d), min(f, h)), high = max(max(b, d), max(f, h));
    float3 a = max(-low / (4 * high + 1e-5), (1 - high) / (4 * low - 4 - 1e-5));
    float w = clamp(max(a.r, max(a.g, a.b)), -0.1875, 0) * amount;
    // Noise is a pixel that differs from all four neighbours. It is not made stronger.
    float mean = luminance(b + d + f + h) * 0.25;
    float noise = saturate(abs(mean - luminance(e)) / max(luminance(max(high, e) - min(low, e)), 1e-4));
    w *= 1 - 0.5 * noise;
    return max((e + w * (b + d + f + h)) / (1 + 4 * w), 0);
}

float3 cell(float3 at) { return film.SampleLevel((at + 0.5) / TABLE_SIDE, 0).rgb; }

// Reads the table between its steps. The film works on the strongest channel, which makes a crease along grey.
// The eight neighbours of a colour lie on both sides of it, and their mean would darken white. Six tetrahedra
// share the diagonal, so grey is exact. Kasson and others, "Tetrahedral interpolation technique", 1993.
float3 filmed(float3 c)
{
    float3 at = table_place(c);
    float3 base = min(floor(at), TABLE_SIDE - 2), f = at - base;
    float3 first = f.r >= f.g ? (f.r >= f.b ? float3(1, 0, 0) : float3(0, 0, 1)) : (f.g >= f.b ? float3(0, 1, 0) : float3(0, 0, 1));
    float3 last = f.r < f.g ? (f.r < f.b ? float3(1, 0, 0) : float3(0, 0, 1)) : (f.g < f.b ? float3(0, 1, 0) : float3(0, 0, 1));
    float most = max(f.r, max(f.g, f.b)), least = min(f.r, min(f.g, f.b)), mid = f.r + f.g + f.b - most - least;
    return cell(base) * (1 - most) + cell(base + first) * (most - mid) + cell(base + 1 - last) * (mid - least) + cell(base + 1) * least;
}

float hash(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }

[shader("fragment")]
float4 film_fs(Cover i) : SV_Target
{
    float2 one = 1 / frame.counts.zw;
    float k = meter[0].x;
    float2 out_ = i.uv - 0.5;
    float3 c = unsqueeze(sharpened(i.uv, one, k, mine.lens.y), k) * k;
    if (mine.lens.w > 0) {
        // Red lands a little farther out than blue, most in the corners.
        float2 shift = out_ * dot(out_, out_) * mine.lens.w * 0.02;
        c.r = texel(i.uv - shift).r * k;
        c.b = texel(i.uv + shift).b * k;
    }
    c = lerp(c, glow.SampleLevel(i.uv, 0).rgb * k, mine.lens.x);
    // The natural fall of a lens: the fourth power of the cosine.
    float2 wide = out_ * float2(frame.counts.z / frame.counts.w, 1);
    float fall = 1 / (1 + dot(wide, wide) * 1.6);
    c *= lerp(1, fall * fall, mine.lens.z);
    float3 steps = filmed(c);
    float2 p = floor(i.pos.xy);
    if (mine.grain.x > 0) {
        float turn = mine.grain.y * 17.31;
        float n = hash(p + turn) + hash(p + turn + 71.7) - 1;
        // Grain is strongest in the middle tones, as on film.
        float l = luminance(steps);
        steps += n * mine.grain.x * 0.12 * (0.25 + 3 * l * (1 - l));
    }
    // Half a step of noise hides the bands of an 8-bit gradient.
    steps += (frac(52.9829189 * frac(dot(p, float2(0.06711056, 0.00583715)))) - 0.5) / 255;
    return float4(from_srgb(saturate(steps)), 1);
}
