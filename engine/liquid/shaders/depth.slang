#include "output.slangh"
#include "depth.slangh"
#include "sdl.slangh"
COMPUTE_SAMPLED(DEPTH_MAP, depth, 0);
COMPUTE_OUTPUT_2D(float, output, 0, "r32f");
[shader("compute")]
[numthreads(8, 8, 1)]
void liquid_depth_cs(uint3 id : SV_DispatchThreadID)
{
    uint width, height;
    output.GetDimensions(width, height);
    if (id.x >= width || id.y >= height) return;
    COMPUTE_STORE(output, id.xy, DEPTH_LEVEL(depth, (float2(id.xy) + 0.5) / float2(width, height), 0).r);
}
