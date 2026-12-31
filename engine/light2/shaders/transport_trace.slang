// The first three cascades trace short intervals exactly through piecewise constant cells.
#include "transport.slangh"
COMPUTE_READ(StructuredBuffer<float4>, field, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, rays, 0);

float4 trace(float2 from, float2 to)
{
    float2 d = to - from, direction = select(d > 0, 1.0, -1.0);
    float length = sqrt(dot(d, d));
    float4 result = float4(0, 0, 0, 1);
    if (length <= 0) return result;
    int2 cell = int2(floor(from + d * 1e-6));
    float2 t = select(abs(d) < 1e-9, 1e20, (float2(cell) + select(d > 0, 1.0, 0.0) - from) / d);
    float2 step = select(abs(d) < 1e-9, 1e20, 1 / abs(d));
    float was = 0;
    [loop] for (uint j = 0; j < 32; j++) {
        if (was >= 1 || result.a < 1e-5) break;
        float next = min(min(t.x, t.y), 1);
        if (all(cell >= 0) && all(cell < int(transport.side)) && next > was) {
            int2 p = unturned(cell);
            float4 source = field[p.y * transport.side + p.x];
            float distance = (next - was) * length, left = exp(-source.a * distance);
            result.rgb += result.a * source.rgb * (source.a > 1e-6 ? (1 - left) / source.a : distance);
            result.a *= left;
        }
        was = next;
        if (t.x <= t.y) { t.x += step.x; cell.x += int(direction.x); }
        else { t.y += step.y; cell.y += int(direction.y); }
    }
    return result;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void transport_trace_cs(uint3 id : SV_DispatchThreadID)
{
    uint l = transport.level, across = columns(l), ways = (1u << l) + 1;
    if (id.x >= across * transport.side * ways) return;
    uint k = id.x % ways, x = id.x / ways % across, y = id.x / ways / across;
    int2 origin = rotated_origin();
    int gx = first_column(l) + int(x), step = 1 << l;
    float2 from = float2(gx * step - origin.x, y) + 0.5;
    rays[id.x] = trace(from, from + float2(step, 2 * int(k) - step));
}
