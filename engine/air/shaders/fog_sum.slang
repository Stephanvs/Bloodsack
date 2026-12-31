#include "output.slangh"
// Adds the cells of the fog grid up from the eye: light so far, and the share of light left.
#include "air.slang"
COMPUTE_UNIFORM(AirFrame, frame, 0);
COMPUTE_SAMPLED(Sampler3D, cells, 0);
COMPUTE_WRITE(WRITE_ONLY_3D(float4, "rgba16f"), sum, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void fog_sum_cs(uint3 id : SV_DispatchThreadID)
{
    uint3 grid = uint3(frame.fog_grid.xyz);
    if (any(id.xy >= grid.xy)) return;
    float3 light = 0;
    float left = 1, from = 0;
    for (uint z = 0; z < grid.z; z++)
    {
        float to = slice_start(frame, float(z + 1) / grid.z);
        float length = to - from;
        from = to;
        float4 cell = cells.SampleLevel((uint3(id.xy, z) + 0.5) / float3(grid), 0);
        // The exact integral over a cell with one source and one extinction.
        float kept = exp(-cell.a * length);
        light += left * cell.rgb * (cell.a * length > 1e-4 ? (1 - kept) / cell.a : length);
        left *= kept;
        COMPUTE_STORE(sum, uint3(id.xy, z), float4(light, left));
    }
}
