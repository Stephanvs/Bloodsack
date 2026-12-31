"""Judges what the backend asks of Vulkan, by the rules of the specification. It needs no card and no Vulkan.

    python engine/vulkan/judge.py                 plays the chance games, and judges them and itself
    python engine/vulkan/judge.py FOLDER|FILE...  judges traces that are there already

`trace.blood` writes the traces. The judge goes through each one in the order in which the card got the work, and keeps for
every part of an image and every range of a buffer who wrote it, who read it, and what has waited for that. It finds:

- a read before a write is visible to it, and a write that does not wait for what came before it, with the stages and the
  kinds of access of each barrier
- layouts that differ from what a barrier, a copy, a shader or a pass says, and content that a barrier threw away
- things used for what they were not made for, copies past an end, and sizes of 0
- sets, pipelines, passes and samples that do not fit each other, and commands on the wrong side of a pass
- readings of the clock that nobody took
- for rays: builds that read or write past what is theirs, that are larger than what the size was asked for or have other
  flags, scratch memory that is too small or in the wrong place, a shape that is bent although it was never built or was
  made otherwise, a scene that is asked after a shape in it changed, and barriers for builds on a card without rays

It is no validation layer. It does not know whether the outputs of one shader fit the inputs of the next, what a shader does
with an index, or whether two things lie in the same memory. Of rays it sees neither the corners nor where a thing stands. So
it does not notice a triangle that comes or goes when its shape is bent (03663, 03664), nor a thing whose rows cannot be
turned round (VkTransformMatrixKHR 03799). `gpu.RayThing.is_there` keeps those out. Numbers in brackets are the ends of the layer's own names.

`python engine/vulkan/everywhere.py --judge` lets it look at the engine's own passes on a real card.
"""
import collections, multiprocessing, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Stages.
INDIRECT, VERTEX, FRAGMENT, DEPTH, COLOR, COMPUTE, HOST, ALL = 0x2, 0x8, 0x80, 0x300, 0x400, 0x800, 0x4000, 0x10000
COPY, RESOLVE, BLIT, CLEAR, INDICES, VERTICES = 1 << 32, 1 << 33, 1 << 34, 1 << 35, 1 << 36, 1 << 37
BUILDS = 0x2000000
STAGES = BUILDS | INDIRECT | VERTEX | FRAGMENT | DEPTH | COLOR | COMPUTE | COPY | RESOLVE | BLIT | CLEAR | INDICES | VERTICES
# Kinds of access.
SAMPLED, STORED, WRITES_STORAGE = 1 << 32, 1 << 33, 1 << 34
# Corners and things are read as a shader reads. A shape, a scene and scratch memory have kinds of their own.
AS_A_SHADER, READS_RAYS, WRITES_RAYS = 0x20, 0x200000, 0x400000
READS = AS_A_SHADER | READS_RAYS | 1 | 2 | 4 | 0x80 | 0x200 | 0x800 | SAMPLED | STORED
WRITES = WRITES_RAYS | 0x100 | 0x400 | 0x1000 | WRITES_STORAGE
UNDEFINED, GENERAL, COPY_FROM, COPY_TO, READ_ONLY, ATTACHED, SHOWN = 0, 1, 6, 7, 0x3B9F9490, 0x3B9F9491, 0x3B9ACDEA
LOW = 0xFFFFFFFF
# Bytes of a block of each format, and its side in pixels.
BLOCKS = {9: (1, 1), 16: (2, 1), 37: (4, 1), 43: (4, 1), 44: (4, 1), 50: (4, 1), 64: (4, 1), 76: (2, 1), 83: (4, 1), 97: (8, 1), 98: (4, 1),
          100: (4, 1), 101: (8, 1), 103: (8, 1), 109: (16, 1), 122: (4, 1), 124: (2, 1), 126: (4, 1), 129: (4, 1), 130: (4, 1), 134: (8, 4),
          138: (16, 4), 139: (8, 4), 141: (16, 4), 143: (16, 4), 145: (16, 4), 146: (16, 4)}


def stages(s): return (s & ~ALL) | (STAGES if s & ALL else 0)
def kinds(a): return a | (READS if a & 0x8000 else 0) | (WRITES if a & 0x10000 else 0)
def is_depth(f): return 124 <= f <= 130


