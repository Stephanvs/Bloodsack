// Test the production metadata codec through real half storage, including every finite coordinate code.
#include "pass.slangh"
#include "output.slangh"
#include "../../../engine/lens/shaders/color.slangh"
#include "../../../engine/lens/shaders/reflection.slangh"
REFLECTION_DATA(source, 0);
COMPUTE_OUTPUT_2D(float4, encoded, 0, "rgba16f");

[shader("compute")]
[numthreads(8, 8, 1)]
void reflection_encode_cs(uint3 id : SV_DispatchThreadID)
{
    uint width, height;
    encoded.GetDimensions(width, height);
    if (any(id.xy >= uint2(width, height))) return;
    COMPUTE_STORE(encoded, id.xy, reflection_hit_pack(REFLECTION_FETCH(source, int2(id.xy), 1.0 / float2(width, height))));
}
