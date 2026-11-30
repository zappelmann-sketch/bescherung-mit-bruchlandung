// Bescherung mit Bruchlandung – interaktives Diorama (Three.js)
// Koordinaten: Blender (x, y, z) -> Three.js (x, z, -y)
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const B = (x, y, z) => new THREE.Vector3(x, z, -y);           // Blender -> Three
const DEG = Math.PI / 180;
const MOON = { illum: 0.307, limbFromZenith: 144.3 };          // Abgabenacht 03.12.2026, 04:00 MEZ

const $ = (id) => document.getElementById(id);
const canvas = $('szene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = 1.1;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x040406);
const camera = new THREE.PerspectiveCamera(36, window.innerWidth / window.innerHeight, 0.05, 900);
camera.position.copy(B(0, -60, 11));
const controls = new OrbitControls(camera, canvas);
controls.target.copy(B(0, 0, 8));
controls.enableDamping = true;
controls.minDistance = 12;
controls.maxDistance = 72;
controls.minAzimuthAngle = -80 * DEG;
controls.maxAzimuthAngle = 80 * DEG;
controls.maxPolarAngle = 88 * DEG;
controls.update();

// Licht: Mondlicht, Himmelsfüllung, warme Punktlichter im Dorf
const moonLight = new THREE.DirectionalLight(0xa8c4ff, 1.6);
moonLight.position.copy(B(11.1, 9.8, 11.5).multiplyScalar(2.5));
moonLight.castShadow = true;
moonLight.shadow.mapSize.set(2048, 2048);
Object.assign(moonLight.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 140 });
moonLight.shadow.bias = -0.0006;
scene.add(moonLight);
scene.add(new THREE.HemisphereLight(0x3a4c78, 0x0a0c12, 0.9));
const museum = new THREE.SpotLight(0xffe2c0, 2400, 0, 50 * DEG, 0.8, 2);
museum.position.copy(B(0, -44, 34));
museum.target.position.copy(B(0, -12, -2));
const wandlicht = new THREE.SpotLight(0xffd9a8, 5200, 0, 70 * DEG, 0.9, 2);
wandlicht.position.copy(B(0, 10, 44));
wandlicht.target.position.copy(B(0, 46, 10));
scene.add(wandlicht, wandlicht.target);
const schildlicht = new THREE.PointLight(0xffe6c8, 90, 30, 2);
schildlicht.position.copy(B(0, -22, 1.5));
scene.add(schildlicht);
// Schwache Raumumgebung, damit Messing und Glas etwas zu spiegeln haben
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.18;
scene.add(museum, museum.target);
for (const [x, y, z, e, c] of [[6.7, -4.9, 3.6, 30, 0xffa860], [-1.5, -2.7, 2.4, 22, 0xffb870], [1.8, -2.6, 3.4, 8, 0xffa850],
  [-5.2, -0.6, 3.4, 8, 0xffa850], [2.4, 1.6, 3.4, 8, 0xffa850], [7.4, -2.9, 1.2, 10, 0xff7020]]) {
  const p = new THREE.PointLight(c, e, 14, 2);
  p.position.copy(B(x, y, z));
  scene.add(p);
}

// Nachbearbeitung: Bloom für Fenster, Lichterketten, Mond
const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(window.innerWidth, window.innerHeight), 0.55, 0.45, 0.82);
composer.addPass(bloom);
composer.addPass(new OutputPass());

// ------------------------------------------------------------------ Laden
const draco = new DRACOLoader();
draco.setDecoderPath('https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/libs/draco/gltf/');
const loader = new GLTFLoader();
loader.setDRACOLoader(draco);
const N = {};                 // benannte Knoten
let skyDome = null;

loader.load('modelle/diorama.glb', (gltf) => {
  const root = gltf.scene;
  root.traverse((o) => {
    if (o.name) N[o.name] = o;
    if (o.isMesh) {
      o.castShadow = !/Himmel|Mond|Kulisse|Glashaube|Museum|Haubenprofile/.test(o.name);
      o.receiveShadow = true;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of mats) {
        if (m && m.emissiveIntensity !== undefined && m.emissive && m.emissive.getHex() !== 0) m.toneMapped = true;
        if (m && /Himmelskulisse/.test(m.name)) { m.toneMapped = false; m.emissiveIntensity = 1.0; }
        if (m && /Vitrinenglas/.test(m.name)) { m.transparent = true; m.opacity = 0.05; m.color.set(0x1a2530); m.depthWrite = false; m.roughness = 0.04; m.side = THREE.DoubleSide; o.renderOrder = 5; }
        if (m && /Tannennadeln/.test(m.name)) { m.alphaTest = 0.5; m.transparent = false; m.side = THREE.DoubleSide; }
      }
    }
  });
  scene.add(root);
  setupMoon();
  setupSkyDome();
  setupSnow();
  storyReady.then(bindStory).catch((err) => console.error('Geschichte konnte nicht geladen werden', err));
  $('laden').classList.add('weg');
  setTimeout(() => $('laden').remove(), 900);
}, (ev) => {
  if (ev.total) $('ladebalken').style.width = `${Math.round((ev.loaded / ev.total) * 100)}%`;
}, (err) => {
  $('ladetext').textContent = 'Das Modell konnte nicht geladen werden.';
  console.error(err);
});

