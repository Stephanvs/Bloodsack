#include "pass.slangh"
#include "output.slangh"
#include "../../../engine/lens/shaders/color.slangh"
#include "../../../engine/lens/shaders/reflection.slangh"
REFLECTION_DATA(source, 0);
COMPUTE_OUTPUT_2D(float4, decoded, 0, "rgba32f");
COMPUTE_OUTPUT_2D(float4, metadata, 1, "rgba32f");
[shader("compute")]
[numthreads(8, 8, 1)]
void reflection_scene_decode_cs(uint3 id : SV_DispatchThreadID) {
    uint w, h; decoded.GetDimensions(w, h); if (any(id.xy >= uint2(w, h))) return;
    ReflectionHit hit = reflection_source_read(REFLECTION_FETCH(source, int2(id.xy), 1.0 / float2(w, h)));
    COMPUTE_STORE(decoded, id.xy, float4(hit.at, hit.light));
    COMPUTE_STORE(metadata, id.xy, float4(hit.kind, hit.strength, 0, 0));
}
