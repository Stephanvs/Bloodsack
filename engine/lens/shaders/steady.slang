#include "depth.slangh"
#include "output.slangh"
// Antialiasing and upscaling over time. Each frame is drawn with its samples shifted by a part of a pixel.
// This pass moves the result of the last frames to where things are now, drops what no longer fits, and adds
// the new samples.
//
// After Karis, "High Quality Temporal Supersampling", 2014, and Yang, Liu and Salvi, "A Survey of Temporal
// Antialiasing Techniques", 2020. The lock on thin ridges follows the idea that AMD documents for FidelityFX
// Super Resolution 2 (MIT licence). The code is original.
#include "pass.slangh"
#include "color.slangh"

COMPUTE_FRAME;
struct Mine
{
    float4 how;    // 0 history, 1 plain mean of frames, 2 this frame alone, 3 the mean of several samples a pixel; frames in the mean; 1 for a box in RGB, or for a soft mean; 1 without locks
    float4 keep;   // most frames of history at rest, in motion, the size of the box, frames a lock lives
};
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, hdr, 0);
COMPUTE_SAMPLED(Sampler2D, solid, 1);       // `hdr` before anything see-through
COMPUTE_SAMPLED(DEPTH_MAP, depth, 2);
COMPUTE_SAMPLED(Sampler2D, motion, 3);
COMPUTE_SAMPLED(Sampler2D, ambient, 4);     // the key of the thing in `a`
COMPUTE_SAMPLED(Sampler2D, last, 5);
COMPUTE_SAMPLED(Sampler2D, past, 6);
COMPUTE_READ(StructuredBuffer<float4>, meter, 7);
COMPUTE_OUTPUT_2D(float4, steady, 0, "rgba16f");      // light, and how many samples are in it
COMPUTE_OUTPUT_2D(float4, past_now, 1, "rgba16f");    // depth, key, lock and zone, and the depth of the thin thing they are for

// The weights of six points for a place `f` after the third of them: the polynomial through all six (Lagrange). A frame
// that moves reads the past between its pixels, and each such read loses some detail. Halfway between two pixels a ripple
// four pixels wide loses 5% here, and 12% with the usual four points of Catmull and Rom. No ripple ever grows, so the
// picture stays stable.
void six(float f, out float a, out float b, out float2 c, out float d, out float e)
{
    float p2 = f + 2, p1 = f + 1, m1 = f - 1, m2 = f - 2, m3 = f - 3;
    a = -p1 * f * m1 * m2 * m3 / 120;
    b = p2 * f * m1 * m2 * m3 / 24;
    c = float2(-p2 * p1 * m1 * m2 * m3, p2 * p1 * f * m2 * m3) / 12;
    d = -p2 * p1 * f * m1 * m3 / 24;
    e = p2 * p1 * f * m1 * m2 / 120;
}

// The light of last frame between texels, in 13 reads. The two points in the middle of each side take one read, as in
// Jimenez, "Filmic SMAA", 2016, and the corners that weigh less than a thousandth take none.
float4 history(float2 uv, float2 size)
{
    float2 at = uv * size;
    float2 mid = floor(at - 0.5) + 0.5;
    float2 f = at - mid;
    float2 a, b, d, e, cx, cy;
    six(f.x, a.x, b.x, cx, d.x, e.x);
    six(f.y, a.y, b.y, cy, d.y, e.y);
    float2 c = float2(cx.x + cx.y, cy.x + cy.y);
    float2 pa = (mid - 2) / size, pb = (mid - 1) / size, pc = (mid + float2(cx.y, cy.y) / c) / size, pd = (mid + 2) / size, pe = (mid + 3) / size;
    float4 sum = last.SampleLevel(pc, 0) * c.x * c.y;
    sum += last.SampleLevel(float2(pa.x, pc.y), 0) * a.x * c.y;
    sum += last.SampleLevel(float2(pb.x, pc.y), 0) * b.x * c.y;
    sum += last.SampleLevel(float2(pd.x, pc.y), 0) * d.x * c.y;
    sum += last.SampleLevel(float2(pe.x, pc.y), 0) * e.x * c.y;
    sum += last.SampleLevel(float2(pc.x, pa.y), 0) * c.x * a.y;
    sum += last.SampleLevel(float2(pc.x, pb.y), 0) * c.x * b.y;
    sum += last.SampleLevel(float2(pc.x, pd.y), 0) * c.x * d.y;
    sum += last.SampleLevel(float2(pc.x, pe.y), 0) * c.x * e.y;
    sum += last.SampleLevel(float2(pb.x, pb.y), 0) * b.x * b.y;
    sum += last.SampleLevel(float2(pd.x, pb.y), 0) * d.x * b.y;
    sum += last.SampleLevel(float2(pb.x, pd.y), 0) * b.x * d.y;
    sum += last.SampleLevel(float2(pd.x, pd.y), 0) * d.x * d.y;
    float all = (a.x + b.x + c.x + d.x + e.x) * c.y + (a.y + b.y + d.y + e.y) * c.x + (b.x + d.x) * (b.y + d.y);
    return max(sum / all, 0);
}

