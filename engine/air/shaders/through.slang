#include "output.slangh"
// The share of light that gets through the air from outside, for every height and direction.
#include "air.slang"
COMPUTE_UNIFORM(AirFrame, frame, 0);
COMPUTE_WRITE(WRITE_ONLY_2D(float4, "rgba16f"), image, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void through_cs(uint3 id : SV_DispatchThreadID)
{
    float r0 = frame.planet.x, top = frame.planet.y;
    float2 uv = id.xy / float2(255, 63);
    float widest = sqrt(top * (2 * r0 + top));
    float rho = widest * uv.y;
    float r = sqrt(rho * rho + r0 * r0);
    float h = rho * rho / (r + r0);
    float least = top - h;
    float d = least + uv.x * (rho + widest - least);
    float up = d <= 0 ? 1 : clamp(((top - h) * (2 * r0 + top + h) - d * d) / (2 * r * d), -1, 1);

    float3 at = float3(0, h, 0), dir = float3(sqrt(max(1 - up * up, 0)), up, 0);
    // The air is thickest where the ray is lowest, so the steps are shortest there and grow both ways.
    float end = max(crossings(frame, at, dir, top).y, 0), low = clamp(-(r0 + h) * up, 0, end);
    float3 soft = 0;
    float dust = 0;
    for (uint i = 0; i < 40; i++)
    {
        float k = i % 20;
        float a = square(k / 20), b = square((k + 1) / 20), length = i < 20 ? -low : end - low;
        Medium m = medium_at(frame, altitude(frame, at + dir * (low + length * (a + b) * 0.5)));
        float step = abs(length) * (b - a);
        soft += m.soft * step;
        dust += m.dust.g * step;
    }
    COMPUTE_STORE(image, id.xy, float4(exp(-soft), exp(-dust * onward(frame))));
}
