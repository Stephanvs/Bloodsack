#include "layer_basis.slangh"
#include "layer_means.slangh"

[shader("fragment")]
Out ground_mean_fs(Seen i) { return layer_mean(i); }
