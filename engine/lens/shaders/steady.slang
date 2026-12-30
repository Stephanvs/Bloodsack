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
    float4 how;    // 0 history, 1 plain mean, 2 this frame alone; frames in the mean; 1 for a box in RGB; 1 without locks
    float4 keep;   // most frames of history at rest, in motion, the size of the box, frames a lock lives
};
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, hdr, 0);
COMPUTE_SAMPLED(Sampler2D, solid, 1);       // `hdr` before anything see-through
COMPUTE_SAMPLED(Sampler2D, depth, 2);
COMPUTE_SAMPLED(Sampler2D, motion, 3);
COMPUTE_SAMPLED(Sampler2D, ambient, 4);     // the key of the thing in `a`
COMPUTE_SAMPLED(Sampler2D, last, 5);
COMPUTE_SAMPLED(Sampler2D, past, 6);
COMPUTE_READ(StructuredBuffer<float4>, meter, 7);
COMPUTE_WRITE(RWTexture2D<float4>, steady, 0);      // light, and how many samples are in it
COMPUTE_WRITE(RWTexture2D<float4>, past_now, 1);    // depth, key, the life of a lock

// The light of last frame between texels, with the sharp filter of Catmull and Rom in five reads.
// Jimenez, "Filmic SMAA", 2016.
float4 history(float2 uv, float2 size)
{
    float2 at = uv * size;
    float2 mid = floor(at - 0.5) + 0.5;
    float2 f = at - mid;
    float2 w0 = f * (-0.5 + f * (1 - 0.5 * f));
    float2 w1 = 1 + f * f * (-2.5 + 1.5 * f);
    float2 w2 = f * (0.5 + f * (2 - 1.5 * f));
    float2 w3 = f * f * (-0.5 + 0.5 * f);
    float2 w12 = w1 + w2;
    float2 p0 = (mid - 1) / size, p12 = (mid + w2 / w12) / size, p3 = (mid + 2) / size;
    float4 c = last.SampleLevel(float2(p12.x, p12.y), 0) * w12.x * w12.y;
    c += last.SampleLevel(float2(p12.x, p0.y), 0) * w12.x * w0.y;
    c += last.SampleLevel(float2(p0.x, p12.y), 0) * w0.x * w12.y;
    c += last.SampleLevel(float2(p3.x, p12.y), 0) * w3.x * w12.y;
    c += last.SampleLevel(float2(p12.x, p3.y), 0) * w12.x * w3.y;
    float all = w12.x * w12.y + w12.x * w0.y + w0.x * w12.y + w3.x * w12.y + w12.x * w3.y;
    return max(c / all, 0);
}

