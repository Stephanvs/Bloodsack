// WebGPU behind the engine's flat host boundary. See host.h and ABI.md.
#include "host.h"
#include <webgpu/wgpu.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
#include <stdatomic.h>
#ifdef _WIN32
#include <windows.h>
#else
#include <time.h>
#endif

enum { BUFFER = 1, TEXTURE, SAMPLER, SHADER, PIPELINE, COMPUTE, SURFACE, TICKET };
enum { SLOT_BITS = 16, SLOT_MASK = 0xFFFF, MAX_GENERATION = 0x7FFF };
#define COMPLETION UINT32_C(0x80000000)

typedef struct ReadSignal {
    atomic_uint refs;
    atomic_int state;
} ReadSignal;

static void release_signal(ReadSignal *signal) {
    if (signal && atomic_fetch_sub_explicit(&signal->refs, 1, memory_order_acq_rel) == 1)
        free(signal);
}
typedef struct Object {
    uint32_t kind, refs, n[16];
    WGPUBuffer b;
    WGPUTexture t;
    WGPUTextureView view;
    WGPUSampler sampler;
    WGPUShaderModule shader;
    WGPURenderPipeline render;
    WGPUComputePipeline compute;
    WGPUSurface surface;
    char *entry;
    uint64_t bindings[4];
    struct Object *vs, *fs;
    int state;
    uint32_t size, row, pitch, height;
    ReadSignal *reading;
} Object;

typedef struct Slot {
    Object *value;
    uint32_t generation, next;
} Slot;

typedef struct Card {
    WGPUInstance instance;
    WGPUAdapter adapter;
    WGPUDevice device;
    WGPUQueue queue;
    WGPULimits limits;
    Slot *slots;
    uint32_t count, room, errors, free_slot, live;
    uint32_t submitted;
    atomic_uint completed;
    uint32_t surfaces[32], surface_count;
    WGPUShaderModule blit_shader;
    WGPUSampler blit_sampler;
    WGPURenderPipeline blit_pipelines[27];
    WGPUBindGroupLayout blit_layouts[27];
    int state, lost, closed;
    char error[8192];
} Card;
static Card cards[32];
static uint32_t opened;
static WGPUStringView text(const char *s) {
    return (WGPUStringView){s, strlen(s)};
}
static void fail(Card *c, const char *s, ...) {
    va_list v;
    va_start(v, s);
    vsnprintf(c->error, sizeof c->error, s, v);
    va_end(v);
    c->errors++;
}
static Card *card(uint32_t id) {
    return id && id <= opened ? &cards[id] : NULL;
}
// Reusing a slot changes its generation. Retire a slot rather than wrap its generation.
static Object *lookup(Card *c, uint32_t id, uint32_t kind) {
    uint32_t at = id & SLOT_MASK;
    if (!c || !at || at > c->count || (id & COMPLETION))
        return NULL;
    Slot *slot = &c->slots[at];
    if (!slot->value || slot->generation != id >> SLOT_BITS || slot->value->kind != kind)
        return NULL;
    return slot->value;
}

static Object *obj(Card *c, uint32_t id, uint32_t kind) {
    Object *value = lookup(c, id, kind);
    if (!value) {
        if (c)
            fail(c, "invalid or released WebGPU object %u (kind %u)", id, kind);
        return NULL;
    }
    return value;
}
static uint32_t keep(Card *c, uint32_t kind) {
    uint32_t at = c->free_slot;
    if (!at) {
        if (c->count == SLOT_MASK) {
            fail(c, "WebGPU object slots are exhausted");
            return 0;
        }
        if (c->count + 1 >= c->room) {
            uint32_t n = c->room ? c->room * 2 : 128;
            if (n > SLOT_MASK + 1)
                n = SLOT_MASK + 1;
            void *p = realloc(c->slots, n * sizeof *c->slots);
            if (!p) {
                fail(c, "out of CPU memory");
                return 0;
            }
            c->slots = p;
            memset(c->slots + c->room, 0, (n - c->room) * sizeof *c->slots);
            c->room = n;
        }
        at = ++c->count;
        c->slots[at].generation = 1;
    } else {
        c->free_slot = c->slots[at].next;
    }
    Object *o = calloc(1, sizeof *o);
    if (!o) {
        c->slots[at].next = c->free_slot;
        c->free_slot = at;
        fail(c, "out of CPU memory");
        return 0;
    }
    o->kind = kind;
    o->refs = 1;
    c->slots[at].value = o;
    c->live++;
    return c->slots[at].generation << SLOT_BITS | at;
}
static void on_error(WGPUDevice const *d, WGPUErrorType t, WGPUStringView m, void *u, void *v) {
    Card *c = u;
    fail(c, "%.*s", (int)m.length, m.data);
}
static void on_lost(WGPUDevice const *d, WGPUDeviceLostReason r, WGPUStringView m, void *u, void *v) {
    Card *c = u;
    if (c->closed)
        return;
    c->lost = 1;
    fail(c, "device lost: %.*s", (int)m.length, m.data);
}
static void on_device(WGPURequestDeviceStatus s, WGPUDevice d, WGPUStringView m, void *u, void *v) {
    Card *c = u;
    if (c->closed) {
        if (d)
            wgpuDeviceRelease(d);
        return;
    }
    if (s == WGPURequestDeviceStatus_Success) {
        c->device = d;
        c->queue = wgpuDeviceGetQueue(d);
        wgpuDeviceGetLimits(d, &c->limits);
        c->state = 1;
    } else {
        c->state = -1;
        fail(c, "request device: %.*s", (int)m.length, m.data);
    }
}
static void on_adapter(WGPURequestAdapterStatus s, WGPUAdapter a, WGPUStringView m, void *u, void *v) {
    Card *c = u;
    if (c->closed) {
        if (a)
            wgpuAdapterRelease(a);
        return;
    }
    if (s != WGPURequestAdapterStatus_Success) {
        c->state = -1;
        fail(c, "request adapter: %.*s", (int)m.length, m.data);
        return;
    }
    c->adapter = a;
    WGPUFeatureName want[] = {WGPUFeatureName_ShaderF16,
                              WGPUFeatureName_Float32Filterable,
                              WGPUFeatureName_TextureCompressionBC,
                              WGPUFeatureName_Depth32FloatStencil8,
                              WGPUFeatureName_IndirectFirstInstance,
                              WGPUFeatureName_RG11B10UfloatRenderable};
    WGPUFeatureName has[16];
    size_t n = 0;
    for (size_t i = 0; i < sizeof want / sizeof *want; i++)
        if (wgpuAdapterHasFeature(a, want[i]))
            has[n++] = want[i];
    WGPULimits lim = {0};
    wgpuAdapterGetLimits(a, &lim);
    WGPUDeviceDescriptor d = WGPU_DEVICE_DESCRIPTOR_INIT;
    d.requiredFeatures = has;
    d.requiredFeatureCount = n;
    d.requiredLimits = &lim;
    d.uncapturedErrorCallbackInfo = (WGPUUncapturedErrorCallbackInfo){.callback = on_error, .userdata1 = c};
    d.deviceLostCallbackInfo =
        (WGPUDeviceLostCallbackInfo){.mode = WGPUCallbackMode_AllowSpontaneous, .callback = on_lost, .userdata1 = c};
    wgpuAdapterRequestDevice(a, &d,
                             (WGPURequestDeviceCallbackInfo){
                                 .mode = WGPUCallbackMode_AllowSpontaneous, .callback = on_device, .userdata1 = c});
}
// Device requests complete through callbacks, while info only polls without waiting.
uint32_t sack_wgpu_open(uint32_t flags) {
    if (opened == 31)
        return 0;
    uint32_t id = ++opened;
    Card *c = &cards[id];
    WGPUInstanceExtras ex = {.chain.sType = (WGPUSType)WGPUSType_InstanceExtras,
                             .backends = flags == 1 ? WGPUInstanceBackend_Vulkan : WGPUInstanceBackend_All};
    WGPUInstanceDescriptor d = WGPU_INSTANCE_DESCRIPTOR_INIT;
    d.nextInChain = &ex.chain;
    c->instance = wgpuCreateInstance(&d);
    WGPURequestAdapterOptions o = WGPU_REQUEST_ADAPTER_OPTIONS_INIT;
    o.powerPreference = WGPUPowerPreference_HighPerformance;
    wgpuInstanceRequestAdapter(c->instance, &o,
                               (WGPURequestAdapterCallbackInfo){
                                   .mode = WGPUCallbackMode_AllowSpontaneous, .callback = on_adapter, .userdata1 = c});
    return id;
}
int32_t sack_wgpu_info(uint32_t id, uint32_t *out, size_t count) {
    Card *c = card(id);
    if (!c)
        return -1;
    if (c->device)
        wgpuDevicePoll(c->device, 0, NULL);
    uint32_t a[] = {1,
                    c->lost,
                    c->limits.maxSamplersPerShaderStage,
                    c->limits.maxStorageTexturesPerShaderStage,
                    c->limits.maxStorageBuffersPerShaderStage,
                    c->limits.maxUniformBuffersPerShaderStage,
                    c->limits.maxColorAttachments,
                    c->limits.maxColorAttachmentBytesPerSample,
                    c->limits.minUniformBufferOffsetAlignment,
                    c->errors,
                    c->device ? (wgpuDeviceHasFeature(c->device, WGPUFeatureName_RG11B10UfloatRenderable) ? 1u : 0u) |
                                (wgpuDeviceHasFeature(c->device, WGPUFeatureName_TextureCompressionBC) ? 2u : 0u) |
                                (wgpuDeviceHasFeature(c->device, WGPUFeatureName_Depth32FloatStencil8) ? 4u : 0u) : 0u};
    if (count > sizeof a / sizeof *a)
        count = sizeof a / sizeof *a;
    if (count)
        memcpy(out, a, count * 4);
    return c->state;
}
size_t sack_wgpu_error(uint32_t id, uint8_t *out, size_t n) {
    Card *c = card(id);
    const char *s = c ? c->error : "no WebGPU device";
    size_t len = strlen(s);
    if (n > len)
        n = len;
    if (n)
        memcpy(out, s, n);
    return len;
}
// These arrays translate the engine wire enums to WebGPU values.
static WGPUTextureFormat formats[] = {WGPUTextureFormat_R8Unorm,
                                      WGPUTextureFormat_RG8Unorm,
                                      WGPUTextureFormat_RGBA8Unorm,
                                      WGPUTextureFormat_RGBA8UnormSrgb,
                                      WGPUTextureFormat_BGRA8Unorm,
                                      WGPUTextureFormat_BGRA8UnormSrgb,
                                      WGPUTextureFormat_RGB10A2Unorm,
                                      WGPUTextureFormat_R16Float,
                                      WGPUTextureFormat_RG16Float,
                                      WGPUTextureFormat_RGBA16Float,
                                      WGPUTextureFormat_R32Float,
                                      WGPUTextureFormat_RG32Float,
                                      WGPUTextureFormat_RGBA32Float,
                                      WGPUTextureFormat_RG11B10Ufloat,
                                      WGPUTextureFormat_R32Uint,
                                      WGPUTextureFormat_RG32Uint,
                                      WGPUTextureFormat_BC1RGBAUnormSrgb,
                                      WGPUTextureFormat_BC3RGBAUnormSrgb,
                                      WGPUTextureFormat_BC4RUnorm,
                                      WGPUTextureFormat_BC5RGUnorm,
                                      WGPUTextureFormat_BC6HRGBUfloat,
                                      WGPUTextureFormat_BC7RGBAUnorm,
                                      WGPUTextureFormat_BC7RGBAUnormSrgb,
                                      WGPUTextureFormat_Depth16Unorm,
                                      WGPUTextureFormat_Depth32Float,
                                      WGPUTextureFormat_Depth24PlusStencil8,
                                      WGPUTextureFormat_Depth32FloatStencil8};
