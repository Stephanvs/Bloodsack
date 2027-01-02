#define PAGE_LAYERS
#include "layer_basis.slangh"
#include "layer_means.slangh"

[shader("fragment")]
Out ground_pages_mean_fs(Seen i) { return layer_mean(i); }
