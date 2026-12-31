(() => {

const examples = [
  ['eCommerce & Growth', 'Analiza', 'Popust nije konverzija', 'Kako izmjeriti koliko je kupon donio dodatnih kupnji i koliko je marže ostalo nakon popusta.', 'Pročitaj analizu', '/popust-nije-konverzija-uplift-marza-i-cro/'],
  ['SEO & CRO', 'Istraživanje', 'Koliko košta loša interna tražilica?', 'Na 5.041 upitu provjerio sam kada relevantni proizvodi nestaju iz vrha rezultata i kako testirati učinak na maržu.', 'Pogledaj istraživanje', '/koliko-je-los-search-skup-seo-ux-i-konverzija/'],
  ['Marketinška analitika', 'Analiza', 'Kako prepoznati slabljenje potražnje', 'Pronađi signal koji najavljuje kraj sezone i iskoristi ga za odluke o zalihama, nabavi i oglašavanju.', 'Pročitaj analizu', '/ne-predvidaj-samo-prodaju-pronadi-signal-koji-je-zaustavlja/'],
  ['Python & strojno učenje', 'Studija s kodom', 'Može li model predvidjeti odlazak članova teretane?', 'Eksperiment u Pythonu na 12.000 sintetičkih članova pokazuje što model može predvidjeti i gdje griješi.', 'Pogledaj studiju', '/moze-li-ai-predvidjeti-otkazivanje-clanstva-u-teretani/'],
  ['Sigurnost & privatnost', 'Vodič', 'Kolačići i privola na webu', 'Što provjeriti na cookie banneru i kako upravljati privolom za Google Analytics i Meta Pixel.', 'Pročitaj vodič', '/kolacici-uskladi-se-s-gdpr-om-i-eprivacy-direktivom/'],
  ['Kreativna strategija', 'Analiza', 'Kako mjeriti učinak brand kampanje', 'Kako odvojiti doseg i vidljivost od dodatnog učinka kampanje na prodaju i rast.', 'Pročitaj analizu', '/brand-kampanje-istina-mitovi-i-mjerenje-ucinka/']
];

const controls = document.querySelector('.controls');
const topics = [...controls.querySelectorAll('button')];
const role = document.querySelector('#podrucje');
const category = document.querySelector('#vrsta');
const card = document.querySelector('#rad');
const cardTitle = card.querySelector('h2');
const cardCopy = card.querySelector('p');
const cardLink = card.querySelector('a');
const hero = document.querySelector('.hero');
const canvas = document.querySelector('.matrix');
const paint = canvas.getContext('2d');
const reduce = matchMedia('(prefers-reduced-motion: reduce)');
let index = 0;
let inView = true;
let rotationTimer;
let matrixTimer;
let width, height, streams = [];

function showExample(next, manual = false) {
  index = next;
  const [name, kind, title, copy, link, path] = examples[index];
  if (manual) {
    card.setAttribute('aria-live', 'polite');
  } else {
    card.removeAttribute('aria-live');
  }
  role.textContent = name;
  role.classList.remove('swap');
  card.classList.remove('swap');
  requestAnimationFrame(() => {
    role.classList.add('swap');
    card.classList.add('swap');
  });
  category.textContent = kind;
  cardTitle.textContent = title;
  cardCopy.textContent = copy;
  cardLink.firstChild.nodeValue = link + ' ';
  cardLink.href = path;
  topics.forEach((topic, position) => topic.setAttribute('aria-pressed', String(position === index)));
}

function drawMatrix(advance = false) {
  if (!paint) return;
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
  if (!paint) return;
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
  clearInterval(rotationTimer);
  clearInterval(matrixTimer);
  if (reduce.matches || !inView || document.hidden) return;
  rotationTimer = setInterval(() => {
    if (!card.contains(document.activeElement)) {
      showExample((index + 1) % examples.length);
    }
  }, 4200);
  if (paint) matrixTimer = setInterval(() => drawMatrix(true), 75);
}

topics.forEach((topic, position) => topic.addEventListener('click', () => {
  showExample(position, true);
  syncMotion();
}));
reduce.addEventListener('change', syncMotion);
document.addEventListener('visibilitychange', syncMotion);
new ResizeObserver(sizeMatrix).observe(hero);
new IntersectionObserver(([entry]) => {
  inView = entry.isIntersecting;
  syncMotion();
}).observe(hero);
controls.hidden = false;

const filters = document.querySelector('.featured-filters');
  const buttons = [...filters.querySelectorAll('button')];
  const cards = [...document.querySelectorAll('#istaknuti-clanci [data-topic]')];
  buttons.forEach(button => button.addEventListener('click', () => {
    buttons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    cards.forEach(card => {
      card.hidden = button.dataset.filter !== 'all' && card.dataset.topic !== button.dataset.filter;
    });
  }));
  filters.hidden = false;
})();