static uint32_t bpp[] = {1, 2, 4, 4, 4, 4, 4, 2, 4, 8, 4, 8, 16, 4, 4, 8, 8, 16, 8, 16, 16, 16, 16, 2, 4, 4, 8};
static WGPUTextureFormat fmt(uint32_t n) {
    return n < sizeof formats / sizeof *formats ? formats[n] : WGPUTextureFormat_Undefined;
}
static uint32_t block(uint32_t n) {
    return n >= 16 && n <= 22 ? 4 : 1;
}
static float f32(uint32_t n) {
    float f;
    memcpy(&f, &n, 4);
    return f;
}
static WGPUTextureView view(Object *t, uint32_t mip, uint32_t layer, int single) {
    WGPUTextureViewDescriptor d = WGPU_TEXTURE_VIEW_DESCRIPTOR_INIT;
    d.format = fmt(t->n[2]);
    d.baseMipLevel = mip;
    d.mipLevelCount = single ? 1 : t->n[5] - mip;
    d.baseArrayLayer = layer;
    d.arrayLayerCount = single ? 1 : t->n[4];
    d.dimension = t->n[3] == 2             ? WGPUTextureViewDimension_3D
                  : single || t->n[3] == 0 ? WGPUTextureViewDimension_2D
                  : t->n[3] == 3           ? WGPUTextureViewDimension_Cube
                                           : WGPUTextureViewDimension_2DArray;
    if (d.dimension == WGPUTextureViewDimension_3D) {
        d.baseArrayLayer = 0;
        d.arrayLayerCount = 1;
    }
    return wgpuTextureCreateView(t->t, &d);
}
static void bindings(Object *s, const char *code) {
    const char *p = code;
    while ((p = strchr(p, '@'))) {
        unsigned b, g;
        if ((sscanf(p, "@binding(%u) @group(%u)", &b, &g) == 2 ||
             sscanf(p, "@group(%u) @binding(%u)", &g, &b) == 2) && b < 64 && g < 4)
            s->bindings[g] |= UINT64_C(1) << b;
        p++;
    }
}
static WGPUVertexFormat attrs[] = {WGPUVertexFormat_Float32,   WGPUVertexFormat_Float32x2, WGPUVertexFormat_Float32x3,
                                   WGPUVertexFormat_Float32x4, WGPUVertexFormat_Uint32,    WGPUVertexFormat_Uint32x2,
                                   WGPUVertexFormat_Uint32x4,  WGPUVertexFormat_Uint8x4,   WGPUVertexFormat_Unorm8x4,
                                   WGPUVertexFormat_Snorm16x2, WGPUVertexFormat_Snorm16x4, WGPUVertexFormat_Float16x2,
                                   WGPUVertexFormat_Float16x4};
