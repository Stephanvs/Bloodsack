# Ward material audit

These are the values in the WebGL scene. They are estimates for this artwork. No physical samples were measured. The optical coefficients for the blood are tuned to the size of the hero model.

## Surface settings

Roughness is Three.js perceptual roughness. The ranges below include the green channel of each generated roughness map, rounded to two decimals, before mip filtering. Metalness is zero except where indicated. IOR denotes index of refraction.

| Surface | Roughness | Material response |
| --- | --- | --- |
| Hook and eye | 0.21 | Polished stainless steel, metalness 1 |
| Bed rails, poles, pipes and fittings | 0.23–0.93 | Exposed steel has metalness 1. Oxide has metalness 0 and increases roughness. |
| Painted frames | 0.32–0.66 | Paint covers the conductor underneath |
| Enamel doors and wall panels | 0.28–0.59 | Darker, rougher chipped patches |
| Powder-coated drawers and bed ends | 0.26–0.54 | Coated metal |
| Corroded surfaces | 0.82–0.96 | Iron oxide |
| Plaster and ceiling board | 0.81–0.95 and 0.79–0.93 | Granular relief and water staining |
| Floor | 0.10–0.75 | Wet patches use a local planar reflection |
| Dried splashes | 0.28–0.80 | An opacity mask defines the splatter. Pooled centres reflect more sharply than dried edges. |
| Bedding and curtains | 0.86–0.93 | Woven relief, sheen 0.34 and sheen roughness 0.73 |
| Monitor and door glass | 0.10–0.42 | Dust around the edges and vertical streaks soften reflections locally |
| ABS housings | 0.37–0.68 | Yellowing, scuffed plastic |
| Cables, wheels and gaskets | 0.52–0.90 | Worn rubber with smoother contact patches |
| Loose paper | 0.63–0.96 | Fibres, creases and damp patches |
| Daylight panes and fluorescent tubes | 0.40–0.73 and 0.25–0.45 | Dirt on the diffuser attenuates emission |
| Alarm indicators and CRT lines | 0.21–0.39 and 0.18–0.32 | Textured emission. The CRT lines and their glow flicker together, independently for each cart. |
| Clear tubing and frosted ports | 0.18 and 0.37 | PVC IOR 1.52 and polypropylene IOR 1.49 |
| Blood surface and infusion line | 0.17 and 0.26 | IOR 1.36 |
| Pouch and label | 0.07–0.11 and 0.83 | PVC IOR 1.52. Welds and unresolved folds broaden the highlights. |

## Pouch deformation

The [attachment and closed membrane examples in Physika](https://github.com/voyager-so/physika/blob/main/docs/constraints-in-five-examples.md) inspired the browser simulation. Two 11 × 17 grids share their perimeter and hang from one point at the eyelet. At 120 Hz, the solver limits stretch, shear and bending, then redistributes pressure to preserve the pouch's resting volume. The lower weld can tilt while keeping the ports together.

A drag pulls on the original patch of plastic. Compression there displaces the liquid in the depth-averaged fluid model. The label and droplets stay in material coordinates as the sheets flex. The solver uses approximate stiffness and damping for the artwork and only checks separation between corresponding points on the two sheets.

On devices that require permission, tapping the bag requests motion access. The first reading sets the neutral front-to-back angle. Rotating the screen or returning to the page recalibrates it. Tilting moves the hook and pouch, while a quick push or pull adds a temporary inertial force along the screen normal. The camera follows only the steady tilt. Reduce Motion disables sensor input and leaves direct manipulation available.

## Whole-blood flow

The simulation treats the contents as fresh whole blood. The filled part of the mesh encloses about 0.042 cubic scene units. At 0.22 metres per unit that corresponds to about 448 mL, close to the printed 450 mL. The liquid spans about 11 cm. Its active wave depth is a modelling approximation of 3.5 cm.

The [Carreau model in Aali et al., equation 4 and tables 1–2](https://pmc.ncbi.nlm.nih.gov/articles/PMC11401194/) gives the dynamic viscosity at the local shear rate. The low and high shear limits are 56 and 3.45 mPa·s, with a time constant of 3.313 s and exponent parameter of 0.3568. Dividing by the assumed density of 1,050 kg/m³ gives the kinematic viscosity used in the flow calculation.

The tests compare the curve against all eight reference intervals reported by [Yoon et al., table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC13259933/) for 438 adults. Three points illustrate how the liquid thins as the shear rate rises.

| Shear rate (s⁻¹) | Measured reference interval (mPa·s) | Model (mPa·s) |
| ---: | ---: | ---: |
| 1 | 20.83–38.50 | 27.10 |
| 10 | 6.03–9.65 | 8.98 |
| 300 | 3.74–5.50 | 4.07 |

The 36 × 12 grid updates at 720 Hz. Differences in neighbouring velocities determine the local shear rate. Viscosity affects both the transfer of momentum between cells and drag at the walls. The same curve drives drainage inside the pouch, using the bead's speed and an estimated film thickness. The response of the flexible walls, losses from breaking waves and droplet adhesion are tuned for this scene. [Temperature and haematocrit also affect viscosity](https://pubmed.ncbi.nlm.nih.gov/10960372/). The simulation uses a single reference curve without modelling refrigeration, storage time or donor variation.

## Rendering and checks

- The ward generates 256 × 256 PBR textures at startup. Each finish pairs an sRGB colour texture with a linear texture containing height in red, roughness in green and bare metal coverage in blue. Three.js derives surface normals from the height map. Light fixtures also use their colour map to vary emission.
- Most surfaces tile according to their dimensions. The brushed finish follows the length of the rails, and glass maps fit each pane. The label decodes from sRGB. Opacity, fluid levels and droplet coverage stay linear. Run `npm test` in this directory to check the maps, interfaces and fluid behaviour.
- The pouch uses a GGX specular lobe, angle-dependent Fresnel reflection, screen-space refraction, exponential absorption and approximate scattering. Its printed label has a separate diffuse response. The smaller tubes use alpha blending.
- The renderer caches a filtered HDR capture of the ward and a mirrored view from the neutral camera position. The floor samples the mirror in world space so the image stays on the tiles as the camera moves. The cached views omit ongoing flicker, curtain motion and the moving bag itself. Devices without renderable floating-point textures use direct lighting and an sRGB render target.
- Screen-space occlusion, bloom, depth of field and light shafts run on the room pass. Dust, glow sprites and broad contact shadows use unlit effects. ACES filmic tone mapping controls bright highlights.
- The ward and its floor reflection use up to 4× MSAA before post-processing. The pouch uses the canvas's native MSAA. Lower-density screens also render extra pixels for specular highlights, with a three-megapixel budget for supersampling. If the ward or canvas lacks MSAA, a half-strength FXAA pass filters the combined image. The page text stays outside the WebGL passes.

## Rendering references

- [ThreeRT, December 29, 2026](https://x.com/ThreeRT3D/status/2137837322817417228) shows how shadows and reflections affect scene depth. This page uses WebGL2 and cached reflections.
- [Hakimi Eiqbal, December 26, 2026](https://x.com/hakimieiqbal/status/2136795505153790096) breaks down transmission, absorption, Fresnel reflection and refraction individually.
- [DEXTUNE, December 13, 2026](https://x.com/dextune/status/2131932118733222106) demonstrates contact shading and rough reflections with offscreen illumination.
- [Ben Houston, November 16, 2026](https://x.com/benhouston3d/status/2122411091439583724) discusses combining probes and screen-space techniques in Three.js.
