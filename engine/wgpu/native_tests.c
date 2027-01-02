// Standalone host checks. Including the host lets the stress check inspect its slot and cache bounds.
#include "native.c"
#include <assert.h>

static uint32_t ready_card(void) {
    uint32_t id = sack_wgpu_open(0), info[10];
    assert(id);
    uint64_t deadline = sack_wgpu_now() + UINT64_C(10000000000);
    while (sack_wgpu_info(id, info, 10) == 0 && sack_wgpu_now() < deadline)
        sack_wgpu_yield();
    if (cards[id].state != 1)
        fprintf(stderr, "open: %s\n", cards[id].error);
    assert(cards[id].state == 1);
    WGPUAdapterInfo adapter = WGPU_ADAPTER_INFO_INIT;
    assert(wgpuAdapterGetInfo(cards[id].adapter, &adapter) == WGPUStatus_Success);
    printf("INFO adapter: %.*s, backend=%u type=%u\n", (int)adapter.device.length, adapter.device.data,
           (unsigned)adapter.backendType, (unsigned)adapter.adapterType);
    wgpuAdapterInfoFreeMembers(adapter);
    return id;
}

static void await_ticket(uint32_t id, uint32_t ticket) {
    assert(ticket);
    uint64_t deadline = sack_wgpu_now() + UINT64_C(10000000000);
    int32_t state;
    while ((state = sack_wgpu_poll(id, ticket)) == 0 && sack_wgpu_now() < deadline)
        sack_wgpu_yield();
    if (state < 0)
        fprintf(stderr, "ticket: %s\n", cards[id].error);
    assert(state == 1);
}

static void slots(uint32_t id) {
    Card *c = &cards[id];
    uint32_t first = keep(c, BUFFER), previous = first;
    assert(first);
    sack_wgpu_drop(id, BUFFER, first);
    for (unsigned i = 0; i < 100000; i++) {
        uint32_t next = keep(c, BUFFER);
        assert(next && next != previous && !lookup(c, previous, BUFFER));
        sack_wgpu_drop(id, BUFFER, next);
        previous = next;
    }
    assert(!lookup(c, first, BUFFER) && c->live == 0 && c->count <= 4 && c->room == 128);
    uint32_t errors = c->errors;
    assert(!obj(c, first, BUFFER) && c->errors == errors + 1);
    assert(!sack_wgpu_create(id, 0, NULL, 0, NULL, 0) && c->device && !c->closed);
    printf("PASS 100000 slot reuses: slots=%u capacity=%u, stale and invalid-kind handles refused\n", c->count,
           c->room);
}

static void pixels(uint32_t id) {
    Card *c = &cards[id];
    uint32_t errors = c->errors;
    uint32_t spec[] = {4, 4, 2, 0, 1, 3, 1, 3};
    uint32_t texture = sack_wgpu_create(id, TEXTURE, spec, 8, NULL, 0);
    assert(texture);
    uint8_t input[64];
    for (unsigned i = 0; i < 16; i++) {
        input[4 * i] = 32;
        input[4 * i + 1] = 64;
        input[4 * i + 2] = 128;
        input[4 * i + 3] = 255;
    }
    uint32_t commands[] = {2, 7, texture, 0, 0, 0, 4, 0, 64, 23, 1, texture};
    await_ticket(id, sack_wgpu_submit(id, commands, sizeof commands / 4, input, 64));
    WGPUShaderModule shader = c->blit_shader;
    WGPUSampler sampler = c->blit_sampler;
    WGPURenderPipeline pipeline = c->blit_pipelines[2];
    WGPUBindGroupLayout layout = c->blit_layouts[2];
    assert(shader && sampler && pipeline && layout);
    for (unsigned repeat = 0; repeat < 3; repeat++) {
        uint32_t mips[] = {23, 1, texture};
        await_ticket(id, sack_wgpu_submit(id, mips, 3, NULL, 0));
        assert(shader == c->blit_shader && sampler == c->blit_sampler);
        assert(pipeline == c->blit_pipelines[2] && layout == c->blit_layouts[2]);
    }
    uint32_t read[] = {2, 0};
    uint32_t ticket = sack_wgpu_read(id, 2, texture, read, 2);
    await_ticket(id, ticket);
    uint8_t output[4];
    assert(sack_wgpu_take(id, ticket, output, 4) == 4);
    assert(memcmp(input, output, 4) == 0);
    assert(c->errors == errors);
    assert(sack_wgpu_poll(id, ticket) == -1);
    sack_wgpu_drop(id, TEXTURE, texture);
    assert(!c->live);
    printf("PASS mip pixels and repeated cache reuse, consumed readback refused\n");
}

