// Light scattered twice or more, after Hillaire (2020), for a sun of 1 lux.
#include "air.slang"
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_SAMPLED(Sampler2D, through, 0);
COMPUTE_WRITE([vk::image_format("rgba16f")] RWTexture2D<float4>, image, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void again_cs(uint3 id : SV_DispatchThreadID)
{
    float u = id.x / 31.0 * 2 - 1;
    u *= abs(u);
    float3 at = float3(0, max(square(id.y / 31.0) * frame.planet.y, 10), 0);
    float3 sun = float3(sqrt(max(1 - u * u, 0)), u, 0);
    float3 first = 0, passed_on = 0;
    for (uint k = 0; k < 64; k++)
    {
        float y = 1 - (2 * k + 1) / 64.0;
        float across = sqrt(max(1 - y * y, 0)), turn = frac(k * 0.61803399) * 2 * PI;
        float3 dir = float3(across * cos(turn), y, across * sin(turn));
        float2 range = inside_air(frame, at, dir);
        if (range.y <= range.x) continue;
        float length = range.y - range.x;
        float3 left = 1;
        for (uint i = 0; i < 20; i++)
        {
            float a = square(i / 20.0), b = square((i + 1) / 20.0), step = length * (b - a);
            float3 q = at + dir * (range.x + length * (a + b) * 0.5);
            float h = altitude(frame, q);
            Medium m = medium_at(frame, h);
            float3 scatter = m.gas + m.dust * (1 - onward(frame));
            float3 kept = exp(-m.soft * step);
            float3 part = left * scatter * (1 - kept) / max(m.soft, 1e-12);
            first += part * from_space(frame, through, h, dot(up_at(frame, q, h), sun), frame.planet.w).soft / (4 * PI);
            passed_on += part;
            left *= kept;
        }
        float g = ground_hit(frame, at, dir);
        if (g > 0)
        {
            float lit = dot(up_at(frame, at + dir * g, 0), sun);
            first += left * frame.ground.rgb * from_space(frame, through, 0, lit, frame.planet.w).soft * max(lit, 0) / PI;
        }
    }
    image[id.xy] = float4(first / 64 / (1 - passed_on / 64), 1);
}
