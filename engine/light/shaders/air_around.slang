#include "depth.slangh"
#include "output.slangh"
// The light that gets to points in the air before the camera, for fog: the sky as far as they see it, and what walls send back.
#include "field.slangh"
#include "veil.slangh"
COMPUTE_FRAME;
struct Mine { Field field; };
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, field_map, 0);
COMPUTE_SAMPLED(Sampler2D, reach_map, 1);
COMPUTE_SAMPLED(Sampler2D, environment, 2);
COMPUTE_SAMPLED(DEPTH_MAP, depth, 3);
COMPUTE_WRITE(WRITE_ONLY_3D(float4, "rgba16f"), around, 0);

[shader("compute")]
[numthreads(4, 4, 4)]
void air_around_cs(uint3 id : SV_DispatchThreadID)
{
    uint3 size;
    around.GetDimensions(size.x, size.y, size.z);
    if (any(id >= size)) return;
    float2 uv = (id.xy + 0.5) / size.xy;
    // A point behind a wall stands for the air before it, because a look close to the wall mixes both.
    float distance = max(min(around_distance(id.z), view_distance(frame, DEPTH_LEVEL(depth, uv, 0).r) * 0.98 - 0.15), 0.2);
    float3 at = world_at(frame, uv, frame.lens.x / distance);
    // Four directions that lie evenly around the point.
    static const float3 WAYS[4] = { float3(0.577, 0.577, 0.577), float3(-0.577, -0.577, 0.577), float3(-0.577, 0.577, -0.577), float3(0.577, -0.577, -0.577) };
    float3 sum = 0;
    // There is no surface here whose front could be asked for, so the points of the field are asked almost from the place itself. A
    // step to one side could be a step through the wall.
    [loop] for (uint k = 0; k < 4; k++) sum += field_light(mine.field, field_map, reach_map, environment, at, WAYS[k] * 0.1, WAYS[k], 0);
    COMPUTE_STORE(around, id, float4(min(sum * 0.25 * frame.expose.x, 60000), 1));
}
