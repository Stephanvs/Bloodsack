#include "output.slangh"
// The shapes of clouds, made once: noise that repeats without a seam.
#include "air.slang"
struct What { uint size; uint unused0; uint unused1; uint unused2; };
COMPUTE_UNIFORM(What, what, 0);
COMPUTE_WRITE(WRITE_ONLY_3D(float4, "rgba8"), volume, 0);

uint mix_bits(uint3 p)
{
    uint n = p.x * 1597334677u ^ p.y * 3812015801u ^ p.z * 2798796415u;
    n = (n ^ (n >> 15)) * 2246822519u;
    n = (n ^ (n >> 13)) * 3266489917u;
    return n ^ (n >> 16);
}
float3 chance(uint n) { return float3(n & 1023, (n >> 10) & 1023, (n >> 20) & 1023) / 1023.0; }

// Noise of gradients on a grid of `n` cells that wraps around (Perlin).
float gradient(float3 p, int n)
{
    p *= n;
    int3 i = int3(floor(p));
    float3 t = p - i;
    float3 s = t * t * t * (t * (t * 6 - 15) + 10);
    float sum = 0;
    for (uint k = 0; k < 8; k++)
    {
        int3 o = int3(k & 1, (k >> 1) & 1, k >> 2);
        float3 g = normalize(chance(mix_bits(uint3((i + o) % n) + n * 131)) * 2 - 1 + 1e-4);
        float3 w = lerp(1 - s, s, float3(o));
        sum += w.x * w.y * w.z * dot(g, t - o);
    }
    return sum;
}

// 1 at points strewn over a grid that wraps around, less with distance to the nearest (Worley).
float cells(float3 p, int n)
{
    p *= n;
    int3 i = int3(floor(p));
    float best = 1;
    for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++)
    {
        int3 c = i + int3(x, y, z);
        float3 d = c + chance(mix_bits(uint3((c + n) % n) + n * 977)) - p;
        best = min(best, dot(d, d));
    }
    return 1 - sqrt(best);
}

float puffs(float3 p, int n) { return cells(p, n) * 0.625 + cells(p, n * 2) * 0.25 + cells(p, n * 4) * 0.125; }

float stretch(float x, float a, float b) { return saturate((x - a) / (b - a)); }

// r: the shape of whole clouds. It is Perlin noise pushed out by round cells (Schneider, 2015).
[shader("compute")]
[numthreads(4, 4, 4)]
void cloud_shape_cs(uint3 id : SV_DispatchThreadID)
{
    float3 p = (id + 0.5) / what.size;
    float soft = 0, weight = 0.5;
    for (int n = 4; n <= 32; n *= 2)
    {
        soft += gradient(p, n) * weight;
        weight *= 0.5;
    }
    soft = saturate(soft * 1.1 + 0.5);
    float round = puffs(p, 4);
    float both = round + soft * (1 - round);
    COMPUTE_STORE(volume, id, float4(stretch(both, (1 - puffs(p, 8)) * 0.55 + 0.05, 1), soft, round, 1));
}

// r: the small billows that eat into the edges.
[shader("compute")]
[numthreads(4, 4, 4)]
void cloud_detail_cs(uint3 id : SV_DispatchThreadID)
{
    float3 p = (id + 0.5) / what.size;
    COMPUTE_STORE(volume, id, float4(puffs(p, 4), 0, 0, 1));
}

// One slice. r: where clouds gather, spread evenly from 0 to 1. g: how tall they grow.
[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_weather_cs(uint3 id : SV_DispatchThreadID)
{
    float3 p = float3((id.xy + 0.5) / what.size, 0.5);
    float sum = 0, weight = 0.5;
    for (int n = 5; n <= 40; n *= 2)
    {
        sum += gradient(p + n * 0.013, n) * weight;
        weight *= 0.55;
    }
    // The sum is bell-shaped, and this S-curve makes every value about as common as any other.
    float even = 1 / (1 + exp(-sum * 13));
    float tall = saturate(gradient(p + 0.37, 9) * 1.2 + 0.5);
    COMPUTE_STORE(volume, uint3(id.xy, 0), float4(even, tall, 0, 1));
}
