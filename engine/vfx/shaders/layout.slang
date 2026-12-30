// Where everything is that the simulator's passes share. `engine/vfx/simulate.blood` has the same
// numbers, and a test compares the two through what the passes do.
#include "sdl.slangh"
#include "exact.slang"

struct Setup
{
    uint order;       // First word of the order being played.
    uint marks;       // Parts of `work`: whether each particle stays, and what else happened to it,
    uint sums;        // how many stay before each,
    uint counts;      // births of each item,
    uint totals;      // births before each item,
    uint blocks;      // and what a parallel sum needs.
    uint runs;        // Parts of `state`: the rows of runs
    uint slots;       // and of beds.
    uint level;       // The level whose births are being handled.
    uint from;        // For a parallel sum: what to add up,
    uint to;          // where to put it,
    uint count_at;    // which word of `state` holds how many,
    uint mask;        // and which bits count.
    uint trail_cap;   // Trails there is room for,
    uint trail_points;// and places in each.
    uint arriving;    // Particles that arrive in this order.
};
COMPUTE_UNIFORM(Setup, u, 0);

struct Particle
{
    float3 pos; float age;
    float3 vel; float life;
    uint id; uint slot; uint trail; uint note;
    float3 was; uint spare;
};

// What a child emitter needs to know about a hit or a birth.
struct Event { float3 pos; float late; float3 vel; float spare0; float3 normal; float spare1; };

// Words of `state` that hold totals.
static const uint G_EXTENT = 0;      // Places in the pool, those of particles just taken out included.
static const uint G_ALIVE = 1;
static const uint G_COMING = 2;      // Births to expect.
static const uint G_FREE = 3;        // Room in the budget.
static const uint G_BORN = 4;        // Births so far in this step.
static const uint G_LEVEL_BORN = 5;  // Where those of this level start.
static const uint G_ITEMS = 6;
static const uint G_EVENTS = 7;
static const uint G_TRAILS = 8;      // Trails that nobody uses.
static const uint G_POPPED = 9;
static const uint G_REFUSED = 10;
static const uint G_PRESSED = 11;    // Times the budget had to take particles out.

// Words of a run's row in `state`.
static const uint R_WANT = 0, R_WEIGHT = 1, R_KEEP = 2, R_WHOLE = 3, R_LEN = 4, R_FLAG = 5, R_COMING = 6;
// Words of a bed's row in `state`.
static const uint S_BASE = 0, S_EXTENT = 1, S_LEN = 2, S_KEEP = 3, S_REFUSED = 4, S_BIRTHS = 5, S_BORN_AT = 6;
static const uint S_ITEM_AT = 7, S_ITEMS = 8, S_SHIFT = 9, S_JOIN = 10, S_LIMIT = 11, S_CLEAR = 12;

// Words of a bed in an order, as `engine/fx/orders.blood` lists them.
static const uint B_RUN = 0, B_ROW = 1, B_FLAT = 2, B_KEY = 3, B_FLAGS = 4, B_PARENT = 5, B_JOB = 6, B_JOBS = 7;
static const uint B_COMING = 8, B_RING = 9, B_CURLS = 10, B_STEP = 11, B_CENTER = 12, B_POINTS = 15, B_BASE = 16;
static const uint B_SPEED = 19, B_TURN = 20, B_POS = 24, B_VEL = 28, B_BEFORE = 32;

// Words of an emitter in the flat form.
static const uint E_LOOK = 0, E_SHAPE = 1, E_RAISES = 3, E_FED_ON = 5, E_FORCE = 6, E_FORCES = 7, E_IMPORTANCE = 15;
static const uint E_COUNT = 16, E_AT = 20, E_SPREAD = 23, E_UP = 24, E_AIM = 28, E_CARRY = 31, E_FORM = 32;
static const uint E_LIFE = 36, E_SPEED = 38, E_DECAY = 61, E_REACH = 62, E_RISE = 63, E_PULL = 64;
static const uint E_TRIANGLE = 68, E_TRIANGLES = 69;

static const uint FLAG_ATTACHED = 2, FLAG_EVEN = 4, FLAG_AIMED = 8, IN_PLANE = 256, MOVES = 512, NOTES = 1024, SLEEPS = 2048;
static const uint ON_BIRTH = 1, ON_DEATH = 2, ON_HIT = 4, ON_ALONG = 8;

// What `marks` says about a particle. The bits above them hold one more than the number of its hit.
static const uint STAYS = 1, DIED = 2;
