import { pouch, POUCH_STEP, filmPoint } from "./pouch.js";
import { pouchGeometry } from "./pouch-geometry.js";
import { wetFilm } from "./droplets.js";
import { bagSurfaces } from "./surfaces.js";
import { fluid, WIDTH, DEPTH, STEP, METRES_PER_UNIT } from "./fluid.js";
import * as T from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

function label() {
  const c = document.createElement("canvas");
  c.width = 768;
  c.height = 484;
  const g = c.getContext("2d");
  g.fillStyle = "#e1dfce";
  g.fillRect(0, 0, 768, 484);
  g.fillStyle = "#181819";
  function print(str, x, y, size) {
    g.font = "bold " + size + "px Arial";
    g.fillText(str, x, y);
  }
  function barcode(x, y, w, h) {
    for (let i = 0; i < w;) {
      const n = 2 + Math.floor((1 + Math.sin(i * 37)) * 3);
      g.fillRect(x + i, y, n, h);
      i += n + 2 + Math.abs(Math.floor(Math.sin(i) * 6));
    }
  }
  print("WHOLE BLOOD", 35, 65, 46);
  print("CPDA-1   /   450 mL", 38, 108, 27);
  barcode(38, 134, 380, 70);
  print("W 0347   26   008391", 40, 239, 24);
  g.fillRect(30, 263, 708, 4);
  print("FOR TRANSFUSION ONLY", 36, 311, 29);
  print("STORE AT 1 – 6 °C", 38, 347, 22);
  barcode(38, 370, 418, 63);
  print("B  0426    11  7304", 42, 461, 18);
  g.fillStyle = "#88111a";
  print("O+", 465, 195, 182);
  print("Rh POSITIVE", 475, 239, 34);
  g.fillRect(583, 304, 52, 138);
  g.fillRect(540, 347, 138, 52);
  const t = new T.CanvasTexture(c);
  t.colorSpace = T.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

const vertex = `
 varying vec2 v;
 varying vec3 surfaceNormal,worldPos; varying float thickness, layer;
 attribute float sheetDepth;
 void main(){
 v=uv;
 layer=step(0.,sheetDepth);
 thickness=abs(sheetDepth);
 surfaceNormal=mat3(modelMatrix)*normalize(normal);
 worldPos=(modelMatrix*vec4(position,1.)).xyz;
 gl_Position=projectionMatrix*viewMatrix*vec4(worldPos,1.);
 }`;
const fragment = `
 varying vec2 v;
 varying vec3 surfaceNormal,worldPos;
 varying float thickness, layer;
 uniform sampler2D sticker,wardImage,wetness;
 uniform vec2 resolution;
 uniform highp sampler2D levels;
 uniform samplerCube probe;
 uniform vec3 probeCenter;
 uniform float maxLod;
 uniform vec3 keyPosition, keyColor, rimPosition, rimColor;
 const float vinylIOR=PVC_IOR;
 const float f0=(vinylIOR-1.)*(vinylIOR-1.)/((vinylIOR+1.)*(vinylIOR+1.));
 float grain(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
 float band(float x,float w,float blur){return 1.-smoothstep(w,w+blur,abs(x));}
 float fresnel(float cosine){return f0+(1.-f0)*pow(1.-clamp(cosine,0.,1.),5.);}

 vec3 radiance(vec3 direction,float roughness){
   #ifdef ROOM_PROBE
     // Invert Three's PMREMGenerator.lodToRoughness for the captured ward.
     // Intersect the reflected ray with the room bounds. Moving the pouch
     // changes the apparent bearing of a strip light along the weld.
     vec3 box=mix(vec3(-4.75,.0,-5.7),vec3(4.75,3.8,4.9),step(vec3(0.),direction));
     vec3 t=abs(box-worldPos)/max(abs(direction),vec3(.0001));
     vec3 hit=worldPos+direction*min(t.x,min(t.y,t.z));
     direction=mix(normalize(hit-probeCenter),direction,roughness*roughness);
     float mip=maxLod*roughness*(2.-roughness);
     return textureLod(probe,direction,mip).rgb;
   #else
     return vec3(.14,.17,.19)*(.65+.35*direction.y);
   #endif
 }

 // GGX distribution with height-correlated Smith visibility. Broaden the
 // highlight by the angular size of the light to avoid subpixel flashes.
 vec3 specular(vec3 n,vec3 view,vec3 source,vec3 intensity,float rough){
    float d2=max(dot(source,source),.01);
    vec3 l=source*inversesqrt(d2), h=normalize(l+view);
    float nl=max(dot(n,l),0.), nv=max(dot(n,view),.001), nh=max(dot(n,h),0.);
    float a2=pow(rough,4.)+.0036/d2;
    float denom=nh*nh*(a2-1.)+1.;
    float D=a2/(3.141593*denom*denom);
    float V=.5/(nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
    return intensity*(nl*D*V*fresnel(dot(h,view))/d2);
 }

 void main(){
   vec2 q=2.*v-1.;
   float side=abs(q.x);
   float edge=max(side,abs(q.y));
   float lip=smoothstep(.845,.914,edge);
   float seal=.24*band(edge-.954,.021,.009)*(.55+.45*sin((v.x+v.y)*860.))
     +band(edge-.926,.009,.009)+band(edge-.979,.004,.01);
   ivec2 grid=textureSize(levels,0)-1;
   float column=clamp(.5+.5*q.x/.91,0.,1.)*float(grid.x);
   int row=int(layer+.5)*grid.y;
   int a=int(column);
   float h=mix(texelFetch(levels,ivec2(a,row),0).r,
               texelFetch(levels,ivec2(min(a+1,grid.x),row),0).r,fract(column));
   float depth=h-v.y;
   float fill=smoothstep(-.006,.006,depth)*(1.-lip);
   float meniscus=band(depth,.003,.012)*(1.-lip);

   vec3 view=normalize(cameraPosition-worldPos);
   vec3 n=normalize(surfaceNormal);
   float crinkle=sin(q.x*51.+sin(q.y*13.)*2.)*cos(q.y*24.+q.x*18.);
   float folds=sin(42.*v.x+sin(11.*v.y))*sin(36.*v.y+v.x*19.);
   n=normalize(n+vec3(crinkle,sin(q.y*78.+q.x*13.),0.)*(.014+.068*pow(edge,4.)));
   float facing=max(.001,dot(n,view));
   vec3 key=keyPosition-worldPos, rim=rimPosition-worldPos;
   float nl=dot(n,normalize(key));
   float wrap=clamp((nl+.44)/1.44,0.,1.);
   float filmGrain=grain(gl_FragCoord.xy)-.5;

   // Project the refracted ray across the pouch. The air pocket transmits
   // the ward; the filled part strongly attenuates green and blue.
   vec3 ray=refract(-view,n,1./vinylIOR);
   vec3 eyeRay=mat3(viewMatrix)*ray;
   vec3 eyeView=mat3(viewMatrix)*view;
   vec2 slope=eyeRay.xy/max(.35,-eyeRay.z)+eyeView.xy/max(.35,eyeView.z);
   vec2 uv=gl_FragCoord.xy/resolution;
   vec2 scale=.866*vec2(resolution.y/resolution.x,1.)*gl_FragCoord.w;
   vec2 offset=scale*slope*(.006+.67*thickness);
   vec3 through=texture2D(wardImage,uv+offset).rgb*vec3(.91,.97,.99);
   float path=thickness/max(.42,-ray.z)*mix(.44,1.,smoothstep(.0,.13,depth));
   vec3 transmission=exp(-vec3(23.,77.,98.)*path);
   float scatter=pow(wrap,2.2)*(.76+.24*folds);
   vec3 liquid=vec3(.026,.00041,.0016)+vec3(.172,.002,.001)*scatter;
   liquid*=1.-.53*smoothstep(.48,.89,-q.y);
   liquid+=vec3(.063,.001,.001)*exp(-abs(depth)*18.);
   liquid+=transmission*(vec3(.52,.026,.008)+min(through,vec3(.42)));
   vec3 color=mix(through,liquid,fill);
   color+=meniscus*vec3(.093,.007,.003);

   // Air trapped along the meniscus and the sealed sides.
   vec2 cells=v*vec2(36.,57.);
   vec2 cell=floor(cells);
   float seed=grain(cell);
   vec2 bubble=fract(cells)-.5+.24*vec2(sin(seed*74.),cos(seed*42.));
   float size=.035+.155*seed*seed;
   float trapped=step(.73,seed)*fill*max(1.-smoothstep(.0,.042,depth),smoothstep(.72,.88,side)*.48);
   color+=trapped*band(length(bubble)-size,.018,.065)*(.084+.15*bubble.y);

   // Wet streaks are on the inside. Their curved edge catches light under
   // the continuous outer highlight and drains back below the surface.
   vec2 wetUV=vec2(v.x,(v.y-.68)/.28);
   float bead=texture2D(wetness,wetUV).r;
   vec2 gradient=vec2(dFdx(bead),dFdy(bead));
   float coverage=layer*smoothstep(.035,.46,bead)*(1.-lip)*(1.-fill)*step(.68,v.y);
   vec3 tint=mix(vec3(.39,.008,.003),vec3(.075,.0005,.001),bead);
   float highlight=clamp(dot(gradient,vec2(.65,-.84))*1.6,0.,.64);
   color=mix(color,tint+highlight,coverage);

   vec2 st=(v-vec2(.51,.42))/vec2(.637,.254)+.5;
   st.x+=.025*(st.y-.5);
   st.y+=.003*folds+.043*pow(abs(st.x-.5),2.);
   vec2 margin=min(st,1.-st)/max(fwidth(st),vec2(.0001));
   float paper=layer*smoothstep(-.5,.5,min(margin.x,margin.y));
   vec3 diffuse=keyColor*max(nl,0.)/dot(key,key);
   diffuse+=rimColor*max(dot(n,normalize(rim)),0.)/dot(rim,rim);
   diffuse+=mix(vec3(.10,.12,.13),vec3(.73,.96,1.1),n.y*.5+.5);
   vec3 label=texture2D(sticker,st).rgb*(diffuse/3.141593+.4*radiance(n,1.));
   float shadow=smoothstep(-3.,0.,min(margin.x,margin.y));
   color=mix(color*(1.-.29*shadow),label*(1.+.064*filmGrain),paper);

   // Filter the specular lobe where subpixel ridges meet a welded edge.
   vec3 dx=dFdx(n), dy=dFdy(n);
   float variance=min(.12,.18*(dot(dx,dx)+dot(dy,dy)));
   float roughness=mix(.088+.018*folds+.07*lip,.83,paper);
   roughness=sqrt(roughness*roughness+variance);
   vec3 r=reflect(-view,n);
   float F=fresnel(facing);
   vec3 reflection=F*radiance(r,roughness);
   reflection+=specular(n,view,key,keyColor,roughness)+specular(n,view,rim,rimColor,roughness);
   color=color*(1.-F)+reflection+seal*vec3(.033,.046,.054);
   // Leave the physical liquid surface visible between the two sheets.
   float opacity=mix(1.,mix(.54,1.,max(max(fill,lip),coverage)),layer);
   gl_FragColor=vec4(color,opacity);
   #include <tonemapping_fragment>
   #include <colorspace_fragment>
   gl_FragColor.rgb+=.012*filmGrain;
 }`;

export function bloodBag(scene, lens, key, rim) {
  const { chrome, port, tube, collar, meniscus: liquidSurface } = bagSurfaces();
  const pivot = new T.Group();
  const hanger = new T.Group();
  scene.add(hanger);
  hanger.add(pivot);
  pivot.position.y = -1.8;
  const liquid = fluid();
  const shell = pouch(),
    sheets = pouchGeometry(shell);
  const levels = new Float32Array(WIDTH * DEPTH);
  const filmFlow = wetFilm({
    ...liquid,
    surface: (i) => levels[i] || liquid.surface(i),
  });
  const wetness = new T.DataTexture(
    filmFlow.data,
    filmFlow.width,
    filmFlow.height,
    T.RedFormat,
  );
  wetness.magFilter = wetness.minFilter = T.LinearFilter;
  wetness.needsUpdate = true;
  const texture = new T.DataTexture(
    levels,
    WIDTH,
    DEPTH,
    T.RedFormat,
    T.FloatType,
  );
  const params = {
    sticker: { value: label() },
    probe: lens.probe,
    probeCenter: { value: scene.environment?.userData.position },
    maxLod: { value: (scene.environment?.mipmaps.length ?? 1) - 1 },
    keyPosition: { value: key.position },
    keyColor: { value: key.color.clone().multiplyScalar(key.intensity) },
    rimPosition: { value: rim.position },
    rimColor: { value: rim.color.clone().multiplyScalar(rim.intensity) },
    wardImage: { value: lens.texture },
    resolution: { value: new T.Vector2() },
    levels: { value: texture },
    wetness: { value: wetness },
  };
  const film = new T.ShaderMaterial({
    name: "Welded PVC, blood and label",
    defines: { PVC_IOR: port.ior, ROOM_PROBE: !!scene.environment },
    uniforms: params,
    vertexShader: vertex,
    fragmentShader: fragment,
    transparent: true,
    side: T.DoubleSide,
    // Both layers are drawn back to front. Within each one the nearest
    // fold must still occlude the rest, especially at a grazing angle.
    depthWrite: true,
    forceSinglePass: true,
  });
  const skins = [sheets.back, sheets.front].map((geometry, i) => {
    const skin = new T.Mesh(geometry, film);
    skin.renderOrder = i === 0 ? -1 : 1;
    pivot.add(skin);
    return skin;
  });
  function pipe(parent, material, radius, points) {
    const path = new T.CatmullRomCurve3(points.map((p) => new T.Vector3(...p)));
    const mesh = new T.Mesh(
      new T.TubeGeometry(path, 64, radius, 12, false),
      material,
    );
    parent.add(mesh);
    return mesh;
  }
  const cable = pipe(hanger, chrome, 0.005, [
    [0, 1.8, 0],
    [0, 0.5, 0],
    [0, 0.083, 0],
    [0.029, 0.025, 0],
    [0.005, -0.015, 0.009],
    [-0.029, 0.002, 0.009],
    [-0.026, 0.03, 0.008],
  ]);
  cable.position.y = pivot.position.y;
  const eye = new T.Mesh(new T.TorusGeometry(0.016, 0.004, 9, 38), chrome);
  eye.position.set(0, -0.021, 0.009);
  pivot.add(eye);
  // Injection-moulded polypropylene sleeves and the barbs inside the PVC.
  const sleeves = [],
    stems = [];
  for (const x of [-0.119, 0.018, 0.12]) {
    stems.push(
      new T.CylinderGeometry(0.026, 0.019, 0.084, 32).translate(x, -0.86, 0),
    );
    sleeves.push(
      new T.CylinderGeometry(0.015, 0.012, 0.07, 32).translate(x, -0.868, 0),
    );
    for (let j = 0; j < 4; j++) {
      sleeves.push(
        new T.CylinderGeometry(0.023, 0.023, 0.004, 32).translate(
          x,
          -0.878 - j * 0.006,
          0,
        ),
      );
    }
  }
  const outlets = new T.Group();
  pivot.add(outlets);
  outlets.add(new T.Mesh(mergeGeometries(stems), port));
  outlets.add(new T.Mesh(mergeGeometries(sleeves), collar));
  const points = [
    [-0.119, -0.88, 0],
    [-0.13, -1.03, 0],
    [-0.265, -1.26, 0.04],
    [-0.28, -1.63, 0.02],
    [-0.1, -2.16, 0.11],
  ];
  pipe(outlets, tube, 0.009, points);
  pipe(outlets, port, 0.011, points);
  pipe(outlets, port, 0.009, [
    [0.12, -0.89, 0],
    [0.15, -1.03, 0.01],
    [0.32, -1.23, 0.04],
    [0.28, -1.61, 0.12],
    [0.1, -2.16, 0.15],
  ]);

  // The reinforced strip carries the ports and their tubes as one unit.
  const left = new T.Vector3(),
    right = new T.Vector3(),
    axis = new T.Vector3(1, 0, 0);
  const base = filmPoint(0.5, 0, 0, new T.Vector3());
  function fitOutlets() {
    sheets.sample(0.3, 0, 0.5, left);
    sheets.sample(0.7, 0, 0.5, right);
    outlets.quaternion.setFromUnitVectors(axis, right.sub(left).normalize());
    sheets.sample(0.5, 0, 0.5, outlets.position);
    outlets.position.sub(left.copy(base).applyQuaternion(outlets.quaternion));
  }

  const point = new T.Vector3();
  // Bridge the front and back sheets at the moving air/liquid interface.
  const surface = new T.PlaneGeometry(1, 1, WIDTH - 1, DEPTH - 1);
  const meniscus = new T.Mesh(surface, liquidSurface);
  meniscus.frustumCulled = false;
  pivot.add(meniscus);
  function updateSurface() {
    const p = surface.attributes.position,
      uv = surface.attributes.uv;
    for (let i = 0; i < p.count; i++) {
      const x = (uv.getX(i) * 2 - 1) * 0.91;
      // PlaneGeometry starts at the front row. Both meshes read the same heights.
      const index = (DEPTH - 1 - Math.floor(i / WIDTH)) * WIDTH + (i % WIDTH);
      const u = 0.5 + 0.5 * x,
        t = uv.getY(i);
      const h = T.MathUtils.clamp(liquid.surface(index), 0.06, 0.942);
      // The free surface stays level when a fold shortens one side.
      // Convert the fluid height back to material coordinates.
      const restY = (0.412 + 0.013 * (1 - x * x)) * (2 * h - 1) - 0.428;
      const dy = sheets.sample(u, h, t, point).y - restY;
      levels[index] = T.MathUtils.clamp(h - dy / 0.824, 0.06, 0.942);
      sheets.sample(u, levels[index], t, point).toArray(p.array, i * 3);
    }
    texture.needsUpdate = true;
    p.needsUpdate = true;
    surface.computeVertexNormals();
  }
  const ray = new T.Raycaster();
  const origin = new T.Vector2(),
    drag = new T.Vector2();
  const start = new T.Vector3(),
    rest = new T.Vector3(),
    pull = new T.Vector3();
  const inverse = new T.Quaternion();
  let hookAngle = 0,
    hookSpeed = 0,
    hookPitch = 0,
    hookPitchSpeed = 0,
    gravity = 0,
    depthGravity = 0,
    swing = 0,
    speed = 0,
    tilt = 0,
    tiltSpeed = 0,
    remainder = 0,
    shellTime = 0,
    pressure = 0,
    pressureSpeed = 0,
    squeeze = 0,
    hold = 0,
    grabAngle = 0;

  function intersect(e, camera) {
    const rect = e.currentTarget.getBoundingClientRect();
    ray.setFromCamera(
      new T.Vector2(
        (2 * (e.clientX - rect.left)) / rect.width - 1,
        1 - (2 * (e.clientY - rect.top)) / rect.height,
      ),
      camera,
    );
    return ray.intersectObjects(skins)[0];
  }

  function relativeToHanger(point) {
    return point
      .applyQuaternion(pivot.quaternion)
      .add(pivot.position)
      .applyQuaternion(hanger.quaternion);
  }

  function press(uv) {
    origin.copy(uv);
    shell.grip(uv.x, uv.y);
    filmPoint(uv.x, uv.y, 1, rest);
    relativeToHanger(sheets.sample(uv.x, uv.y, 1, start));
    grabAngle = swing;
    hold = 1;
    drag.set(0, 0);
    pressure = 0.62;
    pressureSpeed = 4;
    speed = T.MathUtils.clamp(speed + (0.5 - uv.x) * 1.25, -2, 2);
    tiltSpeed = T.MathUtils.clamp(tiltSpeed + 0.52, -2, 2);
    liquid.impulse(uv.x, uv.y, 0.86);
    filmFlow.splash(uv.x);
  }
  function move(x, y, force) {
    drag.set(x, y).clampLength(0, 0.52);
    hold = force;
  }
  function release() {
    hold = 0;
    // The rebounding sheets already draw liquid back into the grip.
    tiltSpeed -= 0.65 * pressure;
  }
  function pose() {
    hanger.rotation.set(hookPitch, 0, hookAngle);
    pivot.rotation.set(tilt, -0.17 + swing * 0.31, -0.055 + swing);
  }

  function deform(angularAcceleration, pitchAcceleration) {
    // Subtract the travel the hook and swinging body already supplied.
    // The remaining pull is applied to the original patch in film space.
    relativeToHanger(pull.copy(rest));
    pull.set(start.x + drag.x - pull.x, start.y + drag.y - pull.y, 0);
    inverse.multiplyQuaternions(hanger.quaternion, pivot.quaternion).invert();
    pull.applyQuaternion(inverse);
    shell.step(
      0.1 * Math.tanh(pull.x / 0.095),
      0.1 * Math.tanh(pull.y / 0.09),
      T.MathUtils.clamp(pressure, 0, 1.25),
      angularAcceleration,
      pitchAcceleration,
    );
    // Convert compression in mesh units to the fluid solver's unit squeeze.
    squeeze = Math.min(
      1.14,
      Math.max(0, pressure) * 1.3,
      shell.compression() / 0.022,
    );
  }

  return {
    pivot,
    hanger,
    bounds: sheets.bounds,
    press,
    move,
    release,
    intersect,
    updateFilm(dt) {
      filmFlow.update(dt, gravity - swing - hookAngle - 0.1 * speed);
      wetness.needsUpdate = true;
    },
    resolution: params.resolution.value,
    update(dt, target = gravity, depthTarget = depthGravity) {
      remainder += dt;
      const lever = rest.x ** 2 + rest.y ** 2;
      const angle = Math.atan2(
        drag.y * rest.x - drag.x * rest.y,
        Math.max(0.09, lever + 0.09 + drag.x * rest.x + drag.y * rest.y),
      );
      const targetAngle = T.MathUtils.clamp(
        grabAngle + angle,
        gravity - 0.42,
        gravity + 0.42,
      );
      while (remainder >= STEP) {
        remainder -= STEP;
        const response = 1 - Math.exp(-12 * STEP);
        gravity += (target - gravity) * response;
        depthGravity += (depthTarget - depthGravity) * response;
        pressureSpeed += STEP * (295 * (hold - pressure) - 23 * pressureSpeed);
        pressure += STEP * pressureSpeed;
        const displacement = swing - gravity;
        const angularAcceleration =
          -24 * displacement -
          3.5 * speed +
          hold * (82 * (targetAngle - swing) - 11 * speed);
        const pitchAcceleration =
          -33 * (tilt - depthGravity) -
          4.8 * tiltSpeed +
          hold *
            (0.4 + 19 * T.MathUtils.clamp(drag.y, -0.25, 0.25) - 7 * tiltSpeed);
        const hookAcceleration =
          42 * (swing * 0.071 - hookAngle) - 6 * hookSpeed;
        const hookPitchAcceleration =
          42 * (tilt * 0.071 - hookPitch) - 6 * hookPitchSpeed;
        hookSpeed += STEP * hookAcceleration;
        hookAngle += STEP * hookSpeed;
        hookPitchSpeed += STEP * hookPitchAcceleration;
        hookPitch += STEP * hookPitchSpeed;
        speed += STEP * angularAcceleration;
        swing += STEP * speed;
        tiltSpeed += STEP * pitchAcceleration;
        tilt += STEP * tiltSpeed;

        shellTime += STEP;
        if (shellTime >= POUCH_STEP) {
          shellTime -= POUCH_STEP;
          pose();
          deform(angularAcceleration, pitchAcceleration);
        }
        // Apparent acceleration at the surface in m/s². Both the cable
        // and the pouch move the liquid, with different lever arms.
        const leverArm = 0.24 * METRES_PER_UNIT;
        const cableArm = leverArm - pivot.position.y * METRES_PER_UNIT;
        liquid.step(
          -9.81 * Math.sin(displacement + hookAngle) -
            leverArm * angularAcceleration -
            cableArm * hookAcceleration,
          9.81 * Math.sin(tilt + hookPitch - depthGravity) +
            leverArm * pitchAcceleration +
            cableArm * hookPitchAcceleration,
          origin.x,
          origin.y,
          squeeze,
        );
      }
      pose();
      sheets.update();
      fitOutlets();
      updateSurface();
    },
  };
}