static void shader_lifetime(uint32_t id) {
    uint32_t errors = cards[id].errors;
    const uint8_t code[] = "main\0@compute @workgroup_size(1) fn main() {}";
    uint32_t spec[] = {2, 0, 0, 0, 0, 0, 0, 4};
    uint32_t shader = sack_wgpu_create(id, SHADER, spec, 8, code, sizeof code - 1);
    uint32_t pipe = sack_wgpu_create(id, COMPUTE, &shader, 1, NULL, 0);
    assert(shader && pipe);
    sack_wgpu_drop(id, SHADER, shader);
    uint32_t commands[] = {18, 2, 0, 0, 19, 1, pipe, 20, 3, 1, 1, 1, 22, 0};
    await_ticket(id, sack_wgpu_submit(id, commands, sizeof commands / 4, NULL, 0));
    sack_wgpu_drop(id, COMPUTE, pipe);
    assert(!cards[id].live && cards[id].errors == errors);
    printf("PASS pipeline metadata survives shader handle release\n");
}

static void array_pixels(uint32_t id) {
    Card *c = &cards[id];
    uint32_t errors = c->errors;
    uint32_t source_spec[] = {16, 8, 2, 1, 3, 5, 1, 3}, target_spec[] = {8, 4, 2, 1, 3, 1, 1, 3};
    uint32_t source = sack_wgpu_create(id, TEXTURE, source_spec, 8, NULL, 0);
    uint32_t target = sack_wgpu_create(id, TEXTURE, target_spec, 8, NULL, 0);
    assert(source && target);
    const uint8_t colours[3][4] = {{255, 32, 8, 255}, {8, 220, 48, 255}, {20, 40, 240, 255}};
    uint8_t input[3 * 16 * 8 * 4];
    uint32_t commands[34], used = 0;
    for (uint32_t layer = 0; layer < 3; layer++) {
        for (unsigned i = 0; i < 16 * 8; i++)
            memcpy(input + (layer * 16 * 8 + i) * 4, colours[layer], 4);
        uint32_t upload[] = {2, 7, source, 0, layer, 0, 8, layer * 512, 512};
        memcpy(commands + used, upload, sizeof upload);
        used += sizeof upload / sizeof *upload;
    }
    uint32_t copies[] = {23, 1, source, 24, 2, source, target};
    memcpy(commands + used, copies, sizeof copies);
    used += sizeof copies / sizeof *copies;
    assert(used == sizeof commands / sizeof *commands);
    await_ticket(id, sack_wgpu_submit(id, commands, used, input, sizeof input));
    unsigned checked = 0;
    for (unsigned image = 0; image < 2; image++) {
        uint32_t texture = image ? target : source;
        unsigned mips = image ? 1 : 5;
        for (uint32_t layer = 0; layer < 3; layer++) {
            for (uint32_t mip = 0; mip < mips; mip++) {
                uint32_t read[] = {mip, layer};
                uint32_t ticket = sack_wgpu_read(id, 2, texture, read, 2);
                await_ticket(id, ticket);
                uint8_t output[512];
                int32_t bytes = sack_wgpu_take(id, ticket, output, sizeof output);
                assert(bytes > 0 && bytes % 4 == 0);
                for (int32_t i = 0; i < bytes; i++)
                    assert(abs((int)output[i] - colours[layer][i % 4]) <= 1);
                checked++;
            }
        }
    }
    assert(checked == 18 && c->errors == errors);
    sack_wgpu_drop(id, TEXTURE, source);
    sack_wgpu_drop(id, TEXTURE, target);
    assert(!c->live);
    puts("PASS array mipmaps and resized blit: 3 distinct slices, 18 checked subresources");
}

