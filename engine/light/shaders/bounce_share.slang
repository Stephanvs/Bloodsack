#include "output.slangh"
// Each pixel that has cast a ray looks at the samples of some neighbours, takes one by its worth here, and asks with a ray
// whether it can see it. If not, it stays with its own.
#include "trace.slangh"
#include "geometry.slangh"
#include "sample.slangh"
#include "gloss.slangh"

COMPUTE_FRAME;
COMPUTE_SAMPLED(Sampler2D, near, 0);
COMPUTE_SAMPLED(Sampler2D, half_surface, 1);
COMPUTE_SAMPLED(Sampler2D, albedo, 2);
COMPUTE_SAMPLED(Sampler2D, energy, 3);
COMPUTE_READ(StructuredBuffer<Node>, nodes, 4);
COMPUTE_READ(StructuredBuffer<Tri>, tris, 5);
COMPUTE_READ(StructuredBuffer<Thing>, things, 6);
COMPUTE_READ(StructuredBuffer<Held>, held, 7);
struct Mine { float4 numbers; };  // half-size pixels that share a ray, across
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_OUTPUT_2D(float4, bounce, 0, "rgba16f");
COMPUTE_OUTPUT_2D(float4, gloss, 1, "rgba16f");   // what a rough surface mirrors of the same light, and how far off that is, or -1 for nothing new
// How much brighter the highlight of the pixel's sample is, seen from here, than from where the eye was a frame ago, and how bright it is.
COMPUTE_OUTPUT_2D(float2, turns, 2, "rgba16f");