// ------------------------------------------------------------------ Mond: Sichel aus jeder Blickrichtung korrekt
const moonUniforms = { map: { value: null }, illum: { value: MOON.illum }, limb: { value: MOON.limbFromZenith * DEG }, full: { value: 0 } };
function setupMoon() {
  const moon = N['Mond'];
  if (!moon) return;
  const mesh = moon.isMesh ? moon : moon.children.find((c) => c.isMesh);
  moonUniforms.map.value = mesh.material.map || mesh.material.emissiveMap;
  mesh.material = new THREE.ShaderMaterial({
    uniforms: moonUniforms,
    transparent: true,
    depthWrite: false,
    vertexShader: `varying vec3 vN; varying vec3 vP; varying vec2 vUv;
      void main(){ vUv = uv; vec4 wp = modelMatrix * vec4(position,1.0); vP = wp.xyz;
        vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * wp; }`,
    fragmentShader: `uniform sampler2D map; uniform float illum; uniform float limb; uniform float full;
      varying vec3 vN; varying vec3 vP; varying vec2 vUv;
      void main(){
        vec3 I = normalize(cameraPosition - vP);
        vec3 Z = vec3(0.0, 1.0, 0.0);
        vec3 up = normalize(Z - I * dot(Z, I));
        vec3 left = normalize(cross(I, up));
        vec3 e = cos(limb) * up + sin(limb) * left;
        float ip = acos(clamp(mix(2.0 * illum - 1.0, 1.0, full), -1.0, 1.0));
        vec3 s = normalize(cos(ip) * I + sin(ip) * e);
        float lam = pow(max(dot(normalize(vN), s), 0.0), 0.75);
        vec3 tex = texture2D(map, vUv).rgb;
        vec3 col = tex * (lam * 3.0 + 0.03);
        float a = clamp(lam * 6.0 + 0.1, 0.0, 1.0);
        gl_FragColor = vec4(col, a);
        #include <colorspace_fragment>
      }`,
  });
  mesh.renderOrder = 2;
}

// Himmel: Sternenbild plus Polarlicht als eigene Ebene, die sich bewegt (gleiche Wellen wie im Film, siehe welt.py)
const skyUniforms = { map: { value: null }, aur: { value: null }, t: { value: 0 } };
const AURORA_GLSL = `uniform sampler2D map; uniform sampler2D aur; uniform float t;
  float aw(float u, float a, float b, float c){ return sin(6.2831853 * (a * u + b * t) + c); }
  vec3 himmel(float u, float v){
    float u1 = u + 0.010 * aw(u, 3.0, 0.11, 0.0), v1 = v + 0.020 * aw(u, 2.2, 0.07, 0.0), m1 = 0.7 + 0.45 * aw(u, 5.0, -0.09, 0.0);
    float u2 = u + 0.013 - 0.008 * aw(u, 4.3, -0.13, 0.0), v2 = v - 0.015 * aw(u, 1.7, -0.05, 0.0), m2 = 0.7 + 0.45 * aw(u, 3.1, 0.06, 2.0);
    float sh = (0.88 + 0.2 * aw(u, 46.0, 0.55, 0.0)) * 0.55;
    vec3 a = (texture2D(aur, vec2(u1, v1)).rgb * m1 + texture2D(aur, vec2(u2, v2)).rgb * m2) * sh;
    return texture2D(map, vec2(u, v)).rgb + a;
  }`;
