#!/bin/sh
# Usage: sh engine/gpu/from_platform.sh FILE...
#
# Moves passes written against `platform.Gpu` to the engine's contract. It renames what moved from
# `platform` to `gpu` and `render`, and running it twice changes nothing more. The compiler points at what
# is left to do by hand:
# - `g.attach(window)` is `platform.attach(g, window)`, and gives a `gpu.Surface`
# - `c.window_texture(window, format)` is `c.next_picture(surface)`
# Then list `gpu` under `deps` in package.blood and run `blood run tools/shaders/shaders.blood`.
#
# In a file that opens a window or a device, or provides the platform, functions keep `platform.Native`, which includes the
# contract, and can fail with both errors, because a call can fail in either package. A file that opens nothing holds only passes, and those need
# `gpu.Driver` and no platform.
set -eu
# One process for all files. The device was called `gpu`, which would hide the package of that name, so it
# becomes `g`, or `device` in a file that has a `g` already.
exec perl -e '
	my $moved = join "|", qw(Format BufferUse TextureUse Shape TextureSpec SamplerSpec Compare Attribute VertexSlot
		Blend Output DepthTest Primitive Cull Stage Shader GraphicsSpec Gpu Buffer Texture Sampler Pipeline
		ComputePipeline Commands RenderPass ComputePass ColorTarget DepthTarget Sampled TextureWrite Draw
		DrawIndexed Staging Slice Download matrix depth_fs);
	for my $path (@ARGV) {
		open my $in, "<:raw", $path or die "from_platform: cannot read $path\n";
		my @lines = <$in>;
		close $in;
		my $code = join "", grep { !m{^\s*//} } @lines;
		my $name = $code =~ /(?<![\w."])g(?![\w"])/ && $code =~ /\bplatform\.Gpu\b|\blet gpu =/ ? "device" : "g";
		for (@lines) {
			next if m{^\s*//};
			s/(?<![\w.])gpu(?=\.(?!$moved\b|Driver\b|Error\b|Checked\b|Sim\b)[a-z]|[,)\]]|: platform\.Gpu\b)/$name/g;
			s/\blet gpu =/let $name =/;
		}
		my $all = join "", @lines;
		$all =~ s/\bplatform\.Gpu\.open\(/platform.open_gpu(/g;
		$all =~ s/\b(g|device)\.driver\(\)/$1.caps().driver/g;
		$all =~ s/\b(g|device)\.name\(\)/$1.caps().card/g;
		$all =~ s/\bplatform\.($moved)\b/gpu.$1/g;
		$all =~ s/\bplatform\.(Flat|Font|Glyph|stroke_distance|linear)\b/render.$1/g;
		if ($all =~ /\bplatform\.(start|stop|open_gpu|Window|Speaker|Desktop|Platform)\b|provide \{[^}]*\bplatform\.Native\b/) {
			$all =~ s/fails \{([^}]*)\bplatform\.Error\b(?![^}]*gpu\.Error)([^}]*)\}/fails {$1platform.Error, gpu.Error$2}/g;
			$all =~ s/\bplatform\.Error \{ what, why \} =>/platform.Error { what, why } | gpu.Error { what, why } =>/g;
		} else {
			$all =~ s/\bplatform\.Native\b/gpu.Driver/g;
			$all =~ s/\bplatform\.Error\b/gpu.Error/g;
		}
		open my $out, ">:raw", $path or die "from_platform: cannot write $path\n";
		print $out $all;
		close $out;
	}
' "$@"
