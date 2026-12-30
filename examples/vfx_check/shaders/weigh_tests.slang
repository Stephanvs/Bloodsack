// Adds up what is in a fog grid whose slices grow from `near` to `far`: extinction times volume, and
// the light it gives off times volume, in millionths.
#include "sdl.slangh"

struct Weigh { float4 cells; float4 shape; };       // Cells; near, logarithm of far over near, width and height of the view at distance 1.
COMPUTE_UNIFORM(Weigh, w, 0);
COMPUTE_SAMPLED(Sampler3D, media, 0);
COMPUTE_SAMPLED(Sampler3D, glow, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, sums, 0);

[shader("compute")]
[numthreads(4, 4, 4)]
void weigh_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id >= uint3(w.cells.xyz))) return;
    float3 at = (float3(id) + 0.5) / w.cells.xyz;
    float z0 = w.shape.x * exp(w.shape.y * float(id.z) / w.cells.z), z1 = w.shape.x * exp(w.shape.y * float(id.z + 1) / w.cells.z);
    float volume = w.shape.z * w.shape.w / (w.cells.x * w.cells.y) * (z1 * z1 * z1 - z0 * z0 * z0) / 3;
    float4 m = media.SampleLevel(at, 0), g = glow.SampleLevel(at, 0);
    InterlockedAdd(sums[0], uint(m.a * volume * 1e6 + 0.5));
    InterlockedAdd(sums[1], uint(g.r * volume * 1e6 + 0.5));
}