static uint32_t widths[] = {4, 8, 12, 16, 4, 8, 16, 4, 4, 4, 8, 4, 8};
static WGPUBlendState blend(uint32_t n) {
    WGPUBlendState b = WGPU_BLEND_STATE_INIT;
    b.color.operation = b.alpha.operation = WGPUBlendOperation_Add;
    b.color.srcFactor = b.alpha.srcFactor = WGPUBlendFactor_One;
    b.color.dstFactor = b.alpha.dstFactor = WGPUBlendFactor_OneMinusSrcAlpha;
    if (n == 1 || n == 3)
        b.color.srcFactor = WGPUBlendFactor_SrcAlpha;
    if (n == 3) {
        b.color.dstFactor = b.alpha.dstFactor = WGPUBlendFactor_One;
        b.alpha.srcFactor = WGPUBlendFactor_Zero;
    }
    if (n == 4) {
        b.color.srcFactor = WGPUBlendFactor_Zero;
        b.color.dstFactor = WGPUBlendFactor_Src;
        b.alpha.srcFactor = WGPUBlendFactor_Zero;
        b.alpha.dstFactor = WGPUBlendFactor_One;
    }
    if (n == 5) {
        b.color.dstFactor = WGPUBlendFactor_OneMinusSrc;
        b.alpha.dstFactor = WGPUBlendFactor_OneMinusSrcAlpha;
    }
    return b;
}
uint32_t sack_wgpu_create(uint32_t id, uint32_t kind, const uint32_t *w, size_t n, const uint8_t *data, size_t bytes) {
    Card *c = card(id);
    if (!c || c->state != 1 || c->lost) {
        if (c)
            fail(c, "the WebGPU device was closed or lost");
        return 0;
    }
    if (kind < BUFFER || kind > SURFACE) {
        fail(c, "unknown WebGPU object kind %u", kind);
        return 0;
    }
    uint32_t before = c->errors, key = keep(c, kind);
    if (!key)
        return 0;
    Object *o = obj(c, key, kind);
    if (kind == BUFFER && n >= 2) {
        WGPUBufferDescriptor d = WGPU_BUFFER_DESCRIPTOR_INIT;
        d.size = (w[0] + 3ull) & ~3ull;
        d.usage = WGPUBufferUsage_CopySrc | WGPUBufferUsage_CopyDst;
        if (w[1] & 1)
            d.usage |= WGPUBufferUsage_Vertex;
        if (w[1] & 2)
            d.usage |= WGPUBufferUsage_Index;
        if (w[1] & 4)
            d.usage |= WGPUBufferUsage_Indirect;
        if (w[1] & 56)
            d.usage |= WGPUBufferUsage_Storage;
        o->b = wgpuDeviceCreateBuffer(c->device, &d);
        o->size = w[0];
    } else if (kind == TEXTURE && n >= 8 && fmt(w[2])) {
        memcpy(o->n, w, 8 * 4);
        WGPUTextureDescriptor d = WGPU_TEXTURE_DESCRIPTOR_INIT;
        d.size = (WGPUExtent3D){w[0], w[1], w[4]};
        d.format = fmt(w[2]);
        d.dimension = w[3] == 2 ? WGPUTextureDimension_3D : WGPUTextureDimension_2D;
        d.mipLevelCount = w[5];
        d.sampleCount = w[6];
        d.usage = WGPUTextureUsage_CopySrc | WGPUTextureUsage_CopyDst;
        if (w[7] & 13)
            d.usage |= WGPUTextureUsage_TextureBinding;
        if (w[7] & 2)
            d.usage |= WGPUTextureUsage_RenderAttachment;
        if (w[7] & 48)
            d.usage |= WGPUTextureUsage_StorageBinding;
        if (w[6] > 1)
            d.usage = WGPUTextureUsage_RenderAttachment;
        o->t = wgpuDeviceCreateTexture(c->device, &d);
        if (o->t)
            o->view = view(o, 0, 0, 0);
    } else if (kind == SAMPLER && n >= 4) {
        WGPUSamplerDescriptor d = WGPU_SAMPLER_DESCRIPTOR_INIT;
        d.addressModeU = d.addressModeV = d.addressModeW = w[1] ? WGPUAddressMode_Repeat : WGPUAddressMode_ClampToEdge;
        d.magFilter = d.minFilter = w[0] ? WGPUFilterMode_Linear : WGPUFilterMode_Nearest;
        d.mipmapFilter = w[0] ? WGPUMipmapFilterMode_Linear : WGPUMipmapFilterMode_Nearest;
        d.maxAnisotropy = w[2];
        d.compare = w[3] ? (WGPUCompareFunction)w[3] : WGPUCompareFunction_Undefined;
        o->sampler = wgpuDeviceCreateSampler(c->device, &d);
    } else if (kind == SHADER && n >= 8 && w[7] < bytes) {
        memcpy(o->n, w, 8 * 4);
        o->entry = calloc(w[7] + 1, 1);
        memcpy(o->entry, data, w[7]);
        char *code = calloc(bytes - w[7], 1);
        memcpy(code, data + w[7] + 1, bytes - w[7] - 1);
        bindings(o, code);
        WGPUShaderSourceWGSL s = {.chain.sType = WGPUSType_ShaderSourceWGSL, .code = text(code)};
        WGPUShaderModuleDescriptor d = WGPU_SHADER_MODULE_DESCRIPTOR_INIT;
        d.nextInChain = &s.chain;
        d.label = text(o->entry);
        o->shader = wgpuDeviceCreateShaderModule(c->device, &d);
        free(code);
    } else if (kind == COMPUTE && n >= 1) {
        Object *s = obj(c, w[0], SHADER);
        if (s) {
            o->vs = s;
            s->refs++;
            WGPUComputePipelineDescriptor d = WGPU_COMPUTE_PIPELINE_DESCRIPTOR_INIT;
            d.compute.module = s->shader;
            d.compute.entryPoint = text(s->entry);
            o->compute = wgpuDeviceCreateComputePipeline(c->device, &d);
        }
    } else if (kind == PIPELINE && n >= 14 && w[2] <= 8 && w[3] <= 8) {
        Object *vs = obj(c, w[0], SHADER), *fs = obj(c, w[1], SHADER);
        if (vs && fs) {
            o->vs = vs;
            o->fs = fs;
            vs->refs++;
            fs->refs++;
            WGPUVertexBufferLayout slots[8];
            WGPUVertexAttribute attributes[32];
            size_t at = 14, a = 0, loc = 0;
            for (unsigned i = 0; i < w[2]; i++) {
                if (at + 2 > n)
                    goto invalid;
                unsigned inst = w[at++], count = w[at++], first = a, pitch = 0;
                for (unsigned j = 0; j < count; j++) {
                    if (at >= n || a == 32 || w[at] >= 13)
                        goto invalid;
                    unsigned f = w[at++];
                    attributes[a++] =
                        (WGPUVertexAttribute){.format = attrs[f], .offset = pitch, .shaderLocation = loc++};
                    pitch += widths[f];
                }
                slots[i] =
                    (WGPUVertexBufferLayout){.arrayStride = pitch,
                                             .stepMode = inst ? WGPUVertexStepMode_Instance : WGPUVertexStepMode_Vertex,
                                             .attributeCount = count,
                                             .attributes = attributes + first};
            }
            WGPUColorTargetState targets[8];
            WGPUBlendState blends[8];
            for (unsigned i = 0; i < w[3]; i++) {
                if (at + 2 > n)
                    goto invalid;
                targets[i] = (WGPUColorTargetState)WGPU_COLOR_TARGET_STATE_INIT;
                targets[i].format = fmt(w[at++]);
                uint32_t b = w[at++];
                blends[i] = blend(b);
                targets[i].blend = b ? &blends[i] : NULL;
            }
            WGPURenderPipelineDescriptor d = WGPU_RENDER_PIPELINE_DESCRIPTOR_INIT;
            d.vertex.module = vs->shader;
            d.vertex.entryPoint = text(vs->entry);
            d.vertex.bufferCount = w[2];
            d.vertex.buffers = slots;
            WGPUFragmentState f = WGPU_FRAGMENT_STATE_INIT;
            f.module = fs->shader;
            f.entryPoint = text(fs->entry);
            f.targetCount = w[3];
            f.targets = targets;
            if (w[3])
                d.fragment = &f;
            WGPUPrimitiveTopology top[] = {WGPUPrimitiveTopology_TriangleList, WGPUPrimitiveTopology_TriangleStrip,
                                           WGPUPrimitiveTopology_LineList, WGPUPrimitiveTopology_LineStrip,
                                           WGPUPrimitiveTopology_PointList};
            if (w[7] >= 5 || w[11])
                goto invalid;
            d.primitive.topology = top[w[7]];
            d.primitive.cullMode = w[8] == 1 ? WGPUCullMode_Front : w[8] == 2 ? WGPUCullMode_Back : WGPUCullMode_None;
            d.primitive.frontFace = w[9] ? WGPUFrontFace_CW : WGPUFrontFace_CCW;
            d.multisample.count = w[10];
            WGPUDepthStencilState depth = WGPU_DEPTH_STENCIL_STATE_INIT;
            if (w[4]) {
                depth.format = fmt(w[4] - 1);
                depth.depthCompare = (WGPUCompareFunction)w[5];
                depth.depthWriteEnabled = w[6] ? WGPUOptionalBool_True : WGPUOptionalBool_False;
                depth.depthBias = (int32_t)f32(w[12]);
                depth.depthBiasSlopeScale = f32(w[13]);
                d.depthStencil = &depth;
            }
            o->render = wgpuDeviceCreateRenderPipeline(c->device, &d);
        }
    } else if (kind == SURFACE && n >= 5) {
        uint64_t connection = (uint64_t)w[0] | (uint64_t)w[1] << 32;
        uint64_t window = (uint64_t)w[2] | (uint64_t)w[3] << 32;
        uint32_t system = n >= 6 ? w[5] : 0;
        WGPUSurfaceDescriptor d = WGPU_SURFACE_DESCRIPTOR_INIT;
#ifdef _WIN32
        if (system != 0)
            goto invalid;
        WGPUSurfaceSourceWindowsHWND source = {.chain.sType = WGPUSType_SurfaceSourceWindowsHWND,
                                               .hinstance = (void *)(uintptr_t)connection,
                                               .hwnd = (void *)(uintptr_t)window};
        d.nextInChain = &source.chain;
        o->surface = wgpuInstanceCreateSurface(c->instance, &d);
#else
        if (system == 1) {
            WGPUSurfaceSourceXlibWindow source = {.chain.sType = WGPUSType_SurfaceSourceXlibWindow,
                                                  .display = (void *)(uintptr_t)connection,
                                                  .window = window};
            d.nextInChain = &source.chain;
            o->surface = wgpuInstanceCreateSurface(c->instance, &d);
        } else if (system == 2) {
            WGPUSurfaceSourceWaylandSurface source = {.chain.sType = WGPUSType_SurfaceSourceWaylandSurface,
                                                      .display = (void *)(uintptr_t)connection,
                                                      .surface = (void *)(uintptr_t)window};
            d.nextInChain = &source.chain;
            o->surface = wgpuInstanceCreateSurface(c->instance, &d);
        } else {
            goto invalid;
        }
#endif
        memcpy(o->n, w, 5 * 4);
    } else
        goto invalid;
    if (c->errors != before)
        goto failed;
    if (kind == SURFACE) {
        if (c->surface_count == 32) {
            fail(c, "this WebGPU device already has 32 surfaces");
            goto failed;
        }
        c->surfaces[c->surface_count++] = key;
    }
    return key;
invalid:
    fail(c, "unsupported or malformed WebGPU descriptor (kind %u)", kind);
failed:
    sack_wgpu_drop(id, kind, key);
    return 0;
}
static void release(Object *o) {
    if (!o || --o->refs)
        return;
    if (o->b)
        wgpuBufferRelease(o->b);
    if (o->view)
        wgpuTextureViewRelease(o->view);
    if (o->t)
        wgpuTextureRelease(o->t);
    if (o->sampler)
        wgpuSamplerRelease(o->sampler);
    if (o->shader)
        wgpuShaderModuleRelease(o->shader);
    if (o->render)
        wgpuRenderPipelineRelease(o->render);
    if (o->compute)
        wgpuComputePipelineRelease(o->compute);
    if (o->surface)
        wgpuSurfaceRelease(o->surface);
    release(o->vs);
    release(o->fs);
    release_signal(o->reading);
    free(o->entry);
    free(o);
}
void sack_wgpu_drop(uint32_t id, uint32_t kind, uint32_t key) {
    Card *c = card(id);
    if (!c)
        return;
    if (!kind) {
        c->closed = 1;
        for (uint32_t i = 1; i <= c->count; i++)
            if (c->slots[i].value)
                release(c->slots[i].value);
        free(c->slots);
        c->slots = NULL;
        c->count = c->room = c->free_slot = c->live = c->surface_count = 0;
        for (unsigned i = 0; i < 27; i++) {
            if (c->blit_layouts[i])
                wgpuBindGroupLayoutRelease(c->blit_layouts[i]);
            if (c->blit_pipelines[i])
                wgpuRenderPipelineRelease(c->blit_pipelines[i]);
            c->blit_layouts[i] = NULL;
            c->blit_pipelines[i] = NULL;
        }
        if (c->blit_sampler)
            wgpuSamplerRelease(c->blit_sampler);
        if (c->blit_shader)
            wgpuShaderModuleRelease(c->blit_shader);
        c->blit_sampler = NULL;
        c->blit_shader = NULL;
        if (c->queue)
            wgpuQueueRelease(c->queue);
        if (c->device)
            wgpuDeviceRelease(c->device);
        if (c->adapter)
            wgpuAdapterRelease(c->adapter);
        if (c->instance)
            wgpuInstanceRelease(c->instance);
        c->queue = NULL;
        c->device = NULL;
        c->adapter = NULL;
        c->instance = NULL;
        c->state = -1;
        c->lost = 1;
        return;
    }
    Object *o = obj(c, key, kind);
    if (!o)
        return;
    if (kind == SURFACE) {
        for (unsigned i = 0; i < c->surface_count; i++)
            if (c->surfaces[i] == key) {
                c->surfaces[i] = c->surfaces[--c->surface_count];
                break;
            }
    }
    release(o);
    Slot *slot = &c->slots[key & SLOT_MASK];
    slot->value = NULL;
    c->live--;
    if (slot->generation < MAX_GENERATION) {
        slot->generation++;
        slot->next = c->free_slot;
        c->free_slot = key & SLOT_MASK;
    }
}
// Readback owns mapped staging until a ready ticket is taken.
static void mapped(WGPUMapAsyncStatus s, WGPUStringView m, void *u, void *v) {
    ReadSignal *signal = u;
    atomic_store_explicit(&signal->state, s == WGPUMapAsyncStatus_Success ? 1 : -1, memory_order_release);
    release_signal(signal);
}

