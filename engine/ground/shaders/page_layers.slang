#define PAGE_LAYERS
#include "layers.slang"

[shader("fragment")]
Out ground_pages_layer_fs(Seen i) { return ground_layer_fs(i); }
