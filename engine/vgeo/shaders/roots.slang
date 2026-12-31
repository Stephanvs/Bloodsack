// Lists the root clusters of every instance, each at a place of its own behind the selected ones: once
// among those without cut-outs and once among those with. The wrong one of the two stays empty.
#include "common.slang"
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_READ(StructuredBuffer<float4>, instances, 0);
COMPUTE_READ(StructuredBuffer<uint>, models, 1);
COMPUTE_READ(StructuredBuffer<uint>, records, 2);
COMPUTE_READ(StructuredBuffer<uint>, paging, 3);
COMPUTE_WRITE(RWStructuredBuffer<uint4>, visible, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void roots_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= frame.count.x) return;
    uint row = id.x * INSTANCE_ROWS;
    uint model = asuint(instances[row + 7].x) * MODEL_WORDS;
    uint4 more = asuint(instances[row + 8]);
    uint first = models[model + 4];
    uint count = models[model + 5];
    for (uint k = 0; k < count; k++) {
        uint place = records[(first + k) * RECORD_WORDS + 15];
        uint words = paging[place >> 13] * PAGE_WORDS + (place & 0x1FFF) * 4;
        bool cut = is_cut(paging[frame.count.z + first + k], more.y);
        // A hidden instance has no matrices, so its clusters point at an empty one.
        bool shown = is_shown(frame, more.y);
        uint solid_at = frame.capacity.x + more.w + k;
        uint cut_at = solid_at + frame.count.w + frame.more.y;
        visible[solid_at] = uint4(shown && !cut ? id.x : NONE, first + k, words, solid_at);
        visible[cut_at] = uint4(shown && cut ? id.x : NONE, first + k, words, cut_at);
    }
}
