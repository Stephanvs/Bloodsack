#include "pass.slangh"
FRAGMENT_FRAME;
FRAGMENT_SAMPLED(Sampler2D, ambient, 0);

// Light from the surroundings, added to the direct light once every pass has had its say about it.
[shader("fragment")]
float4 combine_fs(Cover i) : SV_Target { return float4(ambient.SampleLevel(i.uv, 0).rgb, 1); }
