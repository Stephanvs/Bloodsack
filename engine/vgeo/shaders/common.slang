// What the passes of this package share: the uniform blocks, the counters, how a cluster is read, and
// the tests of `engine/clusters/view.blood`. `layout.blood` writes the same layouts.
//
// It ends in `.slang` and not in `.slangh`, because `tools/shaders` only looks for changes there.

// A plain gather counts as an extended feature for slangc. The code it writes does not use one.
#pragma warning (disable: 41012)
#include "sdl.slangh"

static const uint NONE = 0xFFFFFFFF;
static const uint PAGE_WORDS = 32768;
static const uint RECORD_WORDS = 16;
static const uint NODE_WORDS = 12;
static const uint INSTANCE_ROWS = 10;
static const uint INSIDE_ROWS = 17;
static const uint MODEL_WORDS = 8;
static const float INFINITE = asfloat(0x7F800000);

// A camera in the world.
struct Eye
{
    float4 at;      // position, near
    float4 right;   // axis, slope to the side
    float4 up;      // axis, slope upward
    float4 forward; // axis, floor
    float4 shape;   // extent x and y, then the lengths of the normals of the side planes
    float4 depth;   // clip z is x * distance + y, and clip w is z * distance + w
    float4 picture; // width and height in pixels, then the jitter in pixels, right and down
    float4 reach;   // scale / threshold, then 1 when parallel
};

struct Frame
{
    Eye now;         // the camera that draws
    Eye before;      // the same in the last frame
    Eye choice;      // the camera that clusters are chosen for: `now`, unless a tool holds it still
    uint4 count;     // instances, flags, pages, root clusters of all instances
    uint4 capacity;  // visible clusters, chunks, ranges, levels of the pyramid
    uint4 levels[4]; // where each level of the pyramid starts
};

static const uint HAS_HISTORY = 1;    // the pyramid holds the last frame
static const uint OCCLUSION = 2;      // later passes will test what the last frame hid
static const uint CLEAR_REQUESTS = 4; // the CPU has read the requests
static const uint COUNT_WORK = 8;     // count what is tested, which costs time

bool has(Frame frame, uint flag) { return (frame.count.y & flag) != 0; }

// Counters. Each takes four words of `tally`: three for a dispatch, then how many there are.
static const uint LATE_LEVELS = 16;
static const uint CHUNKS = 32;
static const uint LATE_CHUNKS = 33;
static const uint ROOTS = 34;
static const uint LATE_ROOTS = 35;
static const uint DRAWS = 36;   // four draws: selected and roots, then both again for the late pass
static const uint VISIBLE = 40;
// Single words of `tally`.
static const uint OVERFLOW = 176;       // one bit per list that was too short in this half of the frame
static const uint OVERFLOW_FRAME = 177; // the same for the whole frame
static const uint PRESSURE = 178;       // a float: how much coarser than asked the clusters are
static const uint DRAWN_EARLY = 179;
static const uint COARSE_FRAMES = 180;  // frames that fell back to root clusters, since the start
static const uint WORK = 184;           // nodes, clusters, outside, turned, hidden
static const uint REQUESTS = 256;       // one word per page

// How one instance sees the camera. The rows of the `inside` buffer.
struct Inside
{
    float4 eye;     // position, floor
    float4 right;   // axis, near
    float4 up;      // axis, extent x
    float4 forward; // axis, extent y
};

struct Ball { float3 center; float radius; };

// `dot` may add in any order and fuse. These sums round like the CPU's.
float sum3(float3 a, float3 b)
{
    precise float r = a.x * b.x + a.y * b.y + a.z * b.z;
    return r;
}

// `View.fits`.
bool fits(Inside v, float reach, bool parallel, Ball s, float error)
{
    precise float far = error * reach;
    if (far <= v.eye.w) return true;
    if (parallel) return false;
    precise float3 d = s.center - v.eye.xyz;
    precise float from = far + s.radius;
    precise float square = from * from;
    return square <= sum3(d, d);
}

// How many times over the threshold an error is. Only streaming asks, so it need not be exact.
float excess(Inside v, float reach, bool parallel, Ball s, float error)
{
    float distance = parallel ? 0 : length(s.center - v.eye.xyz) - s.radius;
    return error * reach / max(distance, v.eye.w);
}

// `View.frames`.
bool frames(Inside v, Eye eye, Ball s)
{
    precise float3 d = s.center - v.eye.xyz;
    float z = sum3(d, v.forward.xyz);
    precise float front = z + s.radius;
    if (front < v.right.w) return false;
    precise float x = abs(sum3(d, v.right.xyz)) - z * eye.right.w;
    precise float y = abs(sum3(d, v.up.xyz)) - z * eye.up.w;
    precise float room_x = v.up.w + s.radius * eye.shape.z;
    precise float room_y = v.forward.w + s.radius * eye.shape.w;
    return x <= room_x && y <= room_y;
}

float3 unfold(float2 p)
{
    float z = 1 - abs(p.x) - abs(p.y);
    float t = max(-z, 0);
    return normalize(float3(p.x + (p.x >= 0 ? -t : t), p.y + (p.y >= 0 ? -t : t), z));
}

