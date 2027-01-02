#define GROUND_LAYERS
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
#ifdef PAGE_LAYERS
#include "pages.slangh"
FRAGMENT_STORAGE(StructuredBuffer<uint>, page_raw, 12);
FRAGMENT_STORAGE(StructuredBuffer<uint>, page_table, 13);
FRAGMENT_UNIFORM(PageField, page_field, 2);
#else
FRAGMENT_STORAGE(StructuredBuffer<float>, painted, 12);
#endif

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
#ifdef PAGE_LAYERS
    float4 weights = page_paint(page_raw, page_table, page_field, cell);
#else
    uint word = asuint(painted[asuint(material.layers.y) + cell.y * n + cell.x]);
    float4 weights = float4(word & 255, (word >> 8) & 255, (word >> 16) & 255, word >> 24) / 255;
#endif
    weights *= float4(1, material.layers.x > 1 ? 1 : 0, material.layers.x > 2 ? 1 : 0, material.layers.x > 3 ? 1 : 0);
    float sum = dot(weights, 1);
    return weights / max(sum, 1) + rules * (1 - min(sum, 1));
}
float4 weights_at(Seen i)
{
    float slope = acos(clamp(i.grid.w, -1, 1)) * (180 / PI);
    float2 metres = i.grid.xy * material.grid.y / 32;
    float4 rules = automatic(i.grid.z + (broad_noise(metres) - 0.5) * 2, slope + (broad_noise(metres + float2(17, 31)) - 0.5) * 6);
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
// The CPU in weights.blood uses these same wrapping integer rounds, including negative cells.
uint2 cell_hash(int2 cell)
{
    uint2 v = uint2(cell) * 1664525u + 1013904223u;
    v.x += v.y * 1664525u; v.y += v.x * 1664525u;
    v ^= v >> 16u;
    v.x += v.y * 1664525u; v.y += v.x * 1664525u;
    return v ^ (v >> 16u);
}
float hash_cell(float2 cell) { return float(cell_hash(int2(cell)).x >> 8u) * (1.0 / 16777216.0); }
float broad_noise(float2 at)
{
    float2 cell = floor(at), f = frac(at); f = f * f * (3 - 2 * f);
    return lerp(lerp(hash_cell(cell), hash_cell(cell + float2(1, 0)), f.x),
                lerp(hash_cell(cell + float2(0, 1)), hash_cell(cell + 1), f.x), f.y);
}
float2 tile_offset(float2 cell)
{
    return float2(cell_hash(int2(cell)) >> 8u) * (17.0 / 16777216.0);
}
float2 spin(float2 value, uint turn)
{
    if (turn == 1) return float2(-value.y, value.x);
    if (turn == 2) return -value;
    if (turn == 3) return float2(value.y, -value.x);
    return value;
}
float3 scale_levels(float2 dx, float2 dy, float2 texels)
{
    float2 a = dx * texels, b = dy * texels;
    float square = max(max(dot(a,a),dot(b,b)),1e-16);
    float area = abs(a.x*b.y-a.y*b.x);
    // Keep fine grain until the anisotropic sampler runs out of its sixteen-to-one footprint.
    float level = max(0.5 * log2(max(area*area / square,square / 256)),0) / 3;
    float whole = floor(level), scale = exp2(whole * 3);
    float t = frac(level); t = t*t*(3-2*t);
    return float3(scale,scale*8,t);
}
// Turn adjacent offset choices as well as shifting them, so small marks cannot form aligned rows.
// Normal variations turn in their tangent frame; the map's mean remains its base.
float4 scatter(Sampler2D picture, float2 uv, float2 dx, float2 dy, bool normals = false)
{
    float choice = broad_noise(uv * 0.2) * 16, cell = floor(choice), f = frac(choice);
    f = f * f * (3 - 2 * f);
    uint turn_a = uint(hash_cell(float2(cell, 37)) * 4), turn_b = uint(hash_cell(float2(cell + 1, 37)) * 4);
    float4 a = picture.SampleGrad(spin(uv, turn_a) + tile_offset(float2(cell, 17)), spin(dx, turn_a), spin(dy, turn_a));
    float4 b = picture.SampleGrad(spin(uv, turn_b) + tile_offset(float2(cell + 1, 17)), spin(dx, turn_b), spin(dy, turn_b));
    float4 mean = picture.SampleLevel(float2(0.5, 0.5), 16);
    if (normals) {
        a.xy = mean.xy + spin(a.xy - mean.xy, turn_a);
        b.xy = mean.xy + spin(b.xy - mean.xy, turn_b);
    }
    return saturate(mean + (lerp(a, b, f) - mean) / sqrt(f * f + (1 - f) * (1 - f)));
}
// Two scales eightfold apart share their endpoint at every boundary. Colour stays a
// picture at all distances. Normal and height relief weaken with the selected physical size.
#ifdef SACK_WGSL
// Keep one sampled-resource call site for the two scales on WebGPU.
float4 pair(Sampler2D picture, float2 uv, float2 dx, float2 dy, float2 texels, bool relief = false)
{
    float3 levels = scale_levels(dx, dy, texels);
    float4 mean = picture.SampleLevel(float2(0.5, 0.5), 16);
    float4 choices[2];
    uint count = levels.z == 0 ? 1 : 2;
    [loop] for (uint j = 0; j < count; j++) {
        float scale = levels[j];
        float4 value = scatter(picture, uv / scale, dx / scale, dy / scale);
        choices[j] = relief ? mean + (value - mean) / scale : value;
    }
    if (count == 1) return choices[0];
    float t = levels.z;
    return saturate(mean + (lerp(choices[0], choices[1], t) - mean) / sqrt(t * t + (1 - t) * (1 - t)));
}
#else
float4 pair(Sampler2D picture, float2 uv, float2 dx, float2 dy, float2 texels, bool relief = false)
{
    float3 levels = scale_levels(dx, dy, texels);
    float4 mean = picture.SampleLevel(float2(0.5, 0.5), 16);
    float4 a = scatter(picture, uv / levels.x, dx / levels.x, dy / levels.x);
    if (relief) a = mean + (a - mean) / levels.x;
    if (levels.z == 0) return a;
    float4 b = scatter(picture, uv / levels.y, dx / levels.y, dy / levels.y);
    if (relief) b = mean + (b - mean) / levels.y;
    float t = levels.z;
    return saturate(mean + (lerp(a, b, t) - mean) / sqrt(t * t + (1 - t) * (1 - t)));
}
#endif

float3 scaled_normal(Sampler2D picture, float2 uv, float2 dx, float2 dy, float kind, float scale)
{
    float3 n = data_value(scatter(picture, uv / scale, dx / scale, dy / scale, true).rgb, kind) * 2 - 1;
    return normalize(float3(n.xy / scale, n.z));
}
#ifdef SACK_WGSL
// The normal map uses the same bounded scale loop.
float3 paired_normal(Sampler2D picture, float2 uv, float2 dx, float2 dy, float2 texels, float kind)
{
    float3 levels = scale_levels(dx, dy, texels);
    float3 choices[2];
    uint count = levels.z == 0 ? 1 : 2;
    [loop] for (uint j = 0; j < count; j++) choices[j] = scaled_normal(picture, uv, dx, dy, kind, levels[j]);
    if (count == 1) return choices[0];
    return normalize(lerp(choices[0], choices[1], levels.z));
}
#else
float3 paired_normal(Sampler2D picture, float2 uv, float2 dx, float2 dy, float2 texels, float kind)
{
    float3 levels = scale_levels(dx, dy, texels);
    float3 a = scaled_normal(picture, uv, dx, dy, kind, levels.x);
    if (levels.z == 0) return a;
    float3 b = scaled_normal(picture, uv, dx, dy, kind, levels.y);
    return normalize(lerp(a, b, levels.z));
}

#endif

void sample_layer(uint k, Sampler2D color, Sampler2D normal, Sampler2D height,
                  float2 uv, float2 dx, float2 dy, out float3 rgb, out float3 n, out float h)
{
    float4 tint = material.tint[k * 2], maps = material.tint[k * 2 + 1];
    float2 texels = k % 2 == 0 ? sampling.texels[k / 2].xy : sampling.texels[k / 2].zw;
    rgb = tint.rgb * (maps.y > 0 ? pair(color, uv, dx, dy, texels).rgb : float3(1, 1, 1));
    n = maps.z > 0 ? paired_normal(normal, uv, dx, dy, texels, maps.z) : float3(0, 0, 1);
    if (maps.w > 0) h = data_value(pair(height, uv, dx, dy, texels, true).rgb, maps.w).r;
    else {
        float3 levels = scale_levels(dx, dy, texels);
        float3 mean = tint.rgb * (maps.y > 0 ? color.SampleLevel(float2(0.5, 0.5), 16).rgb : float3(1, 1, 1));
        h = luminance(mean) + (luminance(rgb) - luminance(mean)) * lerp(1 / levels.x, 1 / levels.y, levels.z);
    }
}

// Only steep ground takes a second projection. Subtracting the weakest axis makes the
// secondary contribution vanish when the second and third axes exchange places.
void wall_axes(float3 n, out uint first, out uint second, out float share)
{
    float3 a = abs(n);
    first = a.x >= a.y && a.x >= a.z ? 0 : a.y >= a.z ? 1 : 2;
    second = first == 0 ? (a.y >= a.z ? 1 : 2) : first == 1 ? (a.x >= a.z ? 0 : 2) : (a.x >= a.y ? 0 : 1);
    uint third = 3 - first - second;
    float3 q = a * a; q *= q; q *= q;
    float main = max(q[first] - q[third], 1e-6), other = max(q[second] - q[third], 0);
    share = other / (main + other);
    // Y is among the two strongest throughout this fade, so it still needs only two samples.
    float slope = 1 - smoothstep(0.6, 0.85, a.y);
    if (first == 1) share *= slope;
    else if (second == 1) share = 1 - (1 - share) * slope;
}
float2 wall_uv(float3 p, uint axis, float3 n)
{
    if (axis == 0) return float2((n.x < 0 ? -1 : 1) * p.z, p.y);
    if (axis == 2) return float2((n.z < 0 ? 1 : -1) * p.x, p.y);
    return p.xz;
}
float3 wall_normal(float3 mapped, uint axis, float3 n)
{
    float3 u = axis == 0 ? float3(0, 0, n.x < 0 ? -1 : 1) : axis == 2 ? float3(n.z < 0 ? 1 : -1, 0, 0) : float3(1, 0, 0);
    float3 projected = u - n * dot(u, n);
    float3 tangent = projected * rsqrt(max(dot(projected, projected), 1e-12));
    // Numeric maps use green against picture +V, as on the unchanged top projection.
    return normalize(tangent * mapped.x + cross(n, tangent) * mapped.y + n * mapped.z);
}
#ifdef SACK_WGSL
// Keep the two projections in one browser call site; native shaders retain their established form.
void sample_wall(uint k, Sampler2D color, Sampler2D normal, Sampler2D height,
                 float2 uv, float2 u, float2 v, bool walls,
                 float3 p, float3 dx, float3 dy, float3 n, uint first, uint second, float share,
                 out float3 rgb, out float3 mapped, out float h)
{
    float3 colors[2], normals[2]; float heights[2];
    uint count = walls && share > 0.00001 ? 2 : 1;
    [loop] for (uint j = 0; j < count; j++) {
        uint axis = j == 0 ? first : second;
        float2 at = uv, a = u, b = v;
        if (walls) { at = wall_uv(p, axis, n); a = wall_uv(dx, axis, n); b = wall_uv(dy, axis, n); }
        sample_layer(k, color, normal, height, at, a, b, colors[j], normals[j], heights[j]);
        if (walls) normals[j] = wall_normal(normals[j], axis, n);
    }
    rgb = colors[0]; mapped = normals[0]; h = heights[0];
    if (count == 1) return;
    rgb = lerp(rgb, colors[1], share); h = lerp(h, heights[1], share);
    mapped = normalize(lerp(mapped, normals[1], share));
}

#else
void sample_wall(uint k, Sampler2D color, Sampler2D normal, Sampler2D height,
                 float2 uv, float2 u, float2 v, bool walls,
                 float3 p, float3 dx, float3 dy, float3 n, uint first, uint second, float share,
                 out float3 rgb, out float3 mapped, out float h)
{
    if (walls) { uv = wall_uv(p, first, n); u = wall_uv(dx, first, n); v = wall_uv(dy, first, n); }
    sample_layer(k, color, normal, height, uv, u, v, rgb, mapped, h);
    if (!walls) return;
    mapped = wall_normal(mapped, first, n);
    if (share <= 0.00001) return;
    float3 b, nb; float hb;
    sample_layer(k, color, normal, height, wall_uv(p, second, n), wall_uv(dx, second, n), wall_uv(dy, second, n), b, nb, hb);
    rgb = lerp(rgb, b, share); h = lerp(h, hb, share);
    mapped = normalize(lerp(mapped, wall_normal(nb, second, n), share));
}

#endif

[shader("fragment")]
Out ground_layer_fs(Seen i)
{
#ifdef PAGE_LAYERS
    Out o;
    o.surface = float4(fold(normalize(i.normal)), clamp(material.eye.z, 0.045, 1), 1);
    o.albedo = float4(material.color.rgb, 0); o.glow = float4(0, 0, 0, material.eye.w);
    o.motion = page_changed(page_table, page_field, i.grid.xy) ? float2(8, -8) : (i.last.xy / i.last.z - i.now.xy / i.now.z) * float2(0.5, -0.5);
#else
    Out o = plain(i, painted);
#endif
    float4 weights = weights_at(i), heights = 0;
    float3 colors[4], normals[4];
    float2 at = i.grid.xy * material.grid.y * material.layers.w;
    float2 dx = ddx(at), dy = ddy(at);
    // Derivatives stay outside slope-dependent control flow, also on WebGPU.
    float3 p3 = float3(at.x, i.grid.z * material.layers.w, at.y);
    float3 dx3 = float3(dx.x, ddx(p3.y), dx.y), dy3 = float3(dy.x, ddy(p3.y), dy.y);
#ifdef GROUND_TOP_ONLY
    bool walls = false;
#else
    bool walls = abs(i.grid.w) < 0.85;
#endif
    float3 x_axis = float3(1, 0, 0), y_axis = float3(0, 1, 0), z_axis = float3(0, 0, 1), local_normal = float3(0, 1, 0);
    uint first = 1, second = 0; float share = 0;
    if (walls) {
        x_axis = normalize(float3(material.now[0].x, material.now[1].x, material.now[2].x));
        y_axis = normalize(float3(material.now[0].y, material.now[1].y, material.now[2].y));
        z_axis = normalize(float3(material.now[0].z, material.now[1].z, material.now[2].z));
        float3 n = normalize(i.normal);
        local_normal = normalize(float3(dot(n, x_axis), dot(n, y_axis), dot(n, z_axis)));
        wall_axes(local_normal, first, second, share);
    }
    [unroll] for (uint k = 0; k < 4; k++) {
        float size = material.tint[k * 2 + 1].x;
        float2 uv = at / size, u = dx / size, v = dy / size;
        colors[k] = 0; normals[k] = float3(0, 0, 1);
        if (weights[k] <= 0) continue;
        if (k == 0) sample_wall(k, color0, normal0, height0, uv, u, v, walls, p3 / size, dx3 / size, dy3 / size, local_normal, first, second, share, colors[k], normals[k], heights[k]);
        else if (k == 1) sample_wall(k, color1, normal1, height1, uv, u, v, walls, p3 / size, dx3 / size, dy3 / size, local_normal, first, second, share, colors[k], normals[k], heights[k]);
        else if (k == 2) sample_wall(k, color2, normal2, height2, uv, u, v, walls, p3 / size, dx3 / size, dy3 / size, local_normal, first, second, share, colors[k], normals[k], heights[k]);
        else sample_wall(k, color3, normal3, height3, uv, u, v, walls, p3 / size, dx3 / size, dy3 / size, local_normal, first, second, share, colors[k], normals[k], heights[k]);
    }
    float4 scores = heights + weights;
    float top = -1e20;
    for (uint k = 0; k < 4; k++) if (weights[k] > 0) top = max(top, scores[k]);
    weights *= max(0, scores - top + material.layers.z);
    weights /= max(dot(weights, 1), 1e-8);
    float3 rgb = 0, mapped = 0; float roughness = 0, textured = 0;
    for (uint k = 0; k < 4; k++) { rgb += colors[k] * weights[k]; mapped += normals[k] * weights[k]; roughness += material.tint[k * 2].w * weights[k]; textured += (material.tint[k * 2 + 1].y > 0 ? 1 : 0) * weights[k]; }
    rgb *= lerp(1, 0.8 + 0.2 * broad_noise(at / 40), textured);
    float3 n = normalize(i.normal);
    if (walls) n = normalize(x_axis * mapped.x + y_axis * mapped.y + z_axis * mapped.z);
    else {
        float3 tangent = normalize(float3(material.now[0].x, material.now[1].x, material.now[2].x));
        tangent = normalize(tangent - n * dot(tangent, n));
        float3 across = cross(n, tangent);
        n = normalize(tangent * mapped.x + across * mapped.y + n * mapped.z);
    }
    o.surface = float4(fold(n), clamp(roughness, 0.045, 1), 1);
    o.albedo = float4(rgb, 0);
    return o;
}
