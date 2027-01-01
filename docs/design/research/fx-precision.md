# Particle CPU and GPU dot precision

Blood 0.0.30 widens the math package's Vec3 dot intermediates to f64. The
particle shader already uses its explicit f32 `dot_of`; the CPU collision
projection must use the same operations. A small difference changes a bounce,
and the later particle trajectory no longer agrees bit for bit.

The hill effect in `examples/vfx_check/simulate_tests.blood` exposed this. It
combines sampled sloping ground, a tilted wall, gravity, friction and children
born on collision. CPU `fx.strike` now uses a private f32 dot for velocity and
force projections onto the normal. `Flat.free_pull` uses it for the same
projection when finding free motion. Two shader-facing vfx view and distance
checks use their own private f32 helper too. No shader or test tolerance changed.

The existing native regression compares every sixth step of 120, at budgets
20,000, 700 and 150, on Direct3D12 and Vulkan. It requires both `wrong == 0`
and `inexact == 0`, checks live counts, and proves the constrained budgets
actually fill and discard particles. Both tests pass: six runs and 120 parity
checkpoints. The preserved patch also passed all 76 fx and eight vfx tests.
The selected-file dot guard now covers these CPU modules without changing
unrelated approximate vector calculations. Full verification remains pending CI.
