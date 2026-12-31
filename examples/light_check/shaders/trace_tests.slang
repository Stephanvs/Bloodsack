// Casts the rays of a test, so that it can compare them with the same rays on the CPU.
#include "../../../engine/light/shaders/trace.slangh"
struct Asking { uint4 numbers; };
COMPUTE_UNIFORM(Asking, asking, 0);

struct Given { float4 from_; float4 way; };
COMPUTE_READ(StructuredBuffer<Node>, nodes, 0);
COMPUTE_READ(StructuredBuffer<Tri>, tris, 1);
COMPUTE_READ(StructuredBuffer<Thing>, things, 2);
COMPUTE_READ(StructuredBuffer<Given>, rays, 3);
COMPUTE_WRITE(RWStructuredBuffer<float4>, found, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void trace_test_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= asking.numbers.x) return;
    Given r = rays[id.x];
    Hit h = trace(nodes, tris, things, r.from_.xyz, r.way.xyz, 1000, false);
    bool any_ = trace(nodes, tris, things, r.from_.xyz, r.way.xyz, 1000, true).tri != NOBODY;
    found[id.x] = float4(h.t, h.tri == NOBODY ? 0 : 1, any_ ? 1 : 0, h.tri == NOBODY ? -1 : tris[h.tri].at.x);
}
