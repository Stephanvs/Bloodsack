#include "sdl.slangh"

struct Out { float4 pos : SV_Position; float4 color : TEXCOORD0; };

// One square of a 32 by 32 grid. `cell` steps once per instance.
[shader("vertex")]
Out probe_cell_vs(uint cell : TEXCOORD0, uint corner : SV_VertexID)
{
    float2 at = float2(corner == 1 || corner == 2 || corner == 4 ? 1 : 0, corner == 2 || corner == 4 || corner == 5 ? 1 : 0);
    float2 grid = (float2(cell % 32, cell / 32) + at) / 32;
    Out o;
    o.pos = float4(grid.x * 2 - 1, 1 - grid.y * 2, 0, 1);
    o.color = float4((cell % 32) / 31.0, (cell / 32) / 31.0, 1, 1);
    return o;
}

[shader("fragment")]
float4 probe_cell_fs(Out i) : SV_Target { return i.color; }