function setupSkyDome() {
  const tl = new THREE.TextureLoader();
  for (const [key, file] of [['map', 'textur/himmel.jpg'], ['aur', 'textur/polarlicht.jpg']]) {
    const tex = tl.load(file);
    tex.colorSpace = THREE.SRGBColorSpace;
    skyUniforms[key].value = tex;
  }
  // Rundum-Himmel für den Flak-Modus (gleiche Abbildung wie im Film)
  skyDome = new THREE.Mesh(new THREE.SphereGeometry(400, 64, 32), new THREE.ShaderMaterial({
    uniforms: skyUniforms,
    side: THREE.BackSide,
    depthWrite: false,
    vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
    fragmentShader: `${AURORA_GLSL} varying vec3 vD;
      void main(){
        vec3 d = normalize(vD);
        float phi = atan(d.x, -d.z);
        float u = phi * 0.272837 + 0.5; u = 1.0 - abs(mod(u, 2.0) - 1.0);
        float z = d.y;
        float v = clamp(z / sqrt(max(1.0 - z * z, 1e-4)), 0.0, 0.999);
        if (z < 0.0) v = 0.0;
        gl_FragColor = vec4(himmel(u, v), 1.0);
        #include <colorspace_fragment>
      }`,
  }));
  skyDome.visible = false;
  skyDome.renderOrder = -1;
  scene.add(skyDome);
  // Hufeisen-Kulisse der Vitrine
  const bd = N['Himmelskulisse'];
  const mesh = bd && (bd.isMesh ? bd : bd.children.find((c) => c.isMesh));
  if (mesh) {
    mesh.material = new THREE.ShaderMaterial({
      uniforms: skyUniforms,
      side: THREE.DoubleSide,
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
      fragmentShader: `${AURORA_GLSL} varying vec2 vUv;
        void main(){ gl_FragColor = vec4(himmel(vUv.x, 1.0 - vUv.y), 1.0);
          #include <colorspace_fragment>
        }`,
    });
  }
}

