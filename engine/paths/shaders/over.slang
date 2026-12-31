// What path tracing changes about the picture: the light that it found, less the game's own. While everything stands still that
// is worked out anew for each frame. Once something moves, the last of it goes along with the surfaces and fades, so there is
// no flash. It also tells how much grain there still is.
#include "pass.slangh"

COMPUTE_FRAME;
struct Mine
{
    uint2 size;
    uint2 tile;       // the size of a piece of the picture
    uint index;       // paths that every pixel has had, and how many pieces have had one more
    uint done;
    uint fresh;       // 0 to take the last difference along, 1 to work it out from the sums, 2 when `last` is of the frame before too
    float weight;     // how much of the difference shows, or how much of the last one stays
    float shows_at;   // the grain that an eye sees, and the one above which a pixel gets more paths
    float done_at;
    uint back;        // piece `p` has its turn at `p * back % all`: `Order` in `pace.blood`
    uint all;
};
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, hdr, 0);
COMPUTE_SAMPLED(Sampler2D, motion, 1);
COMPUTE_SAMPLED(Sampler2D, depth, 2);
COMPUTE_SAMPLED(Sampler2D, surface, 3);
COMPUTE_SAMPLED(Sampler2D, last, 4);
COMPUTE_SAMPLED(Sampler2D, last_facing, 5);
COMPUTE_READ(StructuredBuffer<float4>, sums, 6);
COMPUTE_READ(StructuredBuffer<float2>, blocks, 7);     // for 8 by 8 pixels: the brightness that they took, and what was too much for one
COMPUTE_WRITE(RWTexture2D<float4>, over, 0);           // the difference as `hdr` has light, and metres along the view, below 0 on an edge
COMPUTE_WRITE(RWTexture2D<float2>, facing, 1);         // the way the surface faces, folded
// Of every sixteenth pixel: those with more grain than `done_at`, and all. Then the pixels that moved. Then those with more
// grain than `shows_at`. A mean would hide a dark corner full of grain behind a large quiet wall. The last ones say themselves
// that they moved.
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 2);

// How much brighter the pixels of a block are than what they took themselves.
float brighter(int2 block)
{
    int2 count = int2(mine.size + 7) / 8;
    block = clamp(block, int2(0, 0), count - 1);
    float2 b = blocks[block.x + block.y * count.x];
    return b.x > 0 ? 1 + b.y / b.x : 1;
}

// The same for a pixel, without steps from one block to the next.
float brighter_at(uint2 pixel)
{
    float2 at = (pixel + 0.5) / 8 - 0.5;
    int2 low = int2(floor(at));
    float2 f = at - low;
    return lerp(lerp(brighter(low), brighter(low + int2(1, 0)), f.x), lerp(brighter(low + int2(0, 1)), brighter(low + int2(1, 1)), f.x), f.y);
}

// Metres along the view, and no more than `over` can hold. The sky would be endlessly far in it.
float distance_at(float2 uv) { return min(view_distance(frame, depth.SampleLevel(uv, 0).r), 60000); }

// A difference that `hdr` can take: together they are no less than nothing and no more than its numbers hold. A sunlit mirror is
// a thousand times brighter than that.
float3 fitting(float3 change, float3 own)
{
    own = min(own, 60000);
    // What is no number must not get into a picture that is kept.
    return all(isfinite(change)) && all(isfinite(own)) ? clamp(change, -own, 60000 - own) : 0;
}

// About what a screen shows of light, from 0 to 1: `film_curve` in `engine/lens/shaders/film.slangh` for an ordinary screen.
float as_shown(float light) { float p = pow(clamp(light, 0, 1e6), 1.25); return pow(min(p / (p * 0.98886 + 0.35648), 1), 1 / 2.2); }