float2 fold(float3 n)
{
    float2 p = n.xy / (abs(n.x) + abs(n.y) + abs(n.z));
    if (n.z >= 0) return p;
    return float2((1 - abs(p.y)) * (p.x >= 0 ? 1 : -1), (1 - abs(p.x)) * (p.y >= 0 ? 1 : -1));
}

float3 unpack_direction(uint code, uint bits)
{
    uint mask = (1u << bits) - 1;
    return unfold(float2(code & mask, (code >> bits) & mask) / float(mask) * 2 - 1);
}

// `View.behind`.
bool behind(Inside v, bool parallel, Ball s, uint cone)
{
    uint packed = (cone >> 16) & 255;
    if (packed == 255) return false;
    float cutoff = packed / 255.0;
    float3 axis = unpack_direction(cone & 0xFFFF, 8);
    if (parallel) return sum3(v.forward.xyz, axis) >= cutoff;
    precise float3 d = s.center - v.eye.xyz;
    precise float along = sum3(d, axis) - s.radius;
    precise float square = along * along;
    precise float least = cutoff * cutoff * sum3(d, d);
    return along >= 0 && square >= least;
}

uint side_at(uint side, uint level) { return max((side + (1u << level) - 1) >> level, 1); }

float2 outline(float x, float z, float r)
{
    float t = sqrt(max(x * x + z * z - r * r, 0));
    return float2((x * t - z * r) / (z * t + x * r), (x * t + z * r) / (z * t - x * r));
}

// `DepthPyramid.hides`, for a pyramid drawn by `eye`.
bool hides(StructuredBuffer<float> pyramid, Frame frame, Inside v, Eye eye, Ball s)
{
    float3 d = s.center - v.eye.xyz;
    float z = dot(d, v.forward.xyz);
    if (eye.reach.y != 0 || z - s.radius <= v.right.w) return false;
    float2 across = outline(dot(d, v.right.xyz), z, s.radius) / eye.right.w;
    float2 along = outline(-dot(d, v.up.xyz), z, s.radius) / eye.up.w;
    float2 size = eye.picture.xy;
    float2 low = max((float2(across.x, along.x) * 0.5 + 0.5) * size + eye.picture.zw - 0.0625, 0);
    float2 high = min((float2(across.y, along.y) * 0.5 + 0.5) * size + eye.picture.zw + 0.0625, size - 1);
    if (any(high < low)) return false;
    uint span = uint(ceil(max(high.x - low.x, high.y - low.y)));
    uint level = min(span <= 1 ? 0 : firstbithigh(span - 1) + 1, frame.capacity.w - 1);
    uint row = side_at(uint(size.x), level);
    uint base = frame.levels[level / 4][level % 4];
    uint2 first = uint2(low) >> level;
    uint2 last = uint2(high) >> level;
    float far = 1;
    for (uint y = first.y; y <= last.y; y++)
        for (uint x = first.x; x <= last.x; x++) far = min(far, pyramid[base + y * row + x]);
    return v.right.w / (z - s.radius) * 1.000002 < far;
}

Inside inside_of(StructuredBuffer<float4> rows, uint instance, uint which)
{
    uint at = instance * INSIDE_ROWS + which * 4;
    Inside v;
    v.eye = rows[at];
    v.right = rows[at + 1];
    v.up = rows[at + 2];
    v.forward = rows[at + 3];
    return v;
}

// The last row of an instance: its reach, and the distance between two values of a position.
float2 reach_and_step(StructuredBuffer<float4> rows, uint instance) { return rows[instance * INSIDE_ROWS + 16].xy; }

Ball ball_at(StructuredBuffer<uint> words, uint at)
{
    Ball s;
    s.center = float3(asfloat(words[at]), asfloat(words[at + 1]), asfloat(words[at + 2]));
    s.radius = asfloat(words[at + 3]);
    return s;
}

// The three vertices of a triangle of the cluster whose words start at `at`.
uint3 corners_of(StructuredBuffer<uint> pages, uint at, uint tri)
{
    uint word = pages[at + 8 + tri];
    return uint3(word & 127, (word >> 7) & 127, (word >> 14) & 127);
}

// The position of a vertex in steps, as whole numbers. `head` is word 3 of the cluster.
float3 steps_of(StructuredBuffer<uint> pages, uint at, uint head, uint vertex)
{
    uint3 bits = uint3(head >> 16, head >> 21, head >> 26) & 31;
    uint stream = at + 8 + ((head >> 8) & 255) + (head & 255) * 2;
    uint bit = vertex * (bits.x + bits.y + bits.z);
    int3 place;
    for (uint k = 0; k < 3; k++) {
        uint first = stream + (bit >> 5);
        uint shift = bit & 31;
        // The part from the second word. A shift by 32 is not defined, so it is done in two steps.
        uint field = (pages[first] >> shift) | ((pages[first + 1] << (31 - shift)) << 1);
        place[k] = int(pages[at + k]) + int(field & ((1u << bits[k]) - 1));
        bit += bits[k];
    }
    return float3(place);
}
