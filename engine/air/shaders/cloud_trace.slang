#include "depth.slangh"
#include "output.slangh"
// Marches through the clouds for a quarter of the screen's pixels in each direction.
#include "cloud_shapes.slang"
COMPUTE_UNIFORM(AirFrame, frame, 0);
COMPUTE_SAMPLED(Sampler3D, shape, 0);
COMPUTE_SAMPLED(Sampler3D, detail, 1);
COMPUTE_SAMPLED(Sampler3D, weather, 2);
COMPUTE_SAMPLED(DEPTH_MAP, depths, 3);
COMPUTE_SAMPLED(Sampler2D, through, 4);
COMPUTE_SAMPLED(Sampler2D, again, 5);
COMPUTE_SAMPLED(Sampler3D, haze, 6);
COMPUTE_SAMPLED(Sampler3D, haze_through, 7);
COMPUTE_SAMPLED(Sampler2D, shade, 8);
COMPUTE_WRITE(WRITE_ONLY_2D(float4, "rgba16f"), light, 0);
COMPUTE_WRITE(WRITE_ONLY_2D(float, "r32f"), far, 1);

// So many short steps make a long one.
static const uint SHORT = 5;

// The part of a ray that is in the layer of clouds.
float2 in_layer(float3 eye, float3 dir)
{
    float low = frame.cloud.x, top = low + frame.cloud.y, h = frame.eye.w;
    float2 a = crossings(frame, eye, dir, low), b = crossings(frame, eye, dir, top);
    if (h < low) return ground_hit(frame, eye, dir) > 0 ? 0 : float2(a.y, b.y);
    if (b.x > b.y || b.y <= 0) return 0;
    float end = a.x <= a.y && a.x > 0 ? a.x : b.y;
    return float2(h > top ? max(b.x, 0) : 0, end);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_trace_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 size = uint2(frame.cloud_size.xy);
    if (any(id.xy >= size)) return;
    // Which of the four kept pixels this one stands for goes around.
    uint n = uint(frame.depth.w) & 3;
    float2 turn = float2(n == 1 || n == 2 ? 1 : 0, n == 1 || n == 3 ? 1 : 0);
    float2 uv = (id.xy * 2 + turn + 0.5) / frame.cloud_size.zw;
    float longer;
    float3 dir = ray_through(frame, uv, longer);
    float3 eye = frame.eye.xyz;
    float2 range = in_layer(eye, dir);
    // The furthest thing around decides. A pixel beside a ridge needs the cloud behind the ridge, so a
    // cloud goes on behind things, and `compose` leaves it out where they are in front of it.
    float behind = 0;
    for (int k = 0; k < 5; k++)
    {
        float2 off = float2(k == 1 ? -1 : k == 2 ? 1 : 0, k == 3 ? -1 : k == 4 ? 1 : 0) * 1.5;
        float raw = DEPTH_LEVEL(depths, uv + off / frame.cloud_size.xy, 0).r;
        behind = max(behind, raw == frame.depth.z ? 1e9 : linear_depth(frame, raw) * longer);
    }
    if (behind <= range.x) range.y = 0;
    else range.y = min(range.y, behind);
    COMPUTE_STORE(light, id.xy, float4(0, 0, 0, 1));
    COMPUTE_STORE(far, id.xy, 1000);
    if (range.y <= range.x) return;

    float3 way = frame.sun_way();
    float c = dot(dir, way);
    float3 outside = frame.main.w > 0 ? frame.sun_light.rgb : frame.moon_light.rgb;
    float3 from_up = frame.cloud_top.rgb, from_down = ambient_on(frame, float3(0, -1, 0)) * 0.5 + frame.cloud_low.rgb;
    // Light that bounced more often is weaker, reaches deeper and has less of a direction (Wrenninge,
    // Kulla and Lundqvist, 2013). Each row is one more bounce.
    static const uint BOUNCES = 4;
    float phase[BOUNCES];
    float g = 1;
    for (uint k = 0; k < BOUNCES; k++)
    {
        phase[k] = lerp(hg(c, 0.8 * g), hg(c, -0.25 * g), 0.25);
        g *= 0.5;
    }

    float3 sum = 0;
    float left = 1, reach = 0, weight = 0;
    float t = range.x;
    float jitter = dither(id.xy + 0.5, floor(frame.depth.w * 0.25));
    uint steps = uint(frame.cloud_more.y * frame.cloud_top.w);
    float fine = frame.cloud_top.w, least = frame.cloud.y / 34 / fine, most = (range.y - range.x) / 14 / fine, pixel = 2 * frame.up.w / frame.cloud_size.w;
    // Long steps lead through clear air. Where one meets a cloud the ray goes back to its start and on in short ones, because
    // light gets only some tens of metres into a cloud, and all of its shape is in them.
    bool within = false;
    uint clear = 0, lit = 0;
    float3 source = 0;
    for (uint i = 0; i < steps && t < range.y && left > 0.01; i++)
    {
        float wide = min(max(least, t * 0.0065 / fine), max(most, 1));
        float step = within ? max(wide / SHORT, t * pixel) : wide;
        float at_t = t + step * jitter;
        float3 at = eye + dir * at_t;
        float high = 0;
        float thick = at_t < range.y ? cloud_at(frame, shape, detail, weather, at, true, at_t * pixel, high) : 0;
        if (thick <= 0)
        {
            t += step;
            if (within && ++clear > SHORT) within = false;
            continue;
        }
        clear = 0;
        if (!within)
        {
            within = true;
            lit = 0;
            continue;
        }
        t += step;
        // The light changes more slowly than the cloud, so every second step asks for it.
        if ((lit++ & 1) == 0)
        {
            // How much cloud is between here and the sun, in steps that grow.
            float depth = 0, s = 0, length = 25;
            for (uint k = 0; k < 7; k++)
            {
                float unused = 0;
                depth += cloud_at(frame, shape, detail, weather, at + way * (s + length * 0.5), k < 3, max(at_t * pixel, length * 0.5), unused) * length;
                s += length;
                length *= 1.8;
            }
            float h = altitude(frame, at);
            float3 sun = outside * from_space(frame, through, h, dot(up_at(frame, at, h), way), frame.planet.w).exact;
            source = 0;
            float share = 1, thin = 1;
            for (uint k = 0; k < BOUNCES; k++)
            {
                source += sun * share * phase[k] * exp(-depth * thin);
                share *= 0.6;
                thin *= 0.35;
            }
            // Light from all around gets less deep into the middle of a cloud than to its edges.
            source += lerp(from_down, from_up, saturate(high)) * (0.35 + 0.65 * exp(-depth * 0.06));
        }
        float kept = exp(-thick * step);
        sum += left * source * (1 - kept);
        reach += at_t * left * (1 - kept);
        weight += left * (1 - kept);
        left *= kept;
    }
    if (weight <= 0) return;
    reach /= weight;
    if (left < 0.01) left = 0;
    Seen h;
    if (frame.sun.w > 0) h = march_air(frame, through, again, shade, eye, dir, 0, reach, 16);
    else h = haze_to(frame, haze, haze_through, uv, reach);
    COMPUTE_STORE(light, id.xy, float4(min(h.light * (1 - left) + h.through * sum, 60000), left));
    COMPUTE_STORE(far, id.xy, reach / 1000);
}
