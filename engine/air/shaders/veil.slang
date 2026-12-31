#include "output.slangh"
// Haze and fog before every place in view, in the volume that see-through things read.
#include "air.slang"
#include "veil.slangh"
COMPUTE_UNIFORM(AirFrame, frame, 0);
COMPUTE_SAMPLED(Sampler3D, haze, 0);
COMPUTE_SAMPLED(Sampler3D, haze_through, 1);
COMPUTE_SAMPLED(Sampler3D, fog, 2);
COMPUTE_SAMPLED(Sampler2D, shade, 3);
COMPUTE_WRITE(WRITE_ONLY_3D(float4, "rgba16f"), veil, 0);

[shader("compute")]
[numthreads(8, 8, 4)]
void veil_cs(uint3 id : SV_DispatchThreadID)
{
    uint3 size;
    veil.GetDimensions(size.x, size.y, size.z);
    if (any(id >= size)) return;
    // White that covers all, so that its colour is what gets through and the light is what comes on top.
    float2 uv = (id.xy + 0.5) / size.xy;
    float longer;
    float3 dir = ray_through(frame, uv, longer);
    float distance = veil_distance(id.z) * longer;
    Seen h = haze_to(frame, haze, haze_through, uv, distance);
    Fogged g = fog_to(frame, fog, shade, uv, dir, distance);
    COMPUTE_STORE(veil, id, float4(min((h.light * g.through + g.light) * frame.shown.x, 60000), dot(h.through, float3(0.2126, 0.7152, 0.0722)) * g.through));
}
