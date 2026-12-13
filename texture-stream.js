/* A small, bounded queue for local maps. A jump replaces pending work,
   but an in-flight decode can still benefit other scenes sharing a map. */
function createTextureStream(renderer, install) {
  'use strict';
  const loader = new THREE.TextureLoader();
  const requested = new Set();
  let queue = [];
  let active = 0;

  function mapLimit(key) {
    const height = renderer.domElement.height;
    // Large displays retain the full 4K maps. Avoid four times the
    // decoded storage for the same small on-screen disc on a phone.
    const limit = height > 1800 ? 4096 : height > 800 ? 2048 : 1024;
    return Math.min(renderer.capabilities.maxTextureSize,
      key === 'milkyway' ? Math.max(2048, limit) : limit);
  }

  async function read(key) {
    const url = 'assets/textures/' + key + '.webp';
    const cap = mapLimit(key);
    let texture;
    // Keep the image-element route on iOS, which can ignore bitmap flipY.
    const ios = /iP(hone|ad|od)/.test(navigator.userAgent) ||
      (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    if (window.createImageBitmap && window.fetch && !ios && location.protocol !== 'file:') {
      try {
        const response = await fetch(url);
        if (!response.ok) return null;
        const options = {imageOrientation: 'flipY', premultiplyAlpha: 'none'};
        const width = ['earth','saturn','jupiter','milkyway','ringPat','ringSat'].includes(key)
          ? 4096 : key === 'iss' ? 256 : key.endsWith('Bump') ? 1024 : 2048;
        if (width > cap) options.resizeWidth = cap;
        texture = new THREE.Texture(await createImageBitmap(await response.blob(), options));
        texture.flipY = false;
      } catch (_) { /* Try the image element decoder. */ }
    }
    if (!texture) {
      texture = await new Promise(resolve => {
        loader.load(url, resolve, undefined, () => resolve(null));
      });
      if (!texture) return null;
    }
    const image = texture.image;
    if (image.width > cap) {
      const canvas = document.createElement('canvas');
      canvas.width = cap;
      canvas.height = Math.max(1, Math.round(image.height * cap / image.width));
      canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
      texture.image = canvas;
      if (image.close) image.close();
    }
    texture.encoding = key.endsWith('Bump') || key === 'ringPat'
      ? THREE.LinearEncoding : THREE.sRGBEncoding;
    texture.anisotropy = renderer.capabilities.getMaxAnisotropy();
    texture.needsUpdate = true;
    return texture;
  }

  function pump() {
    while (active < 2 && queue.length) {
      const key = queue.shift();
      if (requested.has(key)) continue;
      requested.add(key);
      active++;
      read(key).catch(() => null)
        .then(texture => install(key, texture))
        .finally(() => { active--; pump(); });
    }
  }

  return function prioritize(keys) {
    queue = keys.slice();
    pump();
  };
}
