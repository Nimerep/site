(() => {
  const canvas = document.querySelector('.portfolio-home .matrix');
  if (!canvas) return;

  const hero = canvas.closest('.hero');
  const paint = canvas.getContext('2d');
  if (!paint) return;

  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  let inView = true;
  let matrixTimer;
  let width, height, streams = [];

function drawMatrix(advance = false) {
  paint.clearRect(0, 0, width, height);
  paint.font = '12px Consolas, monospace';
  for (const stream of streams) {
    stream.y += advance ? stream.speed : 0;
    if (stream.y > height + 155) stream.y = -10;
    stream.glyphs.forEach((glyph, row) => {
      paint.fillStyle = 'rgba(121,242,178,' + (stream.strength * (1 - row / stream.glyphs.length)) + ')';
      paint.fillText(glyph, stream.x, stream.y - row * 16);
    });
  }
}

function sizeMatrix() {
  width = canvas.clientWidth;
  height = canvas.clientHeight;
  const scale = Math.min(devicePixelRatio || 1, 1.5);
  canvas.width = width * scale;
  canvas.height = height * scale;
  paint.setTransform(scale, 0, 0, scale, 0, 0);
  const glyphs = '01+÷=·<>:αβλΣΔ';
  streams = Array.from({length: width < 690 ? 10 : 24}, (_, column) => {
    const distance = (column >> 1) * (width < 690 ? 13 : 20) + 8;
    return {
      x: column % 2 ? width - distance - 7 : distance,
      y: Math.random() * height,
      speed: 2 + Math.random() * 4,
      strength: (width < 690 ? .12 : .22) / (1 + distance / 95),
      glyphs: Array.from({length: 9}, () => glyphs[Math.floor(Math.random() * glyphs.length)])
    };
  });
  drawMatrix();
}


function syncMotion() {
  clearInterval(matrixTimer);
  if (!reduce.matches && inView && !document.hidden) {
    matrixTimer = setInterval(() => drawMatrix(true), 75);
  }
}

reduce.addEventListener('change', syncMotion);
document.addEventListener('visibilitychange', syncMotion);
new ResizeObserver(sizeMatrix).observe(hero);
new IntersectionObserver(([entry]) => {
  inView = entry.isIntersecting;
  syncMotion();
}).observe(hero);
})();