// Moves `c` toward the middle of a box until it is inside.
float3 into_box(float3 c, float3 middle, float3 reach)
{
    float3 d = c - middle;
    float3 a = abs(d) / max(reach, 1e-5);
    float most = max(a.x, max(a.y, a.z));
    return most > 1 ? middle + d / most : c;
}

// Thin things. A line thinner than a pixel is missed by most frames, and what these frames show in its place says
// nothing against it. Two numbers in the past protect it, packed into one: its lock, which is 1 where a sample has just
// hit it and fades, and the zone around it. In the zone the past moves with the thin thing and is not held against
// this frame's colours.
//
// The zone is three pixels wide each way for a reason. The filter that moves the past keeps a line in its place only
// together with the faint dips that it makes beside it. Without those, a line lags a third of a pixel behind. Beside
// something very bright the dips would show as a dark rim, so they have a limit. The sign of the number tells which side
// the dips are on: it is negative for a thing that is darker than what is around it.
static const float BLUR_OF_A_READ = 0.1;
static const float LOCKS = 31, ZONES = 63, ZONE_STEP = 21, DEEPEST_DIP = 0.1, CLUTTER = 0.3;
float packed(float lock, float zone, float side) { return (round(saturate(lock) * LOCKS) * (ZONES + 1) + clamp(round(zone), 0, ZONES)) * side; }
float lock_of(float x) { return floor(abs(x) / (ZONES + 1)) / LOCKS; }
float zone_of(float x) { return abs(x) - floor(abs(x) / (ZONES + 1)) * (ZONES + 1); }

// How much of a lock the past holds at a place between its pixels, for the thing at this depth: the part of each of
// the four around it.
float lock_at(float2 uv, float2 size, float expected, float slack)
{
    float2 at = uv * size - 0.5;
    float2 corner = floor(at + 0.001), f = saturate(at - corner);
    float sum = 0;
    for (int i = 0; i < 4; i++) {
        float2 o = float2(i & 1, i >> 1);
        float4 held = TEXEL(past, corner + o, 1 / size);
        if (abs(held.r - expected) > slack) continue;
        float2 w = lerp(1 - f, f, o);
        sum += w.x * w.y * lock_of(held.b);
    }
    return sum;
}

// The zone that reaches this place, and the depth, key and side of its thin thing. It grows by a pixel a frame, and each step
// takes a third of it.
float zone_at(float2 uv, float2 size, out float thin, out float key, out float side)
{
    float2 mid = floor(uv * size);
    float best = 0;
    thin = 0;
    key = 0;
    side = 1;
    for (int i = 0; i < 9; i++) {
        float2 o = float2(i % 3 - 1, i / 3 - 1);
        float4 held = TEXEL(past, mid + o, 1 / size);
        float z = zone_of(held.b) - (i == 4 ? 1 : ZONE_STEP);
        if (z > best || (z == best && z > 0 && held.a > thin)) { best = z; thin = held.a; key = held.g; side = held.b < 0 ? -1 : 1; }
    }
    return best;
}

