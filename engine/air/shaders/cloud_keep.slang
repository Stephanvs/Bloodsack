#include "output.slangh"
// Builds clouds with four times the pixels that were marched, from this frame and the ones before.
#include "air.slang"
#include "float_map.slangh"
COMPUTE_UNIFORM(AirFrame, frame, 0);
COMPUTE_SAMPLED(Sampler2D, light, 0);
COMPUTE_SAMPLED(AIR_FLOAT_MAP, far, 1);
COMPUTE_SAMPLED(Sampler2D, before, 2);
COMPUTE_WRITE(WRITE_ONLY_2D(float4, "rgba16f"), kept, 0);
COMPUTE_WRITE(WRITE_ONLY_2D(float, "r32f"), kept_far, 1);

[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_keep_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 size = uint2(frame.cloud_size.zw), small = uint2(frame.cloud_size.xy);
    if (any(id.xy >= size)) return;
    uint n = uint(frame.depth.w) & 3;
    int2 turn = int2(n == 1 || n == 2 ? 1 : 0, n == 1 || n == 3 ? 1 : 0);
    float2 at = (float2(int2(id.xy) - turn) * 0.5 + 0.5) / small;
    float4 found = light.SampleLevel(at, 0);
    int2 near = clamp(int2(id.xy) / 2, 0, int2(small) - 1);
    float distance = AIR_FLOAT_POINT(far, texel(near, small), 0).r;
    float4 low = 1e9, high = -1e9;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++)
    {
        int2 q = clamp(near + int2(x, y), 0, int2(small) - 1);
        float4 c = light.SampleLevel(texel(q, small), 0);
        low = min(low, c);
        high = max(high, c);
        // The nearest cloud around decides how the pixel moves, so edges move with their cloud.
        distance = min(distance, AIR_FLOAT_POINT(far, texel(q, small), 0).r);
    }
    COMPUTE_STORE(kept_far, id.xy, distance);
    if (frame.old_eye.w > 0)
    {
        float2 uv = (id.xy + 0.5) / size;
        float longer;
        float3 dir = ray_through(frame, uv, longer);
        float3 p = frame.eye.xyz + dir * (distance * 1000) - float3(frame.drift.z, 0, frame.drift.w) - frame.old_eye.xyz;
        float z = dot(p, frame.old_forward.xyz);
        float2 old = float2(dot(p, frame.old_right.xyz) / (z * frame.old_right.w), -dot(p, frame.old_up.xyz) / (z * frame.old_up.w)) * 0.5 + 0.5;
        if (z > 0 && all(old > 0) && all(old < 1))
        {
            float4 was = sharp_at(before, old, frame.cloud_size.zw);
            was.rgb *= frame.moon.w;
            // History may not leave the range of what is there now, or old clouds would drag behind.
            float4 room = (high - low) * 0.25;
            was = clamp(was, low - room, high + room);
            bool fresh = all(int2(id.xy & 1) == turn);
            if (all(isfinite(was))) found = lerp(found, was, fresh ? frame.cloud_more.w * 0.92 : frame.cloud_more.w);
        }
    }
    COMPUTE_STORE(kept, id.xy, max(found, 0));
}
