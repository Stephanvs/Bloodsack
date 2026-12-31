// Rays from the points of the light field, as many from each. A row of the result is a point.
#include "found.slangh"

FOUND_BUFFERS(2, 3, 4, 5, 6, 7)
COMPUTE_READ(StructuredBuffer<uint4>, found_last, 8);
COMPUTE_WRITE(RWStructuredBuffer<uint4>, found, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void field_rays_cs(uint3 id : SV_DispatchThreadID)
{
    uint rays = uint(field.more.x) + WATCH;
    uint count = uint(GRID.x * GRID.y * GRID.z);
    uint point_ = id.y;
    if (id.x >= rays || point_ >= count * LEVELS) return;
    uint level = point_ / count;
    uint frame_no = uint(field.more.y);
    uint slot = point_ * rays + id.x;
    if (!takes_turn(field, level)) {
        found[slot] = id.x < WATCH ? found_last[slot] : pack_found(0, -1, float3(0, 1, 0));
        return;
    }
    uint k = point_ % count;
    int3 c = int3(k % GRID.x, (k / GRID.x) % GRID.y, k / (GRID.x * GRID.y));
    // The place in the grid that this slot stands for now.
    int3 base = int3(field.level[level].xyz);
    c = base + wrapped(c - base);
    float3 at = point_place(c, field.level[level].w);
    float4 turn = turn_now(field);
    bool watches = id.x < WATCH;
    float3 way = watches ? spiral(id.x, WATCH, normalize(float3(0.36, 0.8, 0.48)), 1) : spiral(id.x - WATCH, rays - WATCH, turn.xyz, turn.w);
    uint seed = scramble(slot * 31 + (watches ? 0 : frame_no * 104729));
    float distance;
    bool back;
    float3 normal;
    float3 light = light_along(at, way, watches, seed, distance, back, normal);
    // The back of a surface: the point is inside something, and what it sees there is no light.
    found[slot] = back ? pack_found(0, -2 - distance, normal) : pack_found(light, distance, normal);
}