// ------------------------------------------------------------------ Schneefall im Schaukasten
let snow = null;
function setupSnow() {
  const n = 2500;
  const pos = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const p = B((Math.random() * 2 - 1) * 19.5, (Math.random() * 2 - 1) * 13.5, Math.random() * 19);
    pos.set([p.x, p.y, p.z], i * 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  snow = new THREE.Points(g, new THREE.PointsMaterial({ color: 0xdfe8ff, size: 0.07, transparent: true, opacity: 0.85, depthWrite: false }));
  scene.add(snow);
}
function updateSnow(dt) {
  if (!snow) return;
  const a = snow.geometry.attributes.position;
  for (let i = 0; i < a.count; i++) {
    let y = a.getY(i) - dt * (0.35 + (i % 7) * 0.05);
    let x = a.getX(i) + Math.sin(performance.now() * 0.0004 + i) * dt * 0.08;
    if (y < 0.3) y = 19;
    a.setXY(i, x, y);
  }
  a.needsUpdate = true;
}

// ------------------------------------------------------------------ Geschichte: abgetastete Bewegung aus Blender
// modelle/story.bin enthält für jedes bewegte Objekt je Abtastbild Ort (3), Drehung (4) und Größe (3) in Three-Koordinaten.
// Die Vitrine spielt die Geschichte in Dauerschleife. Das Gespann fliegt dazwischen eine Runde auf der Flugschleife,
// die vollständig vor der Himmelskulisse liegt.
let story = null;
const storyReady = Promise.all([
  fetch('modelle/story.json').then((r) => r.json()),
  fetch('modelle/story.bin').then((r) => r.arrayBuffer()),
]).then(([meta, buf]) => ({ meta, data: new Float32Array(buf) }));

function bindStory(s) {
  const tr = [], vs = [];
  for (const t of s.meta.tracks) {
    const node = N[t.name];
    if (node) tr.push({ node, off: t.off, flak: /^Flak_(Oberlafette|Wiege)$/.test(t.name) });
    else console.warn('Spur ohne Objekt:', t.name);
  }
  for (const v of s.meta.vis) if (N[v.name]) vs.push({ node: N[v.name], hidden: v.hidden });
  story = { ...s.meta, data: s.data, tr, vs, teamNodes: s.meta.team.map((n) => N[n]).filter(Boolean) };
  deerCount = Object.keys(N).filter((n) => /^Rentier_\d+$/.test(n)).length;
}

const qa = new THREE.Quaternion(), qb = new THREE.Quaternion();
function applyStory(f, skipFlak) {
  const S = story, d = S.data;
  const x = THREE.MathUtils.clamp((f - S.f0) / S.step, 0, S.n - 1);
  const i = Math.min(Math.floor(x), S.n - 2), t = x - i;
  for (const tr of S.tr) {
    if (skipFlak && tr.flak) continue;
    const a = tr.off + i * 10, b = a + 10, n = tr.node;
    n.position.set(d[a] + (d[b] - d[a]) * t, d[a + 1] + (d[b + 1] - d[a + 1]) * t, d[a + 2] + (d[b + 2] - d[a + 2]) * t);
    qa.fromArray(d, a + 3); qb.fromArray(d, b + 3);
    n.quaternion.slerpQuaternions(qa, qb, t);
    n.scale.set(d[a + 7] + (d[b + 7] - d[a + 7]) * t, d[a + 8] + (d[b + 8] - d[a + 8]) * t, d[a + 9] + (d[b + 9] - d[a + 9]) * t);
  }
  for (const v of S.vs) {
    let h = false;
    for (const r of v.hidden) if (f >= r[0] && f < r[1]) { h = true; break; }
    v.node.visible = !h;
  }
}

// Ort und Lage auf der Flugschleife, s = Bogenlänge in Metern
function loopPose(s, pos, quat) {
  const L = story.loop, d = L.data;
  const x = ((((s % L.length) + L.length) % L.length) / L.length) * L.n;
  const i = Math.floor(x) % L.n, j = (i + 1) % L.n, t = x - Math.floor(x);
  pos.set(d[i * 7] + (d[j * 7] - d[i * 7]) * t, d[i * 7 + 1] + (d[j * 7 + 1] - d[i * 7 + 1]) * t, d[i * 7 + 2] + (d[j * 7 + 2] - d[i * 7 + 2]) * t);
  qa.fromArray(d, i * 7 + 3); qb.fromArray(d, j * 7 + 3);
  quat.slerpQuaternions(qa, qb, t);
}

// Setzt das Gespann auf eine eigene Lage und nimmt alles mit, was in der Geschichte lose mitfliegt (Weihnachtsmann, Sack)
const mNow = new THREE.Matrix4(), mStory = new THREE.Matrix4(), mD = new THREE.Matrix4(), mT = new THREE.Matrix4();
function applyTeamPose(pos, quat) {
  const g = N['Gespann_Root'];
  mStory.compose(g.position, g.quaternion, g.scale);
  mNow.compose(pos, quat, g.scale);
  mD.multiplyMatrices(mNow, mStory.invert());
  for (const n of story.teamNodes) {
    mT.compose(n.position, n.quaternion, n.scale).premultiply(mD);
    mT.decompose(n.position, n.quaternion, n.scale);
  }
}

let deerCount = 6;
function gallop(phase, amp) {
  for (let i = 1; i <= deerCount; i++) {
    for (const key of ['VL', 'VR', 'HL', 'HR']) {
      const hip = N[`Rentier_${i}_${key}_Schulter`];
      const knee = N[`Rentier_${i}_${key}_Knie`];
      if (!hip || !knee) continue;
      const off = { VL: 0, VR: 0.12, HL: 0.5, HR: 0.62 }[key];
      const ph = (phase + off + i * 0.23) * Math.PI * 2;
      if (key[0] === 'V') {
        hip.rotation.set((35 + 45 * amp * Math.sin(ph)) * DEG, 0, 0);
        knee.rotation.set((-40 - 40 * amp * Math.max(0, Math.cos(ph))) * DEG, 0, 0);
      } else {
        hip.rotation.set((-30 + 40 * amp * Math.sin(ph)) * DEG, 0, 0);
        knee.rotation.set((30 + 35 * amp * Math.max(0, -Math.cos(ph))) * DEG, 0, 0);
      }
    }
  }
}

const CHAPTERS = [
  [121, 'Heiligabend. Das Gespann zieht seine Runde über dem Dorf.'],
  [265, 'Der Muffel kurbelt seine Schneeball-Flak herum und nimmt Maß.'],
  [421, 'Feuer!'],
  [470, 'Treffer! Statt Flammen stiebt eine Wolke aus Schneeflocken.'],
  [553, 'Bruchlandung auf dem Stubendach.'],
  [612, 'Kopfüber durch den Schornstein …'],
  [745, '… und trotzdem wird beschert.'],
  [937, 'Durch den Kamin geht es wieder hinauf.'],
  [1033, 'Die Elfen-Pannenhilfe rückt an und flickt den Schlitten.'],
  [1225, 'Abflug!'],
  [1321, 'Karma: Der Schnee vom Ast erwischt den Muffel.'],
];
let chapterShown = '';
function showChapter(text) {
  if (text === chapterShown) return;
  chapterShown = text;
  const el = $('kapitel');
  if (!el) return;
  el.classList.remove('sichtbar');
  setTimeout(() => { el.textContent = text; if (text) el.classList.add('sichtbar'); }, 220);
}

const team = { state: 'geschichte' };                         // für HUD und Tests
const st = { phase: 'story', f: 121, s: 0, lapT: 0, reset: false, blend: null, trail: 0 };
const LAP_SECONDS = 15, FREE_SPEED = 2.7, FREE_FRAME = 300;
const tP = new THREE.Vector3(), tQ = new THREE.Quaternion(), tV = new THREE.Vector3();

function worldPos(name, out) {
  const n = N[name];
  if (n) n.getWorldPosition(out);
  return out;
}

function muffelPuff() {
  burst(worldPos('Muffel_Hals', tV.set(0, 0, 0)).clone(), 220, 2.6, true);
}

function storyEvents(fa, fb) {
  const m = story.marks;
  const crossed = (x) => fa < x && fb >= x;
  if (crossed(m.shot)) {
    const cra = N['Flak_Wiege'];
    if (cra) { cra.updateWorldMatrix(true, false); for (const mz of MUZZLES) burst(mz.clone().applyMatrix4(cra.matrixWorld), 40, 1.6, false); }
    sound.pop();
  }
  if (crossed(m.hit)) { burst(worldPos('Gespann_Root', tV).clone(), 700, 5.5, true); sound.puff(); }
  if (crossed(m.crash)) { burst(worldPos('Gespann_Root', tV).clone().add(new THREE.Vector3(0, 0.3, 0)), 280, 3.5, false); sound.puff(); }
  if (crossed(m.chimney) || crossed(m.hearth) || crossed(m.out)) burst(worldPos('Weihnachtsmann_Becken', tV).clone(), 90, 1.4, false, 0x1c1a18);
  if (crossed(m.karma)) { burst(worldPos('Muffel_Hals', tV).clone().add(new THREE.Vector3(0, 0.3, 0)), 520, 3.2, true); sound.puff(); }
  if (fb > m.hit + 4 && fb < m.crash) {
    st.trail -= (fb - fa) / story.fps;
    if (st.trail <= 0) { st.trail = 0.07; burst(worldPos('Gespann_Root', tV).clone(), 14, 0.9, true); }
  }
}

function startStory(frame) {
  st.phase = 'story';
  st.f = frame;
  st.blend = null;
}

function updateStory(dt, time) {
  if (!story) return;
  const L = story.loop;
  if (st.phase === 'story') {
    const fa = st.f;
    st.f = Math.min(story.f1, st.f + dt * story.fps);
    applyStory(st.f, mode === 'flak');
    if (st.blend) {
      // nach einem eigenen Treffer: vom Trefferort weich in die Absturzbahn der Geschichte übergehen
      const b = st.blend, g = N['Gespann_Root'];
      b.t += dt;
      const k = Math.min(1, b.t / b.dur), e = k * k * (3 - 2 * k);
      tP.copy(b.p).lerp(g.position, e);
      tQ.copy(b.q).slerp(g.quaternion, e);
      applyTeamPose(tP, tQ);
      if (k >= 1) st.blend = null;
    }
    storyEvents(fa, st.f);
    let text = '';
    for (const [f, tx] of CHAPTERS) if (st.f >= f) text = tx;
    showChapter(text);
    if (st.f >= story.f1) {
      if (mode === 'flak') { st.phase = 'frei'; st.s = L.sE; muffelPuff(); } else { st.phase = 'runde'; st.lapT = 0; st.reset = false; }
    }
  } else if (st.phase === 'runde') {
    // Ehrenrunde: von der Abflugstelle hinten herum zurück zum Anfang, dabei stellt sich die Szene wieder auf
    st.lapT += dt / LAP_SECONDS;
    const k = Math.min(1, st.lapT), e = 0.3 * k + 0.7 * k * k * (3 - 2 * k);
    if (k >= 0.5 && !st.reset) { st.reset = true; muffelPuff(); }
    applyStory(st.reset ? story.f0 : story.f1, false);
    loopPose(L.sE + (L.length - L.sE + L.sA) * e, tP, tQ);
    applyTeamPose(tP, tQ);
    gallop(time / 0.58, 1);
    showChapter(st.reset ? 'Der Muffel schüttelt sich frei. Gleich geht alles von vorn los …' : 'Das Gespann dreht eine Ehrenrunde.');
    if (k >= 1) startStory(story.f0);
  } else {
    // Flak-Modus: das Gespann kreist, bis es getroffen wird
    st.s += dt * FREE_SPEED;
    applyStory(FREE_FRAME, true);
    loopPose(st.s, tP, tQ);
    applyTeamPose(tP, tQ);
    gallop(time / 0.58, 1);
    showChapter('');
  }
  team.state = st.phase === 'frei' ? 'fliegt' : (st.phase === 'runde' ? 'runde' : 'geschichte');
}

// ------------------------------------------------------------------ Flak, Schneebälle, Treffer
const balls = [];
let mode = 'vitrine';
let aim = { yaw: 0, pitch: 25 * DEG };
let hits = 0, shots = 0;
let giftMode = false;
const flakCam = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.05, 900);
const SIGHT_EYE = new THREE.Vector3(-0.62, 0.5, -0.42);       // im Wiegen-Raum (Three-Achsen)
const MUZZLES = [new THREE.Vector3(-0.24, 0.03, -3.62), new THREE.Vector3(0.24, 0.03, -3.62)];
let muzzleIdx = 0;
const giftColors = [0xb3121f, 0x1d6b2f, 0x1b3c8c, 0xd8a23a];

