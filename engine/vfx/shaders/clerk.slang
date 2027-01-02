// The passes that share out room and count. One thread goes through the beds in the order in which
// the CPU does, so both give the same births to the same particles.
#include "layout.slang"

COMPUTE_READ(StructuredBuffer<uint>, book, 0);
COMPUTE_READ(StructuredBuffer<uint>, orders, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, work, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, args, 2);

// Groups to run, three words each.
static const uint A_ALL = 0, A_ALL_SUM = 1, A_CLEAR = 2, A_CLEAR_SUM = 3, A_CLEAR_ONE = 4;
static const uint A_ITEMS = 5, A_ITEMS_SUM = 6, A_BEAR = 7, A_KEEP = 8, A_JOIN = 9;

uint head(uint word) { return orders[u.order + word]; }
uint bed(uint slot, uint word) { return orders[head(4) + slot * 40 + word]; }
uint slot_at(uint i) { return orders[head(6) + i]; }
uint level_slot(uint i) { return orders[head(16 + u.level * 2) + i]; }
void groups(uint which, uint n) { args[which * 3] = n; args[which * 3 + 1] = 1; args[which * 3 + 2] = 1; }

// Takes in what arrives and starts the step.
[shader("compute")]
[numthreads(1, 1, 1)]
void begin_cs()
{
    uint used = min(state[G_POPPED], state[G_TRAILS]);
    state[G_TRAILS] -= used;
    state[G_POPPED] = 0;
    state[G_BORN] = 0;
    state[G_LEVEL_BORN] = 0;
    state[G_EVENTS] = 0;
    uint at = state[G_EXTENT];
    for (uint i = 0; i < head(13); i++)
    {
        uint row = head(12) + i * 8;
        uint s = u.slots + orders[row] * 16;
        uint n = orders[row + 1];
        state[s + S_BASE] = at;
        state[s + S_EXTENT] = n;
        state[s + S_LEN] = n;
        state[s + S_KEEP] = orders[row + 2];
        state[s + S_REFUSED] = orders[row + 3];
        at += n;
        state[G_ALIVE] += n;
    }
    state[G_EXTENT] = at;
    groups(A_ALL, (at + 63) / 64);
    groups(A_ALL_SUM, at / 1024 + 1);
}

// How much each run wants if nothing thins it.
[shader("compute")]
[numthreads(16, 1, 1)]
void want_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= head(3)) return;
    uint run = head(2) + id.x * 8, r = u.runs + id.x * 8;
    VFX_PRECISE float n = 0;
    uint len = 0;
    for (uint i = 0; i < orders[run + 1]; i++)
    {
        uint slot = orders[orders[run + 2] + i];
        uint s = u.slots + slot * 16;
        VFX_PRECISE float have = divided(float(state[s + S_LEN]), asfloat(state[s + S_KEEP]));
        VFX_PRECISE float all = have + float(bed(slot, B_COMING));
        n = n + all;
        len += state[s + S_LEN];
    }
    state[r + R_WANT] = asuint(n);
    state[r + R_WEIGHT] = orders[run + 3];
    state[r + R_LEN] = len;
}

// `share` of `engine/fx/run.blood`, over the runs.
[shader("compute")]
[numthreads(1, 1, 1)]
void share_cs()
{
    uint n = head(3);
    float room = float(head(1));
    VFX_PRECISE float total = 0;
    uint i;
    for (i = 0; i < n; i++)
    {
        uint r = u.runs + i * 8;
        state[r + R_KEEP] = asuint(1.0);
        state[r + R_WHOLE] = 0;
        total = total + asfloat(state[r + R_WANT]);
    }
    if (total <= room) return;
    VFX_PRECISE float left = max(room, 0.0);
    for (uint round = 0; round < n; round++)
    {
        VFX_PRECISE float pressed = 0;
        for (i = 0; i < n; i++)
        {
            uint r = u.runs + i * 8;
            if (state[r + R_WHOLE] != 0) continue;
            VFX_PRECISE float w = asfloat(state[r + R_WANT]) * asfloat(state[r + R_WEIGHT]);
            pressed = pressed + w;
        }
        if (pressed <= 0) break;
        float level = divided(left, pressed);
        bool changed = false;
        for (i = 0; i < n; i++)
        {
            uint r = u.runs + i * 8;
            VFX_PRECISE float k = level * asfloat(state[r + R_WEIGHT]);
            if (state[r + R_WHOLE] == 0 && k >= 1.0)
            {
                state[r + R_WHOLE] = 1;
                left = left - asfloat(state[r + R_WANT]);
                changed = true;
            }
        }
        if (changed) continue;
        for (i = 0; i < n; i++)
        {
            uint r = u.runs + i * 8;
            VFX_PRECISE float k = level * asfloat(state[r + R_WEIGHT]);
            if (state[r + R_WHOLE] == 0) state[r + R_KEEP] = asuint(max(k, 0.0));
        }
        break;
    }
}

// The most emitters in one effect. `Vfx.play` refuses an effect with more.
static const uint MOST = 32;

