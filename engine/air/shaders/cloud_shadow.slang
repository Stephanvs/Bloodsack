#include "output.slangh"
// The share of the sun's light that gets through the clouds, for places on the plane y = 0.
#include "cloud_shapes.slang"
COMPUTE_UNIFORM(AirFrame, frame, 0);
COMPUTE_SAMPLED(Sampler3D, shape, 0);
COMPUTE_SAMPLED(Sampler3D, detail, 1);
COMPUTE_SAMPLED(Sampler3D, weather, 2);
#ifdef SACK_WGSL
COMPUTE_WRITE(WRITE_ONLY_2D(float4, "rgba16f"), map, 0);
#else
COMPUTE_WRITE(WRITE_ONLY_2D(float, "r32f"), map, 0);
#endif

[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_shadow_cs(uint3 id : SV_DispatchThreadID)
{
    float2 on = frame.cloud_shadow.xy + ((id.xy + 0.5) / 512 * 2 - 1) * frame.cloud_shadow.z;
    float3 way = frame.sun_way();
    way = normalize(float3(way.x, max(way.y, 0.08), way.z));
    float3 at = float3(on.x, 0, on.y);
    float from = crossings(frame, at, way, frame.cloud.x).y, to = crossings(frame, at, way, frame.cloud.x + frame.cloud.y).y;
    float step = (to - from) / 20, depth = 0;
    for (uint i = 0; i < 20; i++)
    {
        float unused = 0;
        depth += cloud_at(frame, shape, detail, weather, at + way * (from + (i + 0.5) * step), false, 47, unused) * step;
    }
#ifdef SACK_WGSL
    COMPUTE_STORE(map, id.xy, float4(exp(-depth), 0, 0, 0));
#else
    COMPUTE_STORE(map, id.xy, exp(-depth));
#endif
}
