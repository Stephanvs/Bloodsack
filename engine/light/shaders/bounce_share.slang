// Each pixel that has cast a ray looks at the samples of some neighbours, takes one by its worth here, and asks with a ray
// whether it can see it. If not, it stays with its own.
#include "trace.slangh"
#include "sample.slangh"

COMPUTE_FRAME;
COMPUTE_SAMPLED(Sampler2D, near, 0);
COMPUTE_SAMPLED(Sampler2D, half_surface, 1);
COMPUTE_READ(StructuredBuffer<Node>, nodes, 2);
COMPUTE_READ(StructuredBuffer<Tri>, tris, 3);
COMPUTE_READ(StructuredBuffer<Thing>, things, 4);
COMPUTE_READ(StructuredBuffer<Held>, held, 5);
struct Mine { float4 numbers; };  // half-size pixels that share a ray, across
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_WRITE(RWTexture2D<float4>, bounce, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void bounce_share_cs(uint3 id : SV_DispatchThreadID)
{
    uint every = uint(mine.numbers.x), frame_no = uint(frame.expose.z);
    uint2 size = uint2(ceil(frame.size.xy * 0.5)), squares = (size + every - 1) / every;
    uint2 pixel = min(shares_with(id.xy, every, frame_no), size - 1);
    float2 at = (pixel + 0.5) / size;
    float d = near.SampleLevel(at, 0).r;
    if (d > 50000 || any(id.xy >= squares)) { bounce[id.xy] = float4(0, 0, 0, -1); return; }
    float3 n = unfold(half_surface.SampleLevel(at, 0).xy);
    float3 p = world_from(frame, (float2(stands_for(pixel, frame.size.xy)) + 0.5) * frame.size.zw, d);
    uint seed = scramble(id.x + id.y * 4099 + frame_no * 7919 + 77);
    Held own = held[id.x + id.y * squares.x];
    // No new ray, so nothing new to add to the mean.
    if ((own.marks & OLD) != 0) { bounce[id.xy] = float4(0, 0, 0, -1); return; }
    Held best = own;
    float own_worth = worth(own, p, n);
    float rays = rays_of(own);
    float sum = own_worth * own.weight * rays;
    bool other = false;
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
    }
    float value = worth(best, p, n);
    float weight = value > 1e-9 ? sum / (rays * value) : 0;
    if (other) {
        float3 from_ = p + n * (0.002 + 0.0005 * d);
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
    bounce[id.xy] = float4(min(light, 1000), far);
}
