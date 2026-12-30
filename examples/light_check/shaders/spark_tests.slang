// Adds one lamp on the GPU, as an effect would.
#include "../../../engine/render/shaders/lamp_lists.slangh"

COMPUTE_WRITE(RWStructuredBuffer<Light>, added, 0);

[shader("compute")]
[numthreads(1, 1, 1)]
void spark_cs(uint3 id : SV_DispatchThreadID) { add_lamp(added, point_lamp(float3(-1.2, 1.1, -0.6), 6, float3(9, 6, 3))); }