function snowballMesh() {
  if (giftMode) {
    const grp = new THREE.Group();
    const c = giftColors[Math.floor(Math.random() * giftColors.length)];
    grp.add(new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.3, 0.34), new THREE.MeshStandardMaterial({ color: c, roughness: 0.4 })));
    const band = new THREE.MeshStandardMaterial({ color: 0xf2c250, metalness: 0.7, roughness: 0.3 });
    grp.add(new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.32, 0.07), band));
    grp.add(new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.32, 0.36), band));
    return grp;
  }
  return new THREE.Mesh(new THREE.SphereGeometry(0.17, 18, 12), new THREE.MeshStandardMaterial({ color: 0xeef3ff, roughness: 0.6, emissive: 0x223044 }));
}

function fire() {
  const cradle = N['Flak_Wiege'];
  if (!cradle || mode !== 'flak') return;
  const m = cradle.matrixWorld;
  const muzzle = MUZZLES[muzzleIdx++ % 2].clone().applyMatrix4(m);
  const aimPoint = new THREE.Vector3();
  flakCam.getWorldDirection(aimPoint);
  const target = flakCam.getWorldPosition(new THREE.Vector3()).add(aimPoint.multiplyScalar(30));
  const vel = target.sub(muzzle).normalize().multiplyScalar(38);
  const mesh = snowballMesh();
  mesh.position.copy(muzzle);
  scene.add(mesh);
  balls.push({ mesh, vel, life: 4.5 });
  shots++;
  recoil = 1;
  burst(muzzle, 40, 1.6, false);
  sound.pop();
  updateHud();
}
let recoil = 0;

