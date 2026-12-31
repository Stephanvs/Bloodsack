#include "output.slangh"
// The whole sky as the eye sees it, with the lit ground below the horizon.
#include "air.slang"
COMPUTE_UNIFORM(AirFrame, frame, 0);
COMPUTE_SAMPLED(Sampler2D, through, 0);
COMPUTE_SAMPLED(Sampler2D, again, 1);
COMPUTE_SAMPLED(Sampler2D, shade, 2);
COMPUTE_WRITE(WRITE_ONLY_2D(float4, "rgba16f"), image, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void sky_view_cs(uint3 id : SV_DispatchThreadID)
{
    float3 dir = unpack_sky(frame, id.xy);
    float3 eye = frame.eye.xyz;
    Seen s = march_air(frame, through, again, shade, eye, dir, frame.fog_color.w, 1e9, 40);
    float g = ground_hit(frame, eye, dir);
    if (g > 0) s.light += s.soft * frame.ground.rgb * ground_light(frame, through, again, eye + dir * g) * below_clouds(frame, shade, eye + dir * g, 0).y;
    COMPUTE_STORE(image, id.xy, float4(s.light, dot(s.through, float3(0.2126, 0.7152, 0.0722))));
}
