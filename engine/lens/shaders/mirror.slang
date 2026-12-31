#include "depth.slangh"
#include "output.slangh"
// Makes one steady picture of the rays: those of the neighbours that lie on the same surface, and those of the
// last frames.
#include "pass.slangh"
#include "color.slangh"
COMPUTE_FRAME;
COMPUTE_SAMPLED(Sampler2D, rays, 0);
COMPUTE_SAMPLED(DEPTH_MAP, depth, 1);
COMPUTE_SAMPLED(Sampler2D, surface, 2);
COMPUTE_SAMPLED(Sampler2D, motion, 3);
COMPUTE_SAMPLED(Sampler2D, last, 4);
COMPUTE_SAMPLED(Sampler2D, past, 5);        // the depth of the last frame in its first number: `steady.slang`
COMPUTE_OUTPUT_2D(float4, mirror, 0, "rgba16f");
struct Mine { float4 seen; };                // the frames in a row that have shown this place
COMPUTE_UNIFORM(Mine, mine, 1);

// Light is squeezed before the mean and let go after it, so that one very bright ray does not decide for all. The mean loses light by
// that, the more the fewer rays meet the bright thing: with the same squeeze for all, a door lost two thirds of its sheen on a rough floor.
// A smooth floor needs the most of it, because few rays meet a bulb there and each is a spark. A rough one spreads its rays so far that
// neighbours meet the same, so only light far beyond white is squeezed. `lens_check.main -- sparks` has the numbers.
float squeeze_of(float roughness) { return lerp(0.25, 1.0 / 16, saturate((roughness - 0.15) * 5)); }

static const int2 AROUND[9] = { int2(0, 0), int2(1, 0), int2(-1, 1), int2(0, -1), int2(-2, 0), int2(1, 2), int2(2, -1), int2(-1, -2), int2(-2, 2) };

[shader("compute")]
[numthreads(8, 8, 1)]
void mirror_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size;
    mirror.GetDimensions(size.x, size.y);
    if (any(id.xy >= uint2(size))) return;
    int2 p = min(int2(id.xy) * 2, int2(frame.size.xy) - 1);
    float d = DEPTH_FETCH(depth, p, frame.size.zw).r;
    float4 s = TEXEL(surface, p, frame.size.zw);
    COMPUTE_STORE(mirror, id.xy, 0);
    if (d <= 0 || s.z > 0.8) return;
    float3 n = unfold(s.xy);
    // A smooth mirror needs no neighbours, and would only lose its edges to them.
    float wide = saturate((s.z - 0.07) * 7) * 2;
    float squeeze = squeeze_of(s.z);
    float4 sum = 0, low = 1e9, high = -1e9;
    float weights = 0;
    for (int i = 0; i < 9; i++) {
        int2 q = clamp(int2(id.xy) + int2(round(AROUND[i] * wide)), 0, int2(size) - 1);
        int2 full = min(q * 2, int2(frame.size.xy) - 1);
        float4 r = TEXEL(rays, q, 1 / size);
        r.rgb /= 1 + luminance(r.rgb) * squeeze;
        float qd = DEPTH_FETCH(depth, full, frame.size.zw).r;
        float4 qs = TEXEL(surface, full, frame.size.zw);
        float w = wide * exp(-abs(qd - d) / d * 40) * pow(saturate(dot(unfold(qs.xy), n)), 32) * exp(-abs(qs.z - s.z) * 20);
        w = i == 0 ? 1 : w;
        sum += r * w;
        weights += w;
        low = min(low, r);
        high = max(high, r);
    }
    float4 now = sum / weights;
    // The frame before the first one with rays had none, and after a cut the first rays count in full.
    if (mine.seen.x > 1) {
        float2 then = (id.xy + 0.5) / size + TEXEL(motion, p, frame.size.zw).xy;
        if (all(then > 0) && all(then < 1)) {
            float4 was = last.SampleLevel(then, 0);
            was.rgb *= frame.expose.x / frame.expose.y;
            was.rgb /= 1 + luminance(was.rgb) * squeeze;
            // The past must fit to what the rays around find now, or things that move would leave trails. On a rough floor most frames have
            // no ray among the nearest that meets a door, and its sheen would be cut off again and again. So before that a rough surface
            // asks more rays, farther out on it: while the door is bright one of them sees it, and when it goes dark none does. That holds
            // only where the depth of the last frame says that this is the same place.
            float4 room = (high - low) * 0.5 + 0.01;
            if (s.z > 0.25 && (any(was < low - room) || any(was > high + room))) {
                float4 before = mul(frame.to_clip_last, float4(world_at(frame, (p + 0.5) * frame.size.zw, d), 1));
                float expected = frame.lens.x / max(before.w, frame.lens.x);
                bool same = abs(past.SampleLevel(then, 0).r - expected) < 0.03 * expected;
                float turn = frame.expose.z * 0.7;
                for (int k = 0; k < 16 && same; k++) {
                    float a = k * 2.39996 + turn, far = 2.5 + k * 0.8;
                    int2 q = clamp(int2(id.xy) + int2(round(float2(cos(a), sin(a)) * far)), 0, int2(size) - 1);
                    float4 qs = TEXEL(surface, min(q * 2, int2(frame.size.xy) - 1), frame.size.zw);
                    if (dot(unfold(qs.xy), n) < 0.95 || abs(qs.z - s.z) > 0.1) continue;
                    float4 r = TEXEL(rays, q, 1 / size);
                    r.rgb /= 1 + luminance(r.rgb) * squeeze;
                    low = min(low, r);
                    high = max(high, r);
                }
                room = (high - low) * 0.5 + 0.01;
            }
            was = clamp(was, low - room, high + room);
            now = lerp(was, now, max(0.08, 1 / mine.seen.x));
        }
    }
    now.rgb /= max(1 - luminance(now.rgb) * squeeze, 0.001);
    COMPUTE_STORE(mirror, id.xy, now);
}
