#include "output.slangh"
// The light of the sky from every direction and for every roughness, in the layout that `sky.slangh` of `engine/render`
// reads: eight squares of 64 texels, seven of rising roughness and one of even light. It has no sun and no moon in it, because
// those light things as lamps do.
#include "air.slang"
COMPUTE_UNIFORM(AirFrame, frame, 0);
struct Mine
{
    float4 clouds;      // the light of their undersides, and the share of the sky that they close
    float4 night;       // the glow of the high air, and the share of all of it that gets to the camera
    float4 fog;         // the sunlight that fog spreads over the sky, and the share that it leaves of all else
};
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, view, 0);
COMPUTE_OUTPUT_2D(float4, environment, 0, "rgba16f");

static const uint TILES = 8;
static const float SIDE = 64;

float2 spread(uint i, uint n) { return float2((i + 0.5) / n, float(reversebits(i)) * 2.3283064365386963e-10); }

float3 from_fold(float2 p)
{
    float3 n = float3(p, 1 - abs(p.x) - abs(p.y));
    if (n.z < 0) n.xy = (1 - abs(n.yx)) * float2(n.x >= 0 ? 1 : -1, n.y >= 0 ? 1 : -1);
    return normalize(n);
}

// `level` blurs the table of the sky, so that few looks do not miss the glow around the sun.
float3 sky_at(float3 dir)
{
    float3 clear = view.SampleLevel(pack_sky(frame, dir), 0).rgb;
    float up = dot(dir, up_at(frame, frame.eye.xyz, frame.eye.w));
    // Below the horizon there is the lit ground, which the table has too.
    float above = smoothstep(-0.02, 0.02, up);
    float3 all = clear * lerp(1, 1 - mine.clouds.w, above) + (mine.clouds.rgb * mine.clouds.w + mine.night.rgb) * above;
    return all * lerp(1, mine.fog.w, above) + mine.fog.rgb * above;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void around_cs(uint3 id : SV_DispatchThreadID)
{
    uint tile = id.x / uint(SIDE);
    float2 at = float2(id.x % uint(SIDE), id.y);
    float2 p = (at - 0.5) / (SIDE - 2) * 2 - 1;
    // A border texel lies past the fold. Its direction comes back on the other side.
    if (abs(p.x) > 1) p = float2(sign(p.x) * 2 - p.x, -p.y);
    if (abs(p.y) > 1) p = float2(-p.x, sign(p.y) * 2 - p.y);
    float3 n = from_fold(p);
    float3 x = normalize(cross(abs(n.y) < 0.99 ? float3(0, 1, 0) : float3(1, 0, 0), n)), y = cross(n, x);
    float rough = max(float(tile) / (TILES - 2), 0.045);
    float a2 = pow(rough, 4);
    float3 sum = 0;
    float weight = 0;
    const uint COUNT = 64;
    for (uint i = 0; i < COUNT; i++)
    {
        float2 u = spread(i, COUNT);
        float turn = u.y * 2 * PI;
        if (tile == TILES - 1)
        {
            float r = sqrt(u.x);
            sum += sky_at(normalize(x * r * cos(turn) + y * r * sin(turn) + n * sqrt(1 - u.x)));
            weight += 1;
            continue;
        }
        // Facets by their GGX distribution, seen head on.
        float c = sqrt((1 - u.x) / (1 + (a2 - 1) * u.x)), s = sqrt(1 - c * c);
        float3 h = x * s * cos(turn) + y * s * sin(turn) + n * c;
        float3 l = 2 * dot(n, h) * h - n;
        float nl = dot(n, l);
        if (nl <= 0) continue;
        sum += sky_at(l) * nl;
        weight += nl;
    }
    // The renderer multiplies it by the exposure, and this frame's numbers have that already.
    COMPUTE_STORE(environment, id.xy, float4(sum / max(weight, 0.0001) * mine.night.w / frame.sun_light.w, 1));
}
