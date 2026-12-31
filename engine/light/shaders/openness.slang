#include "output.slangh"
// How open each surface is, and which way its open side looks: the share of the cosine-weighted half sphere
// in which nothing stands within a radius. Jimenez, Wu, Pesce and Jarabo, "Practical Realtime Strategies for
// Accurate Indirect Occlusion", 2016: in a few slices through the view direction the highest horizon to each
// side is found in the depth picture, and the part between them is integrated exactly.
#include "common.slangh"

COMPUTE_FRAME;
struct Mine { float4 numbers; float4 across; };  // radius, slices, steps, seed; the tangents of half the view, and 1 while nothing changes
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, near, 0);
COMPUTE_SAMPLED(Sampler2D, half_surface, 1);
COMPUTE_OUTPUT_2D(float4, open, 0, "rgba16f");

float3 view_place(float2 uv, float d) { return float3((uv.x * 2 - 1) * mine.across.x, (1 - uv.y * 2) * mine.across.y, -1) * d; }

float angle_of(float c) { return acos(clamp(c, -1, 1)); }

[shader("compute")]
[numthreads(8, 8, 1)]
void openness_cs(uint3 id : SV_DispatchThreadID)
{
    float2 one = frame.size.zw * 2;
    float2 size = ceil(frame.size.xy * 0.5);
    float d = near.SampleLevel((id.xy + 0.5) / size, 0).r;
    float4 g = half_surface.SampleLevel((id.xy + 0.5) / size, 0);
    if (d > 50000) { COMPUTE_STORE(open, id.xy, float4(0, 0, 1, 1)); return; }
    // While the camera and the scene stand still, blocks of pixels take turns. An alpha of 0 says that there is nothing new.
    if (mine.across.z > 0 && ((id.x / 8 + id.y / 8 + uint(mine.numbers.w)) & 1) != 0) { COMPUTE_STORE(open, id.xy, 0); return; }
    float2 uv = (float2(stands_for(id.xy, frame.size.xy)) + 0.5) * frame.size.zw - frame.lens.zw;
    float3 world_n = unfold(g.xy);
    float3 n = mul(frame.to_view, float4(world_n, 0)).xyz;
    // A little nearer to the eye, so that a flat surface does not hide itself through rounding.
    float3 p = view_place(uv, d * 0.9995);
    float3 v = normalize(-p);
    float radius = mine.numbers.x;
    // The radius in texture places.
    float2 reach = radius / (d * mine.across.xy * 2);
    uint slices = uint(mine.numbers.y), count = uint(mine.numbers.z);
    float turn = dither(float2(id.xy) + 5.588238 * frac(mine.numbers.w * 0.1) * 10);
    float start = frac(turn * 7.0 + mine.numbers.w * 0.61803399);
    float sum = 0;
    float3 way = 0;
    [loop] for (uint s = 0; s < slices; s++) {
        float a = (s + turn) * PI / slices;
        float3 dir = float3(cos(a), sin(a), 0);
        float3 side = dir - v * dot(dir, v);
        float3 axis = normalize(cross(side, v));
        side = normalize(side);
        float3 flat_n = n - axis * dot(n, axis);
        float length_n = length(flat_n);
        float turned = length_n > 1e-5 ? (dot(side, flat_n) >= 0 ? 1.0 : -1.0) * angle_of(dot(flat_n, v) / length_n) : 0;
        float2 horizon;
        [loop] for (uint k = 0; k < 2; k++) {
            float sign_ = k == 0 ? -1.0 : 1.0;
            // Nothing below the surface itself counts.
            float low = cos(turned + sign_ * PI / 2);
            float high = low;
            [loop] for (uint j = 0; j < count; j++) {
                float t = (j + start) / count;
                t = t * t + 0.002;
                float2 off = sign_ * t * reach * float2(dir.x, -dir.y);
                float far = max(abs(off.x) * size.x, abs(off.y) * size.y);
                if (far < 0.7) { off *= 0.7 / max(far, 1e-4); }
                float2 at = uv + off;
                if (any(at < 0) || any(at > 1)) break;
                float level = clamp(log2(far) - 3.5, 0, 3);
                float2 place;
                float z = near_at(frame, near, at + frame.lens.zw, uint(level), place);
                float3 to = view_place(place - frame.lens.zw, z) - p;
                float gap = length(to);
                float c = dot(to, v) / max(gap, 1e-5);
                // What lies past the radius fades out over its last fifth.
                high = max(high, lerp(low, c, saturate((radius - gap) / (radius * 0.2) + 0.5)));
            }
            horizon[k] = sign_ * angle_of(high);
        }
        float h0 = turned + max(horizon.x - turned, -PI / 2), h1 = turned + min(horizon.y - turned, PI / 2);
        float sn = sin(turned), cn = cos(turned);
        sum += length_n * 0.25 * ((cn + 2 * h0 * sn - cos(2 * h0 - turned)) + (cn + 2 * h1 * sn - cos(2 * h1 - turned)));
        float middle = (h0 + h1) * 0.5;
        way += (v * cos(middle) + side * sin(middle)) * length_n * max(h1 - h0, 0);
    }
    float3 bent = dot(way, way) > 1e-6 ? normalize(mul(transpose((float3x3)frame.to_view), normalize(way))) : world_n;
    COMPUTE_STORE(open, id.xy, float4(fold(bent), saturate(sum / slices), 1));
}
