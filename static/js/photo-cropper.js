/**
 * Lightweight Canvas Photo Cropper calibrated to the Card Photo Frame (208:257 ~ 0.81).
 */
document.addEventListener('DOMContentLoaded', () => {
  const fileInput = document.getElementById('id_photo');
  const hiddenInput = document.getElementById('id_cropped_photo_data');
  const previewCanvas = document.getElementById('photo-crop-canvas');
  const zoomInput = document.getElementById('photo-crop-zoom');
  const resetBtn = document.getElementById('photo-crop-reset');
  const cropControls = document.getElementById('photo-crop-controls');

  if (!fileInput || !previewCanvas || !hiddenInput) return;

  const ctx = previewCanvas.getContext('2d');
  const FRAME_W = 260;
  const FRAME_H = 320; // Matches 207:255 card photo frame ratio
  previewCanvas.width = FRAME_W;
  previewCanvas.height = FRAME_H;

  let loadedImg = null;
  let scale = 1;
  let minScale = 1;
  let offsetX = 0;
  let offsetY = 0;
  let dragging = false;
  let startX = 0;
  let startY = 0;

  function draw() {
    ctx.fillStyle = '#F7F6F3';
    ctx.fillRect(0, 0, FRAME_W, FRAME_H);
    if (!loadedImg) return;

    const drawW = loadedImg.width * scale;
    const drawH = loadedImg.height * scale;
    ctx.drawImage(loadedImg, offsetX, offsetY, drawW, drawH);

    try {
      hiddenInput.value = previewCanvas.toDataURL('image/jpeg', 0.92);
    } catch (_) {}
  }

  function resetCrop() {
    if (!loadedImg) return;
    minScale = Math.max(FRAME_W / loadedImg.width, FRAME_H / loadedImg.height);
    scale = minScale;
    if (zoomInput) {
      zoomInput.min = minScale.toFixed(2);
      zoomInput.max = (minScale * 3).toFixed(2);
      zoomInput.step = '0.02';
      zoomInput.value = scale.toFixed(2);
    }
    offsetX = (FRAME_W - loadedImg.width * scale) / 2;
    offsetY = (FRAME_H - loadedImg.height * scale) / 2;
    draw();
  }

  fileInput.addEventListener('change', (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      const img = new Image();
      img.onload = () => {
        loadedImg = img;
        if (cropControls) cropControls.style.display = 'block';
        resetCrop();
      };
      img.src = ev.target.result;
    };
    reader.readAsDataURL(file);
  });

  if (zoomInput) {
    zoomInput.addEventListener('input', () => {
      if (!loadedImg) return;
      const oldScale = scale;
      scale = parseFloat(zoomInput.value) || minScale;
      const centerX = FRAME_W / 2;
      const centerY = FRAME_H / 2;
      offsetX = centerX - ((centerX - offsetX) / oldScale) * scale;
      offsetY = centerY - ((centerY - offsetY) / oldScale) * scale;
      draw();
    });
  }

  if (resetBtn) {
    resetBtn.addEventListener('click', resetCrop);
  }

  previewCanvas.addEventListener('pointerdown', (e) => {
    if (!loadedImg) return;
    dragging = true;
    startX = e.clientX - offsetX;
    startY = e.clientY - offsetY;
    previewCanvas.setPointerCapture(e.pointerId);
  });

  previewCanvas.addEventListener('pointermove', (e) => {
    if (!dragging || !loadedImg) return;
    offsetX = e.clientX - startX;
    offsetY = e.clientY - startY;
    draw();
  });

  previewCanvas.addEventListener('pointerup', () => { dragging = false; });
  previewCanvas.addEventListener('pointercancel', () => { dragging = false; });
});

