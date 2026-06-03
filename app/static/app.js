const form = document.getElementById('searchForm');
const queryInput = document.getElementById('queryInput');
const parsedBox = document.getElementById('parsedBox');
const statusPanel = document.getElementById('statusPanel');
const statusText = document.getElementById('statusText');
const spinner = document.getElementById('spinner');
const errorsEl = document.getElementById('errors');
const resultsSection = document.getElementById('resultsSection');
const resultsGrid = document.getElementById('resultsGrid');
const resultsCount = document.getElementById('resultsCount');
const submitBtn = document.getElementById('submitBtn');

const availLabel = { in_stock: 'В наличии', order: 'Под заказ', unknown: '—' };
const storeNames = {
  armtek: 'Армтек',
  davinagaz: 'DaviNaGaz',
  amk1: 'AMK1',
  motorex: 'Motorex',
};

let parseTimer;

queryInput.addEventListener('input', () => {
  clearTimeout(parseTimer);
  parseTimer = setTimeout(previewParse, 400);
});

async function previewParse() {
  const q = queryInput.value.trim();
  if (q.length < 5) {
    parsedBox.style.display = 'none';
    return;
  }
  try {
    const res = await fetch('/api/v1/parse-query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: q }),
    });
    const data = await res.json();
    if (data.parsed) {
      parsedBox.style.display = 'block';
      parsedBox.innerHTML =
        'Распознано: <strong>' + escapeHtml(data.brand) + ' ' + escapeHtml(data.model) +
        (data.year ? ' ' + data.year : '') + '</strong> — ' + escapeHtml(data.part_name);
    }
  } catch (_) {
    parsedBox.style.display = 'none';
  }
}

function setStatus(mode, text) {
  statusPanel.classList.add('visible');
  statusPanel.classList.remove('loading', 'error', 'success');
  if (mode) statusPanel.classList.add(mode);
  statusText.textContent = text;
  spinner.style.display = mode === 'loading' ? 'block' : 'none';
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const fd = new FormData(form);
  const body = {};
  const query = (fd.get('query') || '').trim();
  const brand = (fd.get('brand') || '').trim();
  const model = (fd.get('model') || '').trim();
  const part = (fd.get('part_name') || '').trim();
  const city = (fd.get('city') || '').trim();

  if (query) body.query = query;
  else if (brand && model && part) {
    body.brand = brand;
    body.model = model;
    body.part_name = part;
    const y = fd.get('year');
    if (y) body.year = parseInt(y, 10);
  } else {
    setStatus('error', 'Введите запрос одной строкой или заполните марку, модель и деталь');
    return;
  }
  if (city) body.city = city;

  submitBtn.disabled = true;
  setStatus('loading', 'Ищем в 4 магазинах… Обычно 1–2 минуты');
  errorsEl.textContent = '';
  resultsSection.classList.remove('visible');
  resultsGrid.innerHTML = '';

  try {
    const createRes = await fetch('/api/v1/search/async', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!createRes.ok) {
      const err = await createRes.json().catch(() => ({}));
      throw new Error(formatApiError(err) || await createRes.text());
    }
    const { job_id } = await createRes.json();

    let job;
    for (let i = 0; i < 90; i++) {
      await new Promise((r) => setTimeout(r, 2000));
      const poll = await fetch(`/api/v1/search/${job_id}`);
      job = await poll.json();
      const labels = { pending: 'В очереди', running: 'Поиск…', completed: 'Готово', failed: 'Ошибка' };
      setStatus('loading', labels[job.status] || job.status);
      if (job.status === 'completed' || job.status === 'failed') break;
    }

    if (job.status === 'failed') throw new Error(job.error || 'Поиск не удался');

    const result = job.result;
    const req = result.request;
    const n = result.results.length;

    if (result.errors?.length) {
      errorsEl.textContent = result.errors.map((e) => `${storeNames[e.store] || e.store}: ${e.message}`).join(' · ');
    }

        if (n === 0) {
          setStatus('error', `Ничего не найдено: ${req.brand} ${req.model}, ${req.part_name}`);
          resultsSection.classList.add('visible');
          resultsGrid.innerHTML =
            '<div class="empty-state"><p>Попробуйте другую формулировку, например: «opel astra g клапанная крышка»</p></div>';
          return;
        }

    const stores = [...new Set(result.results.map((r) => r.store))];
    setStatus('success', `Найдено ${n} позиций · ${req.brand} ${req.model} · ${req.part_name}`);
    resultsCount.textContent = `${n} ${plural(n, 'позиция', 'позиции', 'позиций')}${stores.length < 4 ? ' · ' + stores.map((s) => storeNames[s] || s).join(', ') : ''}`;

    result.results.forEach((row) => {
      const card = document.createElement('article');
      card.className = 'result-card';
      const price = row.price_byn != null ? row.price_byn.toFixed(2) + ' BYN' : 'цена на сайте';
      const av = row.availability || 'unknown';
      const store = row.store || '';
      card.innerHTML = `
        <span class="store-badge ${escapeHtml(store)}">${escapeHtml(storeNames[store] || store)}</span>
        <div class="result-body">
          <h3>${escapeHtml(row.title)}</h3>
          <div class="result-meta">
            <span class="badge ${av}">${availLabel[av] || av}</span>
            ${row.delivery_hint ? '<span>' + escapeHtml(row.delivery_hint) + '</span>' : ''}
          </div>
        </div>
        <div style="text-align:right">
          <div class="price">${price === 'цена на сайте' ? price : escapeHtml(price)}</div>
          <a class="btn-card" href="${row.product_url}" target="_blank" rel="noopener">Карточка →</a>
        </div>
      `;
      resultsGrid.appendChild(card);
    });
    resultsSection.classList.add('visible');
  } catch (err) {
    setStatus('error', 'Ошибка: ' + (err.message || err));
  } finally {
    submitBtn.disabled = false;
  }
});

function plural(n, one, few, many) {
  const m10 = n % 10;
  const m100 = n % 100;
  if (m100 >= 11 && m100 <= 19) return many;
  if (m10 === 1) return one;
  if (m10 >= 2 && m10 <= 4) return few;
  return many;
}

function escapeHtml(s) {
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}

function formatApiError(err) {
  const d = err?.detail;
  if (typeof d === 'string') return d;
  if (Array.isArray(d)) return d.map((x) => x.msg || x).join('; ');
  return err?.message || '';
}

// API version check
fetch('/health')
  .then((r) => r.json())
  .then((h) => {
    const el = document.getElementById('apiVersion');
    if (el && h.api_version) el.textContent = 'API v' + h.api_version;
  })
  .catch(() => {});
