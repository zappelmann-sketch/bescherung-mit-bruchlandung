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
const RIDGE = B(4.3, -4.5, 7.22);                              // Landeplatz auf dem Stubendach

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

// Rundum-Himmel für den Flak-Modus (gleiche Abbildung wie im Film)
function setupSkyDome() {
  const tex = new THREE.TextureLoader().load('textur/himmel.jpg');
  tex.colorSpace = THREE.SRGBColorSpace;
  skyDome = new THREE.Mesh(new THREE.SphereGeometry(400, 64, 32), new THREE.ShaderMaterial({
    uniforms: { map: { value: tex } },
    side: THREE.BackSide,
    depthWrite: false,
    vertexShader: `varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
    fragmentShader: `uniform sampler2D map; varying vec3 vD;
      void main(){
        vec3 d = normalize(vD);
        float phi = atan(d.x, -d.z);
        float u = phi * 0.272837 + 0.5; u = 1.0 - abs(mod(u, 2.0) - 1.0);
        float z = d.y;
        float v = clamp(z / sqrt(max(1.0 - z * z, 1e-4)), 0.0, 0.999);
        if (z < 0.0) v = 0.0;
        gl_FragColor = vec4(texture2D(map, vec2(u, v)).rgb, 1.0);
        #include <colorspace_fragment>
      }`,
  }));
  skyDome.visible = false;
  skyDome.renderOrder = -1;
  scene.add(skyDome);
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

// ------------------------------------------------------------------ Gespann: Rundflug, Galopp, Absturz
const flight = new THREE.CatmullRomCurve3([
  B(-16, 6, 12.5), B(-8, 0.5, 13.5), B(0, -4.5, 12.5), B(10, -3, 13), B(15, 3, 13.8), B(10, 10, 14.5),
  B(0, 11, 13.5), B(-10, 11, 13),
], true, 'catmullrom', 0.5);
const team = { t: 0, state: 'fliegt', timer: 0, from: new THREE.Vector3(), q0: new THREE.Quaternion() };
const LOOP_SECONDS = 26;
const tmpM = new THREE.Matrix4();

function gallop(phase, amp) {
  for (let i = 1; i <= 4; i++) {
    for (const key of ['VL', 'VR', 'HL', 'HR']) {
      const hip = N[`Rentier_${i}_${key}_Schulter`];
      const knee = N[`Rentier_${i}_${key}_Knie`];
      if (!hip || !knee) continue;
      const off = { VL: 0, VR: 0.12, HL: 0.5, HR: 0.62 }[key];
      const ph = (phase + off + i * 0.23) * Math.PI * 2;
      if (key[0] === 'V') {
        hip.rotation.x = (35 + 45 * amp * Math.sin(ph)) * DEG;
        knee.rotation.x = (-40 - 40 * amp * Math.max(0, Math.cos(ph))) * DEG;
      } else {
        hip.rotation.x = (-30 + 40 * amp * Math.sin(ph)) * DEG;
        knee.rotation.x = (30 + 35 * amp * Math.max(0, -Math.cos(ph))) * DEG;
      }
    }
  }
}

function orientAlong(obj, pos, dir, bank = 0) {
  tmpM.lookAt(pos, pos.clone().add(dir), new THREE.Vector3(0, 1, 0));
  obj.quaternion.setFromRotationMatrix(tmpM);
  obj.rotateZ(bank);
}

function updateTeam(dt, time) {
  const g = N['Gespann_Root'];
  if (!g) return;
  if (team.state === 'fliegt') {
    team.t = (team.t + dt / LOOP_SECONDS) % 1;
    const p = flight.getPointAt(team.t);
    const d = flight.getTangentAt(team.t);
    const d2 = flight.getTangentAt((team.t + 0.01) % 1);
    const turn = d.clone().cross(d2).y;
    g.position.copy(p);
    orientAlong(g, p, d, -turn * 18);
    gallop(time / 0.6, 1);
  } else if (team.state === 'stürzt') {
    team.timer += dt;
    const k = Math.min(1, team.timer / 2.4);
    const e = k * k * (3 - 2 * k);
    const mid = team.from.clone().lerp(RIDGE, 0.5).add(new THREE.Vector3(0, 2.0, 0));
    const p = new THREE.Vector3().copy(team.from).lerp(mid, e).lerp(mid.clone().lerp(RIDGE, e), e);
    g.position.copy(p);
    const spin = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.sin(team.timer * 9) * 0.5 * (1 - k));
    const qEnd = new THREE.Quaternion().setFromEuler(new THREE.Euler(-12 * DEG, -Math.PI / 2, 0, 'YXZ'));
    g.quaternion.copy(team.q0).slerp(qEnd, e).multiply(spin);
    gallop(time / 0.25, 1.4);
    if (k >= 1) { team.state = 'dach'; team.timer = 0; burst(RIDGE.clone().add(new THREE.Vector3(0, 0.6, 0)), 260, 3.5, false); }
  } else if (team.state === 'dach') {
    team.timer += dt;
    gallop(0, 0.15);
    if (team.timer > 3.2) { team.state = 'startet'; team.timer = 0; team.from.copy(g.position); team.q0.copy(g.quaternion); }
  } else if (team.state === 'startet') {
    team.timer += dt;
    const k = Math.min(1, team.timer / 3.0);
    const target = flight.getPointAt(team.t);
    const p = team.from.clone().lerp(target, k * k * (3 - 2 * k));
    p.y += Math.sin(k * Math.PI) * 2.5;
    g.position.copy(p);
    const d = flight.getTangentAt(team.t);
    const qT = new THREE.Quaternion();
    tmpM.lookAt(target, target.clone().add(d), new THREE.Vector3(0, 1, 0));
    qT.setFromRotationMatrix(tmpM);
    g.quaternion.copy(team.q0).slerp(qT, k);
    gallop(time / 0.6, 1);
    if (k >= 1) team.state = 'fliegt';
  }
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
  hits++;
  burst(at, 700, 5.5, true);
  sound.puff();
  const g = N['Gespann_Root'];
  team.state = 'stürzt';
  team.timer = 0;
  team.from.copy(g.position);
  team.q0.copy(g.quaternion);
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
function burst(at, n, speed, flakes) {
  const pos = new Float32Array(n * 3);
  const vel = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    pos.set([at.x, at.y, at.z], i * 3);
    const v = new THREE.Vector3().randomDirection().multiplyScalar(speed * (0.3 + Math.random()));
    vel.set([v.x, v.y, v.z], i * 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const m = new THREE.PointsMaterial({ color: 0xf2f6ff, size: flakes ? 0.12 : 0.09, transparent: true, opacity: 1, depthWrite: false });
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
  for (const [n, o] of Object.entries(N)) if (/^(Himmelskulisse|Kulissenrahmen|Glashaube|Haubenprofile|Museum_)/.test(n)) o.visible = m !== 'flak';
  if (skyDome) skyDome.visible = m === 'flak';
  const cra = N['Flak_Wiege'];
  if (m === 'flak' && cra) {
    cra.add(flakCam);
    flakCam.position.copy(SIGHT_EYE);
    flakCam.rotation.set(0, 0, 0);
    controls.enabled = false;
    const tur = N['Flak_Oberlafette'];
    aim.yaw = tur ? tur.rotation.y : 0;
    aim.pitch = cra.rotation.x || 25 * DEG;
    toast('Zielen mit Maus oder Finger, Feuer mit Klick, Leertaste oder dem roten Knopf.');
  } else {
    controls.enabled = true;
    if (document.pointerLockElement) document.exitPointerLock();
  }
}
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
  updateTeam(dt, time);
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
  window.__dio = { N, team, balls, aim, fire, snowballMesh, scene, THREE, get mode() { return mode; }, get hits() { return hits; },
    get giftMode() { return giftMode; }, get moonFull() { return moonUniforms.full.value; } };
}