// What part of each emitter a run keeps.
[shader("compute")]
[numthreads(16, 1, 1)]
void thin_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= head(3)) return;
    uint run = head(2) + id.x * 8, r = u.runs + id.x * 8;
    uint own = orders[run], n = min(orders[run + 1], MOST), list = orders[run + 2];
    VFX_PRECISE float room = asfloat(state[r + R_WANT]) * asfloat(state[r + R_KEEP]);
    room = min(room, float(own));
    float want[MOST], weight[MOST], keep[MOST];
    bool whole[MOST];
    VFX_PRECISE float total = 0;
    uint i;
    for (i = 0; i < n; i++)
    {
        uint slot = orders[list + i];
        uint s = u.slots + slot * 16;
        VFX_PRECISE float all = divided(float(state[s + S_LEN]), asfloat(state[s + S_KEEP])) + float(bed(slot, B_COMING));
        want[i] = all;
        weight[i] = asfloat(book[bed(slot, B_ROW) + E_IMPORTANCE]);
        keep[i] = 1;
        whole[i] = false;
        total = total + all;
    }
    if (total > room)
    {
        VFX_PRECISE float left = max(room, 0.0);
        for (uint round = 0; round < n; round++)
        {
            VFX_PRECISE float pressed = 0;
            for (i = 0; i < n; i++)
            {
                VFX_PRECISE float w = want[i] * weight[i];
                if (!whole[i]) pressed = pressed + w;
            }
            if (pressed <= 0) break;
            float level = divided(left, pressed);
            bool changed = false;
            for (i = 0; i < n; i++)
            {
                VFX_PRECISE float k = level * weight[i];
                if (!whole[i] && k >= 1.0) { whole[i] = true; left = left - want[i]; changed = true; }
            }
            if (changed) continue;
            for (i = 0; i < n; i++)
            {
                VFX_PRECISE float k = level * weight[i];
                if (!whole[i]) keep[i] = max(k, 0.0);
            }
            break;
        }
    }
    VFX_PRECISE float coming = 0;
    for (i = 0; i < n; i++)
    {
        uint slot = orders[list + i];
        uint s = u.slots + slot * 16;
        VFX_PRECISE float higher = asfloat(state[s + S_KEEP]) + 0.02;
        float k = max(min(keep[i], higher), 0.0001);
        state[s + S_KEEP] = asuint(k);
        VFX_PRECISE float c = float(bed(slot, B_COMING)) * k;
        coming = coming + c;
    }
    uint expected = uint(ceil(coming));
    state[r + R_COMING] = expected;
    state[r + R_FLAG] = state[r + R_LEN] + expected > own ? 1 : 0;
}

// Whether particles have to go at once.
[shader("compute")]
[numthreads(1, 1, 1)]
void press_cs()
{
    uint len = 0, coming = 0, flagged = 0;
    for (uint i = 0; i < head(3); i++)
    {
        uint r = u.runs + i * 8;
        len += state[r + R_LEN];
        coming += state[r + R_COMING];
        flagged |= state[r + R_FLAG];
    }
    state[G_COMING] = coming;
    bool go = flagged != 0 || len + coming > head(1);
    if (go) state[G_PRESSED] += 1;
    uint n = state[G_EXTENT];
    groups(A_CLEAR, go ? (n + 63) / 64 : 0);
    groups(A_CLEAR_SUM, go ? n / 1024 + 1 : 0);
    groups(A_CLEAR_ONE, go ? 1 : 0);
}

uint before(uint i) { return work[u.sums + i]; }

// Which particles go: those that thinning takes from the runs that are too full, and if that does
// not do, the youngest of the least important effects.
[shader("compute")]
[numthreads(1, 1, 1)]
void trim_cs()
{
    uint runs = head(3), total = 0, i, k;
    [loop] for (uint round = 0; round < 2; round++)
    {
        total = 0;
        for (i = 0; i < runs; i++)
        {
            uint run = head(2) + i * 8, r = u.runs + i * 8;
            uint len = 0;
            for (k = 0; k < orders[run + 1]; k++)
            {
                uint s = u.slots + orders[orders[run + 2] + k] * 16;
                uint left = before(state[s + S_BASE] + state[s + S_EXTENT]) - before(state[s + S_BASE]);
                if (state[r + R_FLAG] == 0) left = state[s + S_LEN];
                state[s + S_LIMIT] = left;
                state[s + S_CLEAR] = state[r + R_FLAG];
                len += left;
            }
            state[r + R_LEN] = len;
            total += len;
        }
        if (total + state[G_COMING] <= head(1)) break;
        for (i = 0; i < runs; i++) state[u.runs + i * 8 + R_FLAG] = 1;
    }
    int over = int(total + state[G_COMING]) - int(head(1));
    for (i = 0; i < runs && over > 0; i++)
    {
        uint which = orders[head(10) + runs - 1 - i];
        uint run = head(2) + which * 8;
        for (k = 0; k < orders[run + 1] && over > 0; k++)
        {
            uint s = u.slots + orders[orders[run + 2] + k] * 16;
            uint cut = min(uint(over), state[s + S_LIMIT]);
            state[s + S_LIMIT] -= cut;
            over -= int(cut);
        }
    }
    total = 0;
    for (i = 0; i < head(7); i++)
    {
        uint s = u.slots + slot_at(i) * 16;
        state[s + S_LEN] = state[s + S_LIMIT];
        total += state[s + S_LIMIT];
    }
    state[G_ALIVE] = total;
}

