// A ring of sparks that the GPU places, sorts out and draws without the CPU.
#include "sdl.slangh"

struct Step { uint count; float time; uint unused0; uint unused1; };
COMPUTE_UNIFORM(Step, step, 0);

struct Spark { float4 place; float4 color; };
COMPUTE_WRITE(RWStructuredBuffer<Spark>, sparks, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, draw, 1);

float random(uint n)
{
    n = (n ^ 61) ^ (n >> 16);
    n *= 9;
    n ^= n >> 4;
    n *= 0x27d4eb2d;
    n ^= n >> 15;
    return (n & 0xffffff) / 16777216.0;
}

// Places every spark and keeps those above the floor. Word 1 of `draw` is the instance count.
[shader("compute")]
[numthreads(64, 1, 1)]
void sparks_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= step.count) return;
    float a = random(id.x * 4), b = random(id.x * 4 + 1), c = random(id.x * 4 + 2), d = random(id.x * 4 + 3);
    float angle = a * 6.2831853 + step.time * (0.3 + 0.5 * b);
    float radius = 1.75 + 0.55 * c * c;
    float height = sin(angle * 2 + step.time) * 0.35 + (d - 0.5) * 0.5;
    float3 at = float3(cos(angle) * radius, height, sin(angle) * radius);
    if (at.y < -0.35) return;

    uint slot;
    InterlockedAdd(draw[1], 1, slot);
    Spark s;
    s.place = float4(at, 0.006 + 0.014 * b * b);
    s.color = float4(lerp(float3(1.0, 0.35, 0.08), float3(0.25, 0.55, 1.0), c), 0.35 + 0.65 * d);
    sparks[slot] = s;
}
