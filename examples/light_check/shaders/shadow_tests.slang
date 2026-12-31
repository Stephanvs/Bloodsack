// Asks for a lamp's shadow at some places, from a map that a test has filled.
#include "../../../engine/light/shaders/lamp_shadow.slangh"
struct Asking { uint4 numbers; };
COMPUTE_UNIFORM(Asking, asking, 0);

// The place in `at.xyz`, and the lamp's radius in `at.w`. The lamp stands at zero and shines 10 metres far, and so does its map.
struct Given { float4 at; };
COMPUTE_SAMPLED(Sampler2DShadow, map, 0);
COMPUTE_SAMPLED(DEPTH_MAP, raw, 1);
COMPUTE_READ(StructuredBuffer<Given>, places, 2);
COMPUTE_WRITE(RWStructuredBuffer<float4>, found, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void shadow_test_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= asking.numbers.x) return;
    float4 p = places[id.x].at;
    Light l = point_lamp(0, 10, 1);
    if (p.w > 0) { l.kind = BALL; l.toward.w = p.w; l.inner = p.w; }
    Cube c;
    c.at = float4(0, 0, 0, 10);
    c.place = float4(0, 0, 64, 1.0 / 192);
    // The surface faces the lamp.
    found[id.x] = lamp_shadow(c, l, map, raw, p.xyz, -normalize(p.xyz), 16, 0.5, 0);
}
