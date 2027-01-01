#include "depth.slangh"
#include "output.slangh"
// Mirror images of what is on the screen: one ray for every four pixels, in a direction that the roughness of
// the surface spreads. The picture of the last frame says what the ray sees.
//
// After Stachowiak, "Stochastic Screen-Space Reflections", 2015. Facets: Heitz, "Sampling the GGX Distribution
// of Visible Normals", 2018.
#include "surface.slangh"
#include "color.slangh"
#include "reflection.slangh"
COMPUTE_FRAME;
COMPUTE_SAMPLED(DEPTH_MAP, depth, 0);
COMPUTE_SAMPLED(Sampler2D, surface, 1);
COMPUTE_SAMPLED(Sampler2D, motion, 2);
COMPUTE_SAMPLED(Sampler2D, last, 3);
COMPUTE_SAMPLED(Sampler2D, albedo, 4);
COMPUTE_SAMPLED(Sampler2D, energy, 5);
COMPUTE_OUTPUT_2D(float4, rays, 0, "rgba16f");
COMPUTE_OUTPUT_2D(float4, witness, 1, "rgba16f");    // light times trust, and the trust

// Past this roughness the sky's light is as good.
static const float ROUGHEST = 0.8;
static const int STEPS = 40;

// Two calls with a fixed shift between them give nearly the same number twice, and rays that scatter along a few lines.
// Independent numbers come from the axes the other way round, or from one of them mirrored.
float noise(float2 p) { return frac(52.9829189 * frac(dot(p, float2(0.06711056, 0.00583715)))); }

// How much of the light that comes back along one facet a surface mirrors, over the mean of all facets that the eye sees. At a flat
// angle most of what a floor mirrors comes from the flattest directions, so a door behind it gives a broad sheen.
float weight_of(float nv, float nl, float vh, float roughness, float f0, float2 mean)
{
    float a2 = pow(roughness, 4);
    float on = sqrt(1 + a2 * (1 / (nv * nv) - 1)), off = sqrt(1 + a2 * (1 / (nl * nl) - 1));
    float shadow = (1 + on) / (on + off);
    return (f0 + (1 - f0) * pow(1 - vh, 5)) * shadow / max(f0 * mean.x + mean.y, 1e-4);
}

float3 facet(float3 v, float alpha, float2 u)
{
    float3 h = normalize(float3(alpha * v.xy, v.z));
    float3 a = h.z < 0.9999 ? normalize(cross(float3(0, 0, 1), h)) : float3(1, 0, 0);
    float3 b = cross(h, a);
    float r = sqrt(u.x), t = 2 * PI * u.y;
    float x = r * cos(t), y = r * sin(t);
    float s = 0.5 * (1 + h.z);
    y = lerp(sqrt(1 - x * x), y, s);
    float3 n = x * a + y * b + sqrt(max(1 - x * x - y * y, 0)) * h;
    return normalize(float3(alpha * n.xy, max(n.z, 0)));
}

