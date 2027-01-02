// Atomic word buffers keep the same u32 ABI and native operations.
#include "atomic.slangh"
#ifdef SACK_WGSL
#define VFX_LOAD(word) (word).load()
#define VFX_ADD_OLD(word, value, old) old = (word).add(value)
#define VFX_COMPARE_OLD(word, expected, value, old) old = (word).compareExchange(expected, value)
#else
#define VFX_LOAD(word) word
#define VFX_ADD_OLD(word, value, old) InterlockedAdd(word, value, old)
#define VFX_COMPARE_OLD(word, expected, value, old) InterlockedCompareExchange(word, expected, value, old)
#endif
