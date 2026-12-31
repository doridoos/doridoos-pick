/* 단가연구소 · doridoos 링크허브
   데이터: data/items.json 하나만 수정해 push하면 페이지가 자동으로 바뀝니다. */
(() => {
  'use strict';

  const $ = (sel, root = document) => root.querySelector(sel);
  const listEl = $('#list');
  const emptyEl = $('#empty');
  const noteEl = $('#listNote');
  const chipsEl = $('#chips');
  const qEl = $('#q');
  const clearQEl = $('#clearQ');
  const toastEl = $('#toast');
  const emptyTitleEl = $('#emptyTitle');
  const themeBtn = $('#themeBtn');

  const state = { data: null, items: [], cats: [], q: '', cat: 'all', openId: null };

  /* ---------- 유틸 ---------- */
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const has = (v) => v !== undefined && v !== null && v !== '';
  const num = (n) => Number(n || 0).toLocaleString('ko-KR');
  const won = (n) => num(n) + '원';
  const safeUrl = (u) => (typeof u === 'string' && /^https:\/\//i.test(u) ? u : '');
  const pad2 = (id) => (/^\d+$/.test(id) ? String(id).padStart(2, '0') : id);

  const ICON = {
    info: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5.2M12 7.4h.01"/></svg>',
    chev: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
    go: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6"/></svg>',
    out: '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8"/></svg>',
    clock: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 1.8"/></svg>',
  };

  /* 제휴 채널 배지 — offer.channel 값으로 구분 (쿠팡 파트너스 / 네이버 쇼핑 커넥트) */
  const CHANNELS = {
    coupang: { label: '쿠팡 로켓배송', cls: 'ch-coupang' },
    naver: { label: '네이버 쇼핑 커넥트', cls: 'ch-naver' },
  };

  function fmtDeadline(s) {
    const m = String(s || '').match(/^(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2})/);
    return m ? `${Number(m[2])}/${Number(m[3])} ${m[4]}:${m[5]}까지` : '';
  }

  let toastTimer = null;
  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2400);
  }

  /* ---------- 테마 ---------- */
  const mqDark = window.matchMedia('(prefers-color-scheme: dark)');
  function effectiveTheme() {
    return document.documentElement.getAttribute('data-theme') || (mqDark.matches ? 'dark' : 'light');
  }
  themeBtn.addEventListener('click', () => {
    const next = effectiveTheme() === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try { localStorage.setItem('pick-theme', next); } catch (e) { /* 무시 */ }
  });

  /* ---------- 데이터 ---------- */
  async function load() {
    try {
      const res = await fetch('data/items.json', { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      if (!data || !Array.isArray(data.items)) throw new Error('items.json 형식이 올바르지 않습니다');
      init(data);
    } catch (err) {
      showLoadError();
    }
  }

  function showLoadError() {
    listEl.innerHTML =
      '<div class="empty" role="alert"><p class="empty-title">비교표를 불러오지 못했어요</p>' +
      '<p class="empty-sub">잠시 뒤 다시 시도해 주세요.</p>' +
      '<button type="button" class="reset" id="retryBtn">다시 시도</button></div>';
    const retry = $('#retryBtn');
    if (retry) retry.addEventListener('click', () => { listEl.innerHTML = ''; load(); });
  }

  function init(data) {
    state.data = data;
    state.items = data.items.filter((it) => it && it.id && it.status !== 'hidden');
    state.cats = Array.isArray(data.categories) && data.categories.length
      ? data.categories
      : [{ id: 'all', label: '전체' }];

    // 카테고리 칩 (개수 포함)
    chipsEl.innerHTML = state.cats.map((c) => {
      const cnt = c.id === 'all' ? state.items.length : state.items.filter((it) => it.category === c.id).length;
      return `<button type="button" class="chip" data-cat="${esc(c.id)}" aria-pressed="${c.id === state.cat}">${esc(c.label)}<span class="cnt">${cnt}</span></button>`;
    }).join('');

    render();
    applyHash({ initial: true });
  }

  function catLabel(id) {
    const c = state.cats.find((x) => x.id === id);
    return c ? c.label : id;
  }

  /* ---------- 검색 ---------- */
  function norm(s) {
    return String(s || '').toLowerCase().replace(/[\s·.,/()\[\]\-]+/g, '');
  }

  function haystack(it) {
    const parts = [it.id, it.id.replace(/^0+/, ''), it.title, it.headline, it.subtitle, it.summary, catLabel(it.category)];
    if (Array.isArray(it.keywords)) parts.push(it.keywords.join(' '));
    if (it.blog && it.blog.title) parts.push(it.blog.title);
    (it.offers || []).forEach((o) => parts.push(o.name, o.nameEn, o.shortName, o.brand, o.spec, o.area, o.station, o.stationSub, o.note));
    return norm(parts.filter(Boolean).join(' '));
  }

  function matches(it) {
    if (state.cat !== 'all' && it.category !== state.cat) return false;
    const tokens = norm(state.q).split(/\s+/).filter(Boolean);
    if (!tokens.length) return true;
    const hay = haystack(it);
    return tokens.every((t) => hay.includes(t));
  }

  /* ---------- 렌더 ---------- */
  function previewValue(it, o) {
    if (it.type === 'product' && has(o.unitValue) && has(it.unitSuffix)) return `${num(o.unitValue)}원/${esc(it.unitSuffix)}`;
    return won(o.price);
  }

  function previewHtml(it) {
    const offers = it.offers || [];
    if (!offers.length) return '';
    const top = offers.slice(0, 3);
    const unit = it.type === 'hotel' ? '곳' : '종';
    let html = '<ul class="preview" aria-hidden="true">';
    top.forEach((o, i) => {
      html += `<li><span class="p-rk">${i + 1}</span><span class="p-name">${esc(o.shortName || o.name)}</span><span class="p-val">${previewValue(it, o)}</span></li>`;
    });
    if (offers.length > 3) html += `<li class="p-more">+ ${offers.length - 3}${unit} 더 · 탭해서 ${offers.length}${unit} 전체 비교</li>`;
    html += '</ul>';
    return html;
  }

  function productOfferHtml(it, o, i) {
    const isBest = !!o.badge || i === 0;
    const url = safeUrl(o.url);
    const meta = [];
    if (has(o.rating)) meta.push(`<span class="pill"><span class="st">★</span> ${Number(o.rating).toFixed(2)}${has(o.reviews) ? ` · 후기 ${num(o.reviews)}` : ''}</span>`);

    let big;
    if (has(o.unitValue)) big = `${num(o.unitValue)}<span class="won">원</span>`;
    else big = `${num(o.price)}<span class="won">원</span>`;

    let sub = '';
    if (has(o.listPrice) && o.listPrice > o.price) {
      sub = `<s>${won(o.listPrice)}</s> → <b>${won(o.price)}</b>${o.discountPct ? ` (${o.discountPct}%↓)` : ''}`;
    } else if (has(o.price)) {
      sub = `<b>${won(o.price)}</b>`;
    }

    const channel = CHANNELS[o.channel];
    const goLink = url ? `<a class="go" href="${esc(url)}" target="_blank" rel="noopener noreferrer sponsored" aria-label="${esc(o.shortName || o.name)} 바로가기">바로가기 ${ICON.go}</a>` : '';
    const cta = (channel || goLink)
      ? `<div class="offer-cta">${channel ? `<span class="ch-badge ${channel.cls}">${esc(channel.label)}</span>` : ''}${goLink}</div>`
      : '';

    return `<li class="offer${isBest ? ' is-best' : ''}">
      <div class="offer-top">
        <span class="rank" aria-label="${i + 1}위">${i + 1}</span>
        <div class="offer-name">
          ${has(o.brand) ? `<p class="offer-brand">${esc(o.brand)}</p>` : ''}
          <h3>${esc(o.name)}</h3>
        </div>
        ${has(o.badge) ? `<span class="offer-badge">${esc(o.badge)}</span>` : ''}
      </div>
      ${meta.length ? `<div class="offer-meta">${meta.join('')}</div>` : ''}
      ${has(o.note) ? `<p class="offer-note">${esc(o.note)}</p>` : ''}
      <div class="offer-bottom">
        <div class="price-block">
          <p class="cap">${esc(it.unitLabel || '단가')}</p>
          <p class="big">${big}</p>
          ${sub ? `<p class="price-sub">${sub}</p>` : ''}
        </div>
        ${cta}
      </div>
    </li>`;
  }

  function hotelOfferHtml(it, o, i) {
    const isBest = !!o.badge || i === 0;
    const url = safeUrl(o.url);
    const stars = has(o.stars) ? `<span class="stars" aria-label="${o.stars}성급">${'★'.repeat(Math.max(0, Math.min(5, Number(o.stars) || 0)))}</span>` : '';
    const facts = [];
    if (has(o.station) || has(o.stationSub)) {
      const parts = [has(o.station) ? `<b>${esc(o.station)}</b>` : '', has(o.stationSub) ? esc(o.stationSub) : ''].filter(Boolean).join(' · ');
      facts.push(`<li>${parts}</li>`);
    }
    if (has(o.rating) || has(o.naverRating)) {
      const parts = [];
      if (has(o.rating)) parts.push(`호텔스컴바인 <b>${esc(o.rating)}</b>/10`);
      if (has(o.naverRating)) parts.push(`네이버 ${esc(o.naverRating)}${has(o.naverReviews) ? ` (${num(o.naverReviews)}건)` : ''}`);
      facts.push(`<li>${parts.join(' · ')}</li>`);
    }
    if (has(o.freeCancelPrice)) {
      const dl = fmtDeadline(o.freeCancelDeadline);
      const same = o.freeCancelPrice === o.price;
      facts.push(`<li>무료취소 <b>${won(o.freeCancelPrice)}</b>${same ? ' (최저가 요금 그대로)' : ''}${dl ? ` · ${esc(dl)}` : ''}</li>`);
    }
    if (has(o.breakfastPrice)) facts.push(`<li>조식 포함 <b>${won(o.breakfastPrice)}</b>부터</li>`);

    return `<li class="offer${isBest ? ' is-best' : ''}">
      <div class="offer-top">
        <span class="rank" aria-label="${i + 1}위">${i + 1}</span>
        <div class="offer-name">
          <p class="offer-brand">${stars} ${stars ? '<span aria-hidden="true">·</span> ' : ''}${esc(o.area || '')}</p>
          <h3>${esc(o.name)}</h3>
        </div>
        ${has(o.badge) ? `<span class="offer-badge">${esc(o.badge)}</span>` : ''}
      </div>
      ${facts.length ? `<ul class="offer-facts">${facts.join('')}</ul>` : ''}
      ${has(o.note) ? `<p class="offer-note">${esc(o.note)}</p>` : ''}
      <div class="offer-bottom">
        <div class="price-block">
          <p class="cap">${esc(it.unitLabel || '1박 최저가')}</p>
          <p class="big">${num(o.price)}<span class="won">원</span></p>
          <p class="price-sub">${esc(it.priceCondition || '1박 · 성인 2인 · 세금 포함')}</p>
        </div>
        ${url ? `<a class="go" href="${esc(url)}" target="_blank" rel="noopener noreferrer sponsored" aria-label="${esc(o.shortName || o.name)} 바로가기">바로가기 ${ICON.go}</a>` : ''}
      </div>
    </li>`;
  }

  function panelHtml(it) {
    const offers = it.offers || [];
    const offerHtml = offers.map((o, i) => (it.type === 'hotel' ? hotelOfferHtml(it, o, i) : productOfferHtml(it, o, i))).join('');
    const notes = (it.notes || []).length
      ? `<ul class="notes">${it.notes.map((n) => `<li>${esc(n)}</li>`).join('')}</ul>` : '';
    const blogUrl = it.blog && safeUrl(it.blog.url);
    const blog = blogUrl
      ? `<a class="blog-btn" href="${esc(blogUrl)}" target="_blank" rel="noopener noreferrer"><span>${esc(it.blog.label || '블로그 전체 비교표 보기')}</span>${ICON.out}</a>` : '';
    const foot = [];
    if (has(it.checkedAt)) foot.push(`가격·정보 확인일 ${esc(String(it.checkedAt).replace(/-/g, '.'))}`);
    if (has(it.footnote)) foot.push(esc(it.footnote));

    // 여러 제휴 채널이 섞인 항목은 disclosures 배열로 원문을 모두 표시
    const disclosures = Array.isArray(it.disclosures) && it.disclosures.length
      ? it.disclosures
      : (has(it.disclosure) ? [it.disclosure] : []);
    const disclosureHtml = disclosures
      .map((d, i) => `${i === 0 ? '<b>제휴 안내</b>' : ''}${esc(d)}`)
      .join('<br>');

    return `<div class="panel" id="panel-${esc(it.id)}" inert>
      <div class="panel-clip">
        <div class="panel-body">
          <p class="disclosure">${ICON.info}<span>${disclosureHtml}</span></p>
          ${has(it.subtitle) ? `<p class="lede">${esc(it.subtitle)}</p>` : ''}
          <ol class="offers">${offerHtml}</ol>
          ${notes}
          ${blog}
          ${foot.length ? `<p class="footnote">${foot.join(' · ')}</p>` : ''}
        </div>
      </div>
    </div>`;
  }

  function cardHtml(it) {
    const cat = catLabel(it.category);
    if (it.status === 'coming') {
      return `<article class="card card--coming" id="item-${esc(it.id)}" data-id="${esc(it.id)}" data-cat="${esc(it.category)}">
        <div class="card-head" role="button" tabindex="0" data-coming="${esc(it.id)}" aria-label="${esc(it.id)}번 ${esc(it.title)} 준비 중">
          <span class="num">${esc(it.id)}</span>
          <span class="head-main">
            <span class="cat">${esc(cat)}</span>
            <span class="card-title">${esc(it.title)}</span>
            <span class="soon"><span class="dot" aria-hidden="true"></span>${esc(it.headline || '준비 중')}</span>
            ${has(it.summary) ? `<span class="coming-desc">${esc(it.summary)}</span>` : ''}
          </span>
          <span class="soon-ico" aria-hidden="true">${ICON.clock}</span>
        </div>
      </article>`;
    }
    return `<article class="card" id="item-${esc(it.id)}" data-id="${esc(it.id)}" data-cat="${esc(it.category)}">
      <div class="card-head" role="button" tabindex="0" data-toggle="${esc(it.id)}" aria-expanded="false" aria-controls="panel-${esc(it.id)}">
        <span class="num">${esc(it.id)}</span>
        <span class="head-main">
          <span class="cat">${esc(cat)}</span>
          <span class="card-title">${esc(it.title)}</span>
          <span class="headline">${esc(it.headline || '')}</span>
          ${previewHtml(it)}
        </span>
        <span class="chev" aria-hidden="true">${ICON.chev}</span>
      </div>
      ${panelHtml(it)}
    </article>`;
  }

  function render() {
    const shown = state.items.filter(matches);

    // 칩 상태
    chipsEl.querySelectorAll('.chip').forEach((c) => {
      c.setAttribute('aria-pressed', c.dataset.cat === state.cat ? 'true' : 'false');
    });
    clearQEl.hidden = !state.q;

    if (state.openId && !shown.some((it) => it.id === state.openId)) state.openId = null;

    if (!shown.length) {
      listEl.innerHTML = '';
      emptyEl.hidden = false;
      emptyTitleEl.textContent = state.q ? `“${state.q}”에 맞는 시리즈가 없어요` : '아직 이 카테고리는 비어 있어요';
      noteEl.textContent = '0개 결과';
    } else {
      emptyEl.hidden = true;
      listEl.innerHTML = shown.map(cardHtml).join('');
      if (state.openId) setOpenDom(state.openId, true);
      const upd = has(state.data.updatedAt) ? ` · ${String(state.data.updatedAt).replace(/-/g, '.')} 업데이트` : '';
      if (state.q) noteEl.textContent = `“${state.q}” 검색 결과 ${shown.length}개`;
      else if (state.cat !== 'all') noteEl.textContent = `${catLabel(state.cat)} ${shown.length}개`;
      else noteEl.textContent = `시리즈 ${shown.length}개${upd}`;
    }
  }

  /* ---------- 열기/닫기 ---------- */
  function setOpenDom(id, open) {
    const card = document.getElementById('item-' + id);
    if (!card) return;
    const head = card.querySelector('.card-head');
    const panel = card.querySelector('.panel');
    card.classList.toggle('open', open);
    if (head) head.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (panel) panel.inert = !open;
  }

  function writeHash(id) {
    try {
      const base = location.pathname + location.search;
      history.replaceState(null, '', id ? base + '#' + id : base);
    } catch (e) { /* file:// 등 */ }
  }

  function openCard(id, opts = {}) {
    if (state.openId && state.openId !== id) setOpenDom(state.openId, false);
    state.openId = id;
    setOpenDom(id, true);
    if (opts.hash !== false) writeHash(id);
    if (opts.scroll) {
      const card = document.getElementById('item-' + id);
      if (card) {
        requestAnimationFrame(() => {
          setTimeout(() => card.scrollIntoView({ behavior: opts.instant ? 'auto' : 'smooth', block: 'start' }), 80);
        });
      }
    }
  }

  function closeCard(id, opts = {}) {
    setOpenDom(id, false);
    if (state.openId === id) state.openId = null;
    if (opts.hash !== false) writeHash('');
  }

  function toggleCard(id) {
    if (state.openId === id) closeCard(id);
    else openCard(id);
  }

  /* ---------- 해시 딥링크 (#01, #02, #item-01, #1) ---------- */
  function hashId() {
    const raw = decodeURIComponent((location.hash || '').replace(/^#/, '')).trim();
    if (!raw) return '';
    const m = raw.match(/^item-(\d+)$/i);
    return pad2((m ? m[1] : raw).toLowerCase());
  }

  function findPublished(id) {
    return state.items.find((it) => it.status !== 'coming' && String(it.id).toLowerCase() === id);
  }

  function applyHash(opts = {}) {
    const id = hashId();
    if (!id) {
      if (state.openId && !opts.initial) closeCard(state.openId, { hash: false });
      return;
    }
    const it = findPublished(id);
    if (!it) return;
    // 딥링크로 들어오면 필터를 풀고 해당 비교표를 펼쳐 맨 위로
    if (state.cat !== 'all' || state.q) {
      state.cat = 'all';
      state.q = '';
      qEl.value = '';
      render();
    }
    openCard(it.id, { scroll: true, instant: opts.initial !== true, hash: false });
  }

  /* ---------- 이벤트 ---------- */
  listEl.addEventListener('click', (e) => {
    const tg = e.target.closest('[data-toggle]');
    if (tg) {
      toggleCard(tg.dataset.toggle);
      return;
    }
    const cm = e.target.closest('[data-coming]');
    if (cm) {
      const it = state.items.find((x) => x.id === cm.dataset.coming);
      toast(`${cm.dataset.coming}번 ${it && it.title ? it.title + '는' : ''} 준비 중이에요 · 완성되면 여기 자동으로 올라와요`);
    }
  });

  listEl.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const tg = e.target.closest('[data-toggle],[data-coming]');
    if (!tg) return;
    e.preventDefault();
    tg.click();
  });

  chipsEl.addEventListener('click', (e) => {
    const chip = e.target.closest('.chip');
    if (!chip) return;
    state.cat = chip.dataset.cat;
    render();
    writeHash('');
  });

  qEl.addEventListener('input', () => {
    state.q = qEl.value.trim();
    render();
  });
  qEl.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { qEl.value = ''; state.q = ''; render(); }
  });
  clearQEl.addEventListener('click', () => {
    qEl.value = '';
    state.q = '';
    render();
    qEl.focus();
  });
  $('#resetBtn').addEventListener('click', () => {
    state.q = '';
    state.cat = 'all';
    qEl.value = '';
    writeHash('');
    render();
  });

  window.addEventListener('hashchange', () => applyHash());

  load();
})();
