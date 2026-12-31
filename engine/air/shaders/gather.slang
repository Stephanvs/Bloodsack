#include "output.slangh"
// Gathers all light after the second bounce from the table of the round before, and hands on the rest of that table.
#include "air.slang"
COMPUTE_UNIFORM(AirFrame, frame, 0);
COMPUTE_SAMPLED(Sampler2D, before, 0);
COMPUTE_WRITE(WRITE_ONLY_2D(float4, "rgba16f"), image, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void gather_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = float2(32 * BOUNCED, 32);
    float4 old = before.SampleLevel(texel(id.xy, size), 0);
    if (id.x >= 32) { COMPUTE_STORE(image, id.xy, old); return; }
    float u = id.x / 31.0 * 2 - 1;
    u *= abs(u);
    float3 at = float3(0, max(square(id.y / 31.0) * frame.planet.y, 10), 0);
    float3 sun = float3(sqrt(max(1 - u * u, 0)), u, 0);
    float3 sum = 0;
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
            float a = square(i / 20.0), b = square((i + 1) / 20.0);
            float3 q = at + dir * (range.x + length * (a + b) * 0.5);
            float h = altitude(frame, q);
            Medium m = medium_at(frame, h);
            float3 kept = exp(-m.soft * length * (b - a));
            sum += left * (m.gas + m.dust * (1 - onward(frame))) * scattered_again(frame, before, h, dot(up_at(frame, q, h), sun)) * (1 - kept) / max(m.soft, 1e-12);
            left *= kept;
        }
        float g = ground_hit(frame, at, dir);
        if (g > 0) sum += left * frame.ground.rgb * scattered_again(frame, before, 0, dot(up_at(frame, at + dir * g, 0), sun));
    }
    // The last square has the second bounce alone.
    COMPUTE_STORE(image, id.xy, float4(before.SampleLevel(texel(id.xy + int2(32 * 6, 0), size), 0).rgb + sum / 64, 1));
}
