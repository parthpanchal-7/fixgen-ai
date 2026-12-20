const MAX_SKIP_BYTES = 300 * 1024;

let cachedWebpSupport = null;
function supportsWebP() {
  if (cachedWebpSupport !== null) return cachedWebpSupport;
  try {
    const c = document.createElement('canvas');
    cachedWebpSupport = c.toDataURL('image/webp').startsWith('data:image/webp');
  } catch {
    cachedWebpSupport = false;
  }
  return cachedWebpSupport;
}

/**
 * Resize and re-encode an image file client-side (WebP when supported, else JPEG).
 * Cuts mobile upload size and Gemini Vision latency significantly.
 */
export function resizeImage(file, maxDim = 1024, quality = 0.80) {
  return new Promise((resolve, reject) => {
    if (!file || !file.type.startsWith('image/')) {
      resolve(file);
      return;
    }

    const img = new Image();
    const url = URL.createObjectURL(file);

    img.onload = () => {
      URL.revokeObjectURL(url);
      let { width, height } = img;

      if (width <= maxDim && height <= maxDim && file.size <= MAX_SKIP_BYTES) {
        resolve(file);
        return;
      }

      if (width > maxDim || height > maxDim) {
        if (width > height) {
          height = Math.round((height * maxDim) / width);
          width = maxDim;
        } else {
          width = Math.round((width * maxDim) / height);
          height = maxDim;
        }
      }

      const useWebP = supportsWebP();
      const targetMime = useWebP ? 'image/webp' : 'image/jpeg';
      const targetExt = useWebP ? '.webp' : '.jpg';

      const canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(img, 0, 0, width, height);

      canvas.toBlob(
        (blob) => {
          if (!blob) {
            resolve(file);
            return;
          }
          const baseName = file.name.includes('.')
            ? file.name.replace(/\.[^.]+$/, '')
            : file.name;
          resolve(new File([blob], baseName + targetExt, { type: targetMime }));
        },
        targetMime,
        quality
      );
    };

    img.onerror = (err) => {
      URL.revokeObjectURL(url);
      reject(err);
    };

    img.src = url;
  });
}