// Completion serials have no object-table entry and need no later collection.
static void finished(WGPUQueueWorkDoneStatus s, WGPUStringView m, void *u, void *v) {
    Card *c = u;
    if (s != WGPUQueueWorkDoneStatus_Success) {
        fail(c, "submitted GPU work failed: %.*s", (int)m.length, m.data);
        c->lost = 1;
        return;
    }
    uint32_t serial = (uint32_t)(uintptr_t)v;
    uint32_t before = atomic_load_explicit(&c->completed, memory_order_relaxed);
    while (before < serial && !atomic_compare_exchange_weak_explicit(&c->completed, &before, serial,
                                                                     memory_order_release, memory_order_relaxed)) {
    }
}

static uint32_t completion(Card *c) {
    if (c->submitted == COMPLETION - 1) {
        fail(c, "the WebGPU completion counter is exhausted; reopen the device");
        return 0;
    }
    uint32_t serial = ++c->submitted;
    wgpuQueueOnSubmittedWorkDone(c->queue, (WGPUQueueWorkDoneCallbackInfo){.mode = WGPUCallbackMode_AllowSpontaneous,
                                                                           .callback = finished,
                                                                           .userdata1 = c,
                                                                           .userdata2 = (void *)(uintptr_t)serial});
    return COMPLETION | serial;
}