[shader("compute")]
[numthreads(8, 8, 1)]
void over_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id.xy >= mine.size)) return;
    float2 uv = (id.xy + 0.5) * frame.size.zw;
    float far = distance_at(uv);
    float2 folded = surface.SampleLevel(uv, 0).xy;
    facing[id.xy] = folded;
    float3 own = hdr.SampleLevel(uv, 0).rgb;
    if (mine.fresh == 0) {
        // The texels around the place where this was a frame ago, but only those of the same surface, and none on an edge. What
        // was hidden then has no past, and takes one from beside it in the next frame.
        float2 then = (uv + motion.SampleLevel(uv, 0).xy) * frame.size.xy, middle = floor(then) + 0.5;
        float3 n = unfold(folded), sum = 0;
        float whole = 0;
        [loop] for (int i = 0; i < 9; i++) {
            float2 at = middle + float2(i % 3 - 1, i / 3 - 1);
            if (any(at < 0) || any(at > frame.size.xy)) continue;
            float4 was = last.SampleLevel(at * frame.size.zw, 0);
            if (abs(was.a - far) > 0.05 * far || dot(unfold(last_facing.SampleLevel(at * frame.size.zw, 0).xy), n) < 0.9) continue;
            float2 off = at - then;
            float w = exp(-3 * dot(off, off));
            sum += was.rgb * w;
            whole += w;
        }
        // The exposure may be another one than a frame ago.
        float now = frame.expose.x / max(frame.expose.y, 1e-9);
        over[id.xy] = whole > 0 ? float4(fitting(sum / whole * mine.weight * now, own), far) : float4(0, 0, 0, -far);
        return;
    }
    uint across = (mine.size.x + mine.tile.x - 1) / mine.tile.x;
    uint piece = id.y / mine.tile.y * across + id.x / mine.tile.x;
    uint n = mine.index + (piece * mine.back % mine.all < mine.done ? 1 : 0);
    // On an edge the traced picture is a mean of two surfaces, and the game's own light is of one of them. The difference is
    // right as long as nothing moves, and belongs to neither. Its distance below 0 says so. A lit window in a wall has the same
    // distance and faces the same way, so a strong step in brightness is an edge too.
    bool edge = false;
    float bright = luminance(own);
    [loop] for (int k = 0; k < 4; k++) {
        float2 at = uv + float2(k == 0 ? 1 : k == 1 ? -1 : 0, k == 2 ? 1 : k == 3 ? -1 : 0) * frame.size.zw;
        float beside = luminance(hdr.SampleLevel(at, 0).rgb);
        edge = edge || abs(distance_at(at) - far) > 0.05 * far || dot(unfold(surface.SampleLevel(at, 0).xy), unfold(folded)) < 0.9;
        edge = edge || max(bright, beside) > 3 * min(bright, beside) + 0.01;
    }
    // Nothing that the game placed has moved. Something that a pass drew by itself may have, and then the surface here is nearer
    // or farther than a frame ago. On edges that is so in every frame, because the camera trembles by up to a pixel. Beside them a
    // pixel is no more than 5 parts in 100 away from the next one, to the side and down, so twice that is no movement yet.
    if (mine.fresh == 2 && !edge) {
        float before = last.SampleLevel(uv, 0).a;
        if (before > 0 && abs(before - far) > 0.12 * far) InterlockedAdd(tally[2], 1);
    }
    // Whoever draws a thing says in `motion` how far it went. The camera rests, so that is nothing for all that stands still. A
    // fiftieth of a pixel a frame is one pixel in a second.
    float2 went = motion.SampleLevel(uv, 0).xy * frame.size.xy;
    if (mine.fresh == 2 && dot(went, went) > 0.0004) InterlockedAdd(tally[4], 1);
    if (edge) far = -far;
    if (n == 0) { over[id.xy] = float4(0, 0, 0, far); return; }
    float4 sum = sums[id.x + id.y * mine.size.x] / n;
    float more = brighter_at(id.xy);
    sum *= float4(more, more, more, more * more);
    over[id.xy] = float4(fitting(min(sum.rgb * frame.expose.x, 60000) - min(own, 60000), own) * mine.weight, far);
    if (any((id.xy & 3) != 0)) return;
    // How far the mean is off, probably, as a screen shows it. Where no light comes from, such as a black sky, there is no grain
    // to see, and it would only make the rest seem better than it is.
    float y = luminance(sum.rgb) * frame.expose.x;
    if (n > 8 && sum.a <= 0) return;
    float off = n < 2 ? 1e9 : sqrt(max(sum.a * frame.expose.x * frame.expose.x - y * y, 0) / (n - 1));
    float grain = 0.5 * (as_shown(y + off) - as_shown(y - off));
    if (grain > mine.done_at) InterlockedAdd(tally[0], 1);
    if (grain > mine.shows_at) InterlockedAdd(tally[3], 1);
    InterlockedAdd(tally[1], 1);
}
