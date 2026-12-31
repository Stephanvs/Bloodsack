// Only casting surfaces send reflected light. Lamps themselves never enter the transport field.
#include "pass.slangh"
COMPUTE_FRAME;
struct Grid { uint side; uint count; float metre; float gain; uint layer; uint3 unused; };
COMPUTE_UNIFORM(Grid, grid, 1);
COMPUTE_SAMPLED(Sampler2DArray, materials, 0);
struct Lamp { float4 at; float4 light; float4 toward; float4 more; };
COMPUTE_READ(StructuredBuffer<Lamp>, lamps, 1);
COMPUTE_WRITE(RWStructuredBuffer<float4>, field, 0);

float4 material(int2 p)
{
    if (any(p < 0) || any(p >= int(grid.side))) return 0;
    return materials.SampleLevel(float3((float2(p) + 0.5) / grid.side, grid.layer), 0);
}

// First entry into what casts. A lamp inside a body first leaves that body, as the direct-light pass does.
float first_hit(float2 from, float2 to)
{
    float2 d = to - from;
    float distance = length(d);
    if (distance < 1e-6) return 0;
    int2 cell = int2(floor(from + d * 1e-6));
    bool leaving = material(cell).a >= 0.5;
    float2 direction = select(d > 0, 1.0, -1.0);
    float2 t = select(abs(d) < 1e-9, 1e20, (float2(cell) + select(d > 0, 1.0, 0.0) - from) / d);
    float2 step = select(abs(d) < 1e-9, 1e20, 1 / abs(d));
    float at = 0;
    [loop] for (uint j = 0; j < 2 * grid.side + 8; j++) {
        bool solid = material(cell).a >= 0.01;
        if (leaving && !solid) leaving = false;
        else if (!leaving && solid) return max(at, 0) * distance;
        if (at >= 1) return distance;
        if (t.x <= t.y) { at = t.x; t.x += step.x; cell.x += int(direction.x); }
        else { at = t.y; t.y += step.y; cell.y += int(direction.y); }
    }
    return distance;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void bounce_sources_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= grid.side || id.y >= grid.side) return;
    uint index = id.y * grid.side + id.x;
    float4 surface = material(int2(id.xy));
    if (surface.a < 0.001) { field[index] = 0; return; }
    float2 here = float2(id.xy) + 0.5;
    float3 incoming = 0;
    [loop] for (uint k = 0; k < grid.count; k++) {
        Lamp lamp = lamps[k];
        float2 off = here - lamp.at.xy;
        float d2 = dot(off, off);
        if (d2 >= lamp.at.z * lamp.at.z) continue;
        float r2 = d2 / (lamp.at.z * lamp.at.z), fade = 1 - r2 * r2;
        fade *= fade;
        if (lamp.toward.z > -1) {
            float cone = saturate((dot(off, lamp.toward.xy) / sqrt(max(d2, 1e-6)) - lamp.toward.z) / max(lamp.toward.w - lamp.toward.z, 1e-4));
            fade *= cone * cone;
        }
        float distance = sqrt(max(d2, 1e-6)), seen = 0;
        // Four fixed places on a ball. No frame noise or accumulation is involved.
        for (uint j = 0; j < 4; j++) {
            float a = (j + 0.5) * 1.570796327;
            float2 source = lamp.at.xy + float2(cos(a), sin(a)) * lamp.at.w * 0.72;
            float hit = first_hit(source, here);
            seen += saturate(1 - max(distance - hit - 0.5, 0) / max(0.3 * grid.metre, 1));
        }
        incoming += lamp.light.rgb * (0.25 * seen * fade * grid.metre * grid.metre / max(d2, max(lamp.at.w * lamp.at.w, 1e-4)));
    }
    // A partly covered boundary cell is conservative: a thin wall still stops indirect light.
    float extinction = 16;
    float3 color = surface.rgb / max(surface.a, 1e-6);
    field[index] = float4(min(incoming * color * grid.gain, 60000) * extinction, extinction);
}
