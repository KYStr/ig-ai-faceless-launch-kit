(() => {
  const REPO = 'KYStr/ig-ai-faceless-launch-kit';
  const RAW_BASE = `https://raw.githubusercontent.com/${REPO}/main`;
  const API_BASE = `https://api.github.com/repos/${REPO}`;

  let stateData = null;
  let activeFilter = 'all';
  let refreshTimer = null;

  const $ = (id) => document.getElementById(id);

  function fmtTaipei(isoStr) {
    if (!isoStr) return '—';
    try {
      const d = new Date(isoStr);
      return new Intl.DateTimeFormat('zh-TW', {
        timeZone: 'Asia/Taipei',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
      }).format(d) + ' (台北)';
    } catch {
      return isoStr;
    }
  }

  function escapeHtml(str) {
    return String(str || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  async function safeFetchJson(url) {
    try {
      const sep = url.includes('?') ? '&' : '?';
      const r = await fetch(`${url}${sep}t=${Date.now()}`, { cache: 'no-store' });
      if (!r.ok) return null;
      return await r.json();
    } catch {
      return null;
    }
  }

  /**
   * Merge live GitHub raw states + GitHub Releases + GitHub Actions onto snapshot.json
   * so newly rendered or published posts reflect IMMEDIATELY without waiting for a rebuild!
   */
  async function loadLiveData() {
    const dot = $('live-dot');
    const syncText = $('sync-text');
    dot.classList.add('syncing');
    syncText.textContent = '即時同步 GitHub 雲端數據中…';

    const snap = await safeFetchJson('snapshot.json');
    if (!snap) {
      syncText.textContent = '無法載入 snapshot.json';
      dot.classList.remove('syncing');
      return;
    }

    // Parallel live telemetry fetches (non-blocking if rate-limited)
    const [pubAi, pubMulti, astraState, releases, runsResp] = await Promise.all([
      safeFetchJson(`${RAW_BASE}/studio/vault_publish_state.json`),
      safeFetchJson(`${RAW_BASE}/studio/multi_channel_publish_state.json`),
      safeFetchJson(`${RAW_BASE}/studio/batch_astra_state.json`),
      safeFetchJson(`${API_BASE}/releases?per_page=10`),
      safeFetchJson(`${API_BASE}/actions/runs?per_page=14`),
    ]);

    let liveSources = 0;

    // 1. Live Releases asset sync (instant MP4 & Queue counts!)
    const relMap = {};
    if (Array.isArray(releases)) {
      liveSources++;
      for (const rel of releases) {
        relMap[rel.tag_name] = (rel.assets || []).map((a) => a.name);
      }
    }

    // Helper to find pipeline object by ID
    const findPl = (pid) => {
      for (const ch of snap.channels) {
        const found = ch.pipelines.find((p) => p.id === pid);
        if (found) return found;
      }
      return null;
    };

    // 2. Apply live @agentkystr publish transfers (Vault -> Published)
    if (pubAi) {
      liveSources++;
      const pubGq = new Set(pubAi.published_gq || []);
      const pubAiSet = new Set(pubAi.published_ai || []);
      const pubCar = new Set(pubAi.published_carousels || []);
      const pubNews = pubAi.published_news || [];

      const applyVaultRelease = (pid, prefix, pubSet) => {
        const pl = findPl(pid);
        if (!pl) return;
        const mp4s = relMap['vault-rendered-mp4s']
          ? relMap['vault-rendered-mp4s'].filter((n) => n.endsWith('.mp4') && n.startsWith(prefix)).sort()
          : [...pl.in_vault, ...pl.published].map((x) => `${x.id}.mp4`);
        const uniq = [...new Set(mp4s)].sort();
        pl.in_vault = uniq
          .filter((n) => !pubSet.has(n))
          .map((n) => ({
            id: n.replace(/\.mp4$/, ''),
            title: n.replace(/\.mp4$/, '').replace(/_/g, ' '),
            status: 'mp4_ready',
            url: `https://github.com/${REPO}/releases/download/vault-rendered-mp4s/${n}`,
          }));
        pl.published = [...pubSet].sort().map((n) => ({
          id: n.replace(/\.mp4$/, ''),
          title: n.replace(/\.mp4$/, '').replace(/_/g, ' '),
          status: 'published',
          url: `https://github.com/${REPO}/releases/download/vault-rendered-mp4s/${n}`,
        }));
      };

      applyVaultRelease('ag_gq_reels', 'GQ_', pubGq);
      applyVaultRelease('ag_ai_reels', 'AI_', pubAiSet);

      const plCar = findPl('ag_ppt');
      if (plCar) {
        const allCar = [...plCar.in_vault, ...plCar.published];
        const seen = new Map();
        for (const c of allCar) seen.set(c.id, c);
        const list = [...seen.values()];
        plCar.in_vault = list.filter((c) => !pubCar.has(c.id)).map((c) => ({ ...c, status: 'ppt_ready' }));
        plCar.published = list.filter((c) => pubCar.has(c.id)).map((c) => ({ ...c, status: 'published' }));
      }

      const plNewsCar = findPl('ag_news_ppt');
      if (plNewsCar) {
        plNewsCar.published = pubNews
          .filter((n) => n.endsWith('_carousel'))
          .map((n) => ({ id: n, title: n.replace('_carousel', '').replace(/_/g, ' '), status: 'published', url: '' }));
      }
      const plNewsReel = findPl('ag_news_reels');
      if (plNewsReel) {
        plNewsReel.published = pubNews
          .filter((n) => n.endsWith('_reel'))
          .map((n) => ({ id: n, title: n.replace('_reel', '').replace(/_/g, ' '), status: 'published', url: '' }));
        plNewsReel.in_vault = pubAi.pending_news_reel
          ? [{ id: pubAi.pending_news_reel.prefix || 'pending_news', title: pubAi.pending_news_reel.title || 'Pending News Reel', status: 'mp4_ready', url: '' }]
          : [];
      }

      // Live publish ledger
      const hist = (pubAi.history || []).map((h) => ({
        channel: '@agentkystr',
        slot: h.slot || '',
        item: h.item || '',
        ig_media_id: h.ig_media_id || '',
        published_at: h.published_at_est || '',
      }));
      if (pubMulti && Array.isArray(pubMulti.history)) {
        hist.push(...pubMulti.history);
      }
      hist.sort((a, b) => String(b.published_at || '').localeCompare(String(a.published_at || '')));
      snap.publish_history = hist.slice(0, 40);
    }

    // 3. Apply live Astra Rendered MP4s + Multi-channel publish transfers
    if (relMap['astra-rendered-mp4s'] || pubMulti) {
      const astraMp4s = relMap['astra-rendered-mp4s']
        ? new Set(relMap['astra-rendered-mp4s'].filter((n) => n.endsWith('.mp4')).map((n) => n.replace(/\.mp4$/, '')))
        : null;
      const chPub = (pubMulti && pubMulti.channels) || {};
      const syncAstraReel = (pid, prefix, chKey, plKey) => {
        const pl = findPl(pid);
        if (!pl) return;
        const pubSet = new Set((chPub[chKey] && chPub[chKey][plKey]) || []);
        const combined = [...pl.in_vault, ...pl.published, ...pl.queued];
        const byId = new Map();
        for (const it of combined) byId.set(it.id, it);
        if (astraMp4s) {
          for (const st of astraMp4s) {
            if (st.startsWith(prefix) && !byId.has(st)) {
              byId.set(st, { id: st, title: st.replace(/_/g, ' '), status: 'mp4_ready', url: `https://github.com/${REPO}/releases/download/astra-rendered-mp4s/${st}.mp4` });
            }
          }
        }
        const inv = [], pub = [], q = [];
        for (const it of byId.values()) {
          const isPilot = it.id.includes('PILOT');
          const ready = isPilot || !astraMp4s || astraMp4s.has(it.id);
          if (pubSet.has(it.id) || pubSet.has(`${it.id}.mp4`)) {
            pub.push({ ...it, status: 'published' });
          } else if (ready) {
            inv.push({ ...it, status: 'mp4_ready', url: it.url || `https://github.com/${REPO}/releases/download/astra-rendered-mp4s/${it.id}.mp4` });
          } else {
            q.push({ ...it, status: 'queued_render' });
          }
        }
        pl.in_vault = inv;
        pl.published = pub;
        pl.queued = q;
      };
      syncAstraReel('hlt_biomech', 'HLT_BIO_', '03_biomechlab', 'hlt_biomech');
      syncAstraReel('rel_advice', 'REL_ADV_', '04_securepatterns', 'rel_advice');
      syncAstraReel('rel_story', 'REL_STY_', '04_securepatterns', 'rel_story');
    }

    // 4. Live Astra Batch cost/stage
    if (astraState) {
      liveSources++;
      const p1 = Number(astraState.phase1_cost_usd || 0);
      const p2 = Number(astraState.phase2_cost_usd || 0);
      snap.astra_batch.stage = astraState.stage || snap.astra_batch.stage;
      snap.astra_batch.total_llm_usd = Number((p1 + p2).toFixed(2));
    }

    // 5. Live GitHub Actions runs (exclude routine pages-build-deployment noise)
    if (runsResp && Array.isArray(runsResp.workflow_runs)) {
      liveSources++;
      snap.recent_runs = runsResp.workflow_runs
        .filter((r) => r.name !== 'pages-build-deployment')
        .slice(0, 12)
        .map((r) => ({
          databaseId: r.id,
          workflowName: r.name,
          status: r.status,
          conclusion: r.conclusion,
          createdAt: r.created_at,
          updatedAt: r.updated_at,
          url: r.html_url,
          event: r.event,
        }));
    }

    stateData = snap;
    renderAll();

    dot.classList.remove('syncing');
    const liveLabel = liveSources > 0 ? `即時連線 (${liveSources} 源)` : '快照模式';
    syncText.textContent = `${liveLabel} · ${fmtTaipei(new Date().toISOString())}`;
  }

  function renderAll() {
    if (!stateData) return;

    // 1. Compute global totals
    let totVault = 0, totPub = 0, totQueued = 0, totReels = 0, totPpts = 0;
    for (const ch of stateData.channels) {
      for (const p of ch.pipelines) {
        const iv = p.in_vault.length;
        const pb = p.published.length;
        const qq = p.queued.length;
        totVault += iv;
        totPub += pb;
        totQueued += qq;
        if (p.format.includes('Reels')) totReels += iv + pb + qq;
        else totPpts += iv + pb + qq;
      }
    }
    const totProduced = totVault + totPub + totQueued;

    $('kpi-produced').textContent = totProduced;
    $('kpi-split-tag').textContent = `${totReels} Reels · ${totPpts} PPT`;
    $('kpi-produced-sub').textContent = `4 頻道 × 12 產線累計產出（另有 ${totQueued} 支佇列/待補修）`;

    $('kpi-vault').textContent = totVault;
    $('kpi-vault-sub').textContent = `立即可發存量（已排除已發布件數）`;

    $('kpi-published').textContent = totPub;
    $('kpi-published-sub').textContent = `已由待發庫存移轉至右側發布區（另含首週測試 ${stateData.legacy_published_count || 0} 篇）`;

    const llmUsd = stateData.astra_batch.total_llm_usd || 0;
    $('kpi-cost').textContent = `$${llmUsd.toFixed(2)}`;
    const runningNow = (stateData.recent_runs || []).filter((r) => r.status === 'in_progress' || r.status === 'queued').length;
    $('kpi-batch-stage').textContent = runningNow > 0 ? `運行中 (${runningNow})` : '雲端待命';
    $('kpi-cost-sub').textContent = `方案一 160 件 5 折 LLM 實花 · 佔 $200 額度 ${((llmUsd / 200) * 100).toFixed(1)}%`;

    if (stateData.drive_root_url) {
      $('drive-root-btn').href = stateData.drive_root_url;
    }

    renderChannels();
    renderPublishLedger();
    renderActionsFeed();
  }

  function renderChannels() {
    const root = $('channels-container');
    root.innerHTML = '';

    for (const ch of stateData.channels) {
      if (activeFilter !== 'all' && activeFilter !== 'fresh_cap10' && ch.id !== activeFilter) continue;

      const visiblePipelines = ch.pipelines.filter((p) =>
        activeFilter === 'fresh_cap10' ? p.stock_type === 'fresh_cap10' : true
      );
      if (visiblePipelines.length === 0) continue;

      let chVault = 0, chPub = 0, chProd = 0;
      for (const p of visiblePipelines) {
        chVault += p.in_vault.length;
        chPub += p.published.length;
        chProd += p.in_vault.length + p.published.length + p.queued.length;
      }

      const sec = document.createElement('article');
      sec.className = 'channel-block';
      sec.innerHTML = `
        <div class="channel-head">
          <div class="channel-id-wrap">
            <span class="channel-num">CH #0${ch.index}</span>
            <h2 class="channel-name">${escapeHtml(ch.name)}</h2>
            <span class="channel-handle">${escapeHtml(ch.handle)}</span>
          </div>
          <div class="channel-head-right">
            <span class="channel-totals">產量 ${chProd} · 存量 ${chVault} ⟶ 已發 ${chPub}</span>
            <span class="status-tag ${ch.status === 'auto_live' ? 'live' : 'ready'}">${escapeHtml(ch.status_label)}</span>
            ${ch.drive_url ? `<a class="btn" href="${ch.drive_url}" target="_blank" rel="noopener" style="padding:5px 11px;font-size:12px;">Drive ↗</a>` : ''}
          </div>
        </div>
        <div class="pipeline-list"></div>
      `;

      const listEl = sec.querySelector('.pipeline-list');
      for (const p of visiblePipelines) {
        const iv = p.in_vault.length;
        const pb = p.published.length;
        const qq = p.queued.length;
        const produced = iv + pb + qq;
        const isFresh = p.stock_type === 'fresh_cap10';
        const cap = p.capacity || (isFresh ? 10 : 50);

        let gaugeHtml = '';
        if (isFresh) {
          const cells = Array.from({ length: 10 }, (_, idx) =>
            `<div class="slot-cell ${idx < iv ? 'filled' : ''}" title="槽位 ${idx + 1} / 10"></div>`
          ).join('');
          const isNews = p.id.includes('news');
          const emptyHint = isNews ? '當日現抓現發 · 零過期庫存' : '精選輔助線 · 最多保留 10 支緩衝';
          gaugeHtml = `
            <div class="gauge-head">
              <span>${isNews ? '時效緩衝槽位' : '低庫存槽位'}（最多 ${cap} 支）</span>
              <span class="mono"><strong>${iv}</strong> / ${cap} MAX</span>
            </div>
            <div class="ten-slot-grid">${cells}</div>
            <div class="gauge-foot">
              <span>${iv === 0 ? emptyHint : `待發緩衝 ${iv} 支（不超過 ${cap} 支上限）`}</span>
              <span class="mono">累計已產 ${produced}</span>
            </div>
          `;
        } else {
          const scaleBase = Math.max(cap, produced, 1);
          const pctV = (iv / scaleBase) * 100;
          const pctP = (pb / scaleBase) * 100;
          const pctQ = (qq / scaleBase) * 100;
          const runwayDays = p.daily_rate > 0 ? Math.floor(iv / p.daily_rate) : 0;
          gaugeHtml = `
            <div class="gauge-head">
              <span>常青庫存水位（目標 ${cap}）</span>
              <span class="mono">${produced} 已產 · 可撐 <strong>${runwayDays}</strong> 天</span>
            </div>
            <div class="bar-track">
              <div class="bar-seg-vault" style="width:${pctV.toFixed(1)}%"></div>
              <div class="bar-seg-pub" style="width:${pctP.toFixed(1)}%"></div>
              ${qq > 0 ? `<div class="bar-seg-queued" style="width:${pctQ.toFixed(1)}%"></div>` : ''}
            </div>
            <div class="gauge-foot">
              <span>${escapeHtml(p.schedule)}</span>
              <span class="mono">${qq > 0 ? `⚠ 待補修 ${qq}` : '100% 就緒'}</span>
            </div>
          `;
        }

        const row = document.createElement('div');
        row.className = 'pipeline-row';
        row.setAttribute('role', 'button');
        row.setAttribute('tabindex', '0');
        row.innerHTML = `
          <div class="pl-info">
            <div class="pl-title-line">
              <span class="pl-name">${escapeHtml(p.name)}</span>
              <span class="badge">${escapeHtml(p.format)}</span>
              <span class="badge ${isFresh ? 'fresh' : 'evergreen'}">${isFresh ? '時效 ≤10' : '常青可屯'}</span>
            </div>
            <div class="pl-sub">
              <span>配音：${escapeHtml(p.voice)}</span>
            </div>
          </div>
          <div class="pl-gauge">${gaugeHtml}</div>
          <div class="pl-flow">
            <div class="flow-box ${isFresh ? 'fresh' : 'vault'}">
              <div class="flow-num">${iv}</div>
              <div class="flow-lbl">待發存量</div>
            </div>
            <span class="flow-arrow" aria-hidden="true">⟶</span>
            <div class="flow-box published">
              <div class="flow-num">${pb}</div>
              <div class="flow-lbl">已發布</div>
            </div>
            <span class="inspect-hint" aria-hidden="true">›</span>
          </div>
        `;
        row.addEventListener('click', () => openDrawer(ch, p));
        row.addEventListener('keydown', (e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            openDrawer(ch, p);
          }
        });
        listEl.appendChild(row);
      }

      root.appendChild(sec);
    }
  }

  function renderPublishLedger() {
    const el = $('publish-ledger');
    const items = stateData.publish_history || [];
    $('history-count').textContent = `${items.length} 筆`;
    if (items.length === 0) {
      el.innerHTML = '<div class="empty-state">目前尚無發布移轉紀錄</div>';
      return;
    }
    el.innerHTML = items
      .map(
        (h) => `
      <div class="feed-row">
        <div class="feed-main">
          <div class="feed-title">${escapeHtml(h.item)}</div>
          <div class="feed-meta mono">${escapeHtml(h.channel)} · ${escapeHtml(h.slot)} · ${fmtTaipei(h.published_at)}</div>
        </div>
        <span class="run-pill success mono">已移轉 ✓</span>
      </div>
    `
      )
      .join('');
  }

  function renderActionsFeed() {
    const el = $('actions-feed');
    const runs = stateData.recent_runs || [];
    if (runs.length === 0) {
      el.innerHTML = '<div class="empty-state">尚未取得 GitHub Actions 紀錄</div>';
      return;
    }
    el.innerHTML = runs
      .map((r) => {
        let cls = 'running';
        let label = '運行中';
        if (r.status === 'completed') {
          cls = r.conclusion === 'success' ? 'success' : 'failure';
          label = r.conclusion === 'success' ? '完成' : (r.conclusion || '異常');
        }
        return `
        <div class="feed-row">
          <div class="feed-main">
            <div class="feed-title">${escapeHtml(r.workflowName)}</div>
            <div class="feed-meta mono">${escapeHtml(r.event)} · ${fmtTaipei(r.createdAt)}</div>
          </div>
          <a class="run-pill ${cls}" href="${escapeHtml(r.url)}" target="_blank" rel="noopener">${label} ↗</a>
        </div>
      `;
      })
      .join('');
  }

  function openDrawer(ch, p) {
    $('drawer-title').textContent = `${ch.handle} · ${p.name}`;
    $('drawer-sub').textContent = `${p.format} · 配音：${p.voice} · ${p.schedule}`;
    const dLink = $('drawer-drive-link');
    if (p.drive_url) {
      dLink.href = p.drive_url;
      dLink.style.display = 'inline-flex';
    } else {
      dLink.style.display = 'none';
    }

    const vaultItems = [...p.in_vault, ...p.queued];
    const pubItems = p.published;
    $('drawer-vault-count').textContent = `${p.in_vault.length} 就緒${p.queued.length ? ` (+${p.queued.length} 待補)` : ''}`;
    $('drawer-pub-count').textContent = `${pubItems.length} 已發`;

    const renderList = (arr, emptyMsg) => {
      if (!arr.length) return `<div class="empty-state">${emptyMsg}</div>`;
      return arr
        .map(
          (it) => `
        <div class="item-card">
          <div>
            <div class="item-id">${escapeHtml(it.id)} ${it.status === 'queued_render' ? '<span class="badge fresh">待補修算圖</span>' : ''}</div>
            <div class="item-title">${escapeHtml(it.title)}</div>
          </div>
          ${it.url ? `<a class="item-link" href="${escapeHtml(it.url)}" target="_blank" rel="noopener">開啟 ↗</a>` : ''}
        </div>
      `
        )
        .join('');
    };

    $('drawer-vault-list').innerHTML = renderList(vaultItems, '此產線目前待發庫存為 0');
    $('drawer-pub-list').innerHTML = renderList(pubItems, '尚未有發布紀錄（發布後會自動移至此區）');

    $('drawer-backdrop').classList.add('open');
    $('inspector-drawer').classList.add('open');
    $('inspector-drawer').setAttribute('aria-hidden', 'false');
  }

  function closeDrawer() {
    $('drawer-backdrop').classList.remove('open');
    $('inspector-drawer').classList.remove('open');
    $('inspector-drawer').setAttribute('aria-hidden', 'true');
  }

  // Event bindings
  $('channel-filters').addEventListener('click', (e) => {
    const btn = e.target.closest('.tab-btn');
    if (!btn) return;
    document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    activeFilter = btn.dataset.filter;
    renderChannels();
  });

  $('refresh-btn').addEventListener('click', () => loadLiveData());
  $('drawer-close').addEventListener('click', closeDrawer);
  $('drawer-backdrop').addEventListener('click', closeDrawer);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeDrawer();
  });

  // Boot & 60s auto-refresh
  loadLiveData();
  refreshTimer = setInterval(loadLiveData, 60000);
})();