class State:
    """Who wrote a range last, who read it since, and what has waited for them."""
    __slots__ = ("stage", "access", "chain", "there", "seen", "by", "group", "reads")

    def __init__(self):
        self.stage = self.access = self.chain = 0; self.there = True; self.seen = (); self.by = ""; self.group = None; self.reads = ()

    def copy(self):
        s = State()
        for k in State.__slots__: setattr(s, k, getattr(self, k))
        return s

    def touched(self): return bool(self.by or self.reads)

    def barrier(self, from_, what, to, then):
        if self.by and self.chain & from_:
            # The write leaves its caches when the barrier names its stage and its kind.
            if not self.there and self.stage & from_ and self.access & what == self.access: self.there = True
            self.chain |= to
            # Only what is new, or thousands of barriers would pile up.
            if self.there and not any(d & to == to and k & then == then for d, k in self.seen):
                self.seen = tuple(p for p in self.seen if p[0] & to != p[0] or p[1] & then != p[1]) + ((to, then),)
        if self.reads: self.reads = tuple((s, c | to if c & from_ else c) for s, c in self.reads)

    def read(self, stage, access, what, bad):
        if self.by:
            for b in range(40):
                if stage >> b & 1 and not (self.there and any(d >> b & 1 and access & k == access for d, k in self.seen)):
                    bad("a read that does not see the write before it: " + what, "written by " + self.by); break
        self.reads = tuple(r for r in self.reads if r[0] != stage) + ((stage, stage),)

    def write(self, stage, access, what, bad, group=None):
        if self.by and not (group and self.group is group) and (not self.there or self.chain & stage != stage):
            bad("a write that does not wait for the write before it: " + what, "written by " + self.by)
        for s, c in self.reads:
            if c & stage != stage: bad("a write that does not wait for a read: " + what, f"read in stage {s:x}")
        self.reads = (); self.stage = self.chain = stage; self.access = access; self.there = False; self.seen = (); self.by = what; self.group = group

    def turn(self, from_, what, to, then, name, bad):
        """A change of layout is a write too."""
        if self.by and not self.chain & from_: bad("a change of layout that does not wait for the write before it " + name, "written by " + self.by)
        elif self.by and not self.there and self.access & what != self.access: bad("a change of layout before the write is there " + name, "written by " + self.by)
        for s, c in self.reads:
            if not c & from_: bad("a change of layout that does not wait for a read " + name, f"read in stage {s:x}")
        self.reads = (); self.stage = self.chain = to; self.access = 0; self.there = True; self.seen = ((to, then),); self.by = "a change of layout"; self.group = None


class Spans:
    """States for the ranges of a buffer in bytes, or of one slice of a mip in rows. They split where something ends."""
    __slots__ = ("cuts", "states")

    def __init__(self, length): self.cuts = [0, max(length, 1)]; self.states = [State()]

    def over(self, a, b):
        for x in (a, b):
            if x in self.cuts or x >= self.cuts[-1]: continue
            i = next(k for k, c in enumerate(self.cuts) if c > x)
            self.cuts.insert(i, x); self.states.insert(i, self.states[i - 1].copy())
        return [s for c, s in zip(self.cuts, self.states) if a <= c < b]

    def all(self): return self.states


class Image:
    def __init__(self, flags, shape, format_, w, h, d, mips, layers, samples, usage, window=False):
        self.format, self.w, self.h, self.d, self.mips, self.layers, self.samples, self.usage, self.window = format_, w, h, d, mips, layers, samples, usage, window
        parts = [(m, l) for m in range(mips) for l in range(layers)]
        self.layout = {k: UNDEFINED for k in parts}
        self.spans = {k: Spans(self.size(k[0])[1] * self.size(k[0])[2]) for k in parts}
        # Whether something was drawn or copied there, and whether a barrier threw that away.
        self.filled, self.lost = {k: False for k in parts}, {k: False for k in parts}

    def size(self, mip): return max(self.w >> mip, 1), max(self.h >> mip, 1), max(self.d >> mip, 1)


