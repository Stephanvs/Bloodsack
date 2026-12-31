// Flat things in the light of lamps.
#include "flat.slangh"

struct Lit
{
    float2 texel;     // one over the size of the picture
    float block;      // with pixel art, how many pixels of the picture are one of the art. 0 when nobody knows
    float whole;      // 1 with pixel art
    float2 zero;      // where the middle of the world is in the picture
    float2 unused2;
    float4 sizes[4];  // of the eight images, in their pixels, two in each
};
FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Lit, lit, 1);
FRAGMENT_SAMPLED(Sampler2D, light, 9);

// What light does to a colour: up to daylight it is what it is, and beyond that it grows ever more slowly, up to twice as much. The
// strongest channel decides, so a colour keeps its hue: near a torch things are orange and not white.
float3 shown(float3 x)
{
    float most = max(max(x.r, x.g), max(x.b, 1e-6));
    return most <= 1 ? x : x * ((2 - exp(1 - most)) / most);
}

// `flat_fs` in the light of lamps. Quads without 16 in their kind are as bright as they are.
[shader("fragment")]
float4 flat_lit_fs(Out i) : SV_Target
{
#ifdef SACK_WGSL
    // A flat kind can differ between neighbouring primitives; derivatives must precede that choice.
    float2 pixel_dx = ddx(i.uv), pixel_dy = ddy(i.uv);
#endif
    float lights = floor(i.shape.z / 16), way = floor((i.shape.z - 16 * lights) / 4), kind = i.shape.z - 16 * lights - 4 * way;
    float4 color = color_of(i, kind, lit.sizes);
    float2 at = i.pos.xy;
    bool image = kind == 0 || kind == 3, steps = lit.whole > 0 && (image || lit.block > 1);
    if (steps) {
        // One light for each pixel of the image: that in its middle. A shape has squares as large as those of the art, from the middle of
        // the world on.
        if (image) {
            float2 size = size_of(lit.sizes, uint(i.shape.w) % 8), off = ((floor(i.uv * size) + 0.5) / size - i.uv);
#ifdef SACK_WGSL
            float2 dx = pixel_dx, dy = pixel_dy;
#else
            float2 dx = ddx(i.uv), dy = ddy(i.uv);
#endif
            float det = dx.x * dy.y - dx.y * dy.x;
            if (abs(det) > 1e-12) at += float2(off.x * dy.y - off.y * dy.x, off.y * dx.x - off.x * dx.y) / det;
        } else at = (floor((at - lit.zero) / lit.block) + 0.5) * lit.block + lit.zero;
    }
    if (lights > 0) {
        color.rgb *= shown(clamp(light.SampleLevel(at * lit.texel, 0).rgb, 0, 60000));
        if (!steps) {
            // Half a step of noise hides the bands that a slow change from light to dark has in 8 bits.
            float noise = frac(52.9829189 * frac(dot(floor(i.pos.xy), float2(0.06711056, 0.00583715)))) - 0.5;
            color.rgb = pow(max(pow(color.rgb, 1 / 2.2) + noise / 255, 0), 2.2);
        }
    }
    return float4(color.rgb * color.a, way == 1 ? 0 : color.a);
}
