#include "sdl.slangh"
COMPUTE_SAMPLED(Sampler2D, depth, 0);
COMPUTE_WRITE(RWTexture2D<float>, output, 0);
[shader("compute")]
[numthreads(8, 8, 1)]
void liquid_depth_cs(uint3 id : SV_DispatchThreadID)
{
    uint width, height;
    output.GetDimensions(width, height);
    if (id.x >= width || id.y >= height) return;
    output[id.xy] = depth.SampleLevel((float2(id.xy) + 0.5) / float2(width, height), 0).r;
}
