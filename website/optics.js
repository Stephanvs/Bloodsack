import * as T from "three";
import { FullScreenQuad } from "three/addons/postprocessing/Pass.js";
import { fallbackAA, roomSamples } from "./antialias.js";

// A single capture at the hanger also sees the windows
// and lamps behind the viewer. PMREM stores successively rougher GGX lobes.
function captureRoom(renderer, room) {
  const probe = new T.PMREMGenerator(renderer);
  const position = new T.Vector3(0.25, 1.6, 2.55);
  const target = probe.fromScene(room, 0, 0.06, 22, { position });
  target.texture.userData.position = position;
  room.environment = target.texture;
  room.environmentIntensity = 0.43;
  probe.dispose();
}

// The damp patches need the correct local reflection of nearby beds and
// debris. Render only the part of a mirrored view that can reach the floor.
// Project the cached mirror view onto the floor in world space so the
// reflection stays on the tiles during small camera movements.
function floorReflection(renderer, room, camera, floor, samples) {
  const reflection = new T.WebGLRenderTarget(1, 1, {
    type: T.HalfFloatType,
    samples,
    resolveDepthBuffer: false,
    minFilter: T.LinearMipmapLinearFilter,
    generateMipmaps: true,
  });
  const mirror = camera.clone();
  const mirrorProject = new T.Matrix4();
  const level = new T.Box3().setFromObject(floor).max.y;
  mirror.position.y = 2 * level - camera.position.y;
  floor.material.onBeforeCompile = (shader) => {
    if (!room.environment) return;
    shader.uniforms.mirrorView = { value: reflection.texture };
    shader.uniforms.mirrorProject = { value: mirrorProject };
    shader.vertexShader =
      `uniform mat4 mirrorProject;
       varying vec4 mirrorCoord;
      ` +
      shader.vertexShader.replace(
        "#include <project_vertex>",
        `#include <project_vertex>
         mirrorCoord = mirrorProject * modelMatrix * vec4(transformed, 1.);
        `,
      );
    shader.fragmentShader =
      `
      varying vec4 mirrorCoord;
      uniform sampler2D mirrorView;
    ` +
      shader.fragmentShader.replace(
        "#include <lights_fragment_maps>",
        `
      #include <lights_fragment_maps>
      vec2 uvFloor=.5+.5*mirrorCoord.xy/mirrorCoord.w;
      // The wetness map changes both the footprint and the spread of reflected light.
      vec3 local=textureLod(mirrorView,uvFloor,clamp(roughnessFactor*9.-.6,0.,4.)).rgb;
      float wet=1.-smoothstep(.20,.43,roughnessFactor);
      radiance=mix(radiance,local,wet);
    `,
      );
  };
  return (width, height) => {
    reflection.setSize(Math.ceil(width / 2), Math.ceil(height / 4));
    mirror.setViewOffset(width, height, 0, 0, width, height / 2);
    floor.visible = false;
    renderer.setRenderTarget(reflection);
    renderer.clear();
    renderer.render(room, mirror);
    mirrorProject.multiplyMatrices(
      mirror.projectionMatrix,
      mirror.matrixWorldInverse,
    );
    renderer.setRenderTarget(null);
    floor.visible = true;
  };
}

