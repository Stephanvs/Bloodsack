// Which lamps and which bodies of fog touch each block of the fog grid, one bit for each.
// Every block looks at every light, so no list can overflow.
#include "air.slang"
COMPUTE_UNIFORM(AirFrame, frame, 0);
COMPUTE_READ(StructuredBuffer<float4>, lamps, 0);
COMPUTE_READ(StructuredBuffer<float4>, bodies, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, bits, 0);

static const uint3 BLOCKS = uint3(16, 9, 24);

float3 in_view(float3 p)
{
    p -= frame.eye.xyz;
    return float3(dot(p, frame.right.xyz), dot(p, frame.up.xyz), dot(p, frame.forward.xyz));
}

bool touches(float3 low, float3 high, float4 ball)
{
    float3 p = in_view(ball.xyz);
    float3 d = p - clamp(p, low, high);
    return dot(d, d) <= ball.w * ball.w;
}

[shader("compute")]
[numthreads(4, 4, 4)]
void fog_lists_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id >= BLOCKS)) return;
    // Jitter moves samples by up to a slice, so the blocks are a little larger than they are.
    float2 a = (id.xy - 0.1) / BLOCKS.xy * 2 - 1, b = (id.xy + 1.1) / BLOCKS.xy * 2 - 1;
    float2 t = float2(frame.right.w, frame.up.w);
    // The grid is made of shells around the eye, so its blocks start nearer at the corners.
    float near = slice_start(frame, max(id.z - 0.5, 0) / BLOCKS.z) / sqrt(1 + dot(t, t)), far = slice_start(frame, (id.z + 1.5) / BLOCKS.z);
    float2 low = float2(a.x, -b.y) * t, high = float2(b.x, -a.y) * t;
    float3 lo = float3(min(low * near, low * far), near), hi = float3(max(high * near, high * far), far);

    uint at = (id.z * BLOCKS.y + id.y) * BLOCKS.x + id.x;
    for (uint w = 0; w < 8; w++)
    {
        uint word = 0;
        for (uint i = w * 32; i < min(w * 32 + 32, uint(frame.fog_grid.w)); i++) if (touches(lo, hi, lamps[i * 4])) word |= 1u << (i & 31);
        bits[at * 40 + w] = word;
    }
    for (uint w = 0; w < 32; w++)
    {
        uint word = 0;
        for (uint i = w * 32; i < min(w * 32 + 32, uint(frame.fog_more.x)); i++) if (touches(lo, hi, bodies[i * 4])) word |= 1u << (i & 31);
        bits[at * 40 + 8 + w] = word;
    }
}
