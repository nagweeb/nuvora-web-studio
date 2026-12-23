/** The mug on the Services page. Everything here is made in code: a turned body, a handle, and the visitor's words as a printed glaze. */
import * as THREE from 'three';
import { moving } from './prefs';

export function mug(stage: HTMLElement) {
  const canvas = stage.querySelector('canvas')!;
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(26, 1.6, 0.1, 30);
  camera.position.set(0, 1.5, 7.2);
  camera.lookAt(0, -0.02, 0);

  // Two windows and a dark room, seen only in the glaze.
  const room = new THREE.Scene();
  room.background = new THREE.Color(0x191a1d);
  const pane = (x: number, y: number, z: number, w: number, h: number, power: number) => {
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(power, power, power * 0.97), side: THREE.DoubleSide }));
    mesh.position.set(x, y, z);
    mesh.lookAt(0, 0, 0);
    room.add(mesh);
  };
  pane(-6, 3, 4, 3, 6, 7); pane(6, 2, 2, 1.2, 6, 6); pane(0, 8, 1, 7, 3, 3.5);
  const maker = new THREE.PMREMGenerator(renderer);
  scene.environment = maker.fromScene(room, 0.02).texture;
  maker.dispose();
  const sun = new THREE.DirectionalLight(0xfff6ea, 2.6);
  sun.position.set(-3, 5, 4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  sun.shadow.radius = 6;
  Object.assign(sun.shadow.camera, { left: -3, right: 3, top: 3, bottom: -3, near: 1, far: 14 });
  scene.add(sun);

  // Profile in order: under the foot, up the outside, over the lip, down the inside.
  const [R, H] = [0.92, 2];
  const point = (x: number, y: number) => new THREE.Vector2(x, y - H / 2);
  const outside = [point(0, 0.03), point(0.66, 0.03), point(0.7, 0), point(0.76, 0.005), point(0.84, 0.05), point(0.895, 0.14), point(R, 0.28), point(R, 0.6), point(R, 1), point(R, 1.4), point(R, 1.8), point(R - 0.004, 1.94), point(R - 0.02, 1.985), point(R - 0.05, 2), point(R - 0.08, 1.985), point(R - 0.095, 1.94), point(R - 0.1, 1.5), point(R - 0.1, 0.4), point(0.7, 0.16), point(0, 0.14)];
  const glaze = new THREE.MeshPhysicalMaterial({ color: 0x1a35c4, roughness: 0.24, clearcoat: 1, clearcoatRoughness: 0.12 });
  const cup = new THREE.Group();
  const add = (geometry: THREE.BufferGeometry, material: THREE.Material) => { const mesh = new THREE.Mesh(geometry, material); mesh.castShadow = mesh.receiveShadow = true; cup.add(mesh); return mesh; };
  add(new THREE.LatheGeometry(outside, 96), glaze);
  const ear = new THREE.CatmullRomCurve3([[0.86, 0.62], [1.18, 0.66], [1.44, 0.42], [1.5, 0.02], [1.34, -0.38], [1.06, -0.56], [0.84, -0.6]].map(([x, y]) => new THREE.Vector3(x, y, 0)));
  add(new THREE.TubeGeometry(ear, 60, 0.115, 18), glaze).scale.z = 1.25;
  const coffee = new THREE.Mesh(new THREE.CircleGeometry(R - 0.1, 64), new THREE.MeshPhysicalMaterial({ color: 0x1c0d06, roughness: 0.08 }));
  coffee.rotation.x = -Math.PI / 2;
  coffee.position.y = 0.72;
  cup.add(coffee);

  // The words are drawn flat, then wrapped around the front.
  const sheet = Object.assign(document.createElement('canvas'), { width: 1024, height: 512 });
  const pen = sheet.getContext('2d')!;
  const print = new THREE.CanvasTexture(sheet);
  print.colorSpace = THREE.SRGBColorSpace;
  print.anisotropy = 8;
  const arc = 2.3;
  const label = new THREE.Mesh(new THREE.CylinderGeometry(R + 0.003, R + 0.003, 1.15, 64, 1, true, -arc / 2, arc), new THREE.MeshPhysicalMaterial({ map: print, transparent: true, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.12 }));
  label.position.y = 0.05;
  cup.add(label);
  scene.add(cup);
  const table = new THREE.Mesh(new THREE.CircleGeometry(5, 48), new THREE.ShadowMaterial({ opacity: 0.55 }));
  table.rotation.x = -Math.PI / 2;
  table.position.y = -H / 2;
  table.receiveShadow = true;
  scene.add(table);

  let [angle, goal, speed, frame, last] = [-0.2, -0.2, 0, 0, 0];
  let held = false;
  let seen = true;
  const color = new THREE.Color(0x1a35c4);
  const draw = (time: number) => {
    frame = 0;
    const passed = last ? Math.min(0.05, (time - last) / 1000) : 0.016;
    last = time;
    if (!held) { goal += speed * passed; speed *= Math.exp(-passed * 3); }
    const calm = !moving();
    angle = calm ? goal : angle + (goal - angle) * (1 - Math.exp(-passed * 9));
    if (calm) glaze.color.copy(color); else glaze.color.lerp(color, 1 - Math.exp(-passed * 7));
    cup.rotation.y = angle;
    renderer.render(scene, camera);
    const far = Math.abs(goal - angle) > 0.001 || Math.abs(speed) > 0.01 || Math.abs(glaze.color.r - color.r) + Math.abs(glaze.color.g - color.g) + Math.abs(glaze.color.b - color.b) > 0.003;
    if (far && seen) frame = requestAnimationFrame(draw); else last = 0;
  };
  const wake = () => { frame ||= requestAnimationFrame(draw); };
  const fit = () => {
    const { clientWidth: w, clientHeight: h } = stage;
    if (!w || !h) return;
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  };
  new ResizeObserver(fit).observe(stage);
  new IntersectionObserver(([entry]) => { seen = entry!.isIntersecting; if (seen) wake(); }).observe(stage);
  let [x, t] = [0, 0];
  canvas.addEventListener('pointerdown', (event) => { held = true; speed = 0; x = event.clientX; t = event.timeStamp; canvas.setPointerCapture(event.pointerId); });
  canvas.addEventListener('pointermove', (event) => {
    if (!held) return;
    const by = ((event.clientX - x) / stage.clientWidth) * 5;
    speed = Math.max(-8, Math.min(8, by / Math.max(0.008, (event.timeStamp - t) / 1000)));
    goal += by; x = event.clientX; t = event.timeStamp;
    wake();
  });
  for (const type of ['pointerup', 'pointercancel'] as const) canvas.addEventListener(type, (event) => { held = false; if (event.timeStamp - t > 80 || !moving()) speed = 0; wake(); });

  return {
    dress(words: string, paint: string) {
      color.set(paint);
      const light = color.getHSL({ h: 0, s: 0, l: 0 }).l > 0.5;
      pen.clearRect(0, 0, 1024, 512);
      pen.fillStyle = light ? '#2b2620' : '#f4efe4';
      pen.textAlign = 'center';
      pen.textBaseline = 'middle';
      // One line while it fits at a good size, then two.
      const split = words.length > 9 && words.includes(' ') ? [words.slice(0, words.indexOf(' ', Math.max(0, words.length / 2 - 5)) + 1 || undefined), words.slice(words.indexOf(' ', Math.max(0, words.length / 2 - 5)) + 1)] : [words];
      const lines = split.map((part) => part.trim()).filter(Boolean);
      let size = 190;
      const font = () => (pen.font = `600 ${size}px "Inter Tight Variable", sans-serif`);
      for (font(); size > 40 && Math.max(...lines.map((part) => pen.measureText(part).width), 0) > 660; font()) size -= 6;
      lines.forEach((part, i) => pen.fillText(part, 512, 256 + (i - (lines.length - 1) / 2) * size * 1.02));
      print.needsUpdate = true;
      wake();
    },
    turn() { goal = angle + Math.PI * 2; speed = 0; wake(); },
    face() { goal = Math.round(goal / (Math.PI * 2)) * Math.PI * 2; speed = 0; wake(); },
  };
}
