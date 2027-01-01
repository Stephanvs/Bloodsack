#define GROUND_INLINE_PATCHES
#include "page_instances.slang"

[shader("vertex")]
Seen ground_page_inline_instances_vs(uint id : SV_VertexID, uint which : SV_InstanceID) { return page_instance_seen(id, which); }
[shader("vertex")]
float4 ground_page_inline_instances_shadow_vs(uint id : SV_VertexID, uint which : SV_InstanceID) : SV_Position { return page_instance_shadow(id, which); }
