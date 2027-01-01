// What the passes of this package share: the uniform blocks, the counters, how a cluster is read, and
// the tests of `engine/clusters/view.blood`. `layout.blood` writes the same layouts.
//
// It ends in `.slang` and not in `.slangh`, because `tools/shaders` only looks for changes there.

// A plain gather counts as an extended feature for slangc. The code it writes does not use one.
#pragma warning (disable: 41012)
#ifndef VERTEX_SAMPLED
#include "sdl.slangh"
#endif

static const uint NONE = 0xFFFFFFFF;
static const uint PAGE_WORDS = 32768;
static const uint RECORD_WORDS = 16;
static const uint NODE_WORDS = 12;
static const uint INSTANCE_ROWS = 12;
static const uint INSIDE_ROWS = 20;
static const uint MODEL_WORDS = 8;
static const float INFINITE = asfloat(0x7F800000);
static const float BLEND_STARTS[8] = { 1.0, 1.04, 1.1, 1.2, 1.3, 1.4, 1.5, 2.0 };
static const float BLEND_SHARES[8] = { 1.0, 0.96153843, 0.9090909, 0.8333333, 0.7692308, 0.71428573, 0.6666667, 0.5 };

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
    float4 reach;   // scale / threshold, 1 when parallel, where blending starts, one over that
};

struct Frame
{
    Eye now;         // the camera that draws
    Eye before;      // the same in the last frame
    Eye choice;      // the camera that clusters are chosen for: `now`, unless a tool holds it still
    uint4 count;     // instances, flags, pages, root clusters of all instances
    uint4 capacity;  // visible clusters, chunks, ranges, levels of the pyramid
    uint4 levels[4]; // where each level of the pyramid starts
    uint4 more;      // clusters in the scene, visible cut-out clusters that have room, then the first row
                     // of the joints of this frame and of the last one
    uint4 who;       // finer maps of the sun than this one, one bit for each player who looks, 0, 0
    float4 finer[3]; // of each: its middle to the right and up, half its side without a rim, and how far it goes along the light
};

static const uint HAS_HISTORY = 1;    // the pyramid holds the last frame
static const uint OCCLUSION = 2;      // later passes will test what the last frame hid
static const uint CLEAR_REQUESTS = 4; // the CPU has read the requests
static const uint COUNT_WORK = 8;     // count what is tested, which costs time
static const uint IS_MAP = 16;        // a map of the sun for the camera `choice`. `now` and `before` are both the sun's own eye

bool has(Frame frame, uint flag) { return (frame.count.y & flag) != 0; }

// Counters. Each takes four words of `tally`: three for a dispatch, then how many there are.
static const uint LATE_LEVELS = 16;
static const uint SIDE = 16; // these dispatches are 16 groups wide and as many high as they need
static const uint CHUNKS = 32;
static const uint LATE_CHUNKS = 33;
static const uint ROOTS = 34;
static const uint LATE_ROOTS = 35;
static const uint DRAWS = 36;   // four draws: selected and roots, then both again for the late pass
static const uint VISIBLE = 40;
static const uint CUT_DRAWS = 48; // the same four draws for clusters with cut-out materials
static const uint CUT_VISIBLE = 52;
// Single words of `tally`.
static const uint OVERFLOW = 176;       // one bit per list that was too short in this half of the frame
static const uint OVERFLOW_FRAME = 177; // the same for the whole frame
static const uint PRESSURE = 178;       // a float: how much coarser than asked the clusters are
static const uint DRAWN_EARLY = 179;
static const uint COARSE_FRAMES = 180;  // frames that fell back to root clusters, since the start
static const uint CUT_DRAWN_EARLY = 181;
static const uint WORK = 184;           // nodes, clusters, outside, turned, hidden
static const uint REQUESTS = 256;       // one word per page

// The words about finer clusters in `paging`: a page in the low 19 bits, and one flag.
static const uint NO_PAGE = 0x7FFFF;
static const uint IS_CUT = 0x80000;
// What is known of an instance. Its own material wins over those of the mesh.
static const uint SHOWN = 1;
static const uint ALL_SOLID = 2;
static const uint ALL_CUT = 4;
static const uint SKINNED = 8;
static const uint NEW_HERE = 16;  // it was not there in the last frame
static const uint MIRRORED = 32;  // its triangles run the other way around
static const uint HIDDEN_AT = 8;  // from this bit on, one bit for each player who does not see it