// Where a thing at this depth, seen through this pixel, was a frame ago.
float2 place_before(float2 uv, float depth)
{
    float4 back = mul(frame.to_clip_last, float4(world_at(frame, uv + frame.lens.zw, depth), 1));
    return float2(back.x, -back.y) / back.w * 0.5 + 0.5;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void steady_cs(uint3 id : SV_DispatchThreadID)
{
    float2 out_size = frame.counts.zw;
    if (any(float2(id.xy) >= out_size)) return;
    int2 in_size = int2(frame.size.xy);
    float2 uv = (id.xy + 0.5) / out_size;
    float2 jitter = frame.lens.zw * frame.size.xy;
    // Where the middle of this pixel lies among the drawn ones. A drawn pixel shows what lies `jitter` before it.
    float2 q = uv * frame.size.xy;
    int2 near = clamp(int2(floor(q + jitter)), 0, in_size - 1);
    float k = meter[0].x;
    bool boxed_in_rgb = mine.how.z > 0;

    if (mine.how.x == 1) {
        // The truth: every sample counts the same, and nothing is dropped. The soft one also takes samples from beside
        // the pixel, where the shift has put them.
        float3 c = TEXEL(hdr, mine.how.z > 0 ? int2(id.xy) : near, frame.size.zw).rgb;
        float n = mine.how.y;
        if (n > 0) c = lerp(TEXEL(last, id.xy, 1 / out_size).rgb, c, 1 / (n + 1));
        COMPUTE_STORE(steady, id.xy, float4(c, n + 1));
        COMPUTE_STORE(past_now, id.xy, 0);
        return;
    }

    if (mine.how.x == 2) {
        COMPUTE_STORE(steady, id.xy, float4(TEXEL(hdr, near, frame.size.zw).rgb, 1));
        COMPUTE_STORE(past_now, id.xy, 0);
        return;
    }

    if (mine.how.x == 3) {
        // The samples that fall into this pixel. A very bright one counts less, or its edge would keep its steps.
        float2 wide = frame.size.xy / out_size;
        float2 from_ = id.xy * wide, to = from_ + wide;
        float3 sum = 0;
        float count = 0;
        for (int y = int(floor(from_.y)); y < to.y; y++) for (int x = int(floor(from_.x)); x < to.x; x++) {
            float2 w = min(float2(x, y) + 1, to) - max(float2(x, y), from_);
            sum += squeeze(TEXEL(hdr, clamp(int2(x, y), 0, in_size - 1), frame.size.zw).rgb, k) * w.x * w.y;
            count += w.x * w.y;
        }
        COMPUTE_STORE(steady, id.xy, float4(min(unsqueeze(sum / count, k), 60000), 1));
        COMPUTE_STORE(past_now, id.xy, 0);
        return;
    }

    // The neighbours: the new light, the box that light of the past must fit into, and the nearest surface.
    float3 samples[9];
    float depths[9];
    float3 low = 1e9, high = -1e9, m1 = 0, m2 = 0;
    float3 darkest = 1e9, lightest = 0;     // in red, green and blue
    float nearest = -1, farthest = 1e9;
    int2 at_nearest = near;
    float reactive = 0;
    for (int i = 0; i < 9; i++) {
        int2 p = clamp(near + int2(i % 3 - 1, i / 3 - 1), 0, in_size - 1);
        float3 c = TEXEL(hdr, p, frame.size.zw).rgb;
        float3 s = TEXEL(solid, p, frame.size.zw).rgb;
        reactive = max(reactive, luminance(abs(c - s)) / (luminance(max(c, s)) + 0.05 / k));
        c = squeeze(c, k);
        darkest = min(darkest, c);
        lightest = max(lightest, c);
        if (!boxed_in_rgb) c = to_ycc(c);
        samples[i] = c;
        low = min(low, c);
        high = max(high, c);
        m1 += c;
        m2 += c * c;
        float d = DEPTH_FETCH(depth, p, frame.size.zw).r;
        depths[i] = d;
        farthest = min(farthest, d);
        if (d > nearest) { nearest = d; at_nearest = p; }
    }
    m1 /= 9;
    bool rims = farthest < nearest * 0.98;     // things at more than one distance
    float3 spread = sqrt(max(m2 / 9 - m1 * m1, 0));

    // Where it was a frame ago. The nearest neighbour decides, so an edge moves with the thing in front.
    float2 place = (at_nearest + 0.5) * frame.size.zw;
    float3 world = world_at(frame, place, max(nearest, 1e-7));
    float4 then = nearest > 0 ? mul(frame.to_clip_last, float4(world, 1)) : mul(frame.to_clip_last, float4(world - frame.eye.xyz, 0));
    float2 by_camera = float2(then.x, -then.y) / then.w * 0.5 + 0.5 - (place - frame.lens.zw);
    float2 moved = nearest > 0 ? TEXEL(motion, at_nearest, frame.size.zw).xy : by_camera;
    float alone = length((moved - by_camera) * out_size);
    float speed = length(moved * out_size);
    float key = TEXEL(ambient, at_nearest, frame.size.zw).a;
    float2 before = uv + moved;

    // Is it the same thing? One neighbour of the past with the right distance and key is enough.
    bool usable = mine.how.x == 0 && frame.expose.w > 0 && all(before > 0) && all(before < 1) && (nearest <= 0 || then.w > 0);
    float expected = nearest > 0 ? frame.lens.x / then.w : 0;
    // Toward the horizon the next row lies much farther away, and a small shift of the picture shows another place.
    // The smaller step on each axis is the slope of the surface itself, and not of an edge.
    float slope = min(abs(depths[1] - depths[4]), abs(depths[7] - depths[4])) + min(abs(depths[3] - depths[4]), abs(depths[5] - depths[4]));
    float slack = (alone > 0.1 ? 0.15 : 0.04) * expected + min(slope * 2, 0.5 * expected) + 1e-5;
    float lock = 0, zone = 0, thin = 0, far_thin = 0, side = 1;
    bool same = false, met = false;
    if (usable) {
        float2 half_texel = 0.5 / out_size;
        float4 d0 = past.GatherRed(before - half_texel), d1 = past.GatherRed(before + half_texel);
        float4 k0 = past.GatherGreen(before - half_texel), k1 = past.GatherGreen(before + half_texel);
        same = any(abs(d0 - expected) < slack && abs(k0 - key) < 0.5) || any(abs(d1 - expected) < slack && abs(k1 - key) < 0.5);
        if (mine.how.w == 0 && alone < 0.1) {
            // Is a thin thing near that this frame may have missed? The past knows its distance, and with that where it
            // was. The camera may have come closer since.
            float held_key;
            zone = zone_at(before, out_size, thin, held_key, side);
            if (zone > 0) {
                float closer = dot(frame.eye.xyz - frame.eye_last.xyz, -frame.to_view[2].xyz);
                thin = frame.lens.x / max(frame.lens.x / max(thin, 1e-7) - closer, frame.lens.x);
                before = place_before(uv, thin);
                zone = zone_at(before, out_size, far_thin, held_key, side);
            }
            // What stands before it hides it.
            if (zone > 0 && nearest < thin * 1.02 + 1e-5 && all(before > 0) && all(before < 1)) {
                speed = length((before - uv) * out_size);
                lock = lock_at(before, out_size, far_thin, 0.04 * far_thin);
                same = true;
                met = nearest >= thin * 0.98;
                if (!met && lock > 0.02) { nearest = thin; key = held_key; }
            } else {
                zone = 0;
                thin = 0;
                before = uv + moved;
            }
        }
    }

    // The new light: the samples around, each by how near it lies to the middle of this pixel.
    float4 old = usable ? history(before, out_size) : 0;
    // Each read between the pixels of the past blurs it, most halfway between two. So the farther between them it falls,
    // the fewer frames are kept. After Yang and others, "Amortized Supersampling", 2009.
    float2 between = frac(before * out_size - 0.5);
    between = 4 * between * (1 - between);
    float most = min(lerp(mine.keep.x, mine.keep.y, saturate(speed * 0.5)), 1 / (BLUR_OF_A_READ * (between.x + between.y) + 1e-4));
    float n = same ? min(old.a, most) : 0;
    // Until there is a past, a wider filter hides the steps.
    float sharp = lerp(1.1, 6, saturate(n / 8));
    float3 fresh = 0;
    float weights = 0, closest = 0;
    for (int j = 0; j < 9; j++) {
        float2 d = near + int2(j % 3 - 1, j / 3 - 1) + 0.5 - jitter - q;
        float w = exp(-dot(d, d) * sharp);
        fresh += samples[j] * w;
        weights += w;
        // Only a sample that falls into this pixel of the finished picture says something new about it.
        float2 e = d * out_size * frame.size.zw;
        closest = max(closest, exp(-dot(e, e) * 1.2));
    }
    fresh /= weights;

    // A thin thing: no square of four that holds the middle has one depth, and none has one brightness. It locks
    // its past for a while, because the next frames may miss it. The edge of a shadow is thin in brightness
    // alone and gets no lock, and neither does what moves by itself. So neither leaves a trail.
    float mid = samples[4].x;
    float4 apart = float4(abs(samples[1].x - mid), abs(samples[3].x - mid), abs(samples[5].x - mid), abs(samples[7].x - mid));
    float4 corner = float4(abs(samples[0].x - mid), abs(samples[2].x - mid), abs(samples[6].x - mid), abs(samples[8].x - mid));
    float step = max(0.04, (high.x - low.x) * 0.35);
    bool ridge = max(corner.x, max(apart.x, apart.y)) > step && max(corner.y, max(apart.x, apart.z)) > step
        && max(corner.z, max(apart.w, apart.y)) > step && max(corner.w, max(apart.w, apart.z)) > step;
    bool4 near_in = bool4(depths[1] < depths[4] * 0.98, depths[3] < depths[4] * 0.98, depths[5] < depths[4] * 0.98, depths[7] < depths[4] * 0.98);
    bool4 near_out = bool4(depths[0] < depths[4] * 0.98, depths[2] < depths[4] * 0.98, depths[6] < depths[4] * 0.98, depths[8] < depths[4] * 0.98);
    ridge = ridge && (near_in.x || near_in.y || near_out.x) && (near_in.x || near_in.z || near_out.y)
        && (near_in.w || near_in.y || near_out.z) && (near_in.w || near_in.z || near_out.w);
    // Three in a row on one side belong to something thick, and this is only its tip, such as the rim of a leaf.
    ridge = ridge && (near_in.x || near_out.x || near_out.y) && (near_in.w || near_out.z || near_out.w)
        && (near_in.y || near_out.x || near_out.z) && (near_in.z || near_out.y || near_out.w);
    float2 off = near + 0.5 - jitter - q;
    bool hit = all(abs(off * out_size * frame.size.zw) < 0.75);
    lock = max(lock - 1 / mine.keep.w, 0);
    if (ridge && hit && alone < 0.1 && mine.how.w == 0) {
        lock = 1;
        thin = nearest;
        side = mid < m1.x ? -1 : 1;
    }
    // Where the thing fills all nine, this frame has missed nothing.
    float kept = zone > 0 && farthest < thin * 0.98 ? 1 : 0;
    if (lock > 0.25) zone = ZONES;

    float3 result = fresh;
    if (n > 0) {
        float3 was = squeeze(old.rgb * frame.expose.x / frame.expose.y, k);
        if (!boxed_in_rgb) was = to_ycc(was);
        float3 a = max(low, m1 - spread * mine.keep.z), b = min(high, m1 + spread * mine.keep.z);
        float3 fit = into_box(was, (a + b) * 0.5, (b - a) * 0.5);
        // Where this frame has met the thin thing, its own colour is among the neighbours and is a limit too. So are they
        // where they hold dark and light at once, as leaves with gaps of sky do: what lies beyond both is the filter's.
        // A wall of light and dark tiles holds both at one distance, and a wire before it would get gaps from this limit.
        // And the filter adds nothing where the past was read right at its pixels, as it is at rest.
        met = met || (rims && between.x + between.y > 0.01 && high.x - low.x > CLUTTER * high.x);
        float3 dip = was;
        if (side > 0 || met) dip = max(dip, low * (1 - DEEPEST_DIP));
        if (side < 0 || met) dip = min(dip, high * (1 + DEEPEST_DIP));
        was = boxed_in_rgb ? dip : float3(dip.x, was.yz);
        fit = lerp(fit, was, kept * (1 - reactive));
        // The corners of a box of brightness and colour hold colours that none of the neighbours comes near, such as a
        // dark green without any blue. They are cut off, but where a thin thing may have been missed.
        if (!boxed_in_rgb && (kept == 0 || met)) fit = to_ycc(clamp(from_ycc(fit), darkest * (1 - DEEPEST_DIP * kept), lightest * (1 + DEEPEST_DIP * kept)));
        n *= 1 - 0.7 * saturate(reactive * 2);
        result = lerp(fit, fresh, closest / (n + closest));
    }
    if (!boxed_in_rgb) result = from_ycc(result);
    result = unsqueeze(max(result, 0), k);
    if (any(isnan(result)) || any(isinf(result))) result = 0;
    COMPUTE_STORE(steady, id.xy, float4(min(result, 60000), n + closest));
    COMPUTE_STORE(past_now, id.xy, float4(max(nearest, 0), key, packed(lock, zone, side), thin));
}
