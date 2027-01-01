#define GROUND_TOP_ONLY
#define PAGE_LAYERS
#include "layers.slang"

[shader("fragment")]
Out ground_pages_top_layer_fs(Seen i) { return ground_layer_fs(i); }
