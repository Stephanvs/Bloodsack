#include "sdl.slangh"

// For passes that write only depth, such as shadow maps. The colour goes nowhere. An empty shader
// would do, but NVIDIA's Vulkan driver 621.47 crashes when it draws with one.
[shader("fragment")]
float4 depth_fs() : SV_Target { return 0; }
