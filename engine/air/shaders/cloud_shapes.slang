// Where clouds are and how thick, for the passes that march through them. No entry point.
#include "air.slang"

// All patterns repeat after so many metres, so that the drift can begin again there: `Drift` in `frame.blood`.
static const float REPEATS = 32000;

float stretch(float x, float a, float b) { return saturate((x - a) / max(b - a, 1e-4)); }

// The extinction of cloud at a place. `fine` adds the small billows at the edges. `grain` is the size
// of a pixel there in metres, and shapes smaller than it give way to their mean.
float cloud_at(AirFrame f, Sampler3D shape, Sampler3D detail, Sampler3D weather, float3 at, bool fine, float grain, out float high)
{
    float h = altitude(f, at);
    high = (h - f.cloud.x) / f.cloud.y;
    if (high <= 0 || high >= 1) return 0;
    // Lay the map around the planet from the origin on, so distances stay right near it.
    float2 q = up_at(f, at, h).xz;
    float3 p = float3(q.x, 0, q.y) * f.planet.x * (1 + dot(q, q) / 6);
    p.y = h - f.cloud.x;
    // Where it is, whatever the wind has done. The fronts go by that, or a game that runs for hours would drift out of its own weather.
    float2 place = p.xz;
    p.xz -= f.drift.xy;
    float4 w = weather.SampleLevel(float3(p.xz / REPEATS, 0.5), 0);
    float gather = lerp(w.r, 0.5, smoothstep(2500, 14000, grain));
    // Far from the origin the weather differs, in fronts of some hundred kilometres and in belts
    // around the planet. Near it the cover is what the game asked for.
    float away = smoothstep(50000, 500000, length(place));
    if (away > 0)
    {
        float2 q = float2(place.x * 0.8 + place.y * 0.6, place.y * 0.8 - place.x * 0.6);
        float2 bend = weather.SampleLevel(float3(q.yx / 9100000 + 0.17, 0.5), 0).rg - 0.5;
        float fronts = weather.SampleLevel(float3((q + bend * 1100000) / 1300000 + 0.31, 0.5), 0).r;
        float belts = weather.SampleLevel(float3((q.yx - bend * 2500000) / 7300000 + 0.17, 0.5), 0).r;
        // A sum of three crowds around its middle, so stretch it out again.
        gather = saturate(lerp(gather, (gather * 0.2 + fronts * 0.35 + belts * 0.45 - 0.5) * 2.1 + 0.42, away));
    }
    float cover = saturate((gather - 1 + f.cloud.z * 1.25) / 0.45);
    if (cover <= 0) return 0;
    float stormy = f.cloud_more.x;
    float tall = lerp(lerp(0.3, 1, w.g) * lerp(0.45, 1, cover), 1, stormy * 0.7);
    float profile = stretch(high, 0, 0.09) * (1 - stretch(high, tall * 0.55, tall));
    // The wind leans the tops over.
    p.xz += high * 350 * float2(0.94, 0.34);
    float body = lerp(shape.SampleLevel(p * (6 / REPEATS), 0).r, 0.5, smoothstep(500, 2500, grain));
    float d = stretch(body * profile, 1 - cover * lerp(0.82, 0.97, f.cloud.z), 1);
    if (d <= 0) return 0;
    if (fine && grain < 200)
    {
        // Three sizes of billows, the smallest only where a pixel can show them.
        float three = saturate(1.6 - grain / 14);
        float small = detail.SampleLevel(p * (26 / REPEATS), 0).r * 0.5 + detail.SampleLevel(p.yzx * (86 / REPEATS) + 0.3, 0).r * 0.32
            + (three > 0 ? lerp(0.5, detail.SampleLevel(p.zxy * (308 / REPEATS) + 0.6, 0).r, three) : 0.5) * 0.18;
        // Billows rise above, and wisps hang below.
        small = stretch(small, 0.26, 0.7);
        small = lerp(0.25 + 0.75 * small, 1 - small, saturate(high * 6));
        d = stretch(d, small * 0.78 * saturate(1.1 - d) * saturate(1.5 - grain / 130), 1);
    }
    // A cloud ends within some metres: there are droplets, or there are none.
    return saturate(d * (fine ? 5.5 : 2.6)) * f.cloud.w * lerp(0.65, 1, high);
}