// Moves `c` toward the middle of a box until it is inside.
float3 into_box(float3 c, float3 middle, float3 reach)
{
    float3 d = c - middle;
    float3 a = abs(d) / max(reach, 1e-5);
    float most = max(a.x, max(a.y, a.z));
    return most > 1 ? middle + d / most : c;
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
        // The truth: every sample counts the same, and nothing is dropped.
        float3 c = TEXEL(hdr, near, frame.size.zw).rgb;
        float n = mine.how.y;
        if (n > 0) c = lerp(TEXEL(last, id.xy, 1 / out_size).rgb, c, 1 / (n + 1));
        steady[id.xy] = float4(c, n + 1);
        past_now[id.xy] = 0;
        return;
    }

    if (mine.how.x == 2) {
        steady[id.xy] = float4(TEXEL(hdr, near, frame.size.zw).rgb, 1);
        past_now[id.xy] = 0;
        return;
    }

    // The neighbours: the new light, the box that light of the past must fit into, and the nearest surface.
    float3 samples[9];
    float depths[9];
    float3 low = 1e9, high = -1e9, m1 = 0, m2 = 0;
    float nearest = -1;
    int2 at_nearest = near;
    float reactive = 0;
    for (int i = 0; i < 9; i++) {
        int2 p = clamp(near + int2(i % 3 - 1, i / 3 - 1), 0, in_size - 1);
        float3 c = TEXEL(hdr, p, frame.size.zw).rgb;
        float3 s = TEXEL(solid, p, frame.size.zw).rgb;
        reactive = max(reactive, luminance(abs(c - s)) / (luminance(max(c, s)) + 0.05 / k));
        c = squeeze(c, k);
        if (!boxed_in_rgb) c = to_ycc(c);
        samples[i] = c;
        low = min(low, c);
        high = max(high, c);
        m1 += c;
        m2 += c * c;
        float d = TEXEL(depth, p, frame.size.zw).r;
        depths[i] = d;
        if (d > nearest) { nearest = d; at_nearest = p; }
    }
    m1 /= 9;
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
    float slack = (alone > 0.1 ? 0.15 : 0.04) * expected + 1e-5;
    float lock = 0;
    bool same = false;
    if (usable) {
        float2 half_texel = 0.5 / out_size;
        float4 d0 = past.GatherRed(before - half_texel), d1 = past.GatherRed(before + half_texel);
        float4 k0 = past.GatherGreen(before - half_texel), k1 = past.GatherGreen(before + half_texel);
        same = any(abs(d0 - expected) < slack && abs(k0 - key) < 0.5) || any(abs(d1 - expected) < slack && abs(k1 - key) < 0.5);
        if (mine.how.w == 0 && alone < 0.1) {
            // A thin thing that this frame has missed. The past knows its distance, and with that where it is now.
            float4 l0 = past.GatherBlue(before - half_texel), l1 = past.GatherBlue(before + half_texel);
            float far0 = 0;
            for (int g = 0; g < 4; g++) {
                if (l0[g] > 0.02) far0 = max(far0, d0[g]);
                if (l1[g] > 0.02) far0 = max(far0, d1[g]);
            }
            if (far0 > nearest * 1.02 + 1e-5) {
                float4 back = mul(frame.to_clip_last, float4(world_at(frame, uv + frame.lens.zw, far0), 1));
                float2 there = float2(back.x, -back.y) / back.w * 0.5 + 0.5;
                float4 held = past.SampleLevel(there, 0);
                if (held.b > 0.02 && abs(held.r - far0) < 0.04 * far0) {
                    before = there;
                    speed = length((there - uv) * out_size);
                    nearest = far0;
                    key = held.g;
                    lock = held.b;
                    same = true;
                }
            } else if (nearest > 0) {
                float4 held = past.SampleLevel(before, 0);
                if (abs(held.r - expected) < slack) lock = held.b;
            }
        }
    }

    // The new light: the samples around, each by how near it lies to the middle of this pixel.
    float4 old = usable ? history(before, out_size) : 0;
    float n = same || lock > 0.05 ? min(old.a, lerp(mine.keep.x, mine.keep.y, saturate(speed * 0.5))) : 0;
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
    float2 off = near + 0.5 - jitter - q;
    bool hit = all(abs(off * out_size * frame.size.zw) < 0.75);
    lock = max(lock - 1 / mine.keep.w, 0);
    if (ridge && hit && alone < 0.1 && mine.how.w == 0) lock = 1;

    float3 result = fresh;
    if (n > 0) {
        float3 was = squeeze(old.rgb * frame.expose.x / frame.expose.y, k);
        if (!boxed_in_rgb) was = to_ycc(was);
        float3 a = max(low, m1 - spread * mine.keep.z), b = min(high, m1 + spread * mine.keep.z);
        float3 fit = into_box(was, (a + b) * 0.5, (b - a) * 0.5);
        fit = lerp(fit, was, saturate(lock * 4) * (1 - reactive));
        n *= 1 - 0.7 * saturate(reactive * 2);
        result = lerp(fit, fresh, closest / (n + closest));
    }
    if (!boxed_in_rgb) result = from_ycc(result);
    result = unsqueeze(max(result, 0), k);
    if (any(isnan(result)) || any(isinf(result))) result = 0;
    steady[id.xy] = float4(min(result, 60000), n + closest);
    past_now[id.xy] = float4(max(nearest, 0), key, lock, 0);
}
