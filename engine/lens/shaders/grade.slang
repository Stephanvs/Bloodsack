#include "output.slangh"
// Works out the film once for every colour. The picture then takes one read of this table a pixel, however
// much a look changes.
#include "pass.slangh"
#include "film.slangh"
COMPUTE_FRAME;
struct Mine { Grade grade; float4 table; };     // the share of the game's own table, and its side
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler3D, own, 0);
COMPUTE_OUTPUT_3D(float4, film, 0, "rgba16f");

[shader("compute")]
[numthreads(4, 4, 4)]
void grade_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id >= uint3(TABLE_SIDE))) return;
    float3 c = develop(mine.grade, table_light(float3(id)));
    if (mine.table.x > 0) {
        // A table made in a paint program works on what the screen shows.
        float peak = mine.grade.light.w;
        float side = mine.table.y;
        float3 at = to_srgb(saturate(c / peak)) * (side - 1);
        float3 graded = own.SampleLevel((at + 0.5) / side, 0).rgb;
        c = lerp(c, from_srgb(saturate(graded)) * peak, mine.table.x);
    }
    // Coded as the screen codes it, so that what lies between two steps is right in the dark as well.
    COMPUTE_STORE(film, id, float4(to_srgb(c), 1));
}