class Judge:
    def __init__(self, path):
        self.path, self.line, self.faults, self.first = path, 0, collections.Counter(), {}
        self.submissions = self.commands = 0
        # Where uniforms may start.
        self.align = 256
        # Shapes and scenes for rays, what the last question about sizes gave, and what lies at which address of the card.
        self.rays, self.ray_sizes, self.ray_places, self.addresses, self.scratch_align = {}, None, {}, {}, 128
        # Whether the device was opened with rays.
        self.has_rays = False
        self.buffers, self.images, self.views, self.set_layouts, self.layouts, self.sets = {}, {}, {}, {}, {}, {}
        self.pipes, self.lists, self.chains, self.clocks, self.about = {}, {}, {}, {}, {}

    def bad(self, what, more=""):
        self.faults[what] += 1
        self.first.setdefault(what, f"{self.path}:{self.line} {more}")

    def find(self, table, x, what):
        got = table.get(x)
        if got is None: self.bad(f"{what} that is not there is used")
        return got

    def need(self, image, usage, what):
        if not image.usage & usage: self.bad(f"an image was not made for {what}")

    def parts(self, image, mip, mips, layer, layers):
        for m in range(mip, mip + mips):
            for l in range(layer, layer + layers):
                if (m, l) in image.layout: yield (m, l)
                else: self.bad("a mip or a layer that an image lacks")

    def run(self, lines):
        for line in lines:
            self.line += 1
            words = line.split()
            if not words: continue
            if words[0] == "c":
                self.lists.setdefault(int(words[1]), []).append([words[2]] + [w if w == ":" else float(w) if "." in w else int(w) for w in words[3:]])
            else: getattr(self, "on_" + words[0])([w if w == ":" else int(w) for w in words[1:]])
        return self

    def on_limits(self, a): self.align = max(a[0], 1)

    # What is made.
    def on_buffer(self, a):
        if a[1] == 0: self.bad("a buffer of 0 bytes (00912)")
        # Staging memory, downloads and uniforms are the ones that the processor reads or writes.
        self.buffers[a[0]] = dict(bytes=a[1], usage=a[2], host=a[2] in (1, 16), spans=Spans(a[1]))
    def on_raylimits(self, a): self.scratch_align = max(a[0], 1)
    def on_address(self, a): self.addresses[a[0]] = a[1]
    def on_device(self, a): self.has_rays = a[0] == 1
    # Allocation accounting is consumed by ray_memory.py; this judge tracks resource use instead.
    def on_memory(self, a): pass
    def on_freememory(self, a): pass
    def on_raysizes(self, a):
        (_, sizes), (_, (type_, flags)), (_, counts) = self.groups(a)
        self.ray_sizes = dict(sizes=sizes, type=type_, flags=flags, counts=counts)
    def on_raysat(self, a): self.ray_places[a[1]] = a[0]
    def on_rays(self, a):
        b = self.find(self.buffers, a[1], "a buffer")
        if not b: return
        if not b["usage"] & 0x100000: self.bad("a buffer was not made for rays (03614)")
        if a[2] % 256 or a[2] + a[3] > b["bytes"]: self.bad("rays past the end of their buffer (03616)")
        # The size was asked for just before.
        self.rays[a[0]] = dict(buffer=a[1], at=a[2], bytes=a[3], type=a[4], asked=self.ray_sizes, version=0, made=None, holds=None)
        if a[3] < self.ray_sizes["sizes"][0]: self.bad("rays with less room than they need")
    def on_image(self, a): self.images[a[0]] = Image(*a[1:])
    def on_view(self, a): self.views[a[0]] = dict(zip(("image", "shape", "format", "aspect", "mip", "mips", "layer", "layers"), a[1:]))
    def on_setlayout(self, a): self.set_layouts[a[0]] = [(a[z] & LOW, a[z] >> 32, a[z + 1] & LOW, a[z + 1] >> 32) for z in range(1, len(a), 3)]
    def on_layout(self, a): self.layouts[a[0]] = a[1:]
    def on_set(self, a): self.sets[a[0]] = dict(layout=a[1], data=[])
    def on_update(self, a):
        if len(a) - 1 != 3 * len(self.set_layouts[self.sets[a[0]]["layout"]]): self.bad("a set gets more or fewer things than its layout has")
        self.sets[a[0]]["data"] = a[1:]
    def on_gpipe(self, a):
        head, formats, samples, vertices = [list(g) for k, g in self.groups(a)][:4]
        self.pipes[head[0]] = dict(layout=head[1], colors=formats[2:], depth=formats[1], samples=samples[2] >> 32, slots=vertices[2] >> 32)
    def on_cpipe(self, a): self.pipes[a[0]] = dict(layout=a[1])
    def on_commands(self, a): self.lists[a[0]] = []
    def on_queries(self, a): self.clocks[a[0]] = {}
    def on_chainof(self, a): self.about[a[0]] = a[1:]
    def on_chain(self, a):
        format_, w, h, usage = self.about[a[0]]
        self.chains[a[0]] = a[1:]
        for x in a[1:]: self.images[x] = Image(0, 1, format_, w, h, 1, 1, 1, 1, usage, True)

    @staticmethod
    def groups(a):
        out, now = [], []
        for x in a:
            if x == ":": out.append(now); now = []
            else: now.append(x)
        return list(enumerate(out + [now]))

    # What is done at once.
    def on_destroy(self, a):
        for x in self.chains.pop(a[0], []): self.images.pop(x, None)
        self.rays.pop(a[0], None); self.addresses.pop(a[0], None)
        self.buffers.pop(a[0], None); self.images.pop(a[0], None); self.views.pop(a[0], None)
    def on_begin(self, a): self.lists[a[0]] = []
    def on_end(self, a): pass
    def on_reset(self, a): pass
    def on_readq(self, a):
        states = [self.clocks[a[0]].get(z) for z in range(a[1], a[1] + a[2])]
        if None in states: self.bad("a reading of the clock that was never reset is fetched (09401)")
        elif "reset" in states: self.bad("a reading of the clock that nobody took is fetched")
    def on_present(self, a):
        image = self.images[self.chains[a[0]][a[1]]]
        if image.layout[(0, 0)] != SHOWN: self.bad("a picture is shown in another layout")
        image.spans[(0, 0)] = Spans(image.h)
    def on_submit(self, a):
        self.submissions += 1
        lists = self.groups(a)[1][1]
        for z in range(0, len(lists), 4): self.play(self.lists[lists[z + 2]])
        for b in self.buffers.values():
            if b["usage"] != 2: continue
            for s in b["spans"].all():
                if s.by and s.group != "told" and not any(d & HOST and k & 0x2000 for d, k in s.seen): self.bad("a download that the processor does not see")
                s.group = "told"

    # What a list does.
    def play(self, commands):
        self.inside, self.pipe, self.bound, self.vertices, self.index, self.group = None, [0, 0], [{}, {}], [], None, object()
        for c in commands:
            self.commands += 1
            name, a = c[0], c[1:]
            if name in ("resetq", "fill", "copyb", "b2i", "i2b", "blit", "barrier", "render", "dispatch", "dispatchn", "raybuild") and self.inside: self.bad(name + " inside of a pass")
            if name in ("draw", "drawi", "drawn", "endrender") and not self.inside: self.bad(name + " outside of a pass")
            getattr(self, "do_" + name)(a)
        if self.inside: self.bad("a list ends inside of a pass")

    def do_resetq(self, a):
        for k in range(a[1], a[1] + a[2]): self.clocks[a[0]][k] = "reset"
    def do_writeq(self, a):
        if self.clocks[a[0]].get(a[1]) != "reset": self.bad("the clock is read into a place that was not reset")
        self.clocks[a[0]][a[1]] = "taken"

    def do_fill(self, a):
        b = self.find(self.buffers, a[0], "a buffer")
        if not b: return
        if not b["usage"] & 2: self.bad("a buffer was not made for zeros")
        for s in b["spans"].all(): s.write(CLEAR, 0x1000, "zeros", self.bad)

    def do_copyb(self, a):
        f, t = self.find(self.buffers, a[0], "a buffer"), self.find(self.buffers, a[1], "a buffer")
        if not f or not t: return
        from_, to, n = a[2:]
        if not f["usage"] & 1 or not t["usage"] & 2: self.bad("a buffer was not made for a copy")
        if n == 0 or from_ + n > f["bytes"] or to + n > t["bytes"]: self.bad("a copy past the end of a buffer")
        if not f["host"]:
            for s in f["spans"].over(from_, from_ + n): s.read(COPY, 0x800, "a copy", self.bad)
        for s in t["spans"].over(to, to + n): s.write(COPY, 0x1000, "a copy", self.bad)

    def rows(self, image, k, y, z, h, d):
        high = image.size(k[0])[1]
        out = []
        for i in range(z, z + d): out += image.spans[k].over(i * high + y, i * high + y + h)
        return out

    def do_b2i(self, a, up=True):
        x, y, layout, offset, aspect, mip, layer, layers, left, top, front, w, h, d = a
        b, image = (self.find(self.buffers, x, "a buffer"), self.find(self.images, y, "an image")) if up else (self.find(self.buffers, y, "a buffer"), self.find(self.images, x, "an image"))
        if not b or not image: return
        what = "an upload" if up else "a download"
        self.need(image, 2 if up else 1, what)
        if image.samples != 1: self.bad(what + " of several samples")
        width, high, deep = image.size(mip)
        size, side = BLOCKS[image.format]
        # The last blocks of a compressed image may stand out.
        if left + w > width or top + h > high or front + d > deep or w == 0 or h == 0: self.bad(what + " past the edge of an image")
        if aspect != (2 if is_depth(image.format) else 1): self.bad(what + " of the wrong aspect")
        n = size * ((w + side - 1) // side) * ((h + side - 1) // side) * d * layers
        if offset % 4 or offset % size or offset + n > b["bytes"]: self.bad(what + " past the end of a buffer", f"{offset} and {n} of {b['bytes']}")
        for k in self.parts(image, mip, 1, layer, layers):
            if image.layout[k] != layout: self.bad(what + " in another layout")
            for s in self.rows(image, k, top, front, h, d):
                if up: s.write(COPY, 0x1000, what, self.bad)
                else: s.read(COPY, 0x800, what, self.bad)
            if up: image.filled[k], image.lost[k] = True, False
            elif image.lost[k]: self.bad("a download of what a barrier threw away")
        if not up:
            for s in b["spans"].over(offset, offset + n): s.write(COPY, 0x1000, what, self.bad)
    def do_i2b(self, a): self.do_b2i(a, False)

    def do_blit(self, a):
        (_, (f, from_layout, t, to_layout, smooth)), (_, p), (_, q) = self.groups(a)
        f, t = self.find(self.images, f, "an image"), self.find(self.images, t, "an image")
        if not f or not t: return
        self.need(f, 1, "a blit"); self.need(t, 2, "a blit")
        if f.samples != 1 or t.samples != 1: self.bad("a blit of several samples (00233, 00234)")
        if (is_depth(f.format) or is_depth(t.format)) and f.format != t.format: self.bad("a blit between depth and something else (00231)")
        elif is_depth(f.format) and smooth: self.bad("a blit of depth that mixes pixels (00232)")
        for image, layout, box, writes in ((f, from_layout, p, False), (t, to_layout, q, True)):
            if tuple(box[4:7]) != image.size(box[1]): self.bad("a blit of another size than the mip")
            for k in self.parts(image, box[1], 1, box[2], box[3]):
                if image.layout[k] != layout: self.bad("a blit in another layout")
                for s in image.spans[k].all():
                    if writes: s.write(BLIT, 0x1000, "a blit", self.bad)
                    else: s.read(BLIT, 0x800, "a blit", self.bad)
                if writes: image.filled[k], image.lost[k] = True, False
                elif image.lost[k]: self.bad("a blit reads what a barrier threw away")

    def do_barrier(self, a):
        (_, _), (_, memory), (_, images) = self.groups(a)
        self.group = object()
        if memory:
            if (memory[2] | memory[4]) & BUILDS and not self.has_rays: self.bad("a barrier for builds of rays on a card without them (10751)")
            from_, what, to, then = stages(memory[2]), kinds(memory[3]), stages(memory[4]), kinds(memory[5])
            for b in self.buffers.values():
                for s in b["spans"].all():
                    if s.touched(): s.barrier(from_, what, to, then)
            for i in self.images.values():
                for spans in i.spans.values():
                    for s in spans.all():
                        if s.touched(): s.barrier(from_, what, to, then)
        seen = set()
        for z in range(0, len(images), 12):
            w = images[z:z + 12]
            from_, what, to, then, old, new = stages(w[2]), kinds(w[3]), stages(w[4]), kinds(w[5]), w[6] & LOW, w[6] >> 32
            image = self.find(self.images, w[8], "an image")
            if not image: continue
            if w[9] & LOW != (6 if image.format in (129, 130) else 2 if is_depth(image.format) else 1): self.bad("a barrier for the wrong aspect")
            for x in (old, new):
                usage = {ATTACHED: 0x30, READ_ONLY: 0x24, COPY_FROM: 1, COPY_TO: 2}.get(x)
                if usage: self.need(image, usage, f"layout {x:x} (03938, 03939)")
            if new == UNDEFINED: self.bad("a barrier to no layout at all")
            for k in self.parts(image, w[9] >> 32, w[10] & LOW, w[10] >> 32, w[11] & LOW):
                if (w[8], k) in seen: self.bad("one part of an image twice in one barrier")
                seen.add((w[8], k))
                if old != UNDEFINED and image.layout[k] != old: self.bad("a barrier from another layout", f"{image.layout[k]:x} is not {old:x}")
                for s in image.spans[k].all():
                    if old == new: s.barrier(from_, what, to, then)
                    else: s.turn(from_, what, to, then, f"from {old:x} to {new:x}", self.bad)
                # A picture of a window holds nothing when it is lent, so there is nothing to throw away.
                if old == UNDEFINED and image.filled[k] and not image.window: image.lost[k] = True
                image.layout[k] = new

    def at_address(self, address, n, usage, what):
        """The buffer at an address of the card, and how far into it. Everything from there on must be inside."""
        for x, start in self.addresses.items():
            b = self.buffers.get(x)
            if b and start <= address < start + b["bytes"]:
                if b["usage"] & usage != usage: self.bad(f"a buffer was not made for {what}")
                if address + n > start + b["bytes"]: self.bad(f"{what} past the end of a buffer")
                return b, address - start
        self.bad(f"{what} at an address where nothing is")

    def ray_states(self, r): return self.buffers[r["buffer"]]["spans"].over(r["at"], r["at"] + r["bytes"]) if r["buffer"] in self.buffers else []

    def do_raybuild(self, a):
        (_, (type_, flags, mode, from_, to, scratch)), (_, counts), (_, parts), (_, things) = self.groups(a)
        r = self.find(self.rays, to, "a shape or a scene")
        if not r: return
        if r["type"] != type_: self.bad("a shape is built as a scene, or a scene as a shape (03699, 03700)")
        # The size holds for these flags, and for so much or less.
        asked = r["asked"]
        if asked["type"] != type_ or asked["flags"] != flags: self.bad("a build with other flags than its size was asked for (10126)")
        if len(asked["counts"]) != len(counts) or any(n > most for n, most in zip(counts, asked["counts"])): self.bad("a build of more than its size was asked for (10126)")
        need = asked["sizes"][2 if mode else 1]
        if scratch % self.scratch_align: self.bad("scratch memory starts in the wrong place (03710)")
        room = self.at_address(scratch, need, 0x20000 | 0x20, "scratch memory")
        if room:
            for s in room[0]["spans"].over(room[1], room[1] + need): s.write(BUILDS, READS_RAYS | WRITES_RAYS, "scratch memory", self.bad)
        made = (flags, tuple(counts), tuple(parts[k * 12 + 11] & LOW for k in range(len(counts))))
        if mode:
            if from_ != to: self.bad("a shape is bent into another one")
            if not r["version"]: self.bad("a shape is bent that was never built (03667)")
            elif r["made"] != made: self.bad("a shape is bent that was built otherwise (03758 to 03768)")
            if not flags & 1: self.bad("a shape is bent that was not made for it (03667)")
        if type_ == 1:
            for k, n in enumerate(counts):
                p = parts[k * 12:k * 12 + 12]
                format_, corners, stride, last = p[5] & LOW, p[6], p[7], p[8] & LOW
                if format_ != 106 or stride % 4 or corners % 4: self.bad("corners that lie where a build cannot read them (03711, 03735)")
                if not n: continue
                if last < n * 3 - 1: self.bad("a build that reads more corners than it says")
                got = self.at_address(corners, n * 3 * stride, 0x20000 | 0x80000, "corners")
                if got:
                    for s in got[0]["spans"].over(got[1], got[1] + n * 3 * stride): s.read(BUILDS, AS_A_SHADER, "corners", self.bad)
        else:
            if parts[6] % 16: self.bad("things that start in the wrong place (03715)")
            if counts[0]: self.at_address(parts[6], counts[0] * 64, 0x20000 | 0x80000, "things")
            if len(things) != counts[0] * 2: self.bad("the trace lacks the things of a scene")
            holds = {}
            for flag, address in zip(things[::2], things[1::2]):
                # 0 stands for no shape at all, and Vulkan allows it.
                x = self.ray_places.get(address); shape = self.rays.get(x)
                if address and not shape: self.bad("a scene with a shape that is not there"); continue
                if not address: continue
                if shape["type"] != 1: self.bad("a scene in a scene")
                if not shape["version"]: self.bad("a scene with a shape that was never built (06707)")
                if flag & ~0xF: self.bad("a thing with flags that mean nothing")
                if x not in holds:
                    for s in self.ray_states(shape): s.read(BUILDS, READS_RAYS, "a shape in a scene", self.bad)
                holds[x] = shape["version"]
            r["holds"] = holds
        for s in self.ray_states(r):
            if mode: s.read(BUILDS, READS_RAYS, "a shape that is bent", self.bad)
            s.write(BUILDS, WRITES_RAYS, "a build", self.bad)
        r["version"] += 1; r["made"] = made

    def asks(self, x, stage):
        """A shader asks a scene, and through it every shape."""
        r = self.find(self.rays, x, "a scene")
        if not r: return
        if r["type"] != 0: self.bad("a shader asks a shape and no scene (03579)")
        if r["holds"] is None: return self.bad("a scene is asked that was never filled")
        for s in self.ray_states(r): s.read(stage, READS_RAYS, "a shader that asks a scene", self.bad)
        for y, version in r["holds"].items():
            shape = self.rays.get(y)
            if not shape: self.bad("a scene is asked, and a shape in it is gone"); continue
            if shape["version"] != version: self.bad("a scene is asked, and a shape in it was built since")
            for s in self.ray_states(shape): s.read(stage, READS_RAYS, "a shader that asks a shape", self.bad)

    def do_render(self, a):
        (_, (w, h)), (_, colors), (_, depth) = self.groups(a)
        self.inside = dict(colors=[], depth=0, samples=set())
        if w == 0 or h == 0: self.bad("a pass over no pixel")
        for color, all_ in ((True, colors), (False, depth)):
            for z in range(0, len(all_), 9):
                x = all_[z:z + 9]
                layout, mode, other, other_layout, load, store = x[3] & LOW, x[3] >> 32, x[4], x[5] & LOW, x[5] >> 32, x[6] & LOW
                if x[2] == 0:
                    self.bad("a target without a view"); self.inside["colors"].append(0); continue
                view = self.find(self.views, x[2], "a view"); image = view and self.find(self.images, view["image"], "an image")
                if not image: continue
                self.need(image, 0x10 if color else 0x20, "drawing into it")
                size = image.size(view["mip"])
                if w > size[0] or h > size[1]: self.bad("a pass that is larger than its target (06079)")
                if view["mips"] != 1 or view["layers"] != 1: self.bad("a target of several mips or layers")
                if color: self.inside["colors"].append(image.format)
                else: self.inside["depth"] = image.format
                self.inside["samples"].add(image.samples)
                stage, access = (COLOR, 0x180) if color else (DEPTH, 0x600)
                # The slices of a volume share one state.
                for k in self.parts(image, view["mip"], 1, 0 if image.d > 1 else view["layer"], 1):
                    if image.layout[k] != layout: self.bad("a target in another layout", f"{image.layout[k]:x} is not {layout:x}")
                    if load == 0 and image.lost[k]: self.bad("a pass keeps what a barrier threw away")
                    if load != 0 and (w, h) != size[:2] and image.lost[k]: self.bad("a barrier threw away more than the pass fills")
                    for s in image.spans[k].all():
                        if load == 0:
                            before = s.reads
                            s.read(stage, access & 0x280, "a target that keeps its content", self.bad)
                            s.reads = before
                        s.write(stage, access & 0x500, "a target", self.bad)
                    image.filled[k], image.lost[k] = store == 0, False
                if not mode: continue
                if image.samples == 1: self.bad("a resolve of one sample (06861)")
                view = self.find(self.views, other, "a view"); to = view and self.find(self.images, view["image"], "an image")
                if not to: continue
                if to.samples != 1: self.bad("a resolve into several samples (06864)")
                if to.format != image.format: self.bad("a resolve into another format (06865)")
                if to.size(view["mip"])[:2] != (w, h): self.bad("a resolve into another size")
                for k in self.parts(to, view["mip"], 1, view["layer"], 1):
                    if to.layout[k] != other_layout: self.bad("a resolve in another layout")
                    for s in to.spans[k].all(): s.write(COLOR, 0x100, "a resolve", self.bad)
                    to.filled[k], to.lost[k] = True, False
        if len(self.inside["samples"]) > 1: self.bad("targets with different numbers of samples")
    def do_endrender(self, a): self.inside = None

    def do_pipe(self, a): self.pipe[a[0]] = a[1]
    def do_sets(self, a):
        (_, head), (_, offsets) = self.groups(a)
        point, layout, first, sets = head[0], head[1], head[2], head[3:]
        used = 0
        for n, x in enumerate(sets):
            k, got, want = first + n, self.sets[x], self.layouts[layout][first + n]
            if got["layout"] != want: self.bad("a set of another layout")
            for i in range(sum(1 for t in self.set_layouts[want] if t[1] == 8)):
                b = self.find(self.buffers, got["data"][i * 3], "a buffer")
                if offsets[used] % self.align: self.bad("uniforms that start in the wrong place")
                if b and offsets[used] + got["data"][i * 3 + 2] > b["bytes"]: self.bad("uniforms past the end of their buffer")
                used += 1
            self.bound[point][k] = (x, layout)
            for z in [z for z in self.bound[point] if z > k and self.layouts[self.bound[point][z][1]][:k + 1] != self.layouts[layout][:k + 1]]: del self.bound[point][z]
        if used != len(offsets): self.bad("more or fewer offsets than uniforms")
    def do_vertices(self, a):
        self.vertices = a
        for x in a:
            b = self.find(self.buffers, x, "a buffer")
            if b and not b["usage"] & 0x80: self.bad("a buffer was not made for vertices")
    def do_indices(self, a):
        self.index = self.find(self.buffers, a[0], "a buffer")
        if self.index and not self.index["usage"] & 0x40: self.bad("a buffer was not made for indices")
    def do_viewport(self, a):
        if not a[0] > 0: self.bad("a viewport without a width")
    def do_scissor(self, a):
        if a[0] < 0 or a[1] < 0: self.bad("a scissor that starts outside")

    def whole(self, b, stage, access, what):
        for s in b["spans"].all(): s.read(stage, access, what, self.bad)
    def do_draw(self, a, indexed=False):
        p = self.pipes.get(self.pipe[0])
        if not p: return self.bad("a draw without a pipeline")
        if self.inside:
            if self.inside["colors"] != p["colors"]: self.bad("a pipeline and a pass with different colours (06179, 08910)", f"{self.inside['colors']} and {p['colors']}")
            if self.inside["depth"] != p["depth"]: self.bad("a pipeline and a pass with different depth (08914)", f"{self.inside['depth']} and {p['depth']}")
            if self.inside["samples"] and self.inside["samples"] != {p["samples"]}: self.bad("a pipeline and a pass with different samples (07285)")
        if len(self.vertices) < p["slots"]: self.bad("a draw without all its vertices")
        for x in self.vertices[:p["slots"]]:
            if x in self.buffers: self.whole(self.buffers[x], VERTICES, 4, "vertices")
        if indexed and not self.index: self.bad("a draw without its indices")
        elif indexed: self.whole(self.index, INDICES, 2, "indices")
        self.reads(p, 0)
    def do_drawi(self, a): self.do_draw(a, True)
    def do_drawn(self, a):
        self.arguments(a[0], a[1], a[2] * a[3])
        self.do_draw(a, a[4] == 1)
    def do_dispatch(self, a):
        p = self.pipes.get(self.pipe[1])
        if p: self.reads(p, 1)
        else: self.bad("a dispatch without a pipeline")
    def do_dispatchn(self, a):
        self.arguments(a[0], a[1], 12)
        self.do_dispatch(a)
    def arguments(self, x, at, n):
        b = self.find(self.buffers, x, "a buffer")
        if not b: return
        if not b["usage"] & 0x100: self.bad("a buffer was not made for arguments")
        if at % 4 or at + n > b["bytes"]: self.bad("arguments past the end of their buffer")
        for s in b["spans"].over(at, at + n): s.read(INDIRECT, 1, "arguments", self.bad)

    def reads(self, p, point):
        """What the shaders of a draw or a dispatch read and write through their sets."""
        for k, want in enumerate(self.layouts[p["layout"]]):
            slots = self.set_layouts[want]
            if not slots: continue
            if k not in self.bound[point] or self.layouts[self.bound[point][k][1]][:k + 1] != self.layouts[p["layout"]][:k + 1]:
                self.bad("a draw or a dispatch without one of its sets"); continue
            data = self.sets[self.bound[point][k][0]]["data"]
            for n, (_, kind, _, stage) in enumerate(slots):
                d, stage, writes = data[n * 3:n * 3 + 3], {1: VERTEX, 16: FRAGMENT, 32: COMPUTE}[stage], point == 1 and k == 1
                if kind in (1, 3):
                    view = self.find(self.views, d[1], "a view"); image = view and self.find(self.images, view["image"], "an image")
                    if not image: continue
                    self.need(image, 4 if kind == 1 else 8, "a shader that reads it so")
                    if kind == 3 and d[2] != GENERAL: self.bad("a texture without a sampler in another layout (04152)")
                    if is_depth(image.format) and view["aspect"] not in (2, 4): self.bad("depth and stencil at once in a set (01976)")
                    if image.d > 1 and view["shape"] != 2: self.bad("a flat view of a volume in a set (06713)")
                    for x in self.parts(image, view["mip"], view["mips"], view["layer"], view["layers"]):
                        if image.layout[x] != d[2]: self.bad("a shader looks at an image in another layout (00344)", f"{image.layout[x]:x} is not {d[2]:x}")
                        for s in image.spans[x].all():
                            if writes: s.write(stage, WRITES_STORAGE, "a compute shader", self.bad, self.group)
                            else: s.read(stage, SAMPLED if kind == 1 else STORED, "a shader that looks at an image", self.bad)
                        if writes: image.filled[x], image.lost[x] = True, False
                        elif image.lost[x]: self.bad("a shader looks at what a barrier threw away")
                elif kind == 1000150000: self.asks(d[0], stage)
                elif kind == 7:
                    b = self.find(self.buffers, d[0], "a buffer")
                    if not b: continue
                    if not b["usage"] & 0x20: self.bad("a buffer was not made for a shader")
                    if d[1] + d[2] > b["bytes"] or d[2] == 0: self.bad("a shader gets more of a buffer than there is")
                    for s in b["spans"].over(d[1], d[1] + d[2]):
                        if writes: s.write(stage, WRITES_STORAGE, "a compute shader", self.bad, self.group)
                        else: s.read(stage, STORED, "a shader that reads a buffer", self.bad)
                elif kind == 8:
                    b = self.find(self.buffers, d[0], "a buffer")
                    if b and not b["usage"] & 0x10: self.bad("a buffer was not made for uniforms")


def judge_file(path):
    with open(path, encoding="utf-8") as f: j = Judge(os.path.basename(path)).run(f)
    return j.submissions, j.commands, j.faults, j.first


def judge_all(paths, quiet=False):
    """Judges files beside each other. Gives how many submissions and commands there were, and the faults."""
    faults, first, submissions, commands = collections.Counter(), {}, 0, 0
    with multiprocessing.Pool(min(8, os.cpu_count() or 1)) as pool:
        for s, c, f, one in pool.imap(judge_file, paths):
            submissions += s; commands += c; faults += f
            for k, v in one.items(): first.setdefault(k, v)
    if not quiet:
        for k, n in faults.most_common(): print(f"{n:6} times {k}\n             first in {first[k]}")
        print(f"{len(paths)} traces with {submissions} submissions and {commands} commands: {sum(faults.values()) or 'no'} faults")
    return submissions, commands, faults


# Changes that spoil a good trace, and a word of the fault that each must show.
SPOILS = [
    ("no barrier at all", r"^c \d+ barrier .*\n", "", "layout"),
    ("barriers that make nothing visible", r"^(c \d+ barrier : \d+ \d+ \d+ \d+ \d+) \d+", r"\1 0", "does not see"),
    ("barriers that wait for no compute shader", r"^(c \d+ barrier : \d+ \d+) (\d+)", lambda m: f"{m.group(1)} {int(m.group(2)) & ~COMPUTE}", "does not"),
    ("passes that never end", r"^c \d+ endrender\n", "", "inside of a pass"),
    ("copies of nothing", r"^(c \d+ copyb \d+ \d+ \d+ \d+) \d+", r"\1 0", "past the end"),
    ("sets that are not bound", r"^c \d+ sets .*\n", "", "without one of its sets"),
    ("a clock that is not reset", r"^c \d+ resetq .*\n", "", "not reset"),
    ("images without a use", r"^(image .*) \d+$", r"\1 0", "not made for"),
    ("barriers that wait for no build", r"^(c \d+ barrier : \d+ \d+) (\d+)", lambda m: f"{m.group(1)} {int(m.group(2)) & ~BUILDS}", "shape"),
    ("builds of more triangles than their size was asked for", r"^(c \d+ raybuild 1 \d+ \d+ \d+ \d+ \d+ :) (\d+)", lambda m: f"{m.group(1)} {int(m.group(2)) + 200}", "more than its size"),
    ("builds of more things than their size was asked for", r"^(c \d+ raybuild 0 \d+ \d+ \d+ \d+ \d+ :) (\d+)", lambda m: f"{m.group(1)} {int(m.group(2)) + 7}", "more than its size"),
    ("builds with other flags", r"^(c \d+ raybuild \d+) (\d+)", lambda m: f"{m.group(1)} {int(m.group(2)) ^ 8}", "other flags"),
    ("cards whose rays are off", r"^device 1", "device 0", "without them"),
    ("scratch memory in the wrong place", r"^(c \d+ raybuild \d+ \d+ \d+ \d+ \d+) (\d+)", lambda m: f"{m.group(1)} {int(m.group(2)) + 8}", "wrong place"),
    ("shapes that are only ever bent", r"^(c \d+ raybuild 1 \d+) 0", r"\1 1", "never built"),
    ("scenes with things of nobody", r"^(c \d+ raybuild 0 .* : .* : .* : \d+) \d+", r"\1 77", "not there"),
]


def prove(paths, base):
    """The judge has to notice each of `SPOILS`, or its word would be worth nothing."""
    missed = 0
    for i, (name, find, put, word) in enumerate(SPOILS):
        folder = os.path.join(base, f"spoiled{i}"); os.mkdir(folder); out = []
        for p in paths:
            with open(p, encoding="utf-8") as f: text = f.read()
            out.append(os.path.join(folder, os.path.basename(p)))
            with open(out[-1], "w", encoding="utf-8", newline="\n") as f: f.write(re.sub(find, put, text, flags=re.M))
        faults = judge_all(out, True)[2]
        seen = sum(n for k, n in faults.items() if word in k)
        print(f"{'noticed' if seen else 'MISSED'}: {name}, {seen} times")
        missed += not seen
    return missed


def store_of():
    """The store that `BLOOD_DB` names, seen from where this was started. `blood` runs in another folder."""
    return ["--db", os.path.abspath(os.environ["BLOOD_DB"])] if "BLOOD_DB" in os.environ else []


def remove(folder):
    """Deletes a folder of ours. Windows needs the prefix for the long paths of a store for compiled code."""
    shutil.rmtree(("\\\\?\\" if os.name == "nt" else "") + os.path.abspath(folder), ignore_errors=True)
    if os.path.exists(folder): print("could not delete all of " + folder)


def main():
    if len(sys.argv) > 1:
        paths = [os.path.join(p, f) for p in sys.argv[1:] if os.path.isdir(p) for f in os.listdir(p) if f.endswith(".trace")] + [p for p in sys.argv[1:] if os.path.isfile(p)]
        if not paths: sys.exit("judge.py: there is no trace in " + " ".join(sys.argv[1:]))
        sys.exit(1 if judge_all(sorted(paths, key=os.path.getsize, reverse=True))[2] else 0)
    base = tempfile.mkdtemp(prefix="vulkan-judge-")
    try:
        folder = os.path.join(base, "traces"); os.mkdir(folder)
        store = store_of()
        env = dict(os.environ, BLOODSACK_VULKAN_TRACE=folder.replace("\\", "/"), BLOOD_NO_VERDICT_CACHE="1")
        run = subprocess.run(["blood", *store, "test", "engine/vulkan", "-k", "chance"], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if run.returncode: sys.exit("judge.py: the chance games fail before anything is judged\n" + run.stdout[-3000:] + run.stderr[-2000:])
        paths = sorted((os.path.join(folder, f) for f in os.listdir(folder)), key=os.path.getsize, reverse=True)
        submissions, _, faults = judge_all(paths)
        if submissions < 1000: sys.exit("judge.py: too little was played to say anything")
        missed = prove(paths[:12], base)
        sys.exit(1 if faults or missed else 0)
    finally: remove(base)


if __name__ == "__main__":
    main()