const moonPos = new THREE.Vector3();
function updateBalls(dt) {
  const g = N['Gespann_Root'];
  const sleighPos = new THREE.Vector3();
  if (g) g.getWorldPosition(sleighPos);
  if (N['Mond']) N['Mond'].getWorldPosition(moonPos);
  for (let i = balls.length - 1; i >= 0; i--) {
    const b = balls[i];
    b.vel.y -= 6.0 * dt;
    b.mesh.position.addScaledVector(b.vel, dt);
    b.mesh.rotation.x += dt * 4;
    b.life -= dt;
    let remove = b.life <= 0 || b.mesh.position.y < 0.3;
    if (!remove && team.state === 'fliegt' && b.mesh.position.distanceTo(sleighPos) < 2.0) {
      hit(b.mesh.position.clone());
      remove = true;
    }
    if (!remove && b.mesh.position.distanceTo(moonPos) < 1.4) {
      moonEgg();
      remove = true;
    }
    if (remove) { scene.remove(b.mesh); balls.splice(i, 1); }
  }
}

function hit(at) {
  if (!story) return;
  hits++;
  burst(at, 700, 5.5, true);
  sound.puff();
  // Ab dem Treffer läuft die Geschichte weiter: Absturz, Kamin, Bescherung, Pannenhilfe, Karma
  const g = N['Gespann_Root'];
  const p = g.position.clone(), q = g.quaternion.clone();
  startStory(story.marks.hit);
  loopPose(story.loop.sH, tP, tQ);
  st.blend = { p, q, t: 0, dur: THREE.MathUtils.clamp(p.distanceTo(tP) / 9, 1.2, 3.2) };
  team.state = 'geschichte';
  toast(giftMode ? 'Volltreffer! Die Bescherung kommt diesmal von unten. 🎁' : 'Treffer! Schneeflocken statt Feuer, Bruchlandung auf dem Stubendach.');
  updateHud();
}

let moonTimer = 0;
function moonEgg() {
  moonTimer = 3.2;
  sound.puff();
  toast('Mondphase zerschossen! Für drei Sekunden Vollmond, dann stimmt die Sichel wieder.');
}

