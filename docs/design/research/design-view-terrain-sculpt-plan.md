# Sculpting ground in the stopped game

Original plan. [Ordinary sculpting A](design-view-ordinary-sculpt.md) is now
implemented. [Paged sculpting B](design-view-paged-sculpt.md) remains a proposal
for agreement; it changes no paged code or storage.

## Where authored edits live

Use a small, versioned text edits asset beside the level, named for its ground
instance. Heights from code or a picture remain the base. Bind the asset to one
source revision, grid spacing and local origin. Record final changed vertices,
hole cells and material weights, sorted by chunk and coordinate. Returning a
sample to its base value removes its record; brush motions are not the format.
One gesture is one Undo step, just as for tiles.

The header fingerprints the base samples and identifies their source asset or
code recipe. A changed base refuses the whole overlay before applying it.
Rebasing authored edits is an explicit reviewed operation. Use source-local
fine-grid coordinates before entity transforms. Resolve falloff and smoothing
to deterministic sample values before recording, without GPU readback.

## Review and Save

Git shows coordinate records with old and new values. The inspector's review
adds counts and bounds per chunk. Retain comments and unchanged records. Specify
height precision in metres, the existing eight-bit material precision, and
bounds in the format; choose them against accuracy tests before implementation.
Do not silently round the base.

Save uses the level editor's existing compare-before-replace host transaction.
An external edit refuses and leaves both versions available. Do not write a
generated height image, a code expression, a parent page or its halo. Ordinary
replay carries bounded changed-sample packets and required asset replies, so it
needs neither an editor nor writable storage.

## What the author writes

Create or load the base as today, bind one edits asset to it, and wait for that
asset before exposing the ground as ready. The proposed loader checks and
applies the overlay at a fixed tick. Existing ground drawing and physics calls
then see the changed samples. Without this binding, the inspector shows the
ground and names the missing binding before sculpting or Save. Custom lights,
navigation and gameplay derived from heights retain their documented rebuild
path.

For paged ground, the asset is an overlay input to the existing page builder.
Rebuild changed fine cores and affected parents and halos, then publish a new
immutable source index. Before a brush changes anything, pin its fine chunks
and smoothing halo and reserve reply, collision and Undo bytes. Waiting refuses
the gesture; a resident coarse parent cannot stand in for unread fine samples.

## Relation to saved worlds

`GroundStream.open_saved` stores the player's durable changes, with immutable
roots, history limits and slot ownership. Its binary objects are not the Git
review format for authored terrain. Apply authored edits to the immutable base
first; the player's slot remains a separate overlay guarded by that revision.
Exporting a saved world for authors is an explicit conversion and review.

Slice 10 owns paged storage. Before implementation, agree through the
coordinator on the revision guard, canonical ownership of shared vertices,
reservations and conversion from text records to existing fine cores. This plan
changes no page, checkpoint or durable-root storage.
