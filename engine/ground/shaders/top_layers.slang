#define GROUND_TOP_ONLY
#include "layers.slang"

[shader("fragment")]
Out ground_top_layer_fs(Seen i) { return ground_layer_fs(i); }
