import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { requiresMeshopt } from './glb';

/** Decode a verified gallery buffer. Keep the decoder out of ordinary model loads. */
export async function parseGalleryGlb(buffer: ArrayBuffer) {
  const loader = new GLTFLoader();
  if (requiresMeshopt(buffer)) {
    const { MeshoptDecoder } = await import('three/examples/jsm/libs/meshopt_decoder.module.js');
    loader.setMeshoptDecoder(MeshoptDecoder);
  }
  return loader.parseAsync(buffer, '');
}
