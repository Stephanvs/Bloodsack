#include "pass.slangh"
#include "output.slangh"
#include "../../../engine/lens/shaders/color.slangh"
#include "../../../engine/lens/shaders/reflection.slangh"
REFLECTION_DATA(source, 0);
COMPUTE_OUTPUT_2D(float4, encoded, 0, "rgba16f");
[shader("compute")]
[numthreads(8, 8, 1)]
void reflection_scene_encode_cs(uint3 id : SV_DispatchThreadID) {
    uint w, h; encoded.GetDimensions(w, h); if (any(id.xy >= uint2(w, h))) return;
    uint i = id.y * w + id.x;
    float4 v = REFLECTION_FETCH(source, int2(id.xy), 1.0 / float2(w, h));
    ReflectionHit hit; hit.kind = i % 17 == 0 ? 2u : 1u; hit.at = v.xyz; hit.light = v.w;
    hit.strength = exp2(float(i % 15) * 2 - 12);
    COMPUTE_STORE(encoded, id.xy, reflection_source_pack(hit));
}
