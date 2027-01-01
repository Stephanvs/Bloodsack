# Paged ground update cost

This CPU-only fixture opens no window or sound device. It reads a checked directory for a logical
16.384 km world, requests the 266 pages around its centre, and leaves four page reads outstanding.
It generates no page bodies and writes no terrain files. The viewer moves inside its current
fine page. Each printed sample measures 256 complete `follow` calls after 32 warm-up calls;
there are eight samples per process. This measures a waiting source, not a fully resident world.

```sh
blood build ground_follow_check.main -o build/ground-follow
build/ground-follow
```

Compare before and after binaries in alternating order and keep the raw sample arrays. Source
selection still has work when a player crosses a page boundary or an answer arrives. These
numbers do not measure graphics, collision or walking deadlines.