// Keep the sharp, transparent pouch out of the ward's depth buffer. This also
// gives the film a focused image of the room to refract without feedback.
export function optics(renderer, room, camera, floor) {
  const hdr =
    renderer.extensions.has("EXT_color_buffer_float") ||
    renderer.extensions.has("EXT_color_buffer_half_float");
  const format = hdr
    ? { type: T.HalfFloatType }
    : { colorSpace: T.SRGBColorSpace };
  // Canvas MSAA covers the pouch. Resolve the ward separately before its
  // edges feed ambient occlusion, bloom, depth of field and refraction.
  const gl = renderer.getContext();
  const samples = roomSamples(gl, hdr);
  const fallback =
    samples && renderer.capabilities.samples > 1 ? null : fallbackAA(renderer);
  const raw = new T.WebGLRenderTarget(1, 1, {
    ...format,
    samples,
    depthTexture: new T.DepthTexture(1, 1),
  });
  const probeUniform = { value: null };
  // Queue the room shaders together before the first draw so the driver
  // can compile in parallel. The capture has no environment of its own.
  function refreshProbe() {
    if (!hdr) return;
    room.environment = null;
    renderer.setRenderTarget(raw);
    renderer.compile(room, camera);
    renderer.setRenderTarget(null);
    captureRoom(renderer, room);
    probeUniform.value = room.environment;
  }
  refreshProbe();
  const reflectFloor = hdr
    ? floorReflection(renderer, room, camera, floor, samples)
    : null;
  const lighting = new T.WebGLRenderTarget(1, 1, {
    ...format,
    depthBuffer: false,
    minFilter: T.LinearMipmapLinearFilter,
    generateMipmaps: true,
  });
  const focused = new T.WebGLRenderTarget(1, 1, {
    ...format,
    depthBuffer: false,
  });
  const uniforms = {
    room: { value: raw.texture },
    depthMap: { value: raw.depthTexture },
    inverseProjection: { value: camera.projectionMatrixInverse },
    wardCamera: { value: camera.matrixWorld },
    focus: { value: 1 },
    pixel: { value: new T.Vector2() },
  };
  function pass(fragmentShader, params) {
    return new FullScreenQuad(
      new T.ShaderMaterial({
        uniforms: params,
        depthTest: false,
        depthWrite: false,
        vertexShader: `varying vec2 v;
        void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}`,
        fragmentShader: `
          varying vec2 v;
          uniform sampler2D room, depthMap;
          uniform mat4 inverseProjection;
          uniform vec2 pixel;
          vec3 positionAt(vec2 uv) {
            vec4 p=inverseProjection*vec4(uv*2.-1.,texture2D(depthMap,uv).r*2.-1.,1.);
            return p.xyz/p.w;
          }
          ${fragmentShader}
        `,
      }),
    );
  }
  // Estimate contact shade in view space at half resolution. The radius is
  // in world units so that folds and casters stay grounded across viewports.
  const lightPass = pass(
    `
    float occlusion(vec3 p){
      vec3 n=normalize(cross(dFdx(p),dFdy(p)));
      float radius=.32;
      vec2 uvRadius=.5*radius/(-p.z*vec2(inverseProjection[0][0],inverseProjection[1][1]));
      vec2 dir=vec2(1.,0.);
      float sum=0.;
      for(int i=0;i<12;i++){
        vec2 uv=v+uvRadius*dir*((float(i)+1.)/12.);
        vec3 delta=positionAt(uv)-p;
        float d=length(delta);
        float horizon=max(dot(n,delta)-.005,0.)/max(.001,d);
        sum+=horizon*(1.-smoothstep(.06,radius,d));
        dir=mat2(-.73737,.67549,-.67549,-.73737)*dir;
      }
      return clamp(1.-sum*.29,.38,1.);
    }

    void main(){
      vec3 p=positionAt(v);
      vec3 light=texture2D(room,v).rgb;
      float peak=max(light.r,max(light.g,light.b));
      // RGB holds linear radiance above the bloom threshold. Mip filtering
      // spreads it over multiple scales without blurring dark silhouettes.
      gl_FragColor=vec4(light*smoothstep(.72,1.8,peak),occlusion(p));
    }`,
    uniforms,
  );

  const filter = pass(
    `
    uniform sampler2D lighting;
    uniform float focus;
    uniform mat4 wardCamera;
    // Integrate light entering through the east windows, stopping at the first
    // opaque surface. Project each sample back onto the blind and its mullions.
    float shafts(vec3 endpoint) {
      float sum=0.;
      vec3 ray=mat3(wardCamera)*endpoint;
      float jitter=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))));
      for(int i=0;i<32;i++){
        vec3 p=wardCamera[3].xyz+ray*((float(i)+jitter)/32.);
        vec2 windowUV=p.yz+(4.72-p.x)*vec2(.32,-.38);
        float aperture=smoothstep(1.48,1.66,windowUV.x)*(1.-smoothstep(3.21,3.38,windowUV.x));
        float frame=abs(mod(windowUV.y+.6+1.5,3.)-1.5);
        float stripe=windowUV.x-.014*windowUV.y;
        float slat=pow(.5+.5*cos((stripe-3.06)*53.),4.);
        float gap=1.-smoothstep(.024,.135,abs(stripe-3.06));
        sum+=aperture*(1.-smoothstep(1.13,1.27,frame))*(.018+.35*slat+.32*gap)*smoothstep(.2,4.6,p.x+1.6);
      }
      return sum*length(endpoint)/32.;
    }
    void main(){
      vec3 end=positionAt(v);
      float radius=clamp(1.-focus/max(.1,-end.z),0.,1.)*.0062;
      vec2 offset=vec2(1.,0.);
      vec3 sum=vec3(0.);
      for(int i=0;i<18;i++){
        vec2 delta=offset*sqrt((float(i)+.5)/18.)*radius*vec2(pixel.x/pixel.y,1.);
        sum+=texture2D(room,v+delta).rgb;
        offset=mat2(-.73737,.67549,-.67549,-.73737)*offset;
      }
      vec4 local=textureLod(lighting,v,0.).rgba;
      vec3 color=sum/18.*mix(local.a,textureLod(lighting,v,1.).a,.55);
      color+=textureLod(lighting,v,2.).rgb*.075;
      color+=textureLod(lighting,v,3.8).rgb*.11;
      color+=textureLod(lighting,v,5.1).rgb*.17;
      color+=shafts(end)*vec3(.042,.071,.079);
      gl_FragColor=vec4(color,1.);
    }`,
    { ...uniforms, lighting: { value: lighting.texture } },
  );
  const present = new FullScreenQuad(
    new T.MeshBasicMaterial({
      map: focused.texture,
      depthTest: false,
      depthWrite: false,
    }),
  );
  return {
    texture: focused.texture,
    probe: probeUniform,
    refreshProbe,
    prepare(subject) {
      renderer.setRenderTarget(raw);
      renderer.compile(room, camera);
      renderer.setRenderTarget(null);
      renderer.compile(subject, camera);
    },
    resize(w, h, distance) {
      // Budget the room by pixel count so portrait and wide views get
      // comparable detail without running the light shafts at full DPR.
      const scale = Math.min(
        renderer.getPixelRatio(),
        1.25,
        Math.sqrt(1_440_000 / (w * h)),
      );
      const width = Math.max(1, Math.round(w * scale)),
        height = Math.max(1, Math.round(h * scale));
      for (const target of [raw, focused]) target.setSize(width, height);
      lighting.setSize(Math.ceil(width / 2), Math.ceil(height / 2));
      uniforms.pixel.value.set(1 / width, 1 / height);
      uniforms.focus.value = distance - 0.08;
      reflectFloor?.(width, height);
      fallback?.resize(gl.drawingBufferWidth, gl.drawingBufferHeight);
    },
    expose() {
      renderer.setRenderTarget(raw);
      renderer.clear();
      renderer.render(room, camera);
      renderer.setRenderTarget(lighting);
      lightPass.render(renderer);
      renderer.setRenderTarget(focused);
      filter.render(renderer);
      renderer.setRenderTarget(null);
    },
    draw(subject) {
      renderer.clear();
      present.render(renderer);
      renderer.render(subject, camera);
      fallback?.draw();
    },
  };
}
