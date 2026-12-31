#include "sdl.slangh"
struct Numbers { float4 first; float4 unused[31]; float4 value; };
VERTEX_UNIFORM(Numbers, vertex_numbers, 0);
FRAGMENT_UNIFORM(Numbers, fragment_numbers, 0);
[shader("vertex")]
float4 blit_keep_vs(uint id : SV_VertexID) : SV_Position
{
    float2 p = id == 0 ? float2(-1, -1) : id == 1 ? float2(3, -1) : float2(-1, 3);
    return float4(p * vertex_numbers.value.xy + vertex_numbers.value.zw + vertex_numbers.first.xy, 0, 1);
}
[shader("fragment")]
float4 blit_keep_fs() : SV_Target { return fragment_numbers.value + fragment_numbers.first; }
