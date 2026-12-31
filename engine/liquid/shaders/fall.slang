#include "setup.slangh"
struct Drop { float3 pos; float volume; float3 velocity; float spare; };
COMPUTE_READ(StructuredBuffer<Drop>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<Drop>, output, 0);
[shader("compute")]
[numthreads(64, 1, 1)]
void liquid_fall_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= count()) return;
    Drop d = state[i];
    d.pos += d.velocity * u.dt + float3(0, -4.905 * u.dt * u.dt, 0);
    d.velocity.y -= 9.81 * u.dt;
    output[i] = d;
}
