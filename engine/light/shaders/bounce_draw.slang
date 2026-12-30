// One new ray from each half-size pixel, and the choice between what it found and what the pixel already holds.
#include "found.slangh"
#include "sample.slangh"

COMPUTE_SAMPLED(Sampler2D, near, 2);
COMPUTE_SAMPLED(Sampler2D, half_surface, 3);
COMPUTE_SAMPLED(Sampler2D, near_last, 4);
COMPUTE_SAMPLED(Sampler2D, surface_last, 5);
COMPUTE_SAMPLED(Sampler2D, motion, 6);
FOUND_BUFFERS(7, 8, 9, 10, 11, 12)
COMPUTE_READ(StructuredBuffer<Held>, held_last, 13);
COMPUTE_WRITE(RWStructuredBuffer<Held>, held, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void bounce_draw_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 size = uint2(ceil(frame.size.xy * 0.5));
    if (any(id.xy >= size)) return;
    uint slot = id.x + id.y * size.x;
    float2 at = (id.xy + 0.5) / size;
    float d = near.SampleLevel(at, 0).r;
    Held none = (Held)0;
    if (d > 50000) { held[slot] = none; return; }
    float3 n = unfold(half_surface.SampleLevel(at, 0).xy);
    float2 uv = (float2(stands_for(id.xy)) + 0.5) * frame.size.zw;
    float3 p = world_from(frame, uv, d);
    uint frame_no = uint(frame.expose.z);
    uint seed = scramble(id.x + id.y * 4099 + frame_no * 104729);
    float2 before = uv + motion.SampleLevel(uv, 0).rg;
    // Each pixel starts anew every 32 frames, in turns. To drop samples by their age instead would make the
    // picture darker, because bright ones are kept the longest.
    bool anew = ((frame_no + scramble(slot)) & 31) == 0;
    // While nothing changes, a quarter of all blocks of pixels cast rays in a frame. They take turns and start anew as
    // blocks, because the card works on neighbours together: one that casts keeps all of them waiting. A block starts
    // anew after 32 rays, as its pixels do otherwise. With more of them the picture would get darker.
    bool rests = field.more.z < -0.5;
    uint2 block = id.xy / 8;
    if (rests) anew = ((frame_no + scramble(block.x + block.y * 4099)) & 127) == 0;
    uint known = 0;
    if (rests && frame.expose.w > 0 && all(before > 0) && all(before < 1)) {
        uint2 q = min(uint2(before * frame.size.xy * 0.5), size - 1);
        float2 there = (q + 0.5) / size;
        float e = near_last.SampleLevel(there, 0).r, was = mul(frame.to_clip_last, float4(p, 1)).w;
        if (abs(e - was) <= 0.01 * was + 0.003 && dot(unfold(surface_last.SampleLevel(there, 0).xy), n) >= 0.99) {
            Held old = held_last[q.x + q.y * size.x];
            known = old.marks & KNOWN;
            bool turn = ((block.x & 1) + (block.y & 1) * 2) == ((frame_no * 3 + (frame_no >> 2)) & 3);
            // A surface that has only just come into view goes on until it is known.
            if (known != 0 && !turn && !anew) { old.marks |= OLD; held[slot] = old; return; }
        }
    }
    // Two numbers that fill the square evenly over time and differ between neighbours: Roberts' sequence.
    float a = frac(dither(float2(id.xy)) + frame_no * 0.7548776662), b = frac(dither(float2(id.yx) + 47.5) + frame_no * 0.5698402910);
    float3 x, y;
    across_of(n, x, y);
    float r = sqrt(a), turn = b * 2 * PI;
    float3 way = x * r * cos(turn) + y * r * sin(turn) + n * sqrt(max(1 - a, 0));
    float distance;
    bool back;
    float3 facing;
    float3 light = light_along(p + n * (0.002 + 0.0005 * d), way, false, seed, distance, back, facing);
    Held now;
    now.at = p + way * (distance >= 1000 ? 100000 : distance);
    now.normal = fold_bits(-way);
    now.marks = 0;
    set_light(now, light * frame.expose.x, 1);
    // Drawn by the cosine, so its worth over its chance is its brightness.
    float sum = luminance(light_of(now)), rays = 1;

    // The same surface one frame ago.
    if (!anew && frame.expose.w > 0 && frame.expose.y > DARKEST && all(before > 0) && all(before < 1)) {
        float was = mul(frame.to_clip_last, float4(p, 1)).w;
        float trend = abs(field_trend(field, field_map, p));
        [loop] for (uint i = 0; i < 3; i++) {
            float2 off = i == 0 ? 0 : float2(chance(seed), chance(seed)) * 3 - 1.5;
            int2 q = int2(floor(before * frame.size.xy * 0.5 + off));
            if (any(q < 0) || any(q >= int2(size))) continue;
            float2 there = (q + 0.5) / size;
            float e = near_last.SampleLevel(there, 0).r;
            if (abs(e - was) > 0.03 * was + 0.01 || dot(unfold(surface_last.SampleLevel(there, 0).xy), n) < 0.9) continue;
            Held old = held_last[q.x + q.y * size.x];
            // The camera has adapted since.
            if (frame.expose.x != frame.expose.y) set_light(old, light_of(old) * (frame.expose.x / max(frame.expose.y, 1e-9)), rays_of(old));
            // Where light changes, a kept sample may no longer be true.
            float most = lerp(20, 1, smoothstep(0.03, 0.2, trend));
            float count = min(rays_of(old), most);
            if (count < 1) break;
            float value = worth(old, p, n);
            float w = value * old.weight * count;
            if (w > 0 && w < 1e9) {
                sum += w;
                if (chance(seed) * sum < w) now = old;
            }
            rays += count;
            break;
        }
    }
    float value = worth(now, p, n);
    now.weight = value > 1e-9 ? sum / (rays * value) : 0;
    now.marks = rays >= 16 ? KNOWN : known;
    set_light(now, light_of(now), rays);
    held[slot] = now;
}
