#include "pass.slangh"
FRAGMENT_SAMPLED(Sampler2D, hdr, 0);

// The picture before anything see-through. `steady.slang` finds sparks and smoke by the difference.
[shader("fragment")]
float4 before_fs(Cover i) : SV_Target { return float4(hdr.SampleLevel(i.uv, 0).rgb, 1); }