// After everything has moved: how many are left, and how much room that leaves.
[shader("compute")]
[numthreads(1, 1, 1)]
void tally_cs()
{
    uint alive = 0;
    for (uint i = 0; i < head(3); i++)
    {
        uint run = head(2) + i * 8;
        uint len = 0;
        for (uint k = 0; k < orders[run + 1]; k++)
        {
            uint s = u.slots + orders[orders[run + 2] + k] * 16;
            uint left = before(state[s + S_BASE] + state[s + S_EXTENT]) - before(state[s + S_BASE]);
            state[s + S_LEN] = left;
            state[s + S_BIRTHS] = 0;
            len += left;
        }
        state[u.runs + i * 8 + R_LEN] = len;
        alive += len;
    }
    state[G_FREE] = head(1) - min(alive, head(1));
}

// Lists what can bring forth particles at this level: chunks of births by rate and burst, and the
// particles of parents.
[shader("compute")]
[numthreads(1, 1, 1)]
void items_cs()
{
    uint at = 0;
    for (uint i = 0; i < head(17 + u.level * 2); i++)
    {
        uint slot = level_slot(i);
        uint s = u.slots + slot * 16;
        uint n = 0;
        uint parent = bed(slot, B_PARENT);
        if ((bed(slot, B_FLAGS) & SLEEPS) != 0) n = 0;
        else if (parent == NONE)
        {
            uint jobs = bed(slot, B_JOBS);
            if (jobs > 0)
            {
                uint last = head(8) + (bed(slot, B_JOB) + jobs - 1) * 8;
                n = orders[last + 6] + (orders[last + 2] + orders[last + 3] - 1) / orders[last + 3];
            }
        }
        else
        {
            uint p = u.slots + parent * 16;
            uint fed_on = book[bed(slot, B_ROW) + E_FED_ON];
            if (fed_on != ON_BIRTH) n += state[p + S_EXTENT];
            if (fed_on == ON_BIRTH || fed_on == ON_ALONG) n += state[p + S_BIRTHS];
        }
        state[s + S_ITEM_AT] = at;
        state[s + S_ITEMS] = n;
        at += n;
    }
    state[G_ITEMS] = at;
    groups(A_ITEMS, (at + 63) / 64);
    groups(A_ITEMS_SUM, at / 1024 + 1);
}

// Gives the births of this level their room, important effects first.
[shader("compute")]
[numthreads(1, 1, 1)]
void allot_cs()
{
    uint born = state[G_BORN], first = born, free = state[G_FREE];
    for (uint i = 0; i < head(17 + u.level * 2); i++)
    {
        uint slot = level_slot(i);
        uint s = u.slots + slot * 16;
        uint which = bed(slot, B_RUN);
        uint r = u.runs + which * 8;
        uint own = orders[head(2) + which * 8];
        uint want = work[u.totals + state[s + S_ITEM_AT] + state[s + S_ITEMS]] - work[u.totals + state[s + S_ITEM_AT]];
        uint n = min(want, min(free, own - min(state[r + R_LEN], own)));
        state[s + S_REFUSED] += want - n;
        state[G_REFUSED] += want - n;
        state[s + S_BIRTHS] = n;
        state[s + S_BORN_AT] = born;
        state[r + R_LEN] += n;
        free -= n;
        born += n;
    }
    state[G_FREE] = free;
    state[G_BORN] = born;
    state[G_LEVEL_BORN] = first;
    groups(A_BEAR, (born - first + 63) / 64);
}

// Where each bed is in the next pool: survivors first, then births, bed after bed.
[shader("compute")]
[numthreads(1, 1, 1)]
void place_cs()
{
    uint n = state[G_EXTENT];
    groups(A_KEEP, (n + 63) / 64);
    groups(A_JOIN, (state[G_BORN] + 63) / 64);
    uint at = 0;
    for (uint i = 0; i < head(7); i++)
    {
        uint s = u.slots + slot_at(i) * 16;
        uint left = state[s + S_LEN], births = state[s + S_BIRTHS];
        state[s + S_SHIFT] = at - before(state[s + S_BASE]);
        state[s + S_JOIN] = at + left - state[s + S_BORN_AT];
        state[s + S_BASE] = at;
        state[s + S_EXTENT] = left + births;
        state[s + S_LEN] = left + births;
        at += left + births;
    }
    state[G_ALIVE] = at;
    // `move` and `keep` have read the old extent through the group counts above.
    state[G_ITEMS] = n;
    state[G_EXTENT] = at;
}