static uint32_t submitted(Card *c, WGPUCommandEncoder e) {
    WGPUCommandBuffer b = wgpuCommandEncoderFinish(e, NULL);
    if (!b)
        return 0;
    wgpuQueueSubmit(c->queue, 1, &b);
    wgpuCommandBufferRelease(b);
    return completion(c);
}
uint32_t sack_wgpu_read(uint32_t id, uint32_t kind, uint32_t key, const uint32_t *w, size_t n) {
    Card *c = card(id);
    if (!c || !c->device)
        return 0;
    Object *from = obj(c, key, kind == 1 ? BUFFER : TEXTURE);
    if (!from || n < 2)
        return 0;
    uint32_t k = keep(c, TICKET);
    if (!k)
        return 0;
    Object *t = obj(c, k, TICKET);
    t->reading = calloc(1, sizeof *t->reading);
    if (!t->reading) {
        fail(c, "out of CPU memory for a readback");
        sack_wgpu_drop(id, TICKET, k);
        return 0;
    }
    atomic_init(&t->reading->refs, 1);
    atomic_init(&t->reading->state, 0);
    WGPUCommandEncoder e = wgpuDeviceCreateCommandEncoder(c->device, NULL);
    if (kind == 1) {
        t->size = w[1];
        t->pitch = t->row = w[1];
        t->height = 1;
    } else {
        uint32_t width = from->n[0] >> w[0], height = from->n[1] >> w[0];
        if (!width)
            width = 1;
        if (!height)
            height = 1;
        uint32_t b = block(from->n[2]);
        t->row = ((width + b - 1) / b) * bpp[from->n[2]];
        t->height = (height + b - 1) / b;
        t->pitch = (t->row + 255) & ~255u;
        t->size = t->row * t->height;
    }
    WGPUBufferDescriptor d = WGPU_BUFFER_DESCRIPTOR_INIT;
    d.size = (uint64_t)t->pitch * t->height;
    d.usage = WGPUBufferUsage_CopyDst | WGPUBufferUsage_MapRead;
    t->b = wgpuDeviceCreateBuffer(c->device, &d);
    if (kind == 1)
        wgpuCommandEncoderCopyBufferToBuffer(e, from->b, w[0], t->b, 0, w[1]);
    else {
        uint32_t width = from->n[0] >> w[0], height = from->n[1] >> w[0];
        WGPUTexelCopyTextureInfo a = {
            .texture = from->t, .mipLevel = w[0], .origin.z = w[1], .aspect = WGPUTextureAspect_All};
        WGPUTexelCopyBufferInfo b = {.buffer = t->b, .layout = {.bytesPerRow = t->pitch, .rowsPerImage = t->height}};
        wgpuCommandEncoderCopyTextureToBuffer(e, &a, &b, &(WGPUExtent3D){width ? width : 1, height ? height : 1, 1});
    }
    WGPUCommandBuffer b = wgpuCommandEncoderFinish(e, NULL);
    wgpuCommandEncoderRelease(e);
    wgpuQueueSubmit(c->queue, 1, &b);
    wgpuCommandBufferRelease(b);
    atomic_fetch_add_explicit(&t->reading->refs, 1, memory_order_relaxed);
    wgpuBufferMapAsync(t->b, WGPUMapMode_Read, 0, d.size,
                       (WGPUBufferMapCallbackInfo){
                           .mode = WGPUCallbackMode_AllowSpontaneous, .callback = mapped, .userdata1 = t->reading});
    return k;
}
int32_t sack_wgpu_poll(uint32_t id, uint32_t key) {
    Card *c = card(id);
    if (!c || !c->device || c->lost)
        return -1;
    wgpuDevicePoll(c->device, 0, NULL);
    if (!key)
        return 1;
    if (key & COMPLETION) {
        uint32_t serial = key & ~COMPLETION;
        if (!serial || serial > c->submitted)
            return -1;
        return serial <= atomic_load_explicit(&c->completed, memory_order_acquire);
    }
    Object *t = obj(c, key, TICKET);
    return t && t->reading ? atomic_load_explicit(&t->reading->state, memory_order_acquire) : -1;
}
int32_t sack_wgpu_take(uint32_t id, uint32_t key, uint8_t *out, size_t count) {
    Card *c = card(id);
    if (key & COMPLETION)
        return sack_wgpu_poll(id, key) == 1 ? 0 : -1;
    Object *t = obj(c, key, TICKET);
    if (!t || !t->reading || atomic_load_explicit(&t->reading->state, memory_order_acquire) != 1)
        return -1;
    int32_t size = (int32_t)t->size;
    if (t->b) {
        if (count < t->size) {
            fail(c, "readback output is too short");
            return -1;
        }
        const uint8_t *p = wgpuBufferGetConstMappedRange(t->b, 0, (uint64_t)t->pitch * t->height);
        for (uint32_t row = 0; row < t->height; row++)
            memcpy(out + row * t->row, p + row * t->pitch, t->row);
        wgpuBufferUnmap(t->b);
    }
    sack_wgpu_drop(id, TICKET, key);
    return size;
}
// Staging addresses refer to CPU bytes, never to a mapped GPU buffer.
uint64_t sack_wgpu_address(uint8_t *p, size_t n) {
    return (uint64_t)(uintptr_t)p;
}
void sack_wgpu_put(uint64_t at, const uint8_t *p, size_t n) {
    if (n)
        memcpy((void *)(uintptr_t)at, p, n);
}
uint64_t sack_wgpu_now(void) {
#ifdef _WIN32
    LARGE_INTEGER n, f;
    QueryPerformanceCounter(&n);
    QueryPerformanceFrequency(&f);
    return n.QuadPart / (uint64_t)f.QuadPart * 1000000000ull +
           n.QuadPart % (uint64_t)f.QuadPart * 1000000000ull / f.QuadPart;
#else
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000ull + t.tv_nsec;
#endif
}
void sack_wgpu_yield(void) {
#ifdef _WIN32
    Sleep(1);
#else
    nanosleep(&(struct timespec){.tv_nsec = 1000000}, NULL);
#endif
}

