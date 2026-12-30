#define MAP Sampler2DArray
#include "pane.slangh"

float held(Seen i, uint k) { return map.SampleLevel(float3(texel_place(i, k), mine.part), 0).r; }

[shader("fragment")]
float4 pane_sun_fs(Seen i) : SV_Target {
    // The far side of a pane may lie on what stands behind it.
    return pane(i, i.pos.z > farthest(float4(held(i, 0), held(i, 1), held(i, 2), held(i, 3))) + 0.01 * mine.depth.y);
}
