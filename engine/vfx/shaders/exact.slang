// Arithmetic that gives the bits the CPU gives on native backends.
//
// Additions and multiplications of f32 round the same way everywhere, as long as the compiler does
// not fuse the two. `precise` forbids that. Division and square root may be off by a unit or two in
// the last place, and by a different one on every card. Here a card's own answer is only a guess,
// and the remainder in whole numbers corrects it. The remainder is small, so 32 bits that wrap
// around hold it.
//
// Every intermediate result needs `precise`, so expressions are cut into named steps, in the order
// in which `engine/fx` computes them.
// WGSL cannot promise that rounding. Its visual particles retain integer budgets and identities,
// but need not have the same float bits as CPU or native particles.

#ifdef SACK_WGSL
#define VFX_PRECISE
#else
#define VFX_PRECISE precise
#endif

static const uint NONE = 0xffffffffu;
static const float STEP = 0.016666667;

float divided(float a, float b)
{
    uint ia = asuint(a), ib = asuint(b);
    uint sign = (ia ^ ib) & 0x80000000u;
    ia &= 0x7fffffffu;
    ib &= 0x7fffffffu;
    if (ia < 0x00800000u) return asfloat(sign);
    uint ma = (ia & 0x7fffffu) | 0x800000u, mb = (ib & 0x7fffffu) | 0x800000u;
    int e = int(ia >> 23) - int(ib >> 23) + 127;
    uint shift = 23;
    if (ma < mb) { e -= 1; shift = 24; }
    float guess = float(ma) / float(mb);
    uint q = uint(guess * (shift == 23 ? 8388608.0 : 16777216.0));
    int r = int((ma << shift) - q * mb);
    [unroll] for (int i = 0; i < 3; i++)
    {
        if (r < 0) { q -= 1; r += int(mb); }
        else if (r >= int(mb)) { q += 1; r -= int(mb); }
    }
    uint twice = uint(r) * 2;
    if (twice > mb || (twice == mb && (q & 1) != 0)) q += 1;
    if (e <= 0) return asfloat(sign);
    return asfloat(sign | ((uint(e) << 23) + (q - 0x800000u)));
}

float root(float x)
{
    uint ix = asuint(x);
    if (ix < 0x00800000u || ix >= 0x7f800000u) return 0;
    int e = int(ix >> 23) - 127;
    uint m = (ix & 0x7fffffu) | 0x800000u;
    float f = asfloat((ix & 0x7fffffu) | 0x3f800000u);
    uint shift = 23;
    if ((e & 1) != 0) { shift = 24; e -= 1; f *= 2; }
    uint r = uint(sqrt(f) * 8388608.0);
    int d = int((m << shift) - r * r);
    [unroll] for (int i = 0; i < 3; i++)
    {
        if (d < 0) { r -= 1; d += int(2 * r + 1); }
        else if (d > int(2 * r)) { d -= int(2 * r + 1); r += 1; }
    }
    if (d > int(r)) r += 1;
    return asfloat((uint((e >> 1) + 127) << 23) + (r - 0x800000u));
}

float dot_of(float3 a, float3 b)
{
    VFX_PRECISE float x = a.x * b.x;
    VFX_PRECISE float y = a.y * b.y;
    VFX_PRECISE float z = a.z * b.z;
    VFX_PRECISE float s = x + y;
    VFX_PRECISE float t = s + z;
    return t;
}

float3 cross_of(float3 a, float3 b)
{
    VFX_PRECISE float3 l = a.yzx * b.zxy;
    VFX_PRECISE float3 r = a.zxy * b.yzx;
    VFX_PRECISE float3 d = l - r;
    return d;
}

float3 scaled(float3 v, float s) { VFX_PRECISE float3 r = v * s; return r; }
float3 plus(float3 a, float3 b) { VFX_PRECISE float3 r = a + b; return r; }
float3 minus(float3 a, float3 b) { VFX_PRECISE float3 r = a - b; return r; }
float pick(float2 range, float x)
{
    VFX_PRECISE float d = range.y - range.x;
    VFX_PRECISE float e = d * x;
    VFX_PRECISE float r = range.x + e;
    return r;
}

// `v`, turned by the unit quaternion `q`.
float3 spun(float4 q, float3 v)
{
    float3 t = scaled(cross_of(q.xyz, v), 2.0);
    return plus(plus(v, scaled(t, q.w)), cross_of(q.xyz, t));
}

float3 unit_of(float3 v)
{
    float square = dot_of(v, v);
    if (square < 1e-30) return 0;
    return scaled(v, divided(1.0, root(square)));
}

