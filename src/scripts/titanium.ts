/** The Nuvora N in 3D, from the model of the home film. Its light follows the pointer, and its parts close as the page brings it in. */
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { moving } from './prefs';

interface Part { name: string; vertices: number; indices: number; at: number; a: number; b: number }

async function model(base: string) {
  const [answer, art] = await Promise.all([
    fetch(`${base}n.data`).then((reply) => { if (!reply.ok) throw new Error(String(reply.status)); return reply.arrayBuffer(); }),
    new THREE.TextureLoader().loadAsync(`${base}n-art.webp`),
    MeshoptDecoder.ready,
  ]);
  const size = new DataView(answer).getUint32(0, true);
  const { scale, parts } = JSON.parse(new TextDecoder().decode(new Uint8Array(answer, 4, size))) as { scale: number; parts: Part[] };
  const bytes = new Uint8Array(answer, 4 + size);
  const shapes = parts.map((part) => {
    const data = new Uint8Array(part.vertices * 16);
    MeshoptDecoder.decodeVertexBuffer(data, part.vertices, 16, bytes.subarray(part.at, part.at + part.a));
    const index = new Uint32Array(part.indices);
    MeshoptDecoder.decodeIndexBuffer(new Uint8Array(index.buffer), part.indices, 4, bytes.subarray(part.at + part.a, part.at + part.a + part.b));
    const view = new DataView(data.buffer);
    const [position, normal, uv] = [new Float32Array(part.vertices * 3), new Float32Array(part.vertices * 3), new Float32Array(part.vertices * 2)];
    for (let i = 0; i < part.vertices; i++) {
      for (let c = 0; c < 3; c++) {
        position[i * 3 + c] = (view.getInt16(i * 16 + c * 2, true) / 32767) * scale;
        normal[i * 3 + c] = view.getInt8(i * 16 + 8 + c) / 127;
      }
      for (let c = 0; c < 2; c++) uv[i * 2 + c] = view.getUint16(i * 16 + 12 + c * 2, true) / 65535;
    }
    const shape = new THREE.BufferGeometry();
    shape.setAttribute('position', new THREE.BufferAttribute(position, 3));
    shape.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
    shape.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    shape.setIndex(new THREE.BufferAttribute(index, 1));
    return { name: part.name, shape };
  });
  art.flipY = false;
  art.colorSpace = THREE.SRGBColorSpace;
  art.anisotropy = 8;
  return { shapes, art };
}

