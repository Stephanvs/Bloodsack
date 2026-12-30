// The light that each cell of the fog grid sends to the eye, for each metre, and its extinction.
#include "air.slang"
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_SAMPLED(Sampler3D, before, 0);
COMPUTE_SAMPLED(Sampler2D, shadow, 1);
COMPUTE_SAMPLED(Sampler2D, clouds, 2);
COMPUTE_READ(StructuredBuffer<float4>, lamps, 3);
COMPUTE_READ(StructuredBuffer<float4>, bodies, 4);
COMPUTE_READ(StructuredBuffer<uint>, bits, 5);
COMPUTE_WRITE([vk::image_format("rgba16f")] RWTexture3D<float4>, now, 0);

float3 turn_back(float4 q, float3 v) { return v + 2 * cross(-q.xyz, cross(-q.xyz, v) + q.w * v); }

// How much of a body is at a place, 0 to 1.
float body_at(uint i, float3 at)
{
    float4 place = bodies[i * 5], shape = bodies[i * 5 + 1];
    float3 p = turn_back(bodies[i * 5 + 2], at - place.xyz) / shape.xyz;
    float soft = bodies[i * 5 + 4].x;
    if (shape.w == 0) return square(saturate(1 - dot(p, p)));
    if (shape.w == 1) return saturate((1 - length(p)) / soft);
    p = saturate((1 - abs(p)) / soft);
    return p.x * p.y * p.z;
}

// 1 where the sun's light arrives in the shadow map the game gave. Outside of it there is no shadow.
float sun_seen(float3 at)
{
    for (uint i = 0; i < uint(frame.fog_more.y); i++)
    {
        float4 p = mul(frame.shadow[i], float4(at, 1));
        p.xyz /= p.w;
        if (any(p.xyz <= 0) || any(p.xyz >= 1)) continue;
        return p.z - frame.fog_more.z <= shadow.SampleLevel(p.xy, 0).r ? 1 : 0;
    }
    return 1;
}

// Light from one lamp that the fog scatters along `dir`, with the lamp's light thinned on its way.
float3 from_lamp(uint i, float3 at, float3 dir, float size, float extinction)
{
    float4 place = lamps[i * 4], color = lamps[i * 4 + 1], spot = lamps[i * 4 + 2];
    float3 to = place.xyz - at;
    float d2 = dot(to, to);
    float window = square(saturate(1 - square(d2 / (place.w * place.w))));
    if (window == 0) return 0;
    float d = sqrt(d2);
    to /= max(d, 1e-4);
    float cone = 1;
    if (lamps[i * 4 + 3].x > 0)
    {
        // Near the lamp a cell is wider than the cone, so it gets the share that the cone fills.
        float blur = size / max(d, size);
        float outer = spot.w - blur * 0.5 * sqrt(1 - spot.w * spot.w), inner = max(lamps[i * 4 + 3].z, outer + 1e-3);
        float narrow = saturate((1 - spot.w) * 2 / max(square(blur * 0.5), 1e-6));
        cone = square(saturate((dot(-to, spot.xyz) - outer) / (inner - outer))) * narrow;
    }
    // A cell has a size, so its mean light stays finite when the lamp is inside it.
    return color.rgb * color.a * window * cone * exp(-extinction * d) * hg(dot(dir, to), frame.fog.w) / (d2 + square(size * 0.5));
}

[shader("compute")]
[numthreads(4, 4, 4)]
void fog_light_cs(uint3 id : SV_DispatchThreadID)
{
    float3 grid = frame.fog_grid.xyz;
    if (any(id >= uint3(grid))) return;
    // Each frame looks at another place in the cell, and history averages them.
    float n = frame.depth.w;
    float2 move = frac(float2(0.75487767, 0.56984029) * n + 0.5) - 0.5;
    float deep = dither(id.xy + 0.5, n) - 0.5;
    float3 uvs = (id + 0.5 + float3(move, deep)) / grid;
    float longer;
    float3 dir = ray_through(frame, uvs.xy, longer);
    float distance = slice_start(frame, uvs.z);
    float3 at = frame.eye.xyz + dir * distance;
    float size = distance * 2 * frame.up.w / grid.y;

    float thick = fog_extinction(frame, at.y);
    float even = thick;
    float3 scatter = thick * frame.fog_color.rgb;
    uint3 block = min(uint3(uvs * float3(16, 9, 24)), uint3(15, 8, 23));
    uint first = ((block.z * 9 + block.y) * 16 + block.x) * 40;
    for (uint w = 0; w * 32 < uint(frame.fog_more.x); w++)
    {
        for (uint word = bits[first + 8 + w]; word != 0; word &= word - 1)
        {
            uint i = w * 32 + firstbitlow(word);
            float4 color = bodies[i * 5 + 3];
            float much = color.a * body_at(i, at);
            thick += much;
            scatter += color.rgb * much;
        }
    }

    float c = dot(dir, frame.sun_way());
    float2 sun = sun_in_fog(frame, at.y);
    float3 beam = frame.fog_sun.rgb * cloud_shadow(frame, clouds, at);
    float seen = sun_seen(at) * sun.x;
    float3 around = ambient_mean(frame) * frame.fog_more.w;
    float3 light = 0;
    if (thick > 0)
    {
        light = beam * (seen * hg(c, frame.fog.w) + sun.y * frame.fog_more.w) + around;
        for (uint w = 0; w * 32 < uint(frame.fog_grid.w); w++)
            for (uint word = bits[first + w]; word != 0; word &= word - 1) light += from_lamp(w * 32 + firstbitlow(word), at, dir, size, even);
    }
    // The air itself, which the haze volume leaves out up to here.
    Medium m = medium_at(frame, altitude(frame, at));
    float3 air = beam * seen * (m.gas * gas_phase(c) + m.dust * dust_phase(c, frame.planet.z)) + around * (m.gas + m.dust);
    float4 found = float4(scatter * light + air, thick + dot(m.extinction, float3(0.2126, 0.7152, 0.0722)));

    if (frame.old_eye.w > 0)
    {
        // Where the middle of the cell was in the last frame.
        float3 centre = (id + 0.5) / grid;
        dir = ray_through(frame, centre.xy, longer);
        float3 p = frame.eye.xyz + dir * (slice_start(frame, centre.z)) - frame.old_eye.xyz;
        float z = dot(p, frame.old_forward.xyz);
        if (z > 0)
        {
            float2 xy = float2(dot(p, frame.old_right.xyz) / (z * frame.old_right.w), -dot(p, frame.old_up.xyz) / (z * frame.old_up.w)) * 0.5 + 0.5;
            float3 old = float3(xy, slice_of(frame, length(p)));
            if (all(old > 0) && all(old < 1))
            {
                float4 kept = before.SampleLevel(old, 0);
                kept.rgb *= frame.moon.w;
                found = lerp(found, kept, frame.fog_sun.w);
            }
        }
    }
    now[id] = min(found, 60000);
}
