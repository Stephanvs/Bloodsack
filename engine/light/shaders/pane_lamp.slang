#define MAP Sampler2D
#include "pane.slangh"
#include "lamp_shadow.slangh"

float held(Seen i, uint k) { return map.SampleLevel(texel_place(i, k), 0).r; }

[shader("fragment")]
float4 pane_lamp_fs(Seen i) : SV_Target {
    // In metres straight ahead. The far side of a pane may lie on what stands behind it.
    float range = mine.depth.x, solid = map_major(range, farthest(float4(held(i, 0), held(i, 1), held(i, 2), held(i, 3))));
    return pane(i, map_major(range, i.pos.z) > solid * 1.003 + 0.005);
}