export async function titanium(section: HTMLElement, box: HTMLElement) {
  const canvas = box.querySelector('canvas')!;
  const context = canvas.getContext('webgl2', { alpha: true, antialias: true, failIfMajorPerformanceCaveat: true });
  if (!context) throw new Error('No WebGL');
  const renderer = new THREE.WebGLRenderer({ canvas, context, alpha: true, antialias: true });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.92;
  const { shapes, art } = await model(section.dataset.model!);

  // The studio: a dim room with soft strips, so the metal has something to mirror.
  const room = new THREE.Scene();
  room.background = new THREE.Color(0x08090b);
  const strip = (x: number, y: number, z: number, w: number, h: number, power: number, blue = false) => {
    const color = blue ? new THREE.Color(0.02 * power, 0.07 * power, power) : new THREE.Color(power, power * 0.985, power * 0.965);
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }));
    mesh.position.set(x, y, z);
    mesh.lookAt(0, 0, 0);
    room.add(mesh);
  };
  strip(-6, 2, 5, 1.6, 8, 7); strip(5, 1, 6, 0.7, 8, 5); strip(0, 8, 2, 9, 2, 5); strip(1, -6, 6, 9, 1.4, 1.2); strip(6, -2, -3, 2, 5, 6, true);
  const maker = new THREE.PMREMGenerator(renderer);
  const env = maker.fromScene(room, 0.03).texture;
  maker.dispose();

  const metal = (options: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial({ envMap: env, metalness: 1, ...options });
  const face = metal({ map: art, roughness: 0.3, color: new THREE.Color(2.1, 2.1, 2.1), emissiveMap: art, emissive: 0xffffff, emissiveIntensity: 0.5 });
  const glow = new THREE.MeshBasicMaterial({ color: new THREE.Color(0.1, 0.24, 2.2), toneMapped: false });
  const kinds: Record<string, THREE.Material> = {
    glow, slit: glow, ink: metal({ color: 0x24262b, roughness: 0.42 }), steel: metal({ color: 0x96989d, roughness: 0.3 }),
    chrome: metal({ color: 0xdcdde0, roughness: 0.12 }), copper: metal({ color: 0xb98563, roughness: 0.3 }),
  };
  const groups: Record<string, THREE.Group> = {};
  const whole = new THREE.Group();
  const places: Record<string, [number, number]> = { rotor0: [-0.2889, 1.1779], rotor1: [0, 0.884], rotor2: [0.2938, 0.5852] };
  for (const { name, shape } of shapes) {
    const [part, kind] = name.split('-') as [string, string];
    const group = (groups[part] ??= new THREE.Group());
    group.add(new THREE.Mesh(shape, kinds[kind.replace(/\d+$/, '')] ?? face));
    const at = places[part];
    // Rotors turn around their own middle. Everything else is measured from the middle of the N.
    if (at) group.userData.home = [at[0], at[1] - 0.95];
    whole.add(group);
  }
  const scene = new THREE.Scene();
  scene.add(whole);
  const lamp = new THREE.PointLight(0xffffff, 13, 0, 1.6);
  const cold = new THREE.PointLight(0x2445ff, 3.2, 0, 1.6);
  const fill = new THREE.DirectionalLight(0xffffff, 0.5);
  fill.position.set(-2, 3, 5);
  scene.add(lamp, cold, fill);
  const camera = new THREE.PerspectiveCamera(24, 1, 0.1, 40);

  const aim = { x: -0.25, y: 0.3 };
  const now = { x: -0.25, y: 0.3, open: 1 };
  let seen = false;
  let frame = 0;
  let last = 0;
  const goal = () => {
    const { top, height } = section.getBoundingClientRect();
    const share = Math.min(1, Math.max(0, (innerHeight * 0.95 - top) / (height * 0.82)));
    return moving() ? 1 - share * share * (3 - 2 * share) : 0;
  };
  const set = (part: string, x: number, y: number, z: number) => {
    const group = groups[part]!;
    const home = (group.userData.home as [number, number] | undefined) ?? [0, 0];
    group.position.set(home[0] + x, home[1] + y, z);
  };
  const draw = (time: number) => {
    frame = 0;
    const passed = last ? Math.min(0.05, (time - last) / 1000) : 0.016;
    last = time;
    const ease = 1 - Math.exp(-passed * 5);
    const wanted = goal();
    now.x += (aim.x - now.x) * ease;
    now.y += (aim.y - now.y) * ease;
    now.open += (wanted - now.open) * ease;
    const o = now.open;
    set('front', 0.02 * o, 0.05 * o, 0.62 * o);
    set('left', -0.26 * o, 0, 0.16 * o);
    set('right', 0.26 * o, 0.03 * o, 0.1 * o);
    set('back', 0, 0, 0.24 * o);
    set('core', 0, 0, -0.06 * o);
    ['rotor0', 'rotor1', 'rotor2'].forEach((name, i) => { set(name, 0, 0, 0.13 * o - 0.05); /* closed, they rest behind the back plate */ groups[name]!.rotation.z = (i % 2 ? 1 : -1) * o * 3; });
    whole.rotation.set(-now.y * 0.1, now.x * 0.26 - 0.5 * o, 0);
    lamp.position.set(now.x * 3.4, 0.6 + now.y * 2.2, 2.7);
    cold.position.set(-now.x * 2.4 + 0.6, -0.9, 1.5);
    face.envMapRotation.y = now.x * 0.5;
    renderer.render(scene, camera);
    section.dataset.ready = '';
    if (seen && Math.abs(aim.x - now.x) + Math.abs(aim.y - now.y) + Math.abs(wanted - now.open) > 0.002) frame = requestAnimationFrame(draw);
    else last = 0;
  };
  const wake = () => { if (seen) frame ||= requestAnimationFrame(draw); };
  const fit = () => {
    const { clientWidth: w, clientHeight: h } = canvas;
    if (!w || !h) return;
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    const wide = innerWidth >= 900;
    // On a wide screen the N stands to the right of the words. On a phone it stands above them.
    const back = wide ? 6.5 : Math.max(5.6, 6.6 / Math.min(1.2, camera.aspect + 0.2));
    camera.position.set(0, 0, back);
    // Its right side keeps to the page's own edge, also on a very wide screen.
    const inner = section.querySelector<HTMLElement>('.words')!;
    const half = w / 2 - parseFloat(getComputedStyle(inner).paddingRight);
    camera.setViewOffset(w, h, wide ? -Math.min(w * 0.225, half - h * 0.36) : 0, 0, w, h);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
    wake();
  };
  new ResizeObserver(fit).observe(canvas);
  new IntersectionObserver(([entry]) => { seen = entry!.isIntersecting; wake(); }).observe(section);
  addEventListener('scroll', wake, { passive: true });
  addEventListener('motionchange', wake);
  section.addEventListener('pointermove', (event) => {
    if (!moving()) return;
    const area = section.getBoundingClientRect();
    aim.x = ((event.clientX - area.left) / area.width) * 2 - 1;
    aim.y = 1 - ((event.clientY - area.top) / area.height) * 2;
    wake();
  }, { passive: true });
  canvas.addEventListener('webglcontextlost', () => { seen = false; delete section.dataset.ready; });
  addEventListener('pagehide', (event) => { if (!event.persisted) { seen = false; renderer.dispose(); renderer.forceContextLoss(); } });
}
