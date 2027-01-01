#include "ground.slangh"

FRAGMENT_SAMPLED(Sampler2D, color0, 0);
FRAGMENT_SAMPLED(Sampler2D, normal0, 1);
FRAGMENT_SAMPLED(Sampler2D, height0, 2);
FRAGMENT_SAMPLED(Sampler2D, color1, 3);
FRAGMENT_SAMPLED(Sampler2D, normal1, 4);
FRAGMENT_SAMPLED(Sampler2D, height1, 5);
FRAGMENT_SAMPLED(Sampler2D, color2, 6);
FRAGMENT_SAMPLED(Sampler2D, normal2, 7);
FRAGMENT_SAMPLED(Sampler2D, height2, 8);
FRAGMENT_SAMPLED(Sampler2D, color3, 9);
FRAGMENT_SAMPLED(Sampler2D, normal3, 10);
FRAGMENT_SAMPLED(Sampler2D, height3, 11);
FRAGMENT_STORAGE(StructuredBuffer<float>, painted, 12);

float4 automatic(float height, float slope)
{
    float high = material.layers.x > 1 ? smoothstep(material.ranges.x - material.ranges.y, material.ranges.x + material.ranges.y, height) : 0;
    float rock = material.layers.x > 2 ? smoothstep(material.ranges.z - material.ranges.w, material.ranges.z + material.ranges.w, slope) : 0;
    return float4((1 - high) * (1 - rock), high * (1 - rock), rock, 0);
}
float4 cell_weights(int2 cell, float4 rules)
{
    int n = int(material.grid.x);
    cell = clamp(cell, 0, n - 1);
    uint word = asuint(painted[asuint(material.layers.y) + cell.y * n + cell.x]);
    float4 weights = float4(word & 255, (word >> 8) & 255, (word >> 16) & 255, word >> 24);
    weights *= float4(1, material.layers.x > 1 ? 1 : 0, material.layers.x > 2 ? 1 : 0, material.layers.x > 3 ? 1 : 0);
    float sum = dot(weights, 1);
    return sum > 0 ? weights / sum : rules;
}
float4 weights_at(Seen i)
{
    float slope = acos(clamp(i.grid.w, -1, 1)) * (180 / PI);
    float4 rules = automatic(i.grid.z, slope);
    float2 at = i.grid.xy - 0.5;
    int2 cell = int2(floor(at)); float2 f = frac(at);
    return lerp(lerp(cell_weights(cell, rules), cell_weights(cell + int2(1, 0), rules), f.x),
                lerp(cell_weights(cell + int2(0, 1), rules), cell_weights(cell + 1, rules), f.x), f.y);
}

