// One independently seeded path per pixel. Surface colour and primary emission are not filtered.
#define RAYS_LOST 3
#include "moving.slangh"
COMPUTE_WRITE(RWTexture2D<float4>, moving_light, 0);
COMPUTE_WRITE(RWTexture2D<float4>, moving_paint, 1);
COMPUTE_WRITE(RWTexture2D<float4>, moving_glow, 2);

[shader("compute")]
[numthreads(8, 8, 1)]
void moving_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 pixel;
    if (!rays_pixel(mine.tile, id.xy, pixel)) return;
    float3 response, emission;
    uint identity;
    float3 value = moving_sample(pixel, pixel.x + pixel.y * mine.width, response, emission, identity);
    moving_light[pixel] = float4(value, 0);
    moving_paint[pixel] = float4(response, identity);
    moving_glow[pixel] = float4(emission, 0);
}
