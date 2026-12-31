// A see-through pane across the whole view, to test the air in front of see-through things.
#include "../../../engine/air/shaders/air.slang"
FRAGMENT_UNIFORM(AirFrame, frame, 0);
struct Pane { float4 color; float4 distance; };
FRAGMENT_UNIFORM(Pane, pane, 1);
FRAGMENT_SAMPLED(Sampler3D, haze, 0);
FRAGMENT_SAMPLED(Sampler3D, haze_through, 1);
FRAGMENT_SAMPLED(Sampler3D, fog, 2);
FRAGMENT_SAMPLED(Sampler2D, shade, 3);

struct Out { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

[shader("vertex")]
Out glass_vs(uint id : SV_VertexID)
{
    Out o;
    o.uv = float2((id << 1) & 2, id & 2);
    o.pos = float4(o.uv * float2(2, -2) + float2(-1, 1), 0, 1);
    return o;
}

[shader("fragment")]
float4 glass_fs(Out i) : SV_Target { return through_air(frame, haze, haze_through, fog, shade, i.uv, pane.distance.x, pane.color); }