// Host images are sRGB textures. Recover their original numeric bytes for normal and height data.
float3 data_value(float3 value, float kind)
{
    if (kind != 1) return value;
    return lerp(value * 12.92, 1.055 * pow(max(value, 0), 1 / 2.4) - 0.055, step(0.0031308, value));
}
float2 rotated(float2 uv) { return float2(0.8 * uv.x - 0.6 * uv.y, 0.6 * uv.x + 0.8 * uv.y) * 0.37; }
float2 tile_offset(float2 cell)
{
    return frac(sin(float2(dot(cell, float2(127.1, 311.7)), dot(cell, float2(269.5, 183.3)))) * 43758.5453) * 17;
}
// Neighbouring four-tile regions share their edge samples. Smooth weights keep seams out while
// changing the picture offsets, so distant ground does not reveal a repeated grid of landmarks.
float4 scatter(Sampler2D picture, float2 uv, float2 dx, float2 dy)
{
    float2 at = uv * 0.25, cell = floor(at), f = frac(at);
    f = f * f * (3 - 2 * f);
    float4 a = picture.SampleGrad(uv + tile_offset(cell), dx, dy);
    float4 b = picture.SampleGrad(uv + tile_offset(cell + float2(1, 0)), dx, dy);
    float4 c = picture.SampleGrad(uv + tile_offset(cell + float2(0, 1)), dx, dy);
    float4 d = picture.SampleGrad(uv + tile_offset(cell + 1), dx, dy);
    return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
}
float4 pair(Sampler2D picture, float2 uv, float2 dx, float2 dy)
{
    float4 a = scatter(picture, uv, dx, dy);
    float4 b = scatter(picture, rotated(uv) + float2(0.31, 0.73), rotated(dx), rotated(dy));
    float mix = 0.45 + 0.15 * sin(dot(uv, float2(0.41, 0.37)));
    return lerp(a, b, mix);
}
float3 paired_normal(Sampler2D picture, float2 uv, float2 dx, float2 dy, float kind)
{
    float3 a = data_value(scatter(picture, uv, dx, dy).rgb, kind) * 2 - 1;
    float3 b = data_value(scatter(picture, rotated(uv) + float2(0.31, 0.73), rotated(dx), rotated(dy)).rgb, kind) * 2 - 1;
    // The second picture's tangent frame was turned, so turn its normal back before blending.
    b.xy = float2(0.8 * b.x + 0.6 * b.y, -0.6 * b.x + 0.8 * b.y);
    return normalize(lerp(a, b, 0.45 + 0.15 * sin(dot(uv, float2(0.41, 0.37)))));
}
void sample_layer(uint k, Sampler2D color, Sampler2D normal, Sampler2D height,
                  float2 uv, float2 dx, float2 dy, out float3 rgb, out float3 n, out float h)
{
    float4 tint = material.tint[k * 2], maps = material.tint[k * 2 + 1];
    rgb = tint.rgb * (maps.y > 0 ? pair(color, uv, dx, dy).rgb : float3(1, 1, 1));
    n = maps.z > 0 ? paired_normal(normal, uv, dx, dy, maps.z) : float3(0, 0, 1);
    h = maps.w > 0 ? data_value(pair(height, uv, dx, dy).rgb, maps.w).r : luminance(rgb);
}

[shader("fragment")]
Out ground_layer_fs(Seen i)
{
    Out o = plain(i, painted);
    float4 weights = weights_at(i), heights = 0;
    float3 colors[4], normals[4];
    float2 at = i.grid.xy * material.grid.y * material.layers.w;
    float2 dx = ddx(at), dy = ddy(at);
    [unroll] for (uint k = 0; k < 4; k++) {
        float size = material.tint[k * 2 + 1].x;
        float2 uv = at / size, u = dx / size, v = dy / size;
        colors[k] = 0; normals[k] = float3(0, 0, 1);
        if (weights[k] <= 0) continue;
        if (k == 0) sample_layer(k, color0, normal0, height0, uv, u, v, colors[k], normals[k], heights[k]);
        else if (k == 1) sample_layer(k, color1, normal1, height1, uv, u, v, colors[k], normals[k], heights[k]);
        else if (k == 2) sample_layer(k, color2, normal2, height2, uv, u, v, colors[k], normals[k], heights[k]);
        else sample_layer(k, color3, normal3, height3, uv, u, v, colors[k], normals[k], heights[k]);
    }
    float4 scores = heights + weights;
    float top = -1e20;
    for (uint k = 0; k < 4; k++) if (weights[k] > 0) top = max(top, scores[k]);
    weights *= max(0, scores - top + material.layers.z);
    weights /= max(dot(weights, 1), 1e-8);
    float3 rgb = 0, mapped = 0; float roughness = 0;
    for (uint k = 0; k < 4; k++) { rgb += colors[k] * weights[k]; mapped += normals[k] * weights[k]; roughness += material.tint[k * 2].w * weights[k]; }
    float3 n = normalize(i.normal);
    float3 tangent = normalize(float3(material.now[0].x, material.now[1].x, material.now[2].x));
    tangent = normalize(tangent - n * dot(tangent, n));
    float3 across = cross(n, tangent);
    n = normalize(tangent * mapped.x + across * mapped.y + n * mapped.z);
    o.surface = float4(fold(n), clamp(roughness, 0.045, 1), 1);
    o.albedo = float4(rgb, 0);
    return o;
}
