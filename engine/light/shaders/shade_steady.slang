#include "output.slangh"
// Adds up what the rays to the lamps without a map have found, for each surface that was already there.
#include "common.slangh"

COMPUTE_FRAME;
struct Mine
{
    uint4 numbers;   // how many half-size pixels share a ray, across and down, the frame's turn, and the most frames to add up
    uint4 more;      // 1 while nothing changes and no ray is cast, and 2 when other lamps than a frame ago have no map. Then 1 while the camera stands
};
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, near, 0);
COMPUTE_SAMPLED(Sampler2D, half_surface, 1);
COMPUTE_SAMPLED(Sampler2D, near_last, 2);
COMPUTE_SAMPLED(Sampler2D, surface_last, 3);
COMPUTE_SAMPLED(Sampler2D, motion, 4);
COMPUTE_SAMPLED(Sampler2D, shade, 5);
COMPUTE_SAMPLED(Sampler2D, held_last, 6);
COMPUTE_SAMPLED(Sampler2D, lamps_last, 7);
COMPUTE_SAMPLED(Sampler2D, reach, 8);
COMPUTE_SAMPLED(Sampler2D, shine_last, 9);
COMPUTE_OUTPUT_2D(float4, held, 0, "rgba16f");    // the mean share, and how many frames are in it
COMPUTE_OUTPUT_2D(float2, shine, 2, "rgba16f");   // the share of the highlights that arrives, and its mean square
COMPUTE_OUTPUT_2D(float4, lamps, 1, "rgba16f");   // how bright the lamps are, the mean square of the share, and the first two of `reach`

