// One ray from each half-size pixel, more often where light counts more, and the light it finds.
#include "found.slangh"

COMPUTE_SAMPLED(Sampler2D, near, 2);
COMPUTE_SAMPLED(Sampler2D, half_surface, 3);
FOUND_BUFFERS(4, 5, 6, 7, 8, 9)
struct Mine { float4 numbers; };  // pixels of the half-size picture that share a ray, across
COMPUTE_UNIFORM(Mine, mine, 2);
COMPUTE_WRITE(RWTexture2D<float4>, bounce, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void bounce_rays_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = ceil(frame.size.xy * 0.5);
    uint every = uint(mine.numbers.x);
    uint frame_no = uint(frame.expose.z);
    // With fewer rays than pixels, the pixels of a square take turns.
    uint2 pixel = id.xy * every + (every == 1 ? 0 : uint2(frame_no & 1, (frame_no >> 1) & 1));
    float2 at = (pixel + 0.5) / size;
    float d = near.SampleLevel(at, 0).r;
    if (d > 50000 || any(at > 1)) { bounce[id.xy] = float4(0, 0, 0, -1); return; }
    float3 n = unfold(half_surface.SampleLevel(at, 0).xy);
    float3 p = world_from(frame, (float2(stands_for(pixel)) + 0.5) * frame.size.zw, d);
    // Two numbers that fill the square evenly over time and differ between neighbours: Roberts' sequence.
    float a = frac(dither(float2(pixel)) + frame_no * 0.7548776662), b = frac(dither(float2(pixel.yx) + 47.5) + frame_no * 0.5698402910);
    float3 x, y;
    across_of(n, x, y);
    float r = sqrt(a), turn = b * 2 * PI;
    float3 way = x * r * cos(turn) + y * r * sin(turn) + n * sqrt(max(1 - a, 0));
    uint seed = scramble(pixel.x + pixel.y * 4099 + frame_no * 104729);
    float distance;
    bool back;
    float3 facing;
    float3 light = light_along(p + n * (0.002 + 0.0005 * d), way, false, seed, distance, back, facing);
    bounce[id.xy] = float4(min(light * frame.expose.x, 1000), distance);
}