[shader("compute")]
[numthreads(8, 8, 1)]
void rays_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = frame.size.xy;
    int2 p = min(int2(id.xy) * 2, int2(size) - 1);
    if (any(id.xy >= uint2(ceil(size * 0.5)))) return;
    COMPUTE_STORE(rays, id.xy, 0);
    COMPUTE_STORE(witness, id.xy, 0);
    float d = DEPTH_FETCH(depth, p, frame.size.zw).r;
    float4 s = TEXEL(surface, p, frame.size.zw);
    if (d <= 0 || s.z > ROUGHEST || frame.expose.w == 0 || frame.expose.y <= 0) return;

    float2 uv = (p + 0.5) * frame.size.zw;
    float3 at = world_at(frame, uv, d);
    float3 n = unfold(s.xy);
    float3 view = normalize(frame.eye.xyz - at);
    float alpha = max(s.z * s.z, 0.0005);
    float3 x = normalize(cross(abs(n.y) < 0.99 ? float3(0, 1, 0) : float3(1, 0, 0), n)), y = cross(n, x);
    float turn = frame.expose.z;
    float2 u = frac(float2(noise(id.xy), noise(float2(id.yx) + 47.5)) + turn * float2(0.75487767, 0.56984029));
    // The far tail of the lobe is rare and noisy, so it is left to the sky's light.
    u.x *= 0.85;
    float3 v = float3(dot(view, x), dot(view, y), max(dot(view, n), 0.001));
    float3 h = facet(v, alpha, u);
    float3 way = reflect(-view, x * h.x + y * h.y + n * h.z);
    if (dot(way, n) <= 0) return;
    // A ray that comes back toward the camera meets the sides of things that the camera does not see. The few
    // it does find would stand in the mirror as scraps, so it fades to the sky's light.
    float forth = 1 - smoothstep(-0.25, 0.25, dot(way, view));
    if (forth <= 0) return;

    // The ray from its start to where it leaves the picture, as a line in screen and depth.
    float far = view_distance(frame, d);
    float3 from_ = at + n * far * 0.002;
    float4 c0 = mul(frame.to_clip, float4(from_, 1));
    float reach = 200;
    float4 c1 = mul(frame.to_clip, float4(from_ + way * reach, 1));
    if (c1.w < frame.lens.x * 2) {
        reach *= (c0.w - frame.lens.x * 2) / (c0.w - c1.w);
        c1 = mul(frame.to_clip, float4(from_ + way * reach, 1));
    }
    float3 a = float3(c0.xy / c0.w * float2(0.5, -0.5) + 0.5, c0.z / c0.w);
    float3 b = float3(c1.xy / c1.w * float2(0.5, -0.5) + 0.5, c1.z / c1.w);
    float3 line_ = b - a;
    float cut = 1;
    for (int k = 0; k < 2; k++) {
        if (a[k] + line_[k] > 1) cut = min(cut, (1 - a[k]) / line_[k]);
        if (a[k] + line_[k] < 0) cut = min(cut, -a[k] / line_[k]);
    }
    line_ *= saturate(cut);
    float pixels = length(line_.xy * size);
    if (pixels < 1) return;

    // Short steps near the start, where contact shows, and longer ones farther out.
    float first = 1.5 / pixels;
    float offset = noise(float2(id.x, -float(id.y)) + frac(turn * 0.618034) * 61);
    float before = 0, t = 0;
    // `lost` once the ray has been behind something. Then nobody knows what it met there.
    bool hit = false, lost = false;
    for (int i = 0; i < STEPS && !hit; i++) {
        float share = (i + offset) / STEPS;
        before = t;
        t = max(first * (i + 1), share * share);
        if (t > 1) break;
        float3 q = a + line_ * t;
        float there = DEPTH_LEVEL(depth, q.xy, 0).r;
        if (there > q.z) {
            // Behind something. It counts when the ray has not passed far behind it.
            float ray_far = frame.lens.x / max(q.z, 1e-7), thing = frame.lens.x / there;
            float slab = 0.1 + thing * 0.02 + abs(frame.lens.x / max(a.z + line_.z * before, 1e-7) - ray_far);
            hit = ray_far - thing < slab;
            lost = lost || !hit;
        }
    }
    // A ray that was in front of everything to its far end sees what is there, most often the sky through a door or a window.
    bool open = !hit && !lost && cut >= 1;
    if (!hit && !open) return;
    if (open) before = t = 1;
    for (int j = 0; j < 5 && hit; j++) {
        float mid = (before + t) * 0.5;
        float3 q = a + line_ * mid;
        if (DEPTH_LEVEL(depth, q.xy, 0).r > q.z) t = mid; else before = mid;
    }
    float2 found = (a + line_ * t).xy;
    float3 hn = unfold(TEXEL(surface, int2(found * size), frame.size.zw).xy);
    // The back of a thing is not on the screen.
    if (hit && dot(hn, way) > 0.05) return;
    float2 then = found - frame.lens.zw + motion.SampleLevel(found, 0).xy;
    float2 edge = min(min(found, 1 - found), min(then, 1 - then));
    float trust = saturate(min(edge.x, edge.y) * 12) * saturate((ROUGHEST - s.z) * 5) * forth;
    if (trust <= 0) return;
    float3 light = last.SampleLevel(then, 0).rgb * frame.expose.x / frame.expose.y;
    float4 stuff = TEXEL(albedo, p, frame.size.zw);
    float nv = v.z, much = weight_of(nv, max(dot(way, n), 1e-3), saturate(dot(v, h)), s.z, lerp(0.04, luminance(stuff.rgb), stuff.a), energy.SampleLevel(energy_place(nv, s.z), 0).rg);
    float3 incident = min(light * min(much, 4), 1000) * trust;
    COMPUTE_STORE(rays, id.xy, float4(incident, trust));
    // Where this incident light can be checked next frame, without another ray.
    COMPUTE_STORE(witness, id.xy, reflection_hit_pack(float4(found - frame.lens.zw, luminance(light), luminance(incident))));
}