static void submissions(uint32_t id) {
    Card *c = &cards[id];
    uint32_t errors = c->errors;
    uint32_t spec[] = {4, 8};
    uint32_t buffer = sack_wgpu_create(id, BUFFER, spec, 2, NULL, 0);
    assert(buffer);
    uint32_t commands[] = {1, 4, buffer, 0, 0, 4}, data = 7;
    // Three runs, each 100000 real command-buffer submissions. Time the first and last 10000.
    for (unsigned repeat = 0; repeat < 3; repeat++) {
        uint64_t early = 0, late = 0;
        uint32_t ticket = 0;
        for (unsigned block = 0; block < 10; block++) {
            uint64_t start = sack_wgpu_now();
            for (unsigned i = 0; i < 10000; i++) {
                ticket = sack_wgpu_submit(id, commands, 6, (const uint8_t *)&data, 4);
                assert(ticket);
            }
            uint64_t ns = sack_wgpu_now() - start;
            if (!block)
                early = ns;
            if (block == 9)
                late = ns;
        }
        await_ticket(id, ticket);
        assert(c->count <= 5 && c->live == 1 && c->room == 128);
        assert(c->errors == errors);
        printf("PASS submit run %u: count=100000 slots=%u live=%u capacity=%u early_ns=%.0f late_ns=%.0f\n", repeat + 1,
               c->count, c->live, c->room, early / 10000.0, late / 10000.0);
        fflush(stdout);
    }
    sack_wgpu_drop(id, BUFFER, buffer);
}

static void binding_order(void) {
    Object s = {0};
    bindings(&s, "@binding(2) @group(0) var a: texture_2d<f32>;\n"
                 "@group(1) @binding(0) var b: texture_storage_2d<rgba16float, write>;\n"
                 "@group(2)\n @binding(3) var<uniform> c: vec4<f32>;");
    assert(s.bindings[0] == 4 && s.bindings[1] == 1 && s.bindings[2] == 8 && s.bindings[3] == 0);
    puts("PASS shader resource attributes in either order");
}

int main(int argc, char **argv) {
    binding_order();
    uint32_t id = ready_card();
    slots(id);
    pixels(id);
    array_pixels(id);
    shader_lifetime(id);
    if (argc > 1 && strcmp(argv[1], "--stress") == 0)
        submissions(id);
    // Drop an unclaimed map before closing, then exercise the closed-device queries twice.
    uint32_t spec[] = {16, 8}, read[] = {0, 16};
    uint32_t buffer = sack_wgpu_create(id, BUFFER, spec, 2, NULL, 0);
    uint32_t ticket = sack_wgpu_read(id, 1, buffer, read, 2);
    assert(ticket);
    sack_wgpu_drop(id, TICKET, ticket);
    sack_wgpu_drop(id, 0, 0);
    sack_wgpu_drop(id, 0, 0);
    uint32_t info[10], output[4];
    assert(sack_wgpu_info(id, info, 10) == -1);
    assert(sack_wgpu_poll(id, ticket) == -1 && sack_wgpu_take(id, ticket, NULL, 0) == -1);
    assert(!sack_wgpu_submit(id, NULL, 0, NULL, 0) && !sack_wgpu_acquire(id, 1, output, 4));
    Card *c = &cards[id];
    assert(!c->slots && !c->device && !c->queue && !c->adapter && !c->instance);
    assert(!c->blit_shader && !c->blit_sampler && !c->blit_pipelines[2] && !c->blit_layouts[2]);
    printf("PASS abandoned readback, repeated close, cleared pointers and closed queries\n");
    return 0;
}