// Schneeflocken-Explosionen als Punktwolken
const bursts = [];
function burst(at, n, speed, flakes, color = 0xf2f6ff) {
  const pos = new Float32Array(n * 3);
  const vel = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    pos.set([at.x, at.y, at.z], i * 3);
    const v = new THREE.Vector3().randomDirection().multiplyScalar(speed * (0.3 + Math.random()));
    vel.set([v.x, v.y, v.z], i * 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const m = new THREE.PointsMaterial({ color, size: flakes ? 0.12 : 0.09, transparent: true, opacity: 1, depthWrite: false });
  const pts = new THREE.Points(g, m);
  scene.add(pts);
  bursts.push({ pts, vel, age: 0, life: flakes ? 3.2 : 1.2 });
}
function updateBursts(dt) {
  for (let k = bursts.length - 1; k >= 0; k--) {
    const b = bursts[k];
    b.age += dt;
    const a = b.pts.geometry.attributes.position;
    for (let i = 0; i < a.count; i++) {
      const j = i * 3;
      b.vel[j] *= 1 - 1.6 * dt; b.vel[j + 1] = b.vel[j + 1] * (1 - 1.6 * dt) - 0.8 * dt; b.vel[j + 2] *= 1 - 1.6 * dt;
      a.array[j] += b.vel[j] * dt; a.array[j + 1] += b.vel[j + 1] * dt; a.array[j + 2] += b.vel[j + 2] * dt;
    }
    a.needsUpdate = true;
    b.pts.material.opacity = Math.max(0, 1 - b.age / b.life);
    if (b.age > b.life) { scene.remove(b.pts); b.pts.geometry.dispose(); bursts.splice(k, 1); }
  }
}

function applyAim(dt) {
  const tur = N['Flak_Oberlafette'], cra = N['Flak_Wiege'];
  if (!tur || !cra) return;
  tur.rotation.set(0, aim.yaw, 0);
  cra.rotation.set(aim.pitch, 0, 0);
  recoil = Math.max(0, recoil - dt * 5);
  cra.position.z = 0 + recoil * 0.25;
}

// ------------------------------------------------------------------ Modi
function setMode(m) {
  mode = m;
  document.body.dataset.modus = m;
  // Im Flak-Modus verschwinden Kulisse, Glashaube und Ausstellungsraum, dafür gibt es den Rundum-Himmel
  for (const [n, o] of Object.entries(N)) if (/^(Himmelskulisse|Kulissenrahmen|Glashaube|Haubenprofile|Museum_|Stellungslaterne)/.test(n)) o.visible = m !== 'flak';
  if (skyDome) skyDome.visible = m === 'flak';
  const cra = N['Flak_Wiege'];
  if (m === 'flak' && cra) {
    cra.add(flakCam);
    flakCam.position.copy(SIGHT_EYE);
    flakCam.rotation.set(0, 0, 0);
    controls.enabled = false;
    const tur = N['Flak_Oberlafette'];
    const eu = new THREE.Euler();
    aim.yaw = tur ? eu.setFromQuaternion(tur.quaternion, 'YXZ').y : 0;
    aim.pitch = THREE.MathUtils.clamp(eu.setFromQuaternion(cra.quaternion, 'YXZ').x || 25 * DEG, 5 * DEG, 80 * DEG);
    if (story) { st.phase = 'frei'; st.blend = null; st.s = story.loop.sA - 16; }
    toast('Zielen: Maus bewegen · Feuer: Klick oder Leertaste · Zurück zur Vitrine: Esc oder rechte Maustaste');
  } else {
    controls.enabled = true;
    if (document.pointerLockElement) document.exitPointerLock();
    if (story) startStory(story.f0);
  }
}
// Wer die Maus mit Esc wieder freigibt, landet automatisch zurück in der Vitrine
let hadLock = false;
document.addEventListener('pointerlockchange', () => {
  if (document.pointerLockElement) { hadLock = true; return; }
  if (hadLock) { hadLock = false; if (mode === 'flak') setMode('vitrine'); }
});
canvas.addEventListener('contextmenu', (e) => { if (mode === 'flak') { e.preventDefault(); setMode('vitrine'); } });
$('btn-flak').addEventListener('click', () => setMode('flak'));
$('btn-vitrine').addEventListener('click', () => setMode('vitrine'));
$('btn-feuer').addEventListener('click', (e) => { e.stopPropagation(); fire(); });

// Zielen: Maus mit Pointer-Lock, sonst Ziehen; Touch-Ziehen
let dragging = false, lastX = 0, lastY = 0;
canvas.addEventListener('click', () => {
  if (mode !== 'flak') return;
  if (!document.pointerLockElement && matchMedia('(pointer: fine)').matches) { canvas.requestPointerLock(); return; }
  fire();
});
document.addEventListener('mousemove', (e) => {
  if (mode !== 'flak' || !document.pointerLockElement) return;
  aim.yaw -= e.movementX * 0.0022;
  aim.pitch = THREE.MathUtils.clamp(aim.pitch - e.movementY * 0.0022, 5 * DEG, 80 * DEG);
});
canvas.addEventListener('pointerdown', (e) => { if (mode === 'flak' && e.pointerType !== 'mouse') { dragging = true; lastX = e.clientX; lastY = e.clientY; } });
window.addEventListener('pointerup', () => { dragging = false; });
window.addEventListener('pointermove', (e) => {
  if (!dragging || mode !== 'flak') return;
  aim.yaw -= (e.clientX - lastX) * 0.004;
  aim.pitch = THREE.MathUtils.clamp(aim.pitch - (e.clientY - lastY) * 0.004, 5 * DEG, 80 * DEG);
  lastX = e.clientX; lastY = e.clientY;
});
canvas.addEventListener('wheel', (e) => {
  if (mode !== 'flak') return;
  flakCam.fov = THREE.MathUtils.clamp(flakCam.fov + Math.sign(e.deltaY) * 3, 18, 60);
  flakCam.updateProjectionMatrix();
}, { passive: true });

// Konami-Code: ↑↑↓↓←→←→BA
const KONAMI = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight', 'b', 'a'];
let kpos = 0;
window.addEventListener('keydown', (e) => {
  const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
  kpos = k === KONAMI[kpos] ? kpos + 1 : (k === KONAMI[0] ? 1 : 0);
  if (kpos === KONAMI.length) {
    kpos = 0;
    giftMode = !giftMode;
    toast(giftMode ? 'Geheimcode erkannt: Die Flak verschießt jetzt Geschenke. 🎁' : 'Geschenke-Flak aus, zurück zu Schneebällen.');
  }
  if (e.code === 'Space' && mode === 'flak') { e.preventDefault(); fire(); }
  if (e.key === 'Escape' && mode === 'flak' && !document.pointerLockElement) setMode('vitrine');
});

// ------------------------------------------------------------------ Geräusche (WebAudio, synthetisch)
const sound = (() => {
  let ctx = null;
  let on = true;
  const ac = () => (ctx ||= new (window.AudioContext || window.webkitAudioContext)());
  function noiseBuf(d) {
    const c = ac();
    const b = c.createBuffer(1, Math.floor(c.sampleRate * d), c.sampleRate);
    const ch = b.getChannelData(0);
    for (let i = 0; i < ch.length; i++) ch[i] = Math.random() * 2 - 1;
    return b;
  }
  return {
    toggle() { on = !on; return on; },
    pop() {
      if (!on) return;
      const c = ac(), t = c.currentTime;
      const o = c.createOscillator(), g = c.createGain();
      o.frequency.setValueAtTime(420, t); o.frequency.exponentialRampToValueAtTime(70, t + 0.12);
      g.gain.setValueAtTime(0.5, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.2);
      o.connect(g).connect(c.destination); o.start(t); o.stop(t + 0.22);
    },
    puff() {
      if (!on) return;
      const c = ac(), t = c.currentTime;
      const s = c.createBufferSource(); s.buffer = noiseBuf(0.8);
      const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 600;
      const g = c.createGain(); g.gain.setValueAtTime(0.7, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.7);
      s.connect(f).connect(g).connect(c.destination); s.start(t);
    },
  };
})();
$('btn-ton').addEventListener('click', () => { $('btn-ton').textContent = sound.toggle() ? '🔊 Ton' : '🔇 Ton'; });

// ------------------------------------------------------------------ HUD
function updateHud() { $('treffer').textContent = `Treffer ${hits} / Schüsse ${shots}`; }
let toastTimer = 0;
function toast(msg) {
  const el = $('meldung');
  el.textContent = msg;
  el.classList.add('sichtbar');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('sichtbar'), 3800);
}