// Each stage keeps its bindings and uniform snapshots across passes in one list.
typedef struct Bound {
    uint32_t sampled[16], samplers[16], textures[16], buffers[16], uniform_at[8], uniform_size[8];
} Bound;
typedef struct Recording {
    Card *c;
    WGPUCommandEncoder encoder;
    WGPURenderPassEncoder render;
    WGPUComputePassEncoder compute;
    WGPUBuffer upload;
    Object *pipeline;
    Bound stages[3];
    uint32_t writes[16], mips[16], layers[16], buffers[16], width, height;
} Recording;
static int groups(Recording *r) {
    Object *p = r->pipeline;
    if (!p)
        return 0;
    uint64_t all[4] = {0};
    for (unsigned g = 0; g < 4; g++)
        all[g] = p->vs->bindings[g] | (p->fs ? p->fs->bindings[g] : 0);
    int last = 3;
    while (last >= 0 && !all[last])
        last--;
    for (int g = 0; g <= last; g++) {
        WGPUBindGroupEntry entries[64];
        WGPUTextureView views[64];
        unsigned n = 0, nv = 0;
        uint64_t bits = all[g];
        for (unsigned b = 0; b < 64; b++)
            if (bits & (UINT64_C(1) << b)) {
                WGPUBindGroupEntry e = WGPU_BIND_GROUP_ENTRY_INIT;
                e.binding = b;
                unsigned stage = r->compute ? 2 : g >= 2 ? 1 : 0;
                Object *s = r->compute ? p->vs : stage ? p->fs : p->vs;
                Bound *x = &r->stages[stage];
                if (!s)
                    return 0;
                int uniform = r->compute ? g == 2 : g == 1 || g == 3;
                if (uniform) {
                    if (b >= 8 || !x->uniform_size[b]) {
                        fail(r->c, "uniform slot %u for stage %u was not set", b, stage);
                        return 0;
                    }
                    e.buffer = r->upload;
                    e.offset = x->uniform_at[b];
                    e.size = x->uniform_size[b];
                } else if (r->compute && g == 1) {
                    unsigned slot = b / 2;
                    if (slot < s->n[4]) {
                        Object *t = obj(r->c, r->writes[slot], TEXTURE);
                        if (!t)
                            return 0;
                        e.textureView = views[nv++] = view(t, r->mips[slot], r->layers[slot], 1);
                    } else {
                        slot -= s->n[4];
                        if (slot >= 16)
                            return 0;
                        Object *t = obj(r->c, r->buffers[slot], BUFFER);
                        if (!t)
                            return 0;
                        e.buffer = t->b;
                        e.size = t->size;
                    }
                } else {
                    unsigned slot = b / 2;
                    if (slot < s->n[1]) {
                        Object *t = obj(r->c, b % 2 ? x->samplers[slot] : x->sampled[slot], b % 2 ? SAMPLER : TEXTURE);
                        if (!t)
                            return 0;
                        if (b % 2)
                            e.sampler = t->sampler;
                        else
                            e.textureView = t->view;
                    } else if (slot < s->n[1] + s->n[2]) {
                        Object *t = obj(r->c, x->textures[slot - s->n[1]], TEXTURE);
                        if (!t)
                            return 0;
                        e.textureView = t->view;
                    } else {
                        slot -= s->n[1] + s->n[2];
                        if (slot >= 16)
                            return 0;
                        Object *t = obj(r->c, x->buffers[slot], BUFFER);
                        if (!t)
                            return 0;
                        e.buffer = t->b;
                        e.size = t->size;
                    }
                }
                entries[n++] = e;
            }
        WGPUBindGroupLayout layout = r->compute ? wgpuComputePipelineGetBindGroupLayout(p->compute, g)
                                                : wgpuRenderPipelineGetBindGroupLayout(p->render, g);
        WGPUBindGroupDescriptor d = WGPU_BIND_GROUP_DESCRIPTOR_INIT;
        char label[256];
        snprintf(label, sizeof label, "%s group %d", p->vs->entry, g);
        d.label = text(label);
        d.layout = layout;
        d.entryCount = n;
        d.entries = entries;
        WGPUBindGroup set = wgpuDeviceCreateBindGroup(r->c->device, &d);
        if (r->compute)
            wgpuComputePassEncoderSetBindGroup(r->compute, g, set, 0, NULL);
        else
            wgpuRenderPassEncoderSetBindGroup(r->render, g, set, 0, NULL);
        wgpuBindGroupRelease(set);
        wgpuBindGroupLayoutRelease(layout);
        for (unsigned i = 0; i < nv; i++)
            wgpuTextureViewRelease(views[i]);
    }
    return 1;
}
// Blits draw a triangle so filtering and colour conversion follow the target format.
static void stretch(Recording *r, Object *from, Object *to, uint32_t smip, uint32_t dmip) {
    if (from->n[3] > 1 || to->n[3] > 1 || from->n[4] != to->n[4] || from->n[6] != 1 || to->n[6] != 1) {
        fail(r->c, "WebGPU blit needs flat or array textures with matching layers and one sample");
        return;
    }
    const char *code = "@group(0) @binding(0) var t:texture_2d<f32>; @group(0) @binding(1) var s:sampler; struct "
                       "O{@builtin(position) p:vec4f,@location(0) uv:vec2f}; @vertex fn vs(@builtin(vertex_index) "
                       "n:u32)->O{var a=array<vec2f,3>(vec2f(-1,-1),vec2f(3,-1),vec2f(-1,3));var "
                       "o:O;o.p=vec4f(a[n],0,1);o.uv=a[n]*vec2f(0.5,-0.5)+0.5;return o;} @fragment fn "
                       "fs(i:O)->@location(0) vec4f{return textureSampleLevel(t,s,i.uv,0);}";
    Card *c = r->c;
    uint32_t target_format = to->n[2];
    if (target_format >= 27) {
        fail(c, "invalid blit target format");
        return;
    }
    if (!c->blit_shader) {
        WGPUShaderSourceWGSL source = {.chain.sType = WGPUSType_ShaderSourceWGSL, .code = text(code)};
        WGPUShaderModuleDescriptor sd = WGPU_SHADER_MODULE_DESCRIPTOR_INIT;
        sd.nextInChain = &source.chain;
        c->blit_shader = wgpuDeviceCreateShaderModule(c->device, &sd);
    }
    if (!c->blit_sampler) {
        WGPUSamplerDescriptor ss = WGPU_SAMPLER_DESCRIPTOR_INIT;
        ss.magFilter = ss.minFilter = WGPUFilterMode_Linear;
        c->blit_sampler = wgpuDeviceCreateSampler(c->device, &ss);
    }
    if (!c->blit_pipelines[target_format]) {
        WGPUColorTargetState target = WGPU_COLOR_TARGET_STATE_INIT;
        target.format = fmt(target_format);
        WGPUFragmentState f = WGPU_FRAGMENT_STATE_INIT;
        f.module = c->blit_shader;
        f.entryPoint = text("fs");
        f.targetCount = 1;
        f.targets = &target;
        WGPURenderPipelineDescriptor pd = WGPU_RENDER_PIPELINE_DESCRIPTOR_INIT;
        pd.vertex.module = c->blit_shader;
        pd.vertex.entryPoint = text("vs");
        pd.fragment = &f;
        c->blit_pipelines[target_format] = wgpuDeviceCreateRenderPipeline(c->device, &pd);
        c->blit_layouts[target_format] = wgpuRenderPipelineGetBindGroupLayout(c->blit_pipelines[target_format], 0);
    }
    WGPURenderPipeline pipe = c->blit_pipelines[target_format];
    WGPUSampler sampler = c->blit_sampler;
    for (uint32_t layer = 0; layer < from->n[4]; layer++) {
        WGPUTextureView a = view(from, smip, layer, 1), b = view(to, dmip, layer, 1);
        WGPUBindGroupEntry entries[2] = {{.binding = 0, .textureView = a}, {.binding = 1, .sampler = sampler}};
        WGPUBindGroupLayout layout = c->blit_layouts[target_format];
        WGPUBindGroupDescriptor gd = WGPU_BIND_GROUP_DESCRIPTOR_INIT;
        gd.layout = layout;
        gd.entryCount = 2;
        gd.entries = entries;
        WGPUBindGroup set = wgpuDeviceCreateBindGroup(r->c->device, &gd);
        WGPURenderPassColorAttachment color = WGPU_RENDER_PASS_COLOR_ATTACHMENT_INIT;
        color.view = b;
        color.loadOp = WGPULoadOp_Clear;
        color.storeOp = WGPUStoreOp_Store;
        WGPURenderPassDescriptor rd = WGPU_RENDER_PASS_DESCRIPTOR_INIT;
        rd.colorAttachmentCount = 1;
        rd.colorAttachments = &color;
        WGPURenderPassEncoder pass = wgpuCommandEncoderBeginRenderPass(r->encoder, &rd);
        wgpuRenderPassEncoderSetPipeline(pass, pipe);
        wgpuRenderPassEncoderSetBindGroup(pass, 0, set, 0, NULL);
        wgpuRenderPassEncoderDraw(pass, 3, 1, 0, 0);
        wgpuRenderPassEncoderEnd(pass);
        wgpuRenderPassEncoderRelease(pass);
        wgpuBindGroupRelease(set);
        wgpuTextureViewRelease(a);
        wgpuTextureViewRelease(b);
    }
}
// Decode uploads in order, then retain submitted resources through WebGPU references.
uint32_t sack_wgpu_submit(uint32_t id, const uint32_t *words, size_t count, const uint8_t *data, size_t bytes) {
    Card *c = card(id);
    if (!c || !c->device || c->lost)
        return 0;
    wgpuDevicePoll(c->device, 0, NULL);
    if (!count)
        return completion(c);
    uint32_t before = c->errors;
    Recording r = {.c = c};
    r.encoder = wgpuDeviceCreateCommandEncoder(c->device, NULL);
    WGPUBufferDescriptor upload = WGPU_BUFFER_DESCRIPTOR_INIT;
    upload.size = bytes ? (bytes + 3) & ~3ull : 4;
    upload.usage = WGPUBufferUsage_Uniform | WGPUBufferUsage_CopySrc;
    upload.mappedAtCreation = 1;
    r.upload = wgpuDeviceCreateBuffer(c->device, &upload);
    if (bytes)
        memcpy(wgpuBufferGetMappedRange(r.upload, 0, upload.size), data, bytes);
    wgpuBufferUnmap(r.upload);
    size_t cursor = 0;
    while (cursor < count) {
        if (cursor + 2 > count) {
            fail(c, "truncated WebGPU command");
            break;
        }
        unsigned op = words[cursor++], n = words[cursor++];
        if (n > count - cursor) {
            fail(c, "truncated WebGPU arguments");
            break;
        }
        const uint32_t *w = words + cursor;
        cursor += n;
        if (op == 1 && n == 4) {
            Object *t = obj(c, w[0], BUFFER);
            if (t && w[2] + (uint64_t)w[3] <= bytes)
                wgpuCommandEncoderCopyBufferToBuffer(r.encoder, r.upload, w[2], t->b, w[1], w[3]);
            else
                fail(c, "invalid buffer upload");
        } else if (op == 2 && n == 7) {
            Object *t = obj(c, w[0], TEXTURE);
            if (!t || w[5] + (uint64_t)w[6] > bytes)
                break;
            unsigned width = t->n[0] >> w[1];
            if (!width)
                width = 1;
            unsigned b = block(t->n[2]), rows = (w[4] + b - 1) / b, row = (width + b - 1) / b * bpp[t->n[2]],
                     pitch = (row + 255) & ~255u;
            WGPUBufferDescriptor d = WGPU_BUFFER_DESCRIPTOR_INIT;
            d.size = (uint64_t)pitch * rows;
            d.usage = WGPUBufferUsage_CopySrc;
            d.mappedAtCreation = 1;
            WGPUBuffer buf = wgpuDeviceCreateBuffer(c->device, &d);
            uint8_t *p = wgpuBufferGetMappedRange(buf, 0, d.size);
            if ((uint64_t)row * rows > w[6]) {
                fail(c, "invalid texture upload");
                wgpuBufferRelease(buf);
                break;
            }
            for (unsigned i = 0; i < rows; i++)
                memcpy(p + i * pitch, data + w[5] + i * row, row);
            wgpuBufferUnmap(buf);
            WGPUTexelCopyBufferInfo from = {.buffer = buf, .layout = {.bytesPerRow = pitch, .rowsPerImage = rows}};
            WGPUTexelCopyTextureInfo to = {
                .texture = t->t, .mipLevel = w[1], .origin = {0, w[3], w[2]}, .aspect = WGPUTextureAspect_All};
            wgpuCommandEncoderCopyBufferToTexture(r.encoder, &from, &to, &(WGPUExtent3D){width, w[4], 1});
            wgpuBufferRelease(buf);
        } else if (op == 3 && n == 5) {
            Object *a = obj(c, w[0], BUFFER), *b = obj(c, w[2], BUFFER);
            if (a && b)
                wgpuCommandEncoderCopyBufferToBuffer(r.encoder, a->b, w[1], b->b, w[3], w[4]);
        } else if (op == 4 && n == 4 && w[0] < 3 && w[1] < 8) {
            r.stages[w[0]].uniform_at[w[1]] = w[2];
            r.stages[w[0]].uniform_size[w[1]] = w[3];
        } else if (op == 5 && n >= 6 && w[0] <= 8 && n == 6 + w[0] * 9) {
            WGPURenderPassColorAttachment colors[8];
            WGPUTextureView views[18];
            unsigned nv = 0;
            for (unsigned i = 0; i < w[0]; i++) {
                const uint32_t *a = w + 6 + i * 9;
                Object *t = obj(c, a[0], TEXTURE);
                if (!t)
                    break;
                r.width = t->n[0] >> a[1];
                r.height = t->n[1] >> a[1];
                colors[i] = (WGPURenderPassColorAttachment)WGPU_RENDER_PASS_COLOR_ATTACHMENT_INIT;
                colors[i].view = views[nv++] = view(t, a[1], a[2], 1);
                colors[i].loadOp = a[3] ? WGPULoadOp_Clear : WGPULoadOp_Load;
                colors[i].storeOp = WGPUStoreOp_Store;
                colors[i].clearValue = (WGPUColor){f32(a[4]), f32(a[5]), f32(a[6]), f32(a[7])};
                if (a[8]) {
                    Object *t = obj(c, a[8], TEXTURE);
                    if (t)
                        colors[i].resolveTarget = views[nv++] = view(t, 0, 0, 1);
                }
            }
            WGPURenderPassDepthStencilAttachment depth = WGPU_RENDER_PASS_DEPTH_STENCIL_ATTACHMENT_INIT;
            WGPURenderPassDescriptor d = WGPU_RENDER_PASS_DESCRIPTOR_INIT;
            d.colorAttachmentCount = w[0];
            d.colorAttachments = colors;
            if (w[1]) {
                Object *t = obj(c, w[1], TEXTURE);
                if (!t)
                    break;
                depth.view = views[nv++] = view(t, 0, w[5], 1);
                depth.depthLoadOp = w[2] ? WGPULoadOp_Clear : WGPULoadOp_Load;
                depth.depthClearValue = f32(w[3]);
                depth.depthStoreOp = w[4] ? WGPUStoreOp_Store : WGPUStoreOp_Discard;
                if (t->n[2] >= 25) {
                    depth.stencilLoadOp = WGPULoadOp_Clear;
                    depth.stencilStoreOp = WGPUStoreOp_Discard;
                }
                d.depthStencilAttachment = &depth;
                r.width = t->n[0];
                r.height = t->n[1];
            }
            r.render = wgpuCommandEncoderBeginRenderPass(r.encoder, &d);
            for (unsigned i = 0; i < nv; i++)
                wgpuTextureViewRelease(views[i]);
            r.pipeline = NULL;
        } else if (op == 6 && r.render) {
            wgpuRenderPassEncoderEnd(r.render);
            wgpuRenderPassEncoderRelease(r.render);
            r.render = NULL;
        } else if (op == 7 && n == 1 && r.render) {
            r.pipeline = obj(c, w[0], PIPELINE);
            if (r.pipeline)
                wgpuRenderPassEncoderSetPipeline(r.render, r.pipeline->render);
        } else if (op == 8 && n == 4 && r.render)
            wgpuRenderPassEncoderSetViewport(r.render, f32(w[0]), f32(w[1]), f32(w[2]), f32(w[3]), 0, 1);
        else if (op == 9 && n == 4 && r.render) {
            int64_t x = (int32_t)w[0], y = (int32_t)w[1], right = x + (int32_t)w[2], bottom = y + (int32_t)w[3];
            if (x < 0)
                x = 0;
            if (y < 0)
                y = 0;
            if (x > r.width)
                x = r.width;
            if (y > r.height)
                y = r.height;
            if (right > r.width)
                right = r.width;
            if (bottom > r.height)
                bottom = r.height;
            wgpuRenderPassEncoderSetScissorRect(r.render, x, y, right > x ? right - x : 0, bottom > y ? bottom - y : 0);
        } else if (op == 10 && n >= 1 && w[0] + 1 == n && r.render) {
            for (unsigned i = 0; i < w[0]; i++) {
                Object *b = obj(c, w[1 + i], BUFFER);
                if (b)
                    wgpuRenderPassEncoderSetVertexBuffer(r.render, i, b->b, 0, b->size);
            }
        } else if (op == 11 && n == 2 && r.render) {
            Object *b = obj(c, w[0], BUFFER);
            if (b)
                wgpuRenderPassEncoderSetIndexBuffer(r.render, b->b,
                                                    w[1] ? WGPUIndexFormat_Uint32 : WGPUIndexFormat_Uint16, 0, b->size);
        } else if (op == 12 && n >= 2 && w[0] < 3 && w[1] <= 16 && n == 2 + w[1] * 2) {
            for (unsigned i = 0; i < w[1]; i++) {
                r.stages[w[0]].sampled[i] = w[2 + 2 * i];
                r.stages[w[0]].samplers[i] = w[3 + 2 * i];
            }
        } else if ((op == 13 || op == 14) && n >= 2 && w[0] < 3 && w[1] <= 16 && n == 2 + w[1]) {
            for (unsigned i = 0; i < w[1]; i++)
                if (op == 13)
                    r.stages[w[0]].textures[i] = w[2 + i];
                else
                    r.stages[w[0]].buffers[i] = w[2 + i];
        } else if (op == 15 && n == 4 && r.render && groups(&r))
            wgpuRenderPassEncoderDraw(r.render, w[0], w[1], w[2], w[3]);
        else if (op == 16 && n == 5 && r.render && groups(&r))
            wgpuRenderPassEncoderDrawIndexed(r.render, w[0], w[1], w[2], (int32_t)w[3], w[4]);
        else if (op == 17 && n == 4 && r.render && groups(&r)) {
            Object *b = obj(c, w[0], BUFFER);
            if (b) {
                for (unsigned i = 0; i < w[2]; i++) {
                    if (w[1])
                        wgpuRenderPassEncoderDrawIndexedIndirect(r.render, b->b, w[3] + i * 20);
                    else
                        wgpuRenderPassEncoderDrawIndirect(r.render, b->b, w[3] + i * 16);
                }
            }
        } else if (op == 18 && n >= 2 && w[0] <= 16 && w[1] <= 16 && n == 2 + w[0] * 3 + w[1]) {
            for (unsigned i = 0; i < w[0]; i++) {
                r.writes[i] = w[2 + 3 * i];
                r.mips[i] = w[3 + 3 * i];
                r.layers[i] = w[4 + 3 * i];
            }
            for (unsigned i = 0; i < w[1]; i++)
                r.buffers[i] = w[2 + w[0] * 3 + i];
            r.compute = wgpuCommandEncoderBeginComputePass(r.encoder, NULL);
            r.pipeline = NULL;
        } else if (op == 19 && n == 1 && r.compute) {
            r.pipeline = obj(c, w[0], COMPUTE);
            if (r.pipeline)
                wgpuComputePassEncoderSetPipeline(r.compute, r.pipeline->compute);
        } else if (op == 20 && n == 3 && r.compute && groups(&r))
            wgpuComputePassEncoderDispatchWorkgroups(r.compute, w[0], w[1], w[2]);
        else if (op == 21 && n == 2 && r.compute && groups(&r)) {
            Object *b = obj(c, w[0], BUFFER);
            if (b)
                wgpuComputePassEncoderDispatchWorkgroupsIndirect(r.compute, b->b, w[1]);
        } else if (op == 22 && r.compute) {
            wgpuComputePassEncoderEnd(r.compute);
            wgpuComputePassEncoderRelease(r.compute);
            r.compute = NULL;
        } else if (op == 23 && n == 1) {
            Object *t = obj(c, w[0], TEXTURE);
            if (t)
                for (unsigned i = 1; i < t->n[5]; i++)
                    stretch(&r, t, t, i - 1, i);
        } else if (op == 24 && n == 2) {
            Object *a = obj(c, w[0], TEXTURE), *b = obj(c, w[1], TEXTURE);
            if (a && b)
                stretch(&r, a, b, 0, 0);
        } else if (op == 25 || op == 26) {
        } // Labels are optional and have no rendering effect.
        else {
            fail(c, "unsupported WebGPU command %u", op);
            break;
        }
        if (c->errors != before)
            break;
    }
    if (r.render) {
        wgpuRenderPassEncoderEnd(r.render);
        wgpuRenderPassEncoderRelease(r.render);
    }
    if (r.compute) {
        wgpuComputePassEncoderEnd(r.compute);
        wgpuComputePassEncoderRelease(r.compute);
    }
    uint32_t ticket = 0;
    if (c->errors == before)
        ticket = submitted(c, r.encoder);
    wgpuCommandEncoderRelease(r.encoder);
    wgpuBufferRelease(r.upload);
    if (ticket)
        for (unsigned i = 0; i < c->surface_count; i++) {
            Object *s = lookup(c, c->surfaces[i], SURFACE);
            if (s && s->surface && s->n[10]) {
                wgpuSurfacePresent(s->surface);
                s->n[10] = 0;
            }
        }
    return ticket;
}
uint32_t sack_wgpu_acquire(uint32_t id, uint32_t key, uint32_t *out, size_t count) {
    Card *c = card(id);
    Object *s = obj(c, key, SURFACE);
    if (!s || count < 4)
        return 0;
#ifdef _WIN32
    HWND window = (HWND)(uintptr_t)((uint64_t)s->n[2] | (uint64_t)s->n[3] << 32);
    RECT rect;
    if (!GetClientRect(window, &rect) || rect.right == 0 || rect.bottom == 0)
        return 0;
    unsigned width = rect.right, height = rect.bottom;
#else
    unsigned width = out[0], height = out[1];
    if (!width || !height)
        return 0;
#endif
    WGPUSurfaceCapabilities caps = {0};
    if (wgpuSurfaceGetCapabilities(s->surface, c->adapter, &caps) != WGPUStatus_Success)
        return 0;
    WGPUTextureFormat format = caps.formatCount ? caps.formats[0] : WGPUTextureFormat_Undefined;
    for (size_t i = 0; i < caps.formatCount; i++)
        if (caps.formats[i] == WGPUTextureFormat_BGRA8UnormSrgb ||
            caps.formats[i] == WGPUTextureFormat_RGBA8UnormSrgb) {
            format = caps.formats[i];
            break;
        }
    WGPUPresentMode mode = WGPUPresentMode_Fifo;
    if (!s->n[4])
        for (size_t i = 0; i < caps.presentModeCount; i++)
            if (caps.presentModes[i] == WGPUPresentMode_Immediate)
                mode = WGPUPresentMode_Immediate;
    WGPUCompositeAlphaMode alpha = caps.alphaModeCount ? caps.alphaModes[0] : WGPUCompositeAlphaMode_Auto;
    wgpuSurfaceCapabilitiesFreeMembers(caps);
    if (!format)
        return 0;
    if (s->n[7] != width || s->n[8] != height) {
        WGPUSurfaceConfiguration d = WGPU_SURFACE_CONFIGURATION_INIT;
        d.device = c->device;
        d.format = format;
        d.width = width;
        d.height = height;
        d.usage = WGPUTextureUsage_RenderAttachment;
        d.presentMode = mode;
        d.alphaMode = alpha;
        wgpuSurfaceConfigure(s->surface, &d);
        s->n[7] = width;
        s->n[8] = height;
    }
    WGPUSurfaceTexture next = {0};
    wgpuSurfaceGetCurrentTexture(s->surface, &next);
    if (!next.texture)
        return 0;
    unsigned f = 0;
    while (f < sizeof formats / sizeof *formats && formats[f] != format)
        f++;
    if (f == sizeof formats / sizeof *formats) {
        wgpuTextureRelease(next.texture);
        return 0;
    }
    unsigned tid = keep(c, TEXTURE);
    if (!tid) {
        wgpuTextureRelease(next.texture);
        return 0;
    }
    Object *t = obj(c, tid, TEXTURE);
    t->t = next.texture;
    t->n[0] = width;
    t->n[1] = height;
    t->n[2] = f;
    t->n[4] = t->n[5] = t->n[6] = 1;
    t->view = view(t, 0, 0, 1);
    s->n[10] = 1;
    out[0] = tid;
    out[1] = width;
    out[2] = height;
    out[3] = f;
    return 1;
}
