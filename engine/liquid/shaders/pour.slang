#include "setup.slangh"
COMPUTE_READ(StructuredBuffer<float4>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, output, 0);
groupshared float local_room[256];
groupshared float all_room[256];

float room(uint i) { return max(0, u.ceiling - state[i].x); }
float weight(uint i)
{
    float2 delta = float2(int(i % u.nx) - int(u.at % u.nx), int(i / u.nx) - int(u.at / u.nx)) * u.cell;
    return max(0, 1 - length(delta) / max(u.radius, u.cell * 2));
}

// One group reduces available headroom before distributing an arrival. Its two sums make
// both a footprint clipped at a wall and a full mound conservative, without atomics or readback.
[shader("compute")]
[numthreads(256, 1, 1)]
void liquid_pour_cs(uint3 thread : SV_GroupThreadID)
{
    uint lane = thread.x;
    float near = 0, total = 0;
    for (uint i = lane; i < count(); i += 256) {
        float capacity = room(i);
        near += capacity * weight(i);
        total += capacity;
    }
    local_room[lane] = near;
    all_room[lane] = total;
    GroupMemoryBarrierWithGroupSync();
    for (uint stride = 128; stride > 0; stride /= 2) {
        if (lane < stride) {
            local_room[lane] += local_room[lane + stride];
            all_room[lane] += all_room[lane + stride];
        }
        GroupMemoryBarrierWithGroupSync();
    }
    float amount = min(u.amount / (u.cell * u.cell), all_room[0]);
    float first = min(amount, local_room[0]);
    float local_scale = local_room[0] > 0 ? first / local_room[0] : 0;
    float far_scale = all_room[0] > first ? (amount - first) / (all_room[0] - first) : 0;
    for (uint i = lane; i < count(); i += 256) {
        float4 a = state[i];
        float received = room(i) * weight(i) * local_scale;
        float farther = max(0, room(i) - received) * far_scale;
        a.x = min(u.ceiling, a.x + received + farther);
        output[i] = a;
    }
}
