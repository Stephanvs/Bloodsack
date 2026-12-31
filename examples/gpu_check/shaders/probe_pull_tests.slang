#include "sdl.slangh"

struct Out { float4 pos : SV_Position; nointerpolation uint cell : TEXCOORD0; };

// The vertex shader fetches its corners from a storage buffer. There is no per-vertex input.
VERTEX_STORAGE(StructuredBuffer<float2>, corners, 0);

[shader("vertex")]
Out probe_pull_vs(uint cell : TEXCOORD0, uint id : SV_VertexID)
{
    float2 grid = (float2(cell % 16, cell / 16) + corners[id]) / 16;
    Out o;
    o.pos = float4(grid.x * 2 - 1, 1 - grid.y * 2, 0.5, 1);
    o.cell = cell;
    return o;
}

// Colours come from a storage buffer too, as bindless-style material data would.
FRAGMENT_STORAGE(StructuredBuffer<float4>, colors, 0);

[shader("fragment")]
float4 probe_pull_fs(Out i) : SV_Target { return colors[i.cell]; }