bool is_shown(Frame frame, uint flags) { return (flags & SHOWN) != 0 && ((flags >> HIDDEN_AT) & frame.who.y) == 0; }

bool is_cut(uint finer_word, uint flags) { return (flags & ALL_CUT) != 0 || ((flags & ALL_SOLID) == 0 && (finer_word & IS_CUT) != 0); }

// How one instance sees the camera. The rows of the `inside` buffer.
struct Inside
{
    float4 eye;     // position, floor
    float4 right;   // axis, near
    float4 up;      // axis, extent x
    float4 forward; // axis, extent y
};

struct Ball { float3 center; float radius; };

// Puts a ball of the mesh into the stretched space that `Inside` is in.
Ball stretched(StructuredBuffer<float4> rows, uint instance, Ball s)
{
    precise float3 center = s.center * rows[instance * INSIDE_ROWS + 18].xyz;
    s.center = center;
    return s;
}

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
//
// `s` is the ball in the mesh as it is, and `unstretch` takes the eye there.
bool behind(Inside v, bool parallel, Ball s, uint cone, float3 unstretch)
{
    uint packed = (cone >> 16) & 255;
    if (packed == 255) return false;
    float cutoff = packed / 255.0;
    float3 axis = unpack_direction(cone & 0xFFFF, 8);
    if (parallel) {
        precise float3 f = v.forward.xyz * unstretch;
        precise float toward = sum3(f, axis);
        precise float left = toward * toward;
        precise float right = cutoff * cutoff * sum3(f, f);
        return toward >= 0 && left >= right;
    }
    precise float3 eye = v.eye.xyz * unstretch;
    precise float3 d = s.center - eye;
    precise float along = sum3(d, axis) - s.radius;
    precise float square = along * along;
    precise float least = cutoff * cutoff * sum3(d, d);
    return along >= 0 && square >= least;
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

// Whether one of the finer maps shows all of this ball, also to its widest filter. Then nothing in the ball asks this map for its own
// shadow. `slack` makes the answer stricter, for those who decide about many balls at once.
bool in_finer_map(StructuredBuffer<float4> rows, Frame frame, uint instance, Ball s, float slack)
{
    Inside sun = inside_of(rows, instance, 1);
    float scale = rows[instance * INSIDE_ROWS + 16].w;
    precise float3 d = s.center - sun.eye.xyz;
    precise float3 at = float3(sum3(d, sun.right.xyz), sum3(d, sun.up.xyz), sum3(d, sun.forward.xyz)) * scale;
    precise float radius = s.radius * scale;
    for (uint k = 0; k < frame.who.x; k++) {
        float4 map = frame.finer[k];
        precise float wide = max(abs(at.x - map.x), abs(at.y - map.y)) + radius;
        precise float deep = at.z + radius;
        if (wide <= map.z * (1 - slack) && deep <= map.w - map.z * slack) return true;
    }
    return false;
}

// Whether an error is small enough for this view. In a map of the sun the camera decides, because a surface that reads its own shadow
// there has to be the same as in the picture. Elsewhere half a texel of the map is enough: where a finer map has the shadow, and where the
// camera does not look. All of these hold for a coarser group only when they hold for all finer ones in it.
bool enough(StructuredBuffer<float4> rows, Frame frame, uint instance, Inside v, float reach, Ball s, float error, float slack)
{
    if (fits(v, reach, frame.choice.reach.y != 0, s, error)) return true;
    if (!has(frame, IS_MAP)) return false;
    precise float texels = error * (frame.now.reach.x * (reach / frame.choice.reach.x));
    if (texels > rows[instance * INSIDE_ROWS + 4].w) return false;
    Ball larger = s;
    larger.radius = s.radius * (1 + slack);
    return !frames(v, frame.choice, larger) || in_finer_map(rows, frame, instance, s, slack);
}

// Whether a ball lies in the picture or in the map.
bool looked_at(StructuredBuffer<float4> rows, Frame frame, uint instance, Inside v, Ball s)
{
    if (has(frame, IS_MAP)) return frames(inside_of(rows, instance, 1), frame.before, s);
    return frames(v, frame.choice, s);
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

// Row 16 of an instance: its reach, the distance between two values of a position, its flags, its scale. Row 17 is
// the ball around it when joints bend it. Row 18 has what each axis is stretched by and the first row
// of its joints, and row 19 one over the stretch and the joints of the last frame.
uint flags_of(StructuredBuffer<float4> rows, uint instance) { return asuint(rows[instance * INSIDE_ROWS + 16].z); }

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

// An entry of the list of clusters holds its instance in the low 24 bits, and above them how far the
// cluster has blended into the coarser level.
uint instance_in(uint packed) { return packed & 0xFFFFFF; }
float blend_in(uint packed) { return (packed >> 24) / 255.0; }

// A cluster that is being read. `head` is its word 3.
struct Source { uint at; uint head; uint attributes; uint stride; uint stream; float blend; };

// `bends` is false in the shaders for scenes without joints. The compiler then leaves out all code for
// them, which these pay for even when nothing bends.
Source open_cluster(StructuredBuffer<uint> pages, uint at, float blend, bool bends)
{
    Source s;
    s.at = at;
    s.head = pages[at + 3];
    bool blends = (s.head >> 31) != 0;
    uint own = s.head & 255;
    s.attributes = at + 8 + ((s.head >> 8) & 255) + (blends ? (own + 3) / 4 : 0);
    uint word = pages[at + 7];
    s.stride = bends && ((word >> 12) & 1) != 0 ? 4 : 2;
    s.stream = s.attributes + (own + (blends ? word >> 24 : 0)) * s.stride;
    s.blend = blends ? blend : 0;
    return s;
}

// The vertex or the extra place that a vertex becomes in the coarser level.
uint end_of(StructuredBuffer<uint> pages, Source s, uint vertex)
{
    return (pages[s.at + 8 + ((s.head >> 8) & 255) + vertex / 4] >> ((vertex % 4) * 8)) & 255;
}

// The position of a vertex in steps, before it blends. These are whole numbers.
float3 own_steps(StructuredBuffer<uint> pages, Source s, uint vertex)
{
    uint3 bits = uint3(s.head >> 16, s.head >> 21, s.head >> 26) & 31;
    uint stream = s.stream;
    uint at = s.at;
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

float3 turned(StructuredBuffer<float4> joints, uint row, float3 d)
{
    return float3(dot(joints[row].xyz, d), dot(joints[row + 1].xyz, d), dot(joints[row + 2].xyz, d));
}

// Three rows come before the joints of an instance. The first has the stretch of its pose.
uint joint_row(uint rows, uint joint) { return rows + 3 + joint * 3; }

// `own_steps`, moved by the joints when the cluster bends.
float3 bent_steps(StructuredBuffer<uint> pages, StructuredBuffer<float4> joints, Source s, uint vertex, uint rows, float step)
{
    float3 p = own_steps(pages, s, vertex);
    if (s.stride == 2) return p;
    uint names = pages[s.attributes + vertex * 4 + 2];
    uint weights = pages[s.attributes + vertex * 4 + 3];
    p *= step;
    float3 to = 0;
    for (uint k = 0; k < 4; k++) {
        uint w = (weights >> (k * 8)) & 255;
        if (w == 0) continue;
        uint row = joint_row(rows, (names >> (k * 8)) & 255);
        to += (turned(joints, row, p) + float3(joints[row].w, joints[row + 1].w, joints[row + 2].w)) * (w / 255.0);
    }
    return to / step;
}

// The normal of a vertex, before it blends.
float3 normal_at(StructuredBuffer<uint> pages, StructuredBuffer<float4> joints, Source s, uint vertex, uint rows)
{
    float3 n = unpack_direction(pages[s.attributes + vertex * s.stride], 16);
    if (s.stride == 2) return n;
    uint names = pages[s.attributes + vertex * 4 + 2];
    uint weights = pages[s.attributes + vertex * 4 + 3];
    float3 to = 0;
    for (uint k = 0; k < 4; k++) {
        uint w = (weights >> (k * 8)) & 255;
        if (w != 0) to += turned(joints, joint_row(rows, (names >> (k * 8)) & 255), n) * (w / 255.0);
    }
    return normalize(to);
}

// A box that grows around balls, and the ball around it: `Hull` in `engine/clusters/skin.blood`.
struct Hull { float3 lo; float3 hi; };

Hull no_hull()
{
    Hull h;
    h.lo = 1.0e30;
    h.hi = -1.0e30;
    return h;
}

void grow(inout Hull h, StructuredBuffer<float4> joints, uint row, Ball rest, float stretch)
{
    precise float radius = rest.radius * stretch;
    precise float3 at = float3(sum3(joints[row].xyz, rest.center), sum3(joints[row + 1].xyz, rest.center), sum3(joints[row + 2].xyz, rest.center));
    precise float3 to = at + float3(joints[row].w, joints[row + 1].w, joints[row + 2].w);
    precise float3 low = to - radius;
    precise float3 high = to + radius;
    h.lo = min(h.lo, low);
    h.hi = max(h.hi, high);
}

Ball ball_of(Hull h)
{
    precise float3 half_ = (h.hi - h.lo) * 0.5;
    precise float flat = max(half_.x, half_.y) + 0.41421357 * min(half_.x, half_.y);
    precise float all = max(flat, half_.z) + 0.41421357 * min(flat, half_.z);
    precise float3 center = (h.lo + h.hi) * 0.5;
    precise float radius = all * 1.00001;
    Ball s;
    s.center = center;
    s.radius = radius;
    return s;
}

// `limb_ball`.
Ball limb_ball(StructuredBuffer<float4> joints, uint rows, uint2 limbs, Ball rest, Ball whole)
{
    if (limbs.x == NONE) return whole;
    float stretch = joints[rows].x;
    Hull h = no_hull();
    for (uint k = 0; k < 8; k++) {
        uint j = (limbs[k / 4] >> ((k % 4) * 8)) & 255;
        if (j != 255) grow(h, joints, joint_row(rows, j), rest, stretch);
    }
    return ball_of(h);
}

// The position of a vertex in steps. All clusters that share a vertex blend it alike, or not at all,
// so no crack opens.
//
// `rows` is where the joints of the instance start, and `step` is the size of a step. Joints first take
// both ends of a blend to where the pose puts them, so the coarser level fits in every pose.
float3 steps_of(StructuredBuffer<uint> pages, StructuredBuffer<float4> joints, Source s, uint vertex, uint rows, float step)
{
    float3 here = bent_steps(pages, joints, s, vertex, rows, step);
    if (s.blend == 0) return here;
    uint end = end_of(pages, s, vertex);
    if (end == vertex) return here; // it stays in the coarser level
    float3 there = bent_steps(pages, joints, s, end, rows, step);
    if (s.blend == 1) return there; // a collapsed corner is exactly its coarser endpoint
    return here + (there - here) * s.blend;
}

// The texture coordinate of a vertex, blended like its position.
float2 uv_at(StructuredBuffer<uint> pages, Source s, uint vertex)
{
    uint word = pages[s.at + 7];
    float step = asfloat((((word >> 16) & 255) - 1) << 23);
    uint packed = pages[s.attributes + vertex * s.stride + 1];
    float2 steps = float2(packed & 0xFFFF, packed >> 16);
    if (s.blend > 0) {
        uint far = pages[s.attributes + end_of(pages, s, vertex) * s.stride + 1];
        steps = lerp(steps, float2(far & 0xFFFF, far >> 16), s.blend);
    }
    return (float2(int2(pages[s.at + 4], pages[s.at + 5])) + steps) * step;
}

// The material of a triangle: the instance's own one, or that of the mesh.
uint material_of(StructuredBuffer<float4> instances, StructuredBuffer<uint> models, StructuredBuffer<uint> pages, uint at, uint instance, uint tri)
{
    uint4 who = asuint(instances[instance * INSTANCE_ROWS + 7]);
    return who.y != NONE ? who.y : models[who.x * MODEL_WORDS + 3] + (pages[at + 8 + tri] >> 21);
}

Ball whole_ball(StructuredBuffer<float4> rows, uint instance)
{
    float4 r = rows[instance * INSIDE_ROWS + 17];
    Ball s;
    s.center = r.xyz;
    s.radius = r.w;
    return s;
}

float pose_stretch(StructuredBuffer<float4> joints, StructuredBuffer<float4> rows, uint instance) { return joints[asuint(rows[instance * INSIDE_ROWS + 18].w)].x; }