[shader("compute")]
[numthreads(8, 8, 1)]
void bounce_share_cs(uint3 id : SV_DispatchThreadID)
{
    uint every = uint(mine.numbers.x), frame_no = uint(frame.expose.z);
    uint2 size = uint2(ceil(frame.size.xy * 0.5)), squares = (size + every - 1) / every;
    uint2 pixel = min(shares_with(id.xy, every, frame_no), size - 1);
    float2 at = (pixel + 0.5) / size;
    COMPUTE_STORE(turns, id.xy, 0);
    float d = near.SampleLevel(at, 0).r;
    if (d > 50000 || any(id.xy >= squares)) { COMPUTE_STORE(bounce, id.xy, float4(0, 0, 0, -1)); COMPUTE_STORE(gloss, id.xy, float4(0, 0, 0, -1)); return; }
    float3 n = unfold(half_surface.SampleLevel(at, 0).xy);
    float3 p = world_from(frame, (float2(stands_for(pixel, frame.size.xy)) + 0.5) * frame.size.zw, d);
    uint seed = scramble(id.x + id.y * 4099 + frame_no * 7919 + 77);
    Held own = held[id.x + id.y * squares.x];
    float2 uv = (float2(stands_for(pixel, frame.size.xy)) + 0.5) * frame.size.zw;
    float4 a = albedo.SampleLevel(uv, 0);
    float3 view = normalize(frame.eye.xyz - p);
    float3 seen = normalize(n + view * max(0, 0.001 - dot(n, view)));
    float roughness = half_surface.SampleLevel(at, 0).z;
    Gloss g = gloss_of(seen, view, roughness, lerp(0.04, luminance(a.rgb), a.a), energy);
    float3 view_last = normalize(frame.eye_last.xyz - p);
    Gloss last = gloss_of(normalize(n + view_last * max(0, 0.001 - dot(n, view_last))), view_last, roughness, g.f0, energy);
    // How much brighter its sample is in the highlight from here than from where the eye was a frame ago. That needs no ray, so each pixel says it
    // in each frame, also where the work is done in turns.
    float3 own_way = normalize(own.at - p);
    float own_light = luminance(light_of(own)), own_shine = own_light * gloss_toward(g, own_way);
    if (own.weight < 1e9) COMPUTE_STORE(turns, id.xy, clamp(float2(own_shine - own_light * gloss_toward(last, own_way), own_shine) * own.weight, -60000, 60000));
    // No new ray, so nothing new to add to the mean.
    if ((own.marks & OLD) != 0) { COMPUTE_STORE(bounce, id.xy, float4(0, 0, 0, -1)); COMPUTE_STORE(gloss, id.xy, float4(0, 0, 0, -1)); return; }
    Held best = own;
    float own_worth = worth(own, p, n);
    float rays = rays_of(own);
    float sum = own_worth * own.weight * rays;
    bool other = false;
    // The same samples, drawn once more by what they bring to the highlight. The best for the dull light is seldom the best here.
    Held shine = own;
    float shines = own_shine * own.weight * rays;
    bool foreign = false;
    float turn = chance(seed) * 2 * PI;
    const uint LOOKS = 5;
    [loop] for (uint i = 0; i < LOOKS; i++) {
        float2 off = sunflower(i, LOOKS, turn) * 20 / every;
        int2 q = int2(id.xy) + int2(round(off));
        if (any(q < 0) || any(q >= int2(squares))) continue;
        uint2 other_pixel = min(shares_with(uint2(q), every, frame_no), size - 1);
        float2 there = (other_pixel + 0.5) / size;
        float e = near.SampleLevel(there, 0).r;
        if (abs(e - d) > 0.1 * d || dot(n, unfold(half_surface.SampleLevel(there, 0).xy)) < 0.9) continue;
        float3 o = world_from(frame, (float2(stands_for(other_pixel, frame.size.xy)) + 0.5) * frame.size.zw, e);
        if (abs(dot(o - p, n)) > 0.02 * d) continue;
        Held x = held[q.x + q.y * squares.x];
        float count = rays_of(x);
        if (count < 1) continue;
        float j = turned(x, o, p);
        // A sample that cannot be turned toward this pixel says nothing, and must not count as darkness.
        if (j <= 0) continue;
        rays += count;
        float w = worth(x, p, n) * j * x.weight * count;
        if (!(w > 0 && w < 1e9)) continue;
        sum += w;
        if (chance(seed) * sum < w) { best = x; other = true; }
        float3 way = normalize(x.at - p);
        float brings = luminance(light_of(x)) * j * x.weight * count;
        if (!(brings > 0 && brings < 1e9)) continue;
        w = brings * gloss_toward(g, way);
        if (!(w > 0)) continue;
        shines += w;
        if (chance(seed) * shines < w) { shine = x; foreign = true; }
    }
    float value = worth(best, p, n);
    float weight = value > 1e-9 ? sum / (rays * value) : 0;
    if (other) {
        float3 from_ = p + n * (0.002 + max(0.0005 * d, geometry_error(frame, half_surface.SampleLevel(at, 0))));
        float3 to = best.at - from_;
        float far = length(to);
        if (trace(nodes, tris, things, from_, to / far, far * 0.998 - 0.004, true).tri != NOBODY) {
            best = own;
            weight = own.weight;
        }
    }
    float3 to = best.at - p;
    float far = length(to);
    float3 light = light_of(best) * saturate(dot(n, to / max(far, 1e-6))) / PI * weight;
    COMPUTE_STORE(bounce, id.xy, float4(min(light, 1000), far));
    // All samples together say how bright it is, and the drawn one its colour and whether anything stands before it.
    float bright = shines / max(rays, 1);
    if (foreign) {
        float3 from_ = p + n * (0.002 + max(0.0005 * d, geometry_error(frame, half_surface.SampleLevel(at, 0))));
        to = shine.at - from_;
        far = length(to);
        if (trace(nodes, tris, things, from_, to / far, far * 0.998 - 0.004, true).tri != NOBODY) {
            shine = own;
            bright = own_shine * own.weight;
        }
    }
    far = length(shine.at - p);
    float3 color = light_of(shine) / max(luminance(light_of(shine)), 1e-9);
    COMPUTE_STORE(gloss, id.xy, float4(min(color * bright, 1000), min(far, 50)));
}
