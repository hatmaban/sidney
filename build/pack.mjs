// Shrinks the exported room for the web: smaller WebP textures and compressed geometry.
// Usage: node pack.mjs raw.glb parlor.glb
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, weld, textureCompress, meshopt } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(process.argv[2]);
const big = /wallpaper|rug|floor|walnut|drape|lace|sketch|books|street|frieze/i, hero = /claret|armchair|gold|sofa|page/i;
for (const m of doc.getRoot().listMaterials()) {
  const small = !big.test(m.getName()) && !hero.test(m.getName());
  for (const [t, role] of [[m.getBaseColorTexture(), 'c'], [m.getNormalTexture(), 'n'], [m.getMetallicRoughnessTexture(), 'r'], [m.getOcclusionTexture(), 'r'], [m.getEmissiveTexture(), 'c']]) {
    if (!t) continue;
    const size = /rug/.test(m.getName()) ? 1720 : small || (role === 'r') || (role === 'n' && !hero.test(m.getName())) ? 512 : 1024;
    t.setExtras({ size: Math.max(size, t.getExtras().size ?? 0) });
  }
  m.setOcclusionTexture(null); m.setEmissiveTexture(null);
}
await doc.transform(prune({ keepAttributes: true, keepExtras: true }), dedup());
for (const t of doc.getRoot().listTextures()) {
  const s = t.getExtras().size ?? 512; t.setExtras({});
  t.setImage(await sharp(t.getImage()).resize(s, s, { fit: 'inside', withoutEnlargement: true }).webp({ quality: 84 }).toBuffer()).setMimeType('image/webp');
}
const { EXTTextureWebP } = await import('@gltf-transform/extensions'); doc.createExtension(EXTTextureWebP).setRequired(true);
await doc.transform(weld(), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizeTexcoord: 14, quantizeGeneric: 10 }));
await io.write(process.argv[3], doc);
const r = doc.getRoot(); console.log(r.listTextures().length, 'textures', r.listMaterials().length, 'materials');
for (const m of r.listMeshes()) console.log(m.getName(), m.listPrimitives().length, m.listPrimitives().reduce((a, p) => a + p.getIndices().getCount() / 3, 0), m.listPrimitives()[0].listSemantics().join());
