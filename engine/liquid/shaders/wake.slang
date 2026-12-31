#include "sdl.slangh"
struct Wake { uint nx; uint nz; float cell; float radius; float3 velocity; uint at; };
COMPUTE_UNIFORM(Wake, u, 0);
COMPUTE_READ(StructuredBuffer<float4>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, output, 0);
[shader("compute")]
[numthreads(64, 1, 1)]
void liquid_wake_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= u.nx * u.nz) return;
    float2 delta = float2(int(i % u.nx) - int(u.at % u.nx), int(i / u.nx) - int(u.at / u.nx)) * u.cell;
    float distance = length(delta);
    float weight = saturate(1 - distance / max(u.radius, u.cell));
    float2 radial = distance > 0 ? delta / distance : 0;
    float2 speed = u.velocity.xz * 0.04 + radial * min(2, max(0, -u.velocity.y)) * 0.025;
    float4 a = state[i];
    a.yz += speed * weight * a.x;
    output[i] = a;
}
