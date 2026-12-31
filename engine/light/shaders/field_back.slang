#include "output.slangh"
// Copies rows of the light field back, so that both copies of it agree where only one grid was at work.
#include "common.slangh"

COMPUTE_FRAME;
struct Mine { float4 numbers; };   // the first row, and one over the size of the texture
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, from_, 0);
COMPUTE_OUTPUT_2D(float4, to, 0, "rgba16f");

[shader("compute")]
[numthreads(8, 8, 1)]
void field_back_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 at = id.xy + uint2(0, uint(mine.numbers.x));
    COMPUTE_STORE(to, at, texel(from_, at, mine.numbers.yz));
}
