// Light from the sky, gathered once for every direction and roughness.
#include "sky.slangh"
#include "output.slangh"

COMPUTE_FRAME;
COMPUTE_OUTPUT_2D(float4, environment, 0, "rgba16f");

float2 spread(uint i, uint n) { return float2((i + 0.5) / n, float(reversebits(i)) * 2.3283064365386963e-10); }

void frame_of(float3 n, out float3 x, out float3 y)
{
    x = normalize(cross(abs(n.y) < 0.99 ? float3(0, 1, 0) : float3(1, 0, 0), n));
    y = cross(n, x);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void environment_cs(uint3 id : SV_DispatchThreadID)
{
    uint tile = id.x / uint(SIDE);
    float2 at = float2(id.x % uint(SIDE), id.y);
    float2 p = (at - 0.5) / (SIDE - 2) * 2 - 1;
    // A border texel lies past the fold. Its direction comes back on the other side.
    if (abs(p.x) > 1) p = float2(sign(p.x) * 2 - p.x, -p.y);
    if (abs(p.y) > 1) p = float2(-p.x, sign(p.y) * 2 - p.y);
    float3 n = unfold(p);
    float3 x, y;
    frame_of(n, x, y);
    float rough = max(float(tile) / (TILES - 2), 0.045);
    float a2 = pow(rough, 4);
    float3 sum = 0;
    float weight = 0;
    const uint COUNT = 128;
    for (uint i = 0; i < COUNT; i++) {
        float2 u = spread(i, COUNT);
        float turn = u.y * 2 * PI;
        if (tile == TILES - 1) {
            float r = sqrt(u.x);
            sum += sky_light(frame, normalize(x * r * cos(turn) + y * r * sin(turn) + n * sqrt(1 - u.x)));
            weight += 1;
        } else {
            // Facets by their GGX distribution, seen head on.
            float c = sqrt((1 - u.x) / (1 + (a2 - 1) * u.x));
            float s = sqrt(1 - c * c);
            float3 h = x * s * cos(turn) + y * s * sin(turn) + n * c;
            float3 l = 2 * dot(n, h) * h - n;
            float nl = dot(n, l);
            if (nl <= 0) continue;
            sum += sky_light(frame, l) * nl;
            weight += nl;
        }
    }
    // Endless light would spread through everything that adds it up, so it ends where a 16-bit float does. What is no number is none.
    float3 light = sum / max(weight, 0.0001);
    // The share of it that gets to where the camera is.
    COMPUTE_STORE(environment, id.xy, float4(min(select((asuint(light) & 0x7FFFFFFF) > 0x7F800000, 0, light), 65504) * frame.sky_side.w, 1));
}
