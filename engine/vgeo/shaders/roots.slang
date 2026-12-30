// Lists the root clusters of every instance, each at a place of its own behind the selected ones.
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
        uint index = frame.capacity.x + more.w + k;
        // A hidden instance has no matrices, so its clusters point at an empty one.
        visible[index] = uint4(more.y == 0 ? NONE : id.x, first + k, paging[place >> 13] * PAGE_WORDS + (place & 0x1FFF) * 4, index);
    }
}
