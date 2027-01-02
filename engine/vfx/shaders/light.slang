// The light on a place in the air. The file that includes this has `show`, `lamps` and `shadow_map`.

Lamp lamp_at(uint i)
{
    uint o = LAMP_AT + i * LAMP_WORDS;
    Lamp l;
    l.pos = asfloat(uint3(lamps[o], lamps[o + 1], lamps[o + 2]));
    l.range = asfloat(lamps[o + 3]);
    l.color = asfloat(uint3(lamps[o + 4], lamps[o + 5], lamps[o + 6]));
    l.power = asfloat(lamps[o + 7]);
    l.way = asfloat(uint3(lamps[o + 8], lamps[o + 9], lamps[o + 10]));
    l.outer = asfloat(lamps[o + 11]);
    l.kind = lamps[o + 12];
    l.shadow = lamps[o + 13];
    l.inner = asfloat(lamps[o + 14]);
    l.flags = lamps[o + 15];
    return l;
}

// What smoke has left of the sun on its way.
static float sun_left = 1;

// How much of the sun reaches a place, from eight looks into the shadow map around it.
float sun_at(float3 p, float turned)
{
    if (show.sun.w == 0) return 1;
    float4 q = mul(show.to_shadow, float4(p, 1));
    float2 uv = float2(q.x * 0.5 + 0.5, 0.5 - q.y * 0.5);
    if (any(uv < 0) || any(uv > 1) || q.z > 1) return 1;
    float lit = 0;
    [unroll] for (uint i = 0; i < 8; i++)
    {
        float a = (float(i) + turned) * 2.39996323, r = sqrt((float(i) + 0.5) / 8.0) * show.shadow.z * show.shadow.x;
        float d = DEPTH_LEVEL(shadow_map, uv + float2(cos(a), sin(a)) * r, 0).r;
        lit += q.z - show.shadow.y <= d ? 1.0 : 0.0;
    }
    return lit / 8;
}

// All light on a place, from the six sides given by the axes `x`, `y` and `z`.
Six light_on(float3 p, float2 uv, float distance, float3 x, float3 y, float3 z, float turned)
{
    Six s;
    float3 axes[3] = { x, y, z };
    [unroll] for (uint i = 0; i < 3; i++)
    {
        s.c[i] = lerp(show.ground.rgb, show.sky.rgb, axes[i].y * 0.5 + 0.5) / 6;
        s.c[i + 3] = lerp(show.ground.rgb, show.sky.rgb, axes[i].y * -0.5 + 0.5) / 6;
    }
    if (any(show.sun_color.rgb > 0)) add_from(s, show.sun.xyz, show.sun_color.rgb * sun_at(p, turned) * sun_left, x, y, z);
    uint cell = cell_word(cell_at(uv, distance));
    uint n = min(lamps[cell], CELL - 1);
    for (uint k = 0; k < n; k++)
    {
        float3 way;
        float3 c = lamp_light(lamp_at(lamps[cell + 1 + k]), p, way);
        add_from(s, way, c, x, y, z);
    }
    return s;
}

float3 sum_of(Six s) { return s.c[0] + s.c[1] + s.c[2] + s.c[3] + s.c[4] + s.c[5]; }