// The shortest turn from +Y to the unit vector `n`.
float4 up_to(float3 n)
{
    VFX_PRECISE float w = 1.0 + n.y;
    if (w < 0.000001) return float4(1, 0, 0, 0);
    VFX_PRECISE float a = n.z * n.z;
    VFX_PRECISE float b = n.x * n.x;
    VFX_PRECISE float c = w * w;
    VFX_PRECISE float s = a + b;
    VFX_PRECISE float t = s + c;
    float k = divided(1.0, root(t));
    VFX_PRECISE float4 q = float4(n.z * k, 0.0, 0.0 - n.x * k, w * k);
    return q;
}

float4 quat_mul(float4 a, float4 b)
{
    VFX_PRECISE float x0 = a.w * b.x, x1 = a.x * b.w, x2 = a.y * b.z, x3 = a.z * b.y;
    VFX_PRECISE float y0 = a.w * b.y, y1 = a.x * b.z, y2 = a.y * b.w, y3 = a.z * b.x;
    VFX_PRECISE float z0 = a.w * b.z, z1 = a.x * b.y, z2 = a.y * b.x, z3 = a.z * b.w;
    VFX_PRECISE float w0 = a.w * b.w, w1 = a.x * b.x, w2 = a.y * b.y, w3 = a.z * b.z;
    VFX_PRECISE float x = ((x0 + x1) + x2) - x3;
    VFX_PRECISE float y = ((y0 - y1) + y2) + y3;
    VFX_PRECISE float z = ((z0 + z1) - z2) + z3;
    VFX_PRECISE float w = ((w0 - w1) - w2) - w3;
    return float4(x, y, z, w);
}

// Random numbers, as in `engine/fx/chance.blood`.
static const uint FOR_PLACE = 1, FOR_AIM = 2, FOR_START = 3, FOR_TURN = 4, FOR_TINT = 5, FOR_THINNING = 6;
static const uint FOR_CHILD = 7, FOR_COUNT = 8, FOR_DEPTH = 9, FOR_SPREAD = 10;

uint3 scramble(uint seed, uint id, uint property)
{
    uint x = seed * 1664525u + 1013904223u;
    uint y = id * 1664525u + 1013904223u;
    uint z = property * 1664525u + 1013904223u;
    x += y * z;
    y += z * x;
    z += x * y;
    x ^= x >> 16;
    y ^= y >> 16;
    z ^= z >> 16;
    x += y * z;
    y += z * x;
    z += x * y;
    return uint3(x, y, z);
}

float unit(uint word) { return float(word >> 8) * 0.000000059604644775390625; }
float3 roll(uint seed, uint id, uint property)
{
    uint3 w = scramble(seed, id, property);
    return float3(unit(w.x), unit(w.y), unit(w.z));
}

bool stays(uint key, uint id, float keep) { return unit(scramble(key, id, FOR_THINNING).x) < keep; }

// Cosine and sine of whole turns.
float2 turn(float turns)
{
    VFX_PRECISE float t = turns - floor(turns);
    VFX_PRECISE float t4 = t * 4.0;
    VFX_PRECISE float th = t4 + 0.5;
    float quarter = floor(th);
    VFX_PRECISE float qb = quarter * 0.25;
    VFX_PRECISE float off = t - qb;
    VFX_PRECISE float a = off * 6.2831855;
    VFX_PRECISE float q = a * a;
    VFX_PRECISE float s0 = q * 0.0000027557319;
    VFX_PRECISE float s1 = -0.0001984127 + s0;
    VFX_PRECISE float s2 = q * s1;
    VFX_PRECISE float s3 = 0.008333333 + s2;
    VFX_PRECISE float s4 = q * s3;
    VFX_PRECISE float s5 = -0.16666667 + s4;
    VFX_PRECISE float s6 = q * s5;
    VFX_PRECISE float s7 = 1.0 + s6;
    VFX_PRECISE float s = a * s7;
    VFX_PRECISE float c0 = q * 0.000024801587;
    VFX_PRECISE float c1 = -0.0013888889 + c0;
    VFX_PRECISE float c2 = q * c1;
    VFX_PRECISE float c3 = 0.041666668 + c2;
    VFX_PRECISE float c4 = q * c3;
    VFX_PRECISE float c5 = -0.5 + c4;
    VFX_PRECISE float c6 = q * c5;
    VFX_PRECISE float c = 1.0 + c6;
    uint n = uint(quarter) & 3;
    if (n == 0) return float2(c, s);
    if (n == 1) return float2(-s, c);
    if (n == 2) return float2(-c, -s);
    return float2(s, -c);
}

float golden(uint k) { return unit(k * 0x9e3779b9u); }