window.addEventListener('resize', () => {
  for (const c of [camera, flakCam]) { c.aspect = window.innerWidth / window.innerHeight; c.updateProjectionMatrix(); }
  renderer.setSize(window.innerWidth, window.innerHeight);
  composer.setSize(window.innerWidth, window.innerHeight);
});

// ------------------------------------------------------------------ Schleife
const clock = new THREE.Clock();
let renderPass = composer.passes[0];
function loop() {
  const dt = Math.min(clock.getDelta(), 0.05);
  const time = clock.elapsedTime;
  updateStory(dt, time);
  skyUniforms.t.value = time;
  updateBalls(dt);
  updateBursts(dt);
  updateSnow(dt);
  if (mode === 'flak') applyAim(dt);
  if (moonTimer > 0) {
    moonTimer -= dt;
    moonUniforms.full.value = Math.min(1, moonUniforms.full.value + dt * 3);
  } else {
    moonUniforms.full.value = Math.max(0, moonUniforms.full.value - dt * 0.8);
  }
  controls.update();
  const cam = mode === 'flak' ? flakCam : camera;
  renderPass.camera = cam;
  if (skyDome) skyDome.position.copy(cam.getWorldPosition(new THREE.Vector3()));
  composer.render();
  requestAnimationFrame(loop);
}
updateHud();
loop();

// Test-Zugang für automatisierte Browsertests, nur mit ?test in der URL
if (new URLSearchParams(location.search).has('test')) {
  window.__dio = { N, team, st, balls, aim, fire, snowballMesh, scene, THREE, camera, controls, get story() { return story; }, get mode() { return mode; }, get hits() { return hits; },
    get giftMode() { return giftMode; }, get moonFull() { return moonUniforms.full.value; } };
}
