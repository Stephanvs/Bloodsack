// Flat host boundary, shared by native.c and the browser. No call waits for the GPU.
#ifndef BLOODSACK_WGPU_HOST_H
#define BLOODSACK_WGPU_HOST_H
#include <stddef.h>
#include <stdint.h>
uint32_t sack_wgpu_open(uint32_t flags);
int32_t sack_wgpu_info(uint32_t device, uint32_t *out, size_t count);
size_t sack_wgpu_error(uint32_t device, uint8_t *out, size_t count);
uint32_t sack_wgpu_create(uint32_t device, uint32_t kind, const uint32_t *words, size_t count, const uint8_t *data,
                          size_t bytes);
void sack_wgpu_drop(uint32_t device, uint32_t kind, uint32_t id);
uint32_t sack_wgpu_submit(uint32_t device, const uint32_t *words, size_t count, const uint8_t *data, size_t bytes);
uint32_t sack_wgpu_read(uint32_t device, uint32_t kind, uint32_t id, const uint32_t *words, size_t count);
int32_t sack_wgpu_poll(uint32_t device, uint32_t ticket);
int32_t sack_wgpu_take(uint32_t device, uint32_t ticket, uint8_t *out, size_t count);
uint32_t sack_wgpu_acquire(uint32_t device, uint32_t surface, uint32_t *out, size_t count);
uint64_t sack_wgpu_address(uint8_t *bytes, size_t count);
void sack_wgpu_put(uint64_t at, const uint8_t *bytes, size_t count);
uint64_t sack_wgpu_now(void);
void sack_wgpu_yield(void);
#endif
