// Packs the model from art/blender/n_export.py for the web: node scripts/pack-n.mjs
// The N is centered on its own middle, and each rotor on its axle.
// One small file: a JSON list of parts, then their corners and triangles, compressed with meshoptimizer.
import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptEncoder } from 'meshoptimizer/encoder';
import sharp from 'sharp';
await MeshoptEncoder.ready;
const glb = readFileSync('art/out/n/n.glb');
const jsonSize = glb.readUInt32LE(12);
const gltf = JSON.parse(glb.subarray(20, 20 + jsonSize));
const bin = glb.subarray(28 + jsonSize);
const kinds = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const read = (index) => {
  const a = gltf.accessors[index];
  const v = gltf.bufferViews[a.bufferView];
  const size = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type];
  const start = bin.byteOffset + (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
  return new kinds[a.componentType](bin.buffer.slice(start, start + a.count * size * kinds[a.componentType].BYTES_PER_ELEMENT));
};
const SCALE = 1.4;
const parts = [];
const chunks = [];
let at = 0;
const add = (bytes) => { chunks.push(bytes); at += bytes.length; return bytes.length; };
for (const node of gltf.nodes) {
  if (node.mesh === undefined) continue;
  for (const p of gltf.meshes[node.mesh].primitives) {
    const [pos, nor, index] = [read(p.attributes.POSITION), read(p.attributes.NORMAL), Uint32Array.from(read(p.indices))];
    const uv = p.attributes.TEXCOORD_0 !== undefined ? read(p.attributes.TEXCOORD_0) : null;
    const count = pos.length / 3;
    const [remap, unique] = MeshoptEncoder.reorderMesh(index, true, true);
    const data = new DataView(new ArrayBuffer(unique * 16));
    for (let i = 0; i < count; i++) {
      const to = remap[i];
      if (to === 0xffffffff) continue;
      for (let c = 0; c < 3; c++) {
        const value = Math.round(((pos[i * 3 + c] - (c === 1 && !node.name.startsWith('rotor') ? 0.95 : 0)) / SCALE) * 32767);
        if (Math.abs(value) > 32767) throw new Error(`${node.name} is out of range`);
        data.setInt16(to * 16 + c * 2, value, true);
        data.setInt8(to * 16 + 8 + c, Math.round(nor[i * 3 + c] * 127));
      }
      if (uv) for (let c = 0; c < 2; c++) data.setUint16(to * 16 + 12 + c * 2, Math.round(uv[i * 2 + c] * 65535), true);
    }
    const vertices = MeshoptEncoder.encodeVertexBuffer(new Uint8Array(data.buffer), unique, 16);
    const triangles = MeshoptEncoder.encodeIndexBuffer(new Uint8Array(index.buffer), index.length, 4);
    parts.push({ name: node.name, vertices: unique, indices: index.length, at, a: add(vertices), b: add(triangles) });
  }
}
const head = Buffer.from(JSON.stringify({ scale: SCALE, parts }));
const size = Buffer.alloc(4);
size.writeUInt32LE(head.length);
writeFileSync('public/n/n.data', Buffer.concat([size, head, ...chunks]));
await sharp('art/out/n/n-art.png').webp({ quality: 86 }).toFile('public/n/n-art.webp');
console.log(parts.length, 'parts', 4 + head.length + at, 'bytes');
