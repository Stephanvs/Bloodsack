// Test oracle: the same field functions as the actual vertex shader, read back as numbers.
#include "sdl.slangh"
#include "pages.slangh"
COMPUTE_UNIFORM(PageField, field, 0);
COMPUTE_READ(StructuredBuffer<uint>, raw, 0);
COMPUTE_READ(StructuredBuffer<uint>, table, 1);
COMPUTE_READ(StructuredBuffer<float4>, queries, 2);
COMPUTE_WRITE(RWStructuredBuffer<float4>, answers, 0);
[shader("compute")]
[numthreads(64, 1, 1)]
void ground_page_probe_cs(uint3 id : SV_DispatchThreadID)
{
    float2 at = queries[id.x].xy;
    answers[id.x * 2] = float4(page_height(raw, table, field, at), page_normal(raw, table, field, at));
    answers[id.x * 2 + 1] = float4(page_paint(raw, table, field, int2(floor(at))).xyz, page_open(raw, table, field, at, max(uint(queries[id.x].z), 1)) ? 1 : 0);
}
