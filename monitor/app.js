(() => {
  const REPO = 'KYStr/ig-ai-faceless-launch-kit';
  const RAW_BASE = `https://raw.githubusercontent.com/${REPO}/main`;
  const API_BASE = `https://api.github.com/repos/${REPO}`;
  const PAT_KEY = 'cf_operator_github_pat_v1';

  let stateData = null;
  let baselineWaterlines = null;
  let draftWaterlines = null;
  let activeFilter = 'all';
  let sandboxMode = false;
  let soundOn = true;
  let operatorToken = localStorage.getItem(PAT_KEY) || '';
  let openDrawerCtx = null; // { chId, plId }
  let audioCtx = null;

  const $ = (id) => document.getElementById(id);

  // =========================================================================
  // 1. Built-in Teenage-Engineering-Inspired Web Audio Tactile Synth (0 MP3s)
  // =========================================================================
  function getAudio() {
    if (!soundOn) return null;
    if (!audioCtx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC) audioCtx = new AC();
    }
    if (audioCtx && audioCtx.state === 'suspended') audioCtx.resume();
    return audioCtx;
  }

  function playClick(pitch = 680) {
    const ac = getAudio();
    if (!ac) return;
    const osc = ac.createOscillator();
    const gain = ac.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(pitch, ac.currentTime);
    osc.frequency.exponentialRampToValueAtTime(pitch * 0.45, ac.currentTime + 0.045);
    gain.gain.setValueAtTime(0.08, ac.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ac.currentTime + 0.045);
    osc.connect(gain).connect(ac.destination);
    osc.start();
    osc.stop(ac.currentTime + 0.05);
  }

  function playLaunchChime() {
    const ac = getAudio();
    if (!ac) return;
    const notes = [523.25, 659.25, 783.99, 1046.5];
    notes.forEach((freq, idx) => {
      const t0 = ac.currentTime + idx * 0.055;
      const osc = ac.createOscillator();
      const gain = ac.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, t0);
      gain.gain.setValueAtTime(0.001, t0);
      gain.gain.linearRampToValueAtTime(0.09, t0 + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.001, t0 + 0.28);
      osc.connect(gain).connect(ac.destination);
      osc.start(t0);
      osc.stop(t0 + 0.3);
    });
  }

  function playPowerUp() {
    const ac = getAudio();
    if (!ac) return;
    [392, 493.88, 587.33].forEach((f, i) => {
      const t0 = ac.currentTime + i * 0.07;
      const osc = ac.createOscillator();
      const gain = ac.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(f, t0);
      gain.gain.setValueAtTime(0.08, t0);
      gain.gain.exponentialRampToValueAtTime(0.001, t0 + 0.25);
      osc.connect(gain).connect(ac.destination);
      osc.start(t0);
      osc.stop(t0 + 0.26);
    });
  }

  // =========================================================================
  // 2. Visual FX: Flying Parabolic Ticket + Sparkle Burst + Toast
  // =========================================================================
  function spawnFlyingLaunch(fromEl, toEl, labelText) {
    const layer = $('fx-layer');
    const r1 = fromEl ? fromEl.getBoundingClientRect() : { left: window.innerWidth * 0.45, top: window.innerHeight * 0.4, width: 60, height: 30 };
    const r2 = toEl ? toEl.getBoundingClientRect() : { left: r1.left + 150, top: r1.top, width: 60, height: 30 };

    const sx = r1.left + r1.width / 2;
    const sy = r1.top + r1.height / 2;
    const ex = r2.left + r2.width / 2;
    const ey = r2.top + r2.height / 2;

    const ticket = document.createElement('div');
    ticket.className = 'flying-ticket';
    ticket.textContent = `▶ ${labelText}`;
    layer.appendChild(ticket);

    const dur = 520;
    const tStart = performance.now();
    function step(now) {
      const u = Math.min(1, (now - tStart) / dur);
      const ease = 1 - Math.pow(1 - u, 3);
      const x = sx + (ex - sx) * ease;
      const arc = Math.sin(u * Math.PI) * -76;
      const y = sy + (ey - sy) * ease + arc;
      const sc = 1 + Math.sin(u * Math.PI) * 0.18;
      ticket.style.transform = `translate3d(${x - 45}px, ${y - 14}px, 0) scale(${sc.toFixed(3)})`;
      ticket.style.opacity = u > 0.85 ? String((1 - u) / 0.15) : '1';
      if (u < 1) {
        requestAnimationFrame(step);
      } else {
        ticket.remove();
        spawnSparks(ex, ey);
        if (toEl) {
          toEl.classList.add('pop');
          setTimeout(() => toEl.classList.remove('pop'), 260);
        }
      }
    }
    requestAnimationFrame(step);
  }

  function spawnSparks(x, y) {
    const layer = $('fx-layer');
    const colors = ['#0D7A6F', '#1D4ED8', '#D97706', '#149E8F'];
    for (let i = 0; i < 10; i++) {
      const sp = document.createElement('div');
      sp.className = 'spark';
      sp.style.background = colors[i % colors.length];
      sp.style.left = `${x}px`;
      sp.style.top = `${y}px`;
      layer.appendChild(sp);
      const ang = (Math.PI * 2 * i) / 10 + (Math.random() - 0.5) * 0.4;
      const dist = 24 + Math.random() * 28;
      const tx = Math.cos(ang) * dist;
      const ty = Math.sin(ang) * dist;
      sp.animate(
        [
          { transform: 'translate(0,0) scale(1)', opacity: 1 },
          { transform: `translate(${tx}px, ${ty}px) scale(0.2)`, opacity: 0 },
        ],
        { duration: 420, easing: 'cubic-bezier(0.2, 0.8, 0.2, 1)' }
      ).onfinish = () => sp.remove();
    }
  }

  function showToast(msg, actionHref = '', actionLabel = '') {
    const stack = $('toast-stack');
    const t = document.createElement('div');
    t.className = 'toast';
    t.innerHTML = `<span>${escapeHtml(msg)}</span>${actionHref ? `<a class="item-link" style="color:#93C5FD" href="${escapeHtml(actionHref)}" target="_blank" rel="noopener">${escapeHtml(actionLabel)} ↗</a>` : ''}`;
    stack.appendChild(t);
    setTimeout(() => {
      t.style.opacity = '0';
      t.style.transition = 'opacity 0.25s ease';
      setTimeout(() => t.remove(), 260);
    }, 4500);
  }

  // =========================================================================
  // 3. Utilities & GitHub Operator API Helpers
  // =========================================================================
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

  async function safeFetchJson(url, useAuth = false) {
    try {
      const sep = url.includes('?') ? '&' : '?';
      const headers = {};
      if (useAuth && operatorToken) {
        headers['Authorization'] = `Bearer ${operatorToken}`;
      }
      const r = await fetch(`${url}${sep}t=${Date.now()}`, { cache: 'no-store', headers });
      if (!r.ok) return null;
      return await r.json();
    } catch {
      return null;
    }
  }

  function isInteractiveUnlocked() {
    return sandboxMode || Boolean(operatorToken);
  }

  async function ghDispatchWorkflow(workflowFile, inputs) {
    const r = await fetch(`${API_BASE}/actions/workflows/${workflowFile}/dispatches`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${operatorToken}`,
        Accept: 'application/vnd.github+json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ ref: 'main', inputs }),
    });
    if (!r.ok) {
      const errTxt = await r.text();
      throw new Error(`GitHub Actions HTTP ${r.status}: ${errTxt.slice(0, 140)}`);
    }
  }

  async function ghCommitWaterlines(newCfg) {
    const path = 'studio/waterlines_config.json';
    const metaResp = await fetch(`${API_BASE}/contents/${path}?ref=main`, {
      headers: { Authorization: `Bearer ${operatorToken}`, Accept: 'application/vnd.github+json' },
    });
    if (!metaResp.ok) throw new Error(`讀取設定檔 SHA 失敗 (HTTP ${metaResp.status})`);
    const meta = await metaResp.json();
    const contentStr = JSON.stringify(newCfg, null, 2) + '\n';
    const b64 = btoa(unescape(encodeURIComponent(contentStr)));
    const putResp = await fetch(`${API_BASE}/contents/${path}`, {
      method: 'PUT',
      headers: {
        Authorization: `Bearer ${operatorToken}`,
        Accept: 'application/vnd.github+json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        message: 'chore(console): update pipeline waterlines via Control Console',
        content: b64,
        sha: meta.sha,
        branch: 'main',
      }),
    });
    if (!putResp.ok) {
      const errTxt = await putResp.text();
      throw new Error(`寫入水位設定失敗 (HTTP ${putResp.status}): ${errTxt.slice(0, 140)}`);
    }
  }

  // =========================================================================
  // 4. Load Live Telemetry (Merges snapshot.json + Live Raw + Releases + API)
  // =========================================================================
  async function loadLiveData() {
    if (sandboxMode && stateData) {
      showToast('目前在試玩模式中（退出試玩即可同步真實雲端數據）');
      return;
    }

    const dot = $('live-dot');
    const syncText = $('sync-text');
    dot.classList.add('syncing');
    syncText.textContent = '即時同步雲端數據中…';

    const snap = await safeFetchJson('snapshot.json');
    if (!snap) {
      syncText.textContent = '無法載入 snapshot.json';
      dot.classList.remove('syncing');
      return;
    }

    const [pubAi, pubMulti, astraState, wlCfg, releases, runsResp] = await Promise.all([
      safeFetchJson(`${RAW_BASE}/studio/vault_publish_state.json`),
      safeFetchJson(`${RAW_BASE}/studio/multi_channel_publish_state.json`),
      safeFetchJson(`${RAW_BASE}/studio/batch_astra_state.json`),
      safeFetchJson(`${RAW_BASE}/studio/waterlines_config.json`),
      safeFetchJson(`${API_BASE}/releases?per_page=10`, true),
      safeFetchJson(`${API_BASE}/actions/runs?per_page=18`, true),
    ]);

    let liveSources = 0;
    const relMap = {};
    if (Array.isArray(releases)) {
      liveSources++;
      for (const rel of releases) {
        relMap[rel.tag_name] = (rel.assets || []).map((a) => a.name);
      }
    }

    const findPl = (pid) => {
      for (const ch of snap.channels) {
        const f = ch.pipelines.find((p) => p.id === pid);
        if (f) return f;
      }
      return null;
    };

    if (wlCfg && wlCfg.pipelines) {
      liveSources++;
      snap.waterlines_config = wlCfg;
      for (const ch of snap.channels) {
        for (const p of ch.pipelines) {
          const pc = wlCfg.pipelines[p.id];
          if (pc) {
            p.waterline = Number(pc.waterline);
            p.max_cap = Number(pc.max_cap);
            p.auto_replenish = Boolean(pc.auto_replenish);
          }
        }
      }
    }

    if (pubAi) {
      liveSources++;
      const pubGq = new Set(pubAi.published_gq || []);
      const pubAiSet = new Set(pubAi.published_ai || []);
      const pubCar = new Set(pubAi.published_carousels || []);
      const pubNews = pubAi.published_news || [];

      const applyVault = (pid, prefix, pubSet) => {
        const pl = findPl(pid);
        if (!pl) return;
        const mp4s = relMap['vault-rendered-mp4s']
          ? relMap['vault-rendered-mp4s'].filter((n) => n.endsWith('.mp4') && n.startsWith(prefix)).sort()
          : [...pl.in_vault, ...pl.published].map((x) => `${x.id}.mp4`);
        const uniq = [...new Set(mp4s)].sort();
        pl.in_vault = uniq.filter((n) => !pubSet.has(n)).map((n) => ({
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
      applyVault('ag_gq_reels', 'GQ_', pubGq);
      applyVault('ag_ai_reels', 'AI_', pubAiSet);

      const plCar = findPl('ag_ppt');
      if (plCar) {
        const seen = new Map();
        for (const c of [...plCar.in_vault, ...plCar.published]) seen.set(c.id, c);
        const all = [...seen.values()];
        plCar.in_vault = all.filter((c) => !pubCar.has(c.id)).map((c) => ({ ...c, status: 'ppt_ready' }));
        plCar.published = all.filter((c) => pubCar.has(c.id)).map((c) => ({ ...c, status: 'published' }));
      }

      const plNewsCar = findPl('ag_news_ppt');
      if (plNewsCar) {
        plNewsCar.in_vault = (pubAi.news_buffer_ppt || []).map((x, i) => ({
          id: x.prefix || `news_ppt_${i}`,
          title: x.title || 'Fresh News Carousel',
          status: 'ppt_ready',
          url: (x.image_urls && x.image_urls[0]) || '',
        }));
        plNewsCar.published = pubNews.filter((n) => n.endsWith('_carousel')).map((n) => ({
          id: n, title: n.replace('_carousel', '').replace(/_/g, ' '), status: 'published', url: '',
        }));
      }

      const plNewsReel = findPl('ag_news_reels');
      if (plNewsReel) {
        const nr = [];
        if (pubAi.pending_news_reel) {
          nr.push({ id: pubAi.pending_news_reel.prefix || 'pending_news', title: pubAi.pending_news_reel.title || 'Pending News Reel', status: 'mp4_ready', url: '' });
        }
        for (const x of pubAi.news_buffer_reels || []) {
          nr.push({ id: x.prefix || 'news_reel_buf', title: x.title || 'Fresh News Reel', status: 'mp4_ready', url: `https://github.com/${REPO}/releases/download/daily-news-assets/${x.mp4_asset || ''}` });
        }
        plNewsReel.in_vault = nr;
        plNewsReel.published = pubNews.filter((n) => n.endsWith('_reel')).map((n) => ({
          id: n, title: n.replace('_reel', '').replace(/_/g, ' '), status: 'published', url: '',
        }));
      }

      const hist = (pubAi.history || []).map((h) => ({
        channel: '@agentkystr',
        slot: h.slot || '',
        item: h.item || '',
        ig_media_id: h.ig_media_id || '',
        published_at: h.published_at_est || '',
      }));
      if (pubMulti && Array.isArray(pubMulti.history)) hist.push(...pubMulti.history);
      hist.sort((a, b) => String(b.published_at || '').localeCompare(String(a.published_at || '')));
      snap.publish_history = hist.slice(0, 40);
    }

    if (relMap['astra-rendered-mp4s'] || pubMulti) {
      const astraMp4s = relMap['astra-rendered-mp4s']
        ? new Set(relMap['astra-rendered-mp4s'].filter((n) => n.endsWith('.mp4')).map((n) => n.replace(/\.mp4$/, '')))
        : null;
      const chPub = (pubMulti && pubMulti.channels) || {};
      const syncOther = (pid, prefix, chKey, plKey, isPpt = false) => {
        const pl = findPl(pid);
        if (!pl) return;
        const pubSet = new Set((chPub[chKey] && chPub[chKey][plKey]) || []);
        const byId = new Map();
        for (const it of [...pl.in_vault, ...pl.published, ...pl.queued]) byId.set(it.id, it);
        if (!isPpt && astraMp4s) {
          for (const st of astraMp4s) {
            if (st.startsWith(prefix) && !byId.has(st)) {
              byId.set(st, { id: st, title: st.replace(/_/g, ' '), status: 'mp4_ready', url: `https://github.com/${REPO}/releases/download/astra-rendered-mp4s/${st}.mp4` });
            }
          }
        }
        const inv = [], pub = [], q = [];
        for (const it of byId.values()) {
          const isPilot = it.id.includes('PILOT') || it.id.includes('SAMPLE') || it.id.includes('MEMO_001');
          const ready = isPpt || isPilot || !astraMp4s || astraMp4s.has(it.id);
          if (pubSet.has(it.id) || pubSet.has(`${it.id}.mp4`)) {
            pub.push({ ...it, status: 'published' });
          } else if (ready) {
            inv.push({ ...it, status: isPpt ? 'ppt_ready' : 'mp4_ready' });
          } else {
            q.push({ ...it, status: 'queued_render' });
          }
        }
        pl.in_vault = inv;
        pl.published = pub;
        pl.queued = q;
      };
      syncOther('fin_ppt', 'FIN_PPT_', '02_capitalmemo', 'fin_ppt', true);
      syncOther('hlt_ppt', 'HLT_PPT_', '03_biomechlab', 'hlt_ppt', true);
      syncOther('rel_ppt', 'REL_PPT_', '04_securepatterns', 'rel_ppt', true);
      syncOther('hlt_biomech', 'HLT_BIO_', '03_biomechlab', 'hlt_biomech', false);
      syncOther('rel_advice', 'REL_ADV_', '04_securepatterns', 'rel_advice', false);
      syncOther('rel_story', 'REL_STY_', '04_securepatterns', 'rel_story', false);
    }

    if (astraState) {
      liveSources++;
      const p1 = Number(astraState.phase1_cost_usd || 0);
      const p2 = Number(astraState.phase2_cost_usd || 0);
      snap.astra_batch.stage = astraState.stage || snap.astra_batch.stage;
      snap.astra_batch.total_llm_usd = Number((p1 + p2).toFixed(2));
    }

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
          url: r.html_url,
          event: r.event,
        }));
    }

    stateData = snap;
    if (!draftWaterlines) {
      baselineWaterlines = JSON.parse(JSON.stringify(snap.waterlines_config || { auto_replenish_enabled: true, pipelines: {} }));
      draftWaterlines = JSON.parse(JSON.stringify(baselineWaterlines));
    }

    renderAll();
    dot.classList.remove('syncing');
    const lbl = liveSources > 0 ? `即時連線 (${liveSources} 源)` : '快照模式';
    syncText.textContent = `${lbl} · ${fmtTaipei(new Date().toISOString())}`;
  }

  // =========================================================================
  // 5. Render Gamified Console
  // =========================================================================
  function getPipeWaterline(p) {
    const d = draftWaterlines && draftWaterlines.pipelines && draftWaterlines.pipelines[p.id];
    return d ? Number(d.waterline) : Number(p.waterline || p.capacity || 50);
  }

  function getPipeMaxCap(p) {
    const d = draftWaterlines && draftWaterlines.pipelines && draftWaterlines.pipelines[p.id];
    return d ? Number(d.max_cap) : Number(p.max_cap || (p.stock_type === 'fresh_cap10' ? 10 : 100));
  }

  function getPipeAuto(p) {
    const d = draftWaterlines && draftWaterlines.pipelines && draftWaterlines.pipelines[p.id];
    return d ? Boolean(d.auto_replenish) : Boolean(p.auto_replenish !== false);
  }

  function countDirtyWaterlines() {
    if (!baselineWaterlines || !draftWaterlines) return 0;
    let diff = 0;
    if (Boolean(baselineWaterlines.auto_replenish_enabled) !== Boolean(draftWaterlines.auto_replenish_enabled)) diff++;
    const bp = baselineWaterlines.pipelines || {};
    const dp = draftWaterlines.pipelines || {};
    for (const k of Object.keys(dp)) {
      if (!bp[k] || Number(bp[k].waterline) !== Number(dp[k].waterline) || Boolean(bp[k].auto_replenish) !== Boolean(dp[k].auto_replenish)) {
        diff++;
      }
    }
    return diff;
  }

  function updateModeChrome() {
    const opBtn = $('operator-btn');
    const sbBtn = $('sandbox-btn');
    const ribbon = $('mode-ribbon');
    const ribbonTxt = $('mode-ribbon-text');
    const resetBtn = $('reset-sandbox-btn');

    if (sandboxMode) {
      sbBtn.classList.add('active');
      sbBtn.textContent = '🧪 試玩中（點此退出）';
      ribbon.className = 'mode-ribbon visible';
      ribbonTxt.textContent = '🧪 試玩沙盒模式：自由拖拉水位標線、測試「立刻發排頭 / 指定選發 / 補貨」互動與飛越動畫（絕不會真的發文）';
      resetBtn.style.display = 'inline-flex';
    } else {
      sbBtn.classList.remove('active');
      sbBtn.textContent = '🧪 試玩模式';
      resetBtn.style.display = 'none';
      if (operatorToken) {
        ribbon.className = 'mode-ribbon visible live';
        ribbonTxt.textContent = '🟢 實戰操作員模式已解鎖：調整水位會直接寫入雲端配置，按下發射將派發 GitHub Actions 執行真實發文！';
      } else {
        ribbon.className = 'mode-ribbon';
      }
    }

    if (operatorToken) {
      opBtn.classList.add('unlocked');
      opBtn.textContent = '🔓 操作員已解鎖';
    } else {
      opBtn.classList.remove('unlocked');
      opBtn.textContent = '🔒 操作員金鑰鎖';
    }

    // Master auto switch state
    const masterOn = Boolean(draftWaterlines && draftWaterlines.auto_replenish_enabled);
    $('master-switch-track').classList.toggle('on', masterOn);

    // Floating Save Waterlines Bar
    const dirty = countDirtyWaterlines();
    const saveBar = $('save-bar');
    if (dirty > 0) {
      saveBar.classList.add('visible');
      $('save-bar-text').textContent = sandboxMode
        ? `🧪 試玩中已微調 ${dirty} 項水位（套用將留存於試玩畫面）`
        : `⚡ 已調整 ${dirty} 項水位 / 自動停補開關`;
    } else {
      saveBar.classList.remove('visible');
    }
  }

  function renderAll() {
    if (!stateData) return;
    updateModeChrome();

    let totVault = 0, totPub = 0, totQueued = 0, totReels = 0, totPpts = 0;
    let totWaterline = 0, fullLines = 0, lowLines = 0;

    for (const ch of stateData.channels) {
      for (const p of ch.pipelines) {
        const iv = p.in_vault.length;
        const pb = p.published.length;
        const qq = p.queued.length;
        const wl = getPipeWaterline(p);
        totVault += iv;
        totPub += pb;
        totQueued += qq;
        totWaterline += wl;
        if (iv >= wl) fullLines++;
        else lowLines++;
        if (p.format.includes('Reels')) totReels += iv + pb + qq;
        else totPpts += iv + pb + qq;
      }
    }

    const totProduced = totVault + totPub + totQueued;
    $('kpi-produced').textContent = totProduced;
    $('kpi-split-tag').textContent = `${totReels} Reels · ${totPpts} PPT`;
    $('kpi-produced-sub').textContent = `4 頻道 × 12 產線（待補算圖 ${totQueued} 支）`;

    const pct = totWaterline > 0 ? Math.min(100, Math.round((totVault / totWaterline) * 100)) : 100;
    $('kpi-vault').textContent = totVault;
    $('kpi-waterline-ratio').textContent = `目標水位 ${totWaterline}`;
    $('kpi-vault-sub').textContent = `${fullLines} 條滿水停機 · ${lowLines} 條低於水位`;
    const circum = 2 * Math.PI * 21;
    $('global-ring').style.strokeDashoffset = (circum * (1 - pct / 100)).toFixed(2);
    $('global-ring-pct').textContent = `${pct}%`;

    $('kpi-published').textContent = totPub;
    $('kpi-published-sub').textContent = `已從左側待發槽移轉至右側（另含首週 ${stateData.legacy_published_count || 0} 篇）`;

    const llmUsd = stateData.astra_batch.total_llm_usd || 0;
    const budget = stateData.astra_batch.budget_usd || 200;
    const remPct = Math.max(0, Math.min(100, ((budget - llmUsd) / budget) * 100));
    $('kpi-cost').textContent = `$${llmUsd.toFixed(2)}`;
    const runningNow = (stateData.recent_runs || []).filter((r) => r.status === 'in_progress' || r.status === 'queued').length;
    $('kpi-batch-stage').textContent = runningNow > 0 ? `運行中 (${runningNow})` : '雲端待命';
    $('kpi-cost-sub').textContent = `油箱剩餘 $${(budget - llmUsd).toFixed(2)}（${remPct.toFixed(1)}%）`;

    const filledFuel = Math.round(remPct / 10);
    $('fuel-bar').innerHTML = Array.from({ length: 10 }, (_, i) => {
      const cls = i < filledFuel ? (filledFuel <= 2 ? 'warn' : 'full') : '';
      return `<div class="fuel-seg ${cls}"></div>`;
    }).join('');

    if (stateData.drive_root_url) $('drive-root-btn').href = stateData.drive_root_url;

    renderChannels();
    renderPublishLedger();
    renderActionsFeed();

    if (openDrawerCtx) {
      const ch = stateData.channels.find((c) => c.id === openDrawerCtx.chId);
      const pl = ch && ch.pipelines.find((p) => p.id === openDrawerCtx.plId);
      if (ch && pl) populateDrawer(ch, pl);
    }
  }

  function renderChannels() {
    const root = $('channels-container');
    root.innerHTML = '';
    const unlocked = isInteractiveUnlocked();

    for (const ch of stateData.channels) {
      if (activeFilter !== 'all' && activeFilter !== 'fresh_cap10' && ch.id !== activeFilter) continue;
      const visible = ch.pipelines.filter((p) => (activeFilter === 'fresh_cap10' ? p.stock_type === 'fresh_cap10' : true));
      if (!visible.length) continue;

      let chVault = 0, chPub = 0, chProd = 0;
      for (const p of visible) {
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
            <span class="mono" style="font-size:12px;color:var(--ink-secondary)">產量 ${chProd} · 存量 ${chVault} ⟶ 已發 ${chPub}</span>
            <span class="status-tag ${ch.status === 'auto_live' ? 'live' : 'ready'}">${escapeHtml(ch.status_label)}</span>
            ${ch.drive_url ? `<a class="btn btn-mini" href="${ch.drive_url}" target="_blank" rel="noopener">Drive ↗</a>` : ''}
          </div>
        </div>
        <div class="pipeline-list"></div>
      `;

      const listEl = sec.querySelector('.pipeline-list');
      for (const p of visible) {
        const iv = p.in_vault.length;
        const pb = p.published.length;
        const qq = p.queued.length;
        const isFresh = p.stock_type === 'fresh_cap10';
        const wl = getPipeWaterline(p);
        const maxCap = getPipeMaxCap(p);
        const autoOn = getPipeAuto(p);
        const deficit = Math.max(0, wl - iv);
        const isFull = deficit === 0;
        const isNews = p.id.includes('news');

        // Build tank / magazine HTML
        let tankHtml = '';
        if (isFresh) {
          const slots = Array.from({ length: 10 }, (_, idx) => {
            const loaded = idx < iv;
            const inTarget = idx < wl;
            return `<div class="mag-slot ${inTarget ? 'target-zone' : ''} ${loaded ? 'loaded' : ''}" title="彈匣槽 ${idx + 1}/10${inTarget ? '（水位內）' : '（保留上限）'}">${loaded ? '●' : idx + 1}</div>`;
          }).join('');
          tankHtml = `
            <div class="tank-top-row">
              <span>${isNews ? '⚡ 時效新聞彈匣（最多 10 支）' : '⚡ 低庫存緩衝槽（最多 10 支）'}</span>
              <span class="badge ${isFull ? 'stopped' : 'need-refill'}">${isFull ? `✓ 滿水停機 (${iv}/${wl})` : `待補 +${deficit} (水位 ${wl}/10)`}</span>
            </div>
            <div class="magazine-wrap">${slots}</div>
            <div class="waterline-control">
              <span class="mono" style="min-width:68px">水位 <strong>${wl}</strong>/10</span>
              <input class="wl-slider" type="range" min="1" max="10" step="1" value="${wl}" data-pid="${p.id}" ${unlocked ? '' : 'disabled'}>
              <span class="mono" style="font-size:11px;color:var(--ink-muted)">${iv > 0 ? '有貨即發' : (isNews ? '無貨現抓現發' : '上限 10 支')}</span>
            </div>
          `;
        } else {
          const fillPct = Math.min(100, (iv / maxCap) * 100);
          const pinPct = Math.min(98, Math.max(4, (wl / maxCap) * 100));
          const flip = pinPct > 76;
          const runway = p.daily_rate > 0 ? Math.floor(iv / p.daily_rate) : 0;
          tankHtml = `
            <div class="tank-top-row">
              <span>常青流體油槽 · 可撐 <strong class="mono">${runway}</strong> 天${qq > 0 ? ` · <span style="color:var(--alert)">待補算 ${qq}</span>` : ''}</span>
              <span class="badge ${isFull ? 'stopped' : 'need-refill'}">${isFull ? `✓ 滿水停機 (${iv}≥${wl})` : `⚡ 低於水位 待補 +${deficit}`}</span>
            </div>
            <div class="fluid-tank">
              <div class="fluid-fill ${isFull ? '' : 'below'}" style="width:${fillPct.toFixed(1)}%"></div>
              <div class="waterline-pin ${flip ? 'flip' : ''}" style="left:${pinPct.toFixed(1)}%" data-label="水位 ${wl}"></div>
            </div>
            <div class="waterline-control">
              <span class="mono" style="min-width:74px">水位 <strong>${wl}</strong>/${maxCap}</span>
              <input class="wl-slider" type="range" min="5" max="${maxCap}" step="5" value="${wl}" data-pid="${p.id}" ${unlocked ? '' : 'disabled'}>
              <label class="toggle-wrap" data-auto-pid="${p.id}" title="此產線是否自動補貨">
                <span style="font-size:11px">自動</span>
                <span class="switch-track ${autoOn ? 'on' : ''}" style="transform:scale(0.82)"><span class="switch-knob"></span></span>
              </label>
            </div>
          `;
        }

        const fireBtnLabel = isNews
          ? (iv > 0 ? '⚡ 立刻發存貨' : '⚡ 現抓新聞發')
          : (ch.id === '01_agentkystr' ? '▶ 立刻發排頭' : '▶ 發排頭 / 移轉');

        const row = document.createElement('div');
        row.className = 'pipeline-row';
        row.dataset.pid = p.id;
        row.innerHTML = `
          <div class="pl-info">
            <div class="pl-title-line">
              <span class="pl-name">${escapeHtml(p.name)}</span>
              <span class="badge">${escapeHtml(p.format)}</span>
              <span class="badge ${isFresh ? 'fresh' : 'evergreen'}">${isFresh ? '時效 ≤10' : '常青可屯'}</span>
            </div>
            <div class="pl-meta">配音：${escapeHtml(p.voice)}</div>
            <div class="pl-meta">排程：${escapeHtml(p.schedule)}</div>
          </div>

          <div class="tank-module">${tankHtml}</div>

          <div class="conveyor-module">
            <div class="tray ${isFresh ? 'fresh' : 'vault'}" id="tray-vault-${p.id}">
              <div class="tray-num">${iv}</div>
              <div class="tray-lbl">待發庫存</div>
            </div>
            <span class="belt-arrows" aria-hidden="true">›››</span>
            <div class="tray published" id="tray-pub-${p.id}">
              <div class="tray-num">${pb}</div>
              <div class="tray-lbl">已發布</div>
            </div>
            <div class="action-stack">
              <button class="btn btn-launch ${isFresh ? 'fresh' : ''} ${unlocked ? '' : 'locked-hint'}" data-fire-ch="${ch.id}" data-fire-pl="${p.id}" type="button">${fireBtnLabel}</button>
              <button class="btn btn-mini" data-inspect-ch="${ch.id}" data-inspect-pl="${p.id}" type="button">挑一支 / 明細 (${iv + pb})</button>
            </div>
          </div>
        `;

        // Bind Waterline slider
        const slider = row.querySelector('.wl-slider');
        if (slider) {
          slider.addEventListener('input', (e) => {
            const val = Number(e.target.value);
            playClick(460 + val * 3.2);
            if (!draftWaterlines.pipelines[p.id]) {
              draftWaterlines.pipelines[p.id] = { waterline: val, max_cap: maxCap, auto_replenish: autoOn, stock_type: p.stock_type };
            } else {
              draftWaterlines.pipelines[p.id].waterline = val;
            }
            renderAll();
          });
        }

        // Bind Per-Pipeline Auto Toggle
        const autoToggle = row.querySelector('[data-auto-pid]');
        if (autoToggle) {
          autoToggle.addEventListener('click', () => {
            if (!requireUnlock()) return;
            playClick(580);
            if (!draftWaterlines.pipelines[p.id]) {
              draftWaterlines.pipelines[p.id] = { waterline: wl, max_cap: maxCap, auto_replenish: !autoOn, stock_type: p.stock_type };
            } else {
              draftWaterlines.pipelines[p.id].auto_replenish = !draftWaterlines.pipelines[p.id].auto_replenish;
            }
            renderAll();
          });
        }

        // Bind Fire Next button
        row.querySelector('[data-fire-pl]').addEventListener('click', (e) => {
          e.stopPropagation();
          handleFireItem(ch, p, 'NEXT', $(`tray-vault-${p.id}`), $(`tray-pub-${p.id}`), e.currentTarget);
        });

        // Bind Open Two-Column Drawer
        row.querySelector('[data-inspect-pl]').addEventListener('click', (e) => {
          e.stopPropagation();
          playClick(740);
          openDrawer(ch, p);
        });

        listEl.appendChild(row);
      }

      root.appendChild(sec);
    }
  }

  // =========================================================================
  // 6. Launch / Transfer Logic (Sandbox Simulation OR Real GitHub Actions!)
  // =========================================================================
  function requireUnlock() {
    if (isInteractiveUnlocked()) return true;
    playClick(260);
    openOperatorModal();
    showToast('目前為唯讀狀態：請先解鎖操作員金鑰，或點「試玩模式」體驗！');
    return false;
  }

  async function handleFireItem(ch, p, itemId, fromEl, toEl, btnEl) {
    if (!requireUnlock()) return;

    const isNews = p.id.includes('news');
    let chosen = null;
    if (itemId === 'NEXT') {
      chosen = p.in_vault[0] || null;
    } else {
      chosen = p.in_vault.find((x) => x.id === itemId) || null;
    }

    if (!chosen && !isNews) {
      playClick(240);
      showToast(`${p.name} 目前庫存為 0，請先補貨！`);
      return;
    }

    const label = chosen ? chosen.id : `FRESH_NEWS_${new Date().getHours()}${new Date().getMinutes()}`;

    // === SANDBOX SIMULATION ===
    if (sandboxMode) {
      playLaunchChime();
      spawnFlyingLaunch(fromEl, toEl, label);
      setTimeout(() => {
        if (chosen) {
          p.in_vault = p.in_vault.filter((x) => x.id !== chosen.id);
          p.published.unshift({ ...chosen, status: 'published' });
        } else {
          // Instant news generated & published on the spot!
          p.published.unshift({
            id: label,
            title: '[試玩現抓新聞] Fresh Real-Source AI Breaking Story',
            status: 'published',
            url: '',
          });
        }
        stateData.publish_history.unshift({
          channel: ch.handle,
          slot: chosen ? `sandbox:${p.id}` : `sandbox:build-now`,
          item: chosen ? `${chosen.id} — ${chosen.title}` : `${label} (無存貨現做即發)`,
          ig_media_id: 'SANDBOX_DEMO',
          published_at: new Date().toISOString(),
        });
        renderAll();
      }, 420);

      showToast(
        chosen
          ? `🧪 試玩發射成功！${chosen.id} 已移轉至已發布區`
          : `🧪 試玩：新聞存貨為 0 → 現場建立並立即發射 ${label}！`
      );
      return;
    }

    // === REAL LIVE OPERATOR DISPATCH ===
    const mode = ch.id === '01_agentkystr' ? 'publish' : 'mark_published';
    const confirmMsg = chosen
      ? (ch.id === '01_agentkystr'
          ? `確定要立刻把「${chosen.id}」發布到真實 Instagram (${ch.handle}) 嗎？`
          : `確定要把「${chosen.id}」移轉到「已發布區」嗎？（若已綁定該頻道 IG Token 則同步真發）`)
      : `新聞存貨目前為 0，確定要現場抓取最新真實 AI 新聞、製作並立刻發布到 Instagram (${ch.handle}) 嗎？（約需 3–4 分鐘）`;

    if (!window.confirm(confirmMsg)) return;

    if (btnEl) {
      btnEl.classList.add('firing');
      btnEl.textContent = '發射派發中…';
    }
    try {
      await ghDispatchWorkflow('manual_publish_dispatch.yml', {
        channel_id: ch.id,
        pipeline_id: p.id,
        item_id: itemId,
        mode,
      });
      playLaunchChime();
      spawnFlyingLaunch(fromEl, toEl, label);
      // Optimistically reflect transfer locally while GitHub Actions runs
      if (chosen) {
        p.in_vault = p.in_vault.filter((x) => x.id !== chosen.id);
        p.published.unshift({ ...chosen, status: 'published' });
      }
      renderAll();
      showToast(
        `🚀 已派發雲端實戰發文：${label}！約 45 秒後自動同步回寫`,
        `https://github.com/${REPO}/actions/workflows/manual_publish_dispatch.yml`,
        '查看執行進度'
      );
    } catch (err) {
      playClick(200);
      showToast(`派發失敗：${err.message}`);
    } finally {
      if (btnEl) btnEl.classList.remove('firing');
    }
  }

  // =========================================================================
  // 7. Drawer, Ledger & Actions Feed
  // =========================================================================
  function openDrawer(ch, p) {
    openDrawerCtx = { chId: ch.id, plId: p.id };
    populateDrawer(ch, p);
    $('drawer-backdrop').classList.add('open');
    $('inspector-drawer').classList.add('open');
    $('inspector-drawer').setAttribute('aria-hidden', 'false');
  }

  function populateDrawer(ch, p) {
    $('drawer-title').textContent = `${ch.handle} · ${p.name}`;
    $('drawer-sub').textContent = `${p.format} · 配音：${p.voice} · 水位線 ${getPipeWaterline(p)}/${getPipeMaxCap(p)}`;
    const dLink = $('drawer-drive-link');
    if (p.drive_url) {
      dLink.href = p.drive_url;
      dLink.style.display = 'inline-flex';
    } else {
      dLink.style.display = 'none';
    }

    const fireBtn = $('drawer-fire-next');
    const isNews = p.id.includes('news');
    fireBtn.textContent = isNews && p.in_vault.length === 0 ? '⚡ 無貨現抓現發' : '▶ 立刻發排頭';
    fireBtn.onclick = () => handleFireItem(ch, p, 'NEXT', $('drawer-vault-list'), $('drawer-pub-list'), fireBtn);

    $('drawer-vault-count').textContent = `${p.in_vault.length} 就緒${p.queued.length ? ` (+${p.queued.length} 待補)` : ''}`;
    $('drawer-pub-count').textContent = `${p.published.length} 已發`;

    const vaultEl = $('drawer-vault-list');
    const allVault = [...p.in_vault, ...p.queued];
    if (!allVault.length) {
      vaultEl.innerHTML = `<div class="empty-state">${isNews ? '目前無緩衝存貨 — 點右上角「⚡ 無貨現抓現發」即可現場抓取最新新聞並發布！' : '待發庫存為 0'}</div>`;
    } else {
      vaultEl.innerHTML = '';
      allVault.forEach((it, idx) => {
        const card = document.createElement('div');
        card.className = `item-card ${idx === 0 && it.status !== 'queued_render' ? 'next-up' : ''}`;
        card.innerHTML = `
          <div style="min-width:0">
            <div class="item-id">
              ${idx === 0 && it.status !== 'queued_render' ? '<span class="badge evergreen" style="margin-right:5px">下一支排頭</span>' : ''}
              ${escapeHtml(it.id)}
              ${it.status === 'queued_render' ? '<span class="badge fresh" style="margin-left:5px">待補修算圖</span>' : ''}
            </div>
            <div class="item-title">${escapeHtml(it.title)}</div>
          </div>
          <div class="item-actions">
            ${it.url ? `<a class="item-link" href="${escapeHtml(it.url)}" target="_blank" rel="noopener">預覽 ↗</a>` : ''}
            ${it.status !== 'queued_render' ? `<button class="btn btn-launch btn-mini" type="button">▶ 發這支</button>` : ''}
          </div>
        `;
        const b = card.querySelector('button');
        if (b) {
          b.addEventListener('click', () => handleFireItem(ch, p, it.id, card, $('drawer-pub-list'), b));
        }
        vaultEl.appendChild(card);
      });
    }

    const pubEl = $('drawer-pub-list');
    if (!p.published.length) {
      pubEl.innerHTML = '<div class="empty-state">尚未有發布紀錄（按左側「▶ 發這支」後就會自動飛到這裡！）</div>';
    } else {
      pubEl.innerHTML = p.published
        .map(
          (it) => `
        <div class="item-card">
          <div style="min-width:0">
            <div class="item-id">${escapeHtml(it.id)} <span class="badge" style="color:var(--published);border-color:var(--published-border);background:var(--published-soft);margin-left:4px">已發布 ✓</span></div>
            <div class="item-title">${escapeHtml(it.title)}</div>
          </div>
          ${it.url ? `<a class="item-link" href="${escapeHtml(it.url)}" target="_blank" rel="noopener">查看 ↗</a>` : ''}
        </div>
      `
        )
        .join('');
    }
  }

  function closeDrawer() {
    openDrawerCtx = null;
    $('drawer-backdrop').classList.remove('open');
    $('inspector-drawer').classList.remove('open');
    $('inspector-drawer').setAttribute('aria-hidden', 'true');
  }

  function renderPublishLedger() {
    const el = $('publish-ledger');
    const items = stateData.publish_history || [];
    $('history-count').textContent = `${items.length} 筆`;
    if (!items.length) {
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
    if (!runs.length) {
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

  // =========================================================================
  // 8. Operator Auth Modal & Global Controls
  // =========================================================================
  function openOperatorModal() {
    $('pat-input').value = operatorToken ? '••••••••••••••••••••' : '';
    $('pat-msg').textContent = operatorToken ? '✅ 本機已儲存操作員金鑰（可直接實戰操控）' : '';
    $('operator-modal').classList.add('open');
  }

  function closeOperatorModal() {
    $('operator-modal').classList.remove('open');
  }

  $('operator-btn').addEventListener('click', () => { playClick(720); openOperatorModal(); });
  $('op-modal-close').addEventListener('click', closeOperatorModal);
  $('operator-modal').addEventListener('click', (e) => { if (e.target === $('operator-modal')) closeOperatorModal(); });

  $('op-try-sandbox').addEventListener('click', () => {
    closeOperatorModal();
    if (!sandboxMode) {
      sandboxMode = true;
      playPowerUp();
      renderAll();
      showToast('🧪 試玩模式已開啟！現在可以盡情拖拉水位與測試一鍵發射');
    }
  });

  $('pat-verify-btn').addEventListener('click', async () => {
    const raw = $('pat-input').value.trim();
    if (!raw || raw.startsWith('••')) {
      $('pat-msg').textContent = '請貼上新的 github_pat_... 金鑰';
      return;
    }
    $('pat-msg').textContent = '正在向 GitHub 驗證權限…';
    try {
      const r = await fetch(API_BASE, { headers: { Authorization: `Bearer ${raw}` } });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const repoInfo = await r.json();
      if (!repoInfo.permissions || !repoInfo.permissions.push) {
        throw new Error('金鑰有效但缺少 Contents / Actions 寫入權限，請確認已勾選 Read and write');
      }
      operatorToken = raw;
      localStorage.setItem(PAT_KEY, raw);
      sandboxMode = false;
      playPowerUp();
      closeOperatorModal();
      updateModeChrome();
      loadLiveData();
      showToast('🔓 操作員實戰模式解鎖成功！金鑰僅存於本機瀏覽器');
    } catch (err) {
      playClick(220);
      $('pat-msg').textContent = `❌ 驗證失敗：${err.message}`;
    }
  });

  $('pat-clear-btn').addEventListener('click', () => {
    operatorToken = '';
    localStorage.removeItem(PAT_KEY);
    playClick(340);
    closeOperatorModal();
    renderAll();
    showToast('已清除本機金鑰，切回唯讀保護模式');
  });

  // Sandbox Toggle & Reset
  $('sandbox-btn').addEventListener('click', () => {
    sandboxMode = !sandboxMode;
    if (sandboxMode) {
      playPowerUp();
      renderAll();
      showToast('🧪 試玩模式開啟！試試拖拉水位滑桿或點「▶ 立刻發排頭」');
    } else {
      playClick(420);
      draftWaterlines = null;
      loadLiveData();
      showToast('已退出試玩模式，恢復真實雲端即時數據');
    }
  });

  $('reset-sandbox-btn').addEventListener('click', () => {
    sandboxMode = false;
    draftWaterlines = null;
    loadLiveData().then(() => {
      sandboxMode = true;
      playClick(600);
      renderAll();
      showToast('試玩數據已重設回最新雲端水位');
    });
  });

  // Sound Toggle
  $('sound-btn').addEventListener('click', () => {
    soundOn = !soundOn;
    $('sound-btn').textContent = soundOn ? '🔊 音效開' : '🔇 靜音';
    if (soundOn) playClick(760);
  });

  // Master Auto-Replenish Switch
  $('master-auto-toggle').addEventListener('click', () => {
    if (!requireUnlock()) return;
    playClick(620);
    draftWaterlines.auto_replenish_enabled = !draftWaterlines.auto_replenish_enabled;
    renderAll();
  });

  // Commit / Discard Waterlines
  $('discard-wl-btn').addEventListener('click', () => {
    playClick(380);
    draftWaterlines = JSON.parse(JSON.stringify(baselineWaterlines));
    renderAll();
  });

  $('commit-wl-btn').addEventListener('click', async () => {
    if (!requireUnlock()) return;
    draftWaterlines.updated_at = new Date().toISOString();
    if (sandboxMode) {
      playPowerUp();
      baselineWaterlines = JSON.parse(JSON.stringify(draftWaterlines));
      renderAll();
      showToast('🧪 試玩：新水位已套用！（解鎖操作員金鑰後會自動寫入雲端）');
      return;
    }
    const btn = $('commit-wl-btn');
    btn.textContent = '寫入雲端中…';
    btn.disabled = true;
    try {
      await ghCommitWaterlines(draftWaterlines);
      baselineWaterlines = JSON.parse(JSON.stringify(draftWaterlines));
      playPowerUp();
      renderAll();
      showToast('💾 新水位上限已寫入雲端！系統達標會自動停機、低於水位自動補貨');
    } catch (err) {
      playClick(200);
      showToast(`儲存失敗：${err.message}`);
    } finally {
      btn.textContent = '💾 套用並鎖定水位';
      btn.disabled = false;
    }
  });

  // Run Waterline Keeper Now
  $('run-keeper-btn').addEventListener('click', async () => {
    if (!requireUnlock()) return;
    if (sandboxMode) {
      playPowerUp();
      let topped = 0;
      for (const ch of stateData.channels) {
        for (const p of ch.pipelines) {
          const wl = getPipeWaterline(p);
          const autoOn = getPipeAuto(p);
          if (draftWaterlines.auto_replenish_enabled && autoOn && p.in_vault.length < wl) {
            const need = Math.min(wl - p.in_vault.length, p.stock_type === 'fresh_cap10' ? 2 : 5);
            for (let k = 0; k < need; k++) {
              p.in_vault.push({
                id: `${p.id.toUpperCase()}_SIM_${Date.now().toString().slice(-3)}_${k + 1}`,
                title: '[試玩自動補貨] Auto-Replenished Evergreen / Fresh Item',
                status: p.format.includes('PPT') ? 'ppt_ready' : 'mp4_ready',
                url: '',
              });
              topped++;
            }
          }
        }
      }
      renderAll();
      showToast(topped > 0 ? `🧪 試玩補貨完成！已自動補進 ${topped} 件（滿水線自動停機）` : '✓ 所有開啟自動補貨的產線都已滿水停機！');
      return;
    }
    try {
      await ghDispatchWorkflow('waterline_keeper.yml', { pipeline_id: 'all', dry_run: 'false' });
      playPowerUp();
      showToast(
        '⚡ 已啟動雲端水位巡檢與自動補貨！（滿水線自動停機）',
        `https://github.com/${REPO}/actions/workflows/waterline_keeper.yml`,
        '查看巡檢 Log'
      );
    } catch (err) {
      playClick(200);
      showToast(`啟動補貨失敗：${err.message}`);
    }
  });

  // Filters, Refresh, Drawer close
  $('channel-filters').addEventListener('click', (e) => {
    const btn = e.target.closest('.tab-btn');
    if (!btn) return;
    playClick(640);
    document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    activeFilter = btn.dataset.filter;
    renderChannels();
  });

  $('refresh-btn').addEventListener('click', () => { playClick(700); loadLiveData(); });
  $('drawer-close').addEventListener('click', closeDrawer);
  $('drawer-backdrop').addEventListener('click', closeDrawer);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { closeDrawer(); closeOperatorModal(); } });

  // Boot + 60s Live Auto-Sync
  loadLiveData();
  setInterval(() => { if (!sandboxMode) loadLiveData(); }, 60000);
})();
