// Only an inspect build creates this pipeline. Arrival rows replace a slot's particles; normal simulation only adds slots.
#include "crowd.slang"

[shader("compute")]
[numthreads(64, 1, 1)]
void editor_reset_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    // begin_cs reserved the new arrivals, but arrive_cs has not written them yet.
    if (i >= VFX_LOAD(state[G_EXTENT]) - u.arriving) return;
    uint slot = a[i].slot;
    if (slot == NONE) return;
    for (uint j = 0; j < head(13); j++)
    {
        uint row = head(12) + j * 8;
        if (orders[row] != slot) continue;
        give_back(a[i].trail);
        a[i].slot = NONE;
        ATOMIC_ADD(state[G_ALIVE], 0u - 1u);
        return;
    }
}
