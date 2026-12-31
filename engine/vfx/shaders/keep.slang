// Keeps a depth in a smaller size, for particles that bounce off what is in it. `over_vs` draws it.
#include "sdl.slangh"

struct Out { float4 pos : SV_Position; float2 uv : TEXCOORD0; };
// The pixels of the whole picture, and one of them as a share of it.
struct Size { float4 size; };
FRAGMENT_UNIFORM(Size, size, 0);
FRAGMENT_SAMPLED(Sampler2D, solid, 0);

// One of the pixels that lie here. Their mean would be a surface that is not there.
[shader("fragment")]
float4 keep_depth_fs(Out i) : SV_Target
{
    float2 at = i.uv * size.size.xy - 0.25;
    return solid.SampleLevel((floor(at) + 0.5) * size.size.zw, 0).r;
}
