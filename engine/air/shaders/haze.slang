#include "output.slangh"
// The haze from the reach of the fog grid to every place in view, up to `forward.w` metres further.
#include "air.slang"
COMPUTE_UNIFORM(AirFrame, frame, 0);
COMPUTE_SAMPLED(Sampler2D, through, 0);
COMPUTE_SAMPLED(Sampler2D, again, 1);
COMPUTE_SAMPLED(Sampler2D, shade, 2);
COMPUTE_WRITE(WRITE_ONLY_3D(float4, "rgba16f"), light, 0);
COMPUTE_WRITE(WRITE_ONLY_3D(float4, "rgba16f"), left, 1);

[shader("compute")]
[numthreads(8, 8, 1)]
void haze_cs(uint3 id : SV_DispatchThreadID)
{
    float longer;
    float3 dir = ray_through(frame, id.xy / (HAZE.xy - 1), longer);
    float2 range = inside_air(frame, frame.eye.xyz, dir);
    // The ground of the planet does not end the haze, because the terrain of a game may lie below it.
    range.y = max(crossings(frame, frame.eye.xyz, dir, frame.planet.y).y, 0);
    Seen s = nothing_seen();
    float from = frame.fog_color.w;
    for (uint z = 0; z < uint(HAZE.z); z++)
    {
        float to = square((z + 1) / HAZE.z) * frame.forward.w + frame.fog_color.w;
        for (uint k = 0; k < 3; k++)
        {
            float a = clamp(lerp(from, to, k / 3.0), range.x, range.y), b = clamp(lerp(from, to, (k + 1) / 3.0), range.x, range.y);
            if (b <= a) continue;
            float3 at = frame.eye.xyz + dir * ((a + b) * 0.5);
            float h = altitude(frame, at);
            Medium m = medium_at(frame, h);
            add_step(s, air_source(frame, through, again, at, dir, h, m, below_clouds(frame, shade, at, h)), m, b - a);
        }
        from = to;
        COMPUTE_STORE(light, uint3(id.xy, z), float4(s.light, 1));
        COMPUTE_STORE(left, uint3(id.xy, z), float4(s.through, 1));
    }
}
