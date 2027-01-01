#define GROUND_INLINE_PATCHES
#include "instances.slang"

[shader("vertex")]
Seen ground_inline_instances_vs(uint id : SV_VertexID, uint which : SV_InstanceID) { return instance_seen(id, which); }
[shader("vertex")]
float4 ground_inline_instances_shadow_vs(uint id : SV_VertexID, uint which : SV_InstanceID) : SV_Position { return instance_shadow(id, which); }
