#include "sdl.slangh"
struct Wake { uint nx; uint nz; float cell; float radius; float3 velocity; uint at; float seconds; float pad0; float pad1; float pad2; };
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
    float2 speed = clamp(u.velocity.xz, -4, 4) * 0.08 + radial * min(2, max(0, -u.velocity.y)) * 0.05;
    float4 a = state[i];
    float blend = weight * (8 * u.seconds / (1 + 8 * u.seconds));
    a.yz += (speed * a.x - a.yz) * blend;
    output[i] = a;
}