[shader("compute")]
[numthreads(8, 8, 1)]
void shade_steady_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = ceil(frame.size.xy * 0.5);
    float2 at = (id.xy + 0.5) / size;
    float d = near.SampleLevel(at, 0).r;
    // Antialiasing shifts each frame a little, and something thin is there in some frames only. While the camera stands, a texel that shows the sky
    // keeps what it knows of that thing until it is back. Nobody asks a texel of the sky for its share.
    bool stands = mine.more.y == 1 && mine.numbers.w > 0 && frame.expose.w > 0;
    bool was_sky = stands && near_last.SampleLevel(at, 0).r > 50000;
    float4 same = stands ? held_last.SampleLevel(at, 0) : 0;
    if (d > 50000) {
        COMPUTE_STORE(held, id.xy, stands ? same : float4(1, 1, 1, 0));
        COMPUTE_STORE(lamps, id.xy, stands ? lamps_last.SampleLevel(at, 0) * float4(frame.expose.x / max(frame.expose.y, 1e-9), 1, 1, 1) : 0);
        COMPUTE_STORE(shine, id.xy, stands ? shine_last.SampleLevel(at, 0).rg : 1);
        return;
    }
    float3 n = unfold(half_surface.SampleLevel(at, 0).xy);
    float2 uv = (float2(stands_for(id.xy, frame.size.xy)) + 0.5) * frame.size.zw;
    float3 p = world_from(frame, uv, d);
    bool rests = mine.more.x == 1;
    if (rests) {
        // This very texel holds the mean so far, if it showed the same surface. Antialiasing shifts each frame a little, and along an edge a
        // texel is the sky in one frame and the wall in the next.
        if (same.a >= 0.5 && (was_sky || abs(near_last.SampleLevel(at, 0).r - d) <= 0.03 * d + 0.01 && dot(unfold(surface_last.SampleLevel(at, 0).xy), n) >= 0.85)) {
            COMPUTE_STORE(held, id.xy, same);
            COMPUTE_STORE(lamps, id.xy, lamps_last.SampleLevel(at, 0));
            COMPUTE_STORE(shine, id.xy, shine_last.SampleLevel(at, 0).rg);
            return;
        }
    }
    uint2 every = mine.numbers.xy;
    bool alone = every.x * every.y == 1;   // each pixel has its own ray
    uint2 turn = turn_in(every, mine.numbers.z);
    float2 rays = ceil(size / every);
    int2 middle = int2(id.xy / every);
    // The rays around here: those on this surface give the share, and all of them say how much it differs.
    float3 sum = 0, first = 0, any_sum = 0;
    float any_count = 0, shine_sum = 0, shine_second = 0, shine_first = 0, shine_square = 0;
    float square = 0, whole = 0, count_all = 0, bright = 0, second = 0;
    float3 known = 0;
    // At rest no ray was cast, and what stands there belongs to another pass.
    [loop] for (int y = -2; y <= 2 && !rests; y++) [loop] for (int x = -2; x <= 2; x++) {
        int2 q = middle + int2(x, y);
        if (any(q < 0) || any(q >= int2(rays))) continue;
        // The rays stand in the corner of a texture that has room for one from each pixel.
        float4 s = shade.SampleLevel((q + 0.5) / size, 0);
        if (s.a <= 0) continue;
        uint2 pixel = uint2(q) * every + turn;
        float2 there = (pixel + 0.5) / size;
        float e = near.SampleLevel(there, 0).r;
        if (e > 50000) continue;
        any_sum += s.rgb;
        any_count += 1;
        float4 r = reach.SampleLevel((q + 0.5) / size, 0);
        float3 o = world_from(frame, (float2(stands_for(pixel, frame.size.xy)) + 0.5) * frame.size.zw, e);
        float w = saturate(1 - abs(dot(o - p, n)) / (0.012 * d + 0.002)) * pow(saturate(dot(n, unfold(half_surface.SampleLevel(there, 0).xy))), 8);
        if (w <= 0) continue;
        first += s.rgb * w;
        shine_first += r.w * w;
        shine_square += r.w * r.w * w;
        square += luminance(s.rgb) * luminance(s.rgb) * w;
        count_all += w;
        if (abs(x) > 1 || abs(y) > 1) continue;
        // Its own ray counts most, so that detail is not lost here.
        w *= x == 0 && y == 0 ? 1 : (alone ? 0.15 : 0.5);
        sum += s.rgb * w;
        second += luminance(s.rgb) * luminance(s.rgb) * w;
        bright += s.a * w;
        known += r.xyz * w;
        shine_sum += r.w * w;
        shine_second += r.w * r.w * w;
        whole += w;
    }
    bool found = whole > 1e-4;
    // A thin thing that no ray has met yet takes what the rays around it found, on whatever surface. All light would be a flash.
    float3 now = found ? sum / whole : any_count > 0 ? min(any_sum / any_count, 1) : 0;
    float2 now_shine = found ? float2(shine_sum, shine_second) / whole : luminance(now);
    bright = found ? bright / whole : 0;
    second = found ? second / whole : luminance(now);
    known = found ? known / whole : 0;
    // The same surface one frame ago: the four pixels around its place, those that fit.
    float2 before = uv + motion.SampleLevel(uv, 0).rg;
    float4 old = 0, old_lamps = 0;
    float2 old_shine = 0;
    float4 around = 0;
    float fit = 0;
    if (frame.expose.w > 0 && mine.numbers.w > 0 && all(before > 0) && all(before < 1)) {
        float was = mul(frame.to_clip_last, float4(p, 1)).w;
        // Counted from this texel. The place of its full pixel lies a quarter of a texel beside its middle, and would smear a little in each frame.
        float2 g = float2(id.xy) + (before - uv) * frame.size.xy * 0.5;
        int2 b = int2(floor(g));
        float2 t = g - b;
        // The four around its place. Antialiasing shifts each frame a little, and along an edge a texel shows the wall in one frame and the sky in
        // the next. Then none of the four may fit, or only one beside the place, and all eight neighbours are asked. The wall is among them.
        // What the texel has kept of a thin thing while it showed the sky comes first.
        if (was_sky && same.a >= 0.5) { old = same; old_lamps = lamps_last.SampleLevel(at, 0); old_shine = shine_last.SampleLevel(at, 0).rg; fit = 1; }
        [loop] for (uint i = fit > 0 ? 13 : 0; i < 13 && (i < 4 || fit < 0.01); i++) {
            int2 o = i < 4 ? int2(i & 1, i >> 1) : int2((i - 4) % 3, (i - 4) / 3) - 1;
            int2 q = (i < 4 ? b : int2(floor(g + 0.5))) + o;
            if (any(q < 0) || any(q >= int2(size))) continue;
            float2 there = (q + 0.5) / size;
            float4 other = held_last.SampleLevel(there, 0);
            if (other.a >= 0.5) around += float4(other.rgb, 1);
            float e = near_last.SampleLevel(there, 0).r;
            float3 m = unfold(surface_last.SampleLevel(there, 0).xy);
            if (abs(e - was) > 0.03 * was + 0.01 || dot(m, n) < 0.85) continue;
            float w = i < 4 ? (o.x == 1 ? t.x : 1 - t.x) * (o.y == 1 ? t.y : 1 - t.y) + 0.001 : 0.02;
            old += other * w;
            old_lamps += lamps_last.SampleLevel(there, 0) * w;
            old_shine += shine_last.SampleLevel(there, 0).rg * w;
            fit += w;
        }
    }
    // At rest no ray says anything about a thing that has just come up between two others. Then their shares are the best guess, and without any it
    // is dark: a thin thing that is too dark for a moment is hardly seen, and one in the light of all hidden lamps shines out.
    bool guessed = !found && any_count <= 0 && around.a > 0;
    if (guessed) {
        now = min(around.rgb / around.a, 1);
        now_shine = luminance(now);
    }
    // While the work rests a guess has to last. A wire shows its front in one frame and its lower side in the next, and with a count of 0 the
    // second would wipe out what is known of the first, for good.
    float count = found || (rests && guessed) ? 1 : 0;
    float3 mean = now;
    if (fit > 0.01 && old.a / fit >= 0.5 && sound(old) && sound(old_lamps)) {
        old /= fit;
        old_lamps /= fit;
        old_shine /= fit;
        // A black frame says nothing about how bright the lamps were.
        float was = min(frame.expose.x, frame.expose.y) > DARKEST ? old_lamps.x * frame.expose.x / frame.expose.y : bright;
        float jump = abs(bright - was) / max(max(bright, was), 1e-9);
        float share = luminance(old.rgb), scale = 1;
        float part = clamp(old_lamps.z, 1e-4, 0.9999), of_known = min(share / part, 1), of_others = saturate((share - part) / (1 - part));
        if (found && known.z > 0.02) {
            // A lamp that rays reach has moved here. How large the part of the known lamps is of all light is worked out exactly, now
            // and a frame ago, and the share that arrives is brought from then to now. Of the known lamps this much
            // arrives, and what is more than they have must come from the others.
            if (known.x > 0 && old_lamps.z > 0 && abs(known.y - old_lamps.w) < 0.5 && share > 0 && share < 1) scale = lerp(of_others, of_known, known.x) / share;
        } else if (found && mine.more.x == 2 && share > 0 && bright != was) {
            // Other lamps have no map now than a frame ago. What came or went and is not of the known lamps was hidden, so as much light
            // arrives as before, but it is another share of all. A known lamp that went took its light along, and one that came counts
            // as hidden as the rest are here. Which lamps are known is only a hint that differs from place to place, so it says no more than what
            // to make of the change. While one walks, lamps change their maps all the time, and walls would waver with it.
            float comes = bright - was, by_known = saturate((known.x * bright - old_lamps.z * was) / comes);
            float arrives = share * was + by_known * comes * (comes > 0 ? share : of_known);
            scale = clamp(arrives / max(bright, 1e-9), 0, max(share, 1)) / share;
        }
        old.rgb *= scale;
        old_lamps.y *= scale * scale;
        if (found) {
            // What is remembered must fit what the rays find now, as far as the mean of so few can be trusted. How much rays
            // differ here is known from the past as well: where one in ten gets through, a frame without any says little.
            // Where all have always agreed, an old shadow goes at once.
            // It is judged by brightness. Single colours differ more from ray to ray, when lamps have many.
            float3 m = first / count_all;
            float l = luminance(old.rgb), middle = luminance(m);
            float differs = max(square / count_all - middle * middle, max(old_lamps.y - l * l, 0));
            // A share is as precise as it shows: a hundredth of strong lamps is much light.
            float slack = 3 * sqrt(differs / max(count_all, 1)) + min(0.05, 0.01 / max(bright, 1e-6));
            float fits = clamp(l, middle - slack, middle + slack);
            if (fits != l) old.rgb = l > 1e-4 ? old.rgb * (fits / l) : m * (fits / max(middle, 1e-4));
            // Where much has changed, what was learnt is about something else.
            float most = lerp(lerp(float(mine.numbers.w), 8, known.z), 4, smoothstep(0.3, 0.6, jump));
            count = min(old.a + 1, most);
            mean = lerp(old.rgb, now, 1 / count);
            // The same for the highlights. One lamp makes most of a strong one, so its share is that lamp's shadow, wherever it is.
            float shine_mean = shine_first / count_all, shine_differs = max(shine_square / count_all - shine_mean * shine_mean, max(old_shine.y - old_shine.x * old_shine.x, 0));
            float shine_slack = 3 * sqrt(shine_differs / max(count_all, 1)) + 0.02;
            old_shine.x = clamp(old_shine.x, shine_mean - shine_slack, shine_mean + shine_slack);
            now_shine = lerp(old_shine, now_shine, 1 / count);
            second = lerp(old_lamps.y, second, 1 / count);
        } else { mean = old.rgb; count = old.a; second = old_lamps.y; bright = old_lamps.x; known.xy = old_lamps.zw; now_shine = old_shine; }
    }
    COMPUTE_STORE(held, id.xy, float4(mean, count));
    COMPUTE_STORE(shine, id.xy, now_shine);
    COMPUTE_STORE(lamps, id.xy, float4(bright, second, known.xy));
}
