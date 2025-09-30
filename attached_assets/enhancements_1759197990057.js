
/*! Smart Sheet Enhancements (single-device UX pack) v0.1
 *  Adds: 
 *   - Автосохранение данных (localStorage)
 *   - Архив периодов (Close & Reset)
 *   - Генератор PDF-отчётов (jsPDF + autoTable) с выбором элементов и языка (RU/PL)
 *   - Напоминания по задачам (внутри вкладки; Notification API при доступности)
 *   - Карточка "Отчёты и архив" в разделе "Настройки"
 *  Подключение: <script src="enhancements.js" defer></script> после основного app.js
 */
(function () {
  'use strict';

  // ---------- Utils ----------
  const $ = (sel, root=document) => root.querySelector(sel);
  const $$ = (sel, root=document) => Array.from(root.querySelectorAll(sel));
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const clone = (obj) => obj ? JSON.parse(JSON.stringify(obj)) : obj;

  // Inject minimal toast styles
  (function injectStyles(){
    const css = `
      .toast-container{position:fixed;right:16px;bottom:16px;z-index:9999;display:flex;flex-direction:column;gap:8px}
      .toast{background:rgba(0,0,0,.85);color:#fff;padding:10px 14px;border-radius:8px;box-shadow:0 4px 16px rgba(0,0,0,.2);font-size:14px;max-width:320px}
      .toast--success{background:rgba(33,128,141,.95)}
      .toast--warn{background:rgba(168,75,47,.95)}
      .badge{display:inline-block;padding:2px 8px;border-radius:9999px;font-size:12px;border:1px solid rgba(255,255,255,.35);margin-left:8px}
      .card.enh-card{margin-top:16px}
      .enh-flex{display:flex;gap:12px;flex-wrap:wrap;align-items:center}
      .enh-grid{display:grid;gap:10px}
      .enh-grid-2{grid-template-columns:repeat(2,minmax(0,1fr))}
      .enh-muted{opacity:.8}
      .enh-ul{margin:8px 0 0 0;padding-left:18px}
      .enh-ul li{margin:2px 0}
      .enh-hr{height:1px;background:var(--color-border);border:0;margin:12px 0}
      .enh-small{font-size:12px;opacity:.7}
      .enh-input{display:inline-block;min-width:120px}
    `;
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  })();

  function toast(msg, type='info', timeout=2800){
    let c = $('.toast-container');
    if(!c){ c = document.createElement('div'); c.className='toast-container'; document.body.appendChild(c); }
    const t = document.createElement('div');
    t.className = `toast ${type==='success'?'toast--success':''} ${type==='warn'?'toast--warn':''}`;
    t.textContent = msg;
    c.appendChild(t);
    setTimeout(()=>{ t.remove(); if(c.children.length===0) c.remove(); }, timeout);
  }

  // ---------- Storage ----------
  const STORAGE = {
    STATE: 'smart_sheet_state_v1',
    ARCH:  'smart_sheet_archives_v1',
    SETTS: 'smart_sheet_settings_v1',
  };

  function getStateSnapshotFromGlobals(){
    // Prefer globals if app.js exposed them; else try to parse table DOM.
    let productionData = window.productionData ? clone(window.productionData) : null;
    if(!productionData){
      // Parse table body rows -> objects by header data-column
      const ths = $$('#dataTable thead th[data-column]');
      const keys = ths.map(th=>th.getAttribute('data-column'));
      productionData = [];
      $$('#dataTableBody tr').forEach(tr=>{
        const obj = {};
        keys.forEach((k, idx)=>{
          const td = tr.children[idx];
          let val = td ? td.textContent.trim() : '';
          // Cast numbers for known fields
          if(['Nr','Mokre_netto','Suche_netto'].includes(k)){
            const num = parseFloat(val.replace(',', '.'));
            obj[k] = !isNaN(num) ? num : 0;
          } else {
            obj[k] = val;
          }
        });
        if(Object.keys(obj).length) productionData.push(obj);
      });
    }
    const tasks = Array.isArray(window.tasks) ? clone(window.tasks) : [];
    const changeHistory = Array.isArray(window.changeHistory) ? clone(window.changeHistory) : [];
    return { productionData, tasks, changeHistory };
  }

  function applyStateToGlobals(state){
    if(!state) return;
    const { productionData, tasks, changeHistory } = state;
    if(Array.isArray(productionData)) window.productionData = clone(productionData);
    if(Array.isArray(tasks)) window.tasks = clone(tasks);
    if(Array.isArray(changeHistory)) window.changeHistory = clone(changeHistory);

    // Try to let the host app rerender if it has helpers:
    if(typeof window.applyFilters === 'function'){ try{ window.applyFilters(); }catch(e){} }
    if(typeof window.renderTable === 'function'){ try{ window.renderTable(); }catch(e){} }
    if(typeof window.updateAnalytics === 'function'){ try{ window.updateAnalytics(); }catch(e){} }
    if(typeof window.renderTasks === 'function'){ try{ window.renderTasks(); }catch(e){} }
  }

  function loadState(){
    try{
      const raw = localStorage.getItem(STORAGE.STATE);
      return raw ? JSON.parse(raw) : null;
    }catch(e){
      console.warn('loadState error', e);
      return null;
    }
  }
  function saveState(state){
    try{
      localStorage.setItem(STORAGE.STATE, JSON.stringify(state));
    }catch(e){
      console.warn('saveState error', e);
    }
  }

  function loadArchives(){
    try{
      const raw = localStorage.getItem(STORAGE.ARCH);
      return raw ? JSON.parse(raw) : [];
    }catch(e){ return []; }
  }
  function saveArchives(list){
    try{
      localStorage.setItem(STORAGE.ARCH, JSON.stringify(list||[]));
    }catch(e){}
  }
  function loadSettings(){
    try{
      const raw = localStorage.getItem(STORAGE.SETTS);
      return raw ? JSON.parse(raw) : { reportLang:'ru' };
    }catch(e){ return { reportLang:'ru' }; }
  }
  function saveSettings(s){
    try{ localStorage.setItem(STORAGE.SETTS, JSON.stringify(s||{})); }catch(e){}
  }

  // ---------- Language pack (reports) ----------
  const I18N = {
    ru: {
      report_title: 'Производственный отчёт',
      summary: 'Сводка',
      total_records: 'Всего записей',
      total_wet: 'Общий мокрый вес',
      total_dry: 'Общий сухой вес',
      sections: 'Секций',
      charts: 'Графики',
      by_color: 'Статистика по цветам',
      by_section: 'Вес по секциям',
      by_container: 'Использование контейнеров',
      table: 'Таблица данных',
      tasks: 'Задачи',
      due_tasks: 'Задачи к сроку',
      generated: 'Сформировано',
      period: 'Период',
      page: 'Стр.'
    },
    pl: {
      report_title: 'Raport produkcyjny',
      summary: 'Podsumowanie',
      total_records: 'Liczba rekordów',
      total_wet: 'Mokra waga (suma)',
      total_dry: 'Sucha waga (suma)',
      sections: 'Sekcje (unikalne)',
      charts: 'Wykresy',
      by_color: 'Statystyka wg koloru',
      by_section: 'Waga wg sekcji',
      by_container: 'Użycie pojemników',
      table: 'Tabela danych',
      tasks: 'Zadania',
      due_tasks: 'Zadania do terminu',
      generated: 'Wygenerowano',
      period: 'Okres',
      page: 'Str.'
    }
  };

  // ---------- Report generation (jsPDF + autoTable) ----------
  async function ensureLibs(){
    async function loadScript(src){
      return new Promise((res, rej)=>{
        const s = document.createElement('script');
        s.src = src; s.async = true;
        s.onload = ()=>res(); s.onerror = ()=>rej(new Error('Failed '+src));
        document.head.appendChild(s);
      });
    }
    // Try local copies first, then fall back to CDN
    if(!(window.jspdf && window.jspdf.jsPDF)){
      try {
        await loadScript('libs/jspdf.umd.min.js');
      } catch(e){
        await loadScript('https://cdn.jsdelivr.net/npm/jspdf@2.5.1/dist/jspdf.umd.min.js');
      }
    }
    if(!(window.jspdf && window.jspdf.jsPDF && window.jspdf.jsPDF.API.autoTable)){
      try {
        await loadScript('libs/jspdf.plugin.autotable.min.js');
      } catch(e){
        await loadScript('https://cdn.jsdelivr.net/npm/jspdf-autotable@3.8.2/dist/jspdf.plugin.autotable.min.js');
      }
    }
  }

  function getSummaryFromDOM(){
    // If analytics has numbers, read; else compute from table.
    const valOr = (id, fallback) => {
      const el = document.getElementById(id);
      if(!el) return fallback;
      const num = parseFloat((el.textContent||'').replace(/[^\d.,-]/g,'').replace(',', '.'));
      return isNaN(num) ? fallback : num;
    };
    let totalRecords = valOr('totalRecords', null);
    let totalWet = valOr('totalWetWeight', null);
    let totalDry = valOr('totalDryWeight', null);
    let uniqueSections = valOr('uniqueSections', null);

    if(totalRecords===null || totalWet===null || totalDry===null || uniqueSections===null){
      // compute from table body
      const rows = $$('#dataTableBody tr');
      totalRecords = rows.length;
      totalWet = 0; totalDry = 0;
      const sectionSet = new Set();
      rows.forEach(tr=>{
        const tds = tr.querySelectorAll('td');
        if(tds[2]) totalWet += parseFloat((tds[2].textContent||'0').replace(',', '.'))||0;
        if(tds[3]) totalDry += parseFloat((tds[3].textContent||'0').replace(',', '.'))||0;
        if(tds[1]) sectionSet.add(tds[1].textContent.trim());
      });
      uniqueSections = sectionSet.size;
    }
    return { totalRecords, totalWet, totalDry, uniqueSections };
  }

  function getTableDataForPDF(maxRows=100){
    // Collect headers and rows from DOM
    const heads = $$('#dataTable thead th[data-column]').map(th=>th.textContent.trim());
    const rows = $$('#dataTableBody tr').slice(0, maxRows).map(tr=>{
      return Array.from(tr.querySelectorAll('td')).slice(0, heads.length).map(td=>td.textContent.trim());
    });
    return { heads, rows };
  }

  function getCanvasDataURL(id){
    const c = document.getElementById(id);
    if(!c || !c.toDataURL) return null;
    try{ return c.toDataURL('image/png', 1.0); }catch(e){ return null; }
  }

  async function generatePDF(opts){
    await ensureLibs();
    const jsPDF = window.jspdf.jsPDF;
    const doc = new jsPDF({ unit:'pt', format:'a4' });
    const margin = 36;
    const line = (y)=>{ doc.setDrawColor(200); doc.line(margin, y, doc.internal.pageSize.getWidth()-margin, y); };

    const lang = opts.lang || 'ru';
    const T = I18N[lang] || I18N.ru;
    const now = new Date();
    const periodTitle = opts.periodTitle || '';

    // Title
    doc.setFontSize(18);
    doc.text(T.report_title, margin, 48);
    doc.setFontSize(11);
    doc.setTextColor(120);
    doc.text(`${T.generated}: ${now.toLocaleString()}  ${periodTitle?`• ${T.period}: ${periodTitle}`:''}`, margin, 64);
    doc.setTextColor(0);
    line(72);

    let y = 90;

    if(opts.includeSummary){
      const s = getSummaryFromDOM();
      doc.setFontSize(13);
      doc.text(T.summary, margin, y); y+=10;
      doc.setFontSize(11);
      const rows = [
        [T.total_records, String(s.totalRecords)],
        [T.total_wet, String(s.totalWet)],
        [T.total_dry, String(s.totalDry)],
        [T.sections, String(s.uniqueSections)]
      ];
      doc.autoTable({
        startY: y+4, head:[['', '']], body: rows, margin:{ left: margin, right: margin }, theme:'plain',
        headStyles:{ fillColor:[245,245,245]}, styles:{ fontSize:11, cellPadding:3 }
      });
      y = doc.lastAutoTable.finalY + 8;
      line(y); y += 16;
    }

    if(opts.includeCharts){
      doc.setFontSize(13); doc.text(T.charts, margin, y); y+=12;

      const chartIds = [];
      if(opts.chartColor) chartIds.push({id:'colorChart', title:T.by_color});
      if(opts.chartSection) chartIds.push({id:'sectionChart', title:T.by_section});
      if(opts.chartContainer) chartIds.push({id:'containerChart', title:T.by_container});

      for(const ch of chartIds){
        const dataUrl = getCanvasDataURL(ch.id);
        if(!dataUrl) continue;
        doc.setFontSize(11); doc.text(ch.title, margin, y);
        const pageW = doc.internal.pageSize.getWidth();
        const imgW = pageW - margin*2;
        const imgH = imgW * 0.56; // approximate
        y+=8;
        if(y+imgH> doc.internal.pageSize.getHeight()-margin){
          doc.addPage(); y = margin;
        }
        doc.addImage(dataUrl, 'PNG', margin, y, imgW, imgH);
        y += imgH + 12;
      }
      line(y); y+=16;
    }

    if(opts.includeTable){
      const { heads, rows } = getTableDataForPDF(opts.maxTableRows || 100);
      doc.setFontSize(13); doc.text(T.table, margin, y); y+=8;
      doc.autoTable({
        startY: y+4, head:[heads], body: rows, margin:{ left: margin, right: margin },
        styles:{ fontSize:10, cellPadding:3 }, headStyles:{ fillColor:[240,240,240] }
      });
      y = doc.lastAutoTable.finalY + 8;
    }

    if(opts.includeTasks){
      const tasks = Array.isArray(window.tasks) ? window.tasks : [];
      const headers = ['#','Title','Due','Done'];
      const rows = tasks.map((t,i)=>{
        const title = t.title || t.name || t.taskTitle || '';
        const due = t.dueDate || t.deadline || '';
        const done = t.completed || t.isDone || (t.status==='completed') || false;
        return [String(i+1), String(title), String(due), done?'✓':''];
      });
      doc.addPage();
      doc.setFontSize(13); doc.text(T.tasks, margin, margin);
      doc.autoTable({
        startY: margin+8, head:[headers], body: rows, margin:{ left: margin, right: margin },
        styles:{ fontSize:10, cellPadding:3 }, headStyles:{ fillColor:[240,240,240] }
      });
    }

    // Footer with page number
    const pageCount = doc.getNumberOfPages();
    for(let i=1;i<=pageCount;i++){
      doc.setPage(i);
      doc.setFontSize(9);
      doc.setTextColor(120);
      const Tpage = T.page || 'Page';
      doc.text(`${Tpage} ${i}/${pageCount}`, doc.internal.pageSize.getWidth()-margin-40, doc.internal.pageSize.getHeight()-margin/2, { align:'right' });
      doc.setTextColor(0);
    }
    return doc;
  }

  // ---------- Archive (close & reset) ----------
  function formatDateFile(ts){
    const d = new Date(ts);
    const pad = n=>String(n).padStart(2,'0');
    return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}_${pad(d.getHours())}-${pad(d.getMinutes())}`;
  }

  async function closeCurrentPeriodAndArchive(periodTitle){
    const state = getStateSnapshotFromGlobals();
    const arch = loadArchives();
    const entry = {
      id: crypto && crypto.randomUUID ? crypto.randomUUID() : ('arch_'+Date.now()),
      title: periodTitle || ('Период '+formatDateFile(Date.now())),
      createdAt: Date.now(),
      state,
    };
    arch.unshift(entry);
    saveArchives(arch);
    // Reset current working set
    if(Array.isArray(window.productionData)) window.productionData = [];
    if(Array.isArray(window.tasks)) window.tasks = [];
    if(Array.isArray(window.changeHistory)) window.changeHistory = [];
    applyStateToGlobals({ productionData:[], tasks:[], changeHistory:[] });
    saveState({ productionData:[], tasks:[], changeHistory:[] });
    toast('Период сохранён в архив и данные обнулены.','success');
  }

  function renderArchivesList(container){
    const arch = loadArchives();
    container.innerHTML = '';
    if(!arch.length){
      container.innerHTML = `<div class="enh-muted">Архив пуст.</div>`;
      return;
    }
    const ul = document.createElement('ul'); ul.className='enh-ul';
    arch.forEach((a, idx)=>{
      const li = document.createElement('li');
      const dt = new Date(a.createdAt).toLocaleString();
      const title = a.title || ('Период '+(idx+1));
      li.innerHTML = `
        <div class="enh-flex" style="justify-content:space-between;">
          <div>
            <strong>${title}</strong>
            <span class="enh-small enh-muted"> · ${dt}</span>
          </div>
          <div class="enh-flex">
            <button class="btn btn--sm btn--outline" data-act="export" data-id="${a.id}">Экспорт PDF</button>
            <button class="btn btn--sm btn--secondary" data-act="load" data-id="${a.id}">Загрузить</button>
            <button class="btn btn--sm btn--outline" data-act="delete" data-id="${a.id}">Удалить</button>
          </div>
        </div>
      `;
      ul.appendChild(li);
    });
    container.appendChild(ul);

    container.addEventListener('click', async (e)=>{
      const btn = e.target.closest('button[data-act]');
      if(!btn) return;
      const id = btn.getAttribute('data-id');
      const act = btn.getAttribute('data-act');
      let arch = loadArchives();
      const idx = arch.findIndex(x=>x.id===id);
      if(idx<0) return;
      if(act==='export'){
        const lang = loadSettings().reportLang || 'ru';
        applyStateToGlobals(arch[idx].state); // temporarily apply for charts/DOM
        await sleep(100); // let DOM render
        const pdf = await generatePDF({ 
          lang, includeSummary:true, includeCharts:true, chartColor:true, chartSection:true, chartContainer:true, 
          includeTable:true, maxTableRows:150, includeTasks:true, periodTitle: arch[idx].title
        });
        pdf.save(`report_${formatDateFile(arch[idx].createdAt)}.pdf`);
        toast('PDF экспортирован.','success');
      } else if(act==='load'){
        applyStateToGlobals(arch[idx].state);
        saveState(arch[idx].state);
        toast('Архив загружен как текущий.','success');
      } else if(act==='delete'){
        if(confirm('Удалить архив? Это действие необратимо.')){
          arch.splice(idx,1); saveArchives(arch); renderArchivesList(container);
          toast('Архив удалён.','warn');
        }
      }
    }, { once:false });
  }

  // ---------- Settings Card (UI) ----------
  function buildSettingsCard(){
    const grid = $('#settings .settings-grid');
    if(!grid) return;
    const card = document.createElement('div');
    card.className = 'settings-card card enh-card';
    card.innerHTML = `
      <h3>Отчёты и архив</h3>
      <div class="enh-grid">
        <div class="enh-flex">
          <label for="reportLang">Язык отчёта:</label>
          <select id="reportLang" class="form-control enh-input">
            <option value="ru">Русский</option>
            <option value="pl">Polski</option>
          </select>
          <span class="enh-small enh-muted">Актуально для заголовков/подписей в PDF</span>
        </div>

        <div class="enh-grid enh-grid-2">
          <div>
            <strong>Содержимое отчёта</strong>
            <div class="enh-ul" style="list-style:none;padding-left:0">
              <label><input type="checkbox" id="repSummary" checked> Сводка</label><br>
              <label><input type="checkbox" id="repCharts" checked> Графики</label><br>
              <div class="enh-ul enh-small enh-muted" style="list-style:none;padding-left:14px;margin-top:6px">
                <label><input type="checkbox" id="repChartColor" checked> По цветам</label><br>
                <label><input type="checkbox" id="repChartSection" checked> По секциям</label><br>
                <label><input type="checkbox" id="repChartContainer" checked> По контейнерам</label>
              </div>
              <label><input type="checkbox" id="repTable" checked> Таблица данных (до 150 строк)</label><br>
              <label><input type="checkbox" id="repTasks" checked> Задачи</label>
            </div>
          </div>
          <div>
            <strong>Действия</strong>
            <div class="enh-flex" style="margin-top:6px">
              <button id="buildReportBtn" class="btn btn--primary">Сформировать PDF</button>
              <button id="closePeriodBtn" class="btn btn--outline">Закрыть период и обнулить</button>
            </div>
            <div class="enh-small enh-muted" style="margin-top:8px">PDF удобно пересылать в Signal/мессенджеры.</div>
          </div>
        </div>

        <div class="enh-hr"></div>
        <div>
          <strong>Архив периодов</strong>
          <div id="archivesList" class="enh-grid" style="margin-top:8px"></div>
        </div>
      </div>
    `;
    grid.appendChild(card);

    // Init settings
    const setts = loadSettings();
    $('#reportLang').value = setts.reportLang || 'ru';
    $('#reportLang').addEventListener('change', (e)=>{
      const s = loadSettings(); s.reportLang = e.target.value; saveSettings(s);
      toast('Язык отчёта сохранён.');
    });

    // Sync dependent checkboxes
    const repCharts = $('#repCharts');
    const subChartBoxes = ['repChartColor','repChartSection','repChartContainer'].map(id=>document.getElementById(id));
    repCharts.addEventListener('change', ()=>{
      subChartBoxes.forEach(cb=>{ cb.disabled = !repCharts.checked; });
    });
    subChartBoxes.forEach(cb=>cb.disabled = !repCharts.checked);

    // Actions
    $('#buildReportBtn').addEventListener('click', async ()=>{
      const lang = $('#reportLang').value;
      const pdf = await generatePDF({
        lang,
        includeSummary: $('#repSummary').checked,
        includeCharts: $('#repCharts').checked,
        chartColor: $('#repChartColor').checked,
        chartSection: $('#repChartSection').checked,
        chartContainer: $('#repChartContainer').checked,
        includeTable: $('#repTable').checked, maxTableRows:150,
        includeTasks: $('#repTasks').checked,
        periodTitle: ''
      });
      const fn = `report_${new Date().toISOString().slice(0,19).replace(/[:T]/g,'-')}.pdf`;
      pdf.save(fn);
      toast('PDF сформирован.','success');
    });

    $('#closePeriodBtn').addEventListener('click', async ()=>{
      const title = prompt('Название периода (необязательно):', '');
      if(confirm('Сохранить текущие данные в архив и обнулить рабочий набор?')){
        await closeCurrentPeriodAndArchive(title||'');
        renderArchivesList($('#archivesList'));
      }
    });

    // Initial render
    renderArchivesList($('#archivesList'));
  }

  // ---------- Task notifications (in-tab) ----------
  let notifPermissionRequested = false;
  async function maybeRequestNotifPermission(){
    try{
      if('Notification' in window && Notification.permission==='default' && !notifPermissionRequested){
        notifPermissionRequested = true;
        await Notification.requestPermission();
      }
    }catch(e){}
  }

  const notifiedTaskKeys = new Set();
  function normalizeDue(due){
    if(!due) return null;
    // Accept ISO, "YYYY-MM-DD HH:mm", or "YYYY-MM-DD"
    const d = new Date(due);
    if(!isNaN(d.getTime())) return d;
    // try manual parse
    const m = String(due).match(/(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}))?/);
    if(m){
      const [_,y,mo,da,h='00',mi='00'] = m;
      return new Date(+y, +mo-1, +da, +h, +mi);
    }
    return null;
  }
  function taskKey(t){
    const title = t.title || t.name || t.taskTitle || '';
    const due = t.dueDate || t.deadline || '';
    return title+'|'+due;
  }
  function showTaskNotification(t){
    const title = t.title || t.name || 'Задача';
    const due = t.dueDate || t.deadline || '';
    const msg = due ? `${title} · срок: ${due}` : title;
    if('Notification' in window && Notification.permission==='granted'){
      new Notification('Напоминание', { body: msg });
    } else {
      toast(`🔔 ${msg}`,'warn', 4500);
    }
  }
  function pollDueTasks(){
    const tasks = Array.isArray(window.tasks) ? window.tasks : [];
    const now = Date.now();
    for(const t of tasks){
      const done = t.completed || t.isDone || (t.status==='completed');
      if(done) continue;
      const due = normalizeDue(t.dueDate || t.deadline);
      if(!due) continue;
      const millisLeft = due.getTime() - now;
      // notify if due within next 1 minute or already overdue within last 5 minutes
      if(millisLeft <= 60*1000 && millisLeft >= -5*60*1000){
        const key = taskKey(t);
        if(!notifiedTaskKeys.has(key)){
          notifiedTaskKeys.add(key);
          showTaskNotification(t);
        }
      }
    }
  }

  // ---------- Auto-save loop ----------
  function startAutoSave(){
    // initial restore (once)
    const saved = loadState();
    if(saved && (Array.isArray(saved.productionData) || Array.isArray(saved.tasks))){
      applyStateToGlobals(saved);
      toast('Восстановлены сохранённые данные.');
    }
    // periodic save
    setInterval(()=>{
      const snap = getStateSnapshotFromGlobals();
      saveState(snap);
    }, 10_000);
    window.addEventListener('beforeunload', ()=>{
      saveState(getStateSnapshotFromGlobals());
    });
  }

  // ---------- Sidebar "Архив" (optional minimal) ----------
  function maybeAddArchiveMenu(){
    const sidebar = $('.sidebar-menu');
    if(!sidebar) return;
    if(sidebar.querySelector('[data-section="archives"]')) return;
    const li = document.createElement('li');
    li.innerHTML = `<a href="#" class="menu-item" data-section="archives">Архив</a>`;
    sidebar.appendChild(li);

    // Create section
    const main = $('.main-content');
    if(main && !$('#archives')){
      const sec = document.createElement('section');
      sec.id = 'archives';
      sec.className = 'content-section';
      sec.innerHTML = `
        <div class="section-header">
          <h1>Архив периодов</h1>
        </div>
        <div class="container">
          <div id="archivesStandalone"></div>
        </div>
      `;
      main.appendChild(sec);
      // Basic navigation hook (mirror existing handler logic)
      sidebar.addEventListener('click', (e)=>{
        const a = e.target.closest('a.menu-item');
        if(!a) return;
        const secId = a.getAttribute('data-section');
        if(!secId) return;
        $$('.content-section').forEach(s=>s.classList.remove('active'));
        const target = document.getElementById(secId);
        if(target){ target.classList.add('active'); }
        $$('.menu-item', sidebar).forEach(mi=>mi.classList.remove('active'));
        a.classList.add('active');
      }, { once:true });
    }
    // Render simple list
    const holder = $('#archivesStandalone');
    if(holder) renderArchivesList(holder);
  }

  // ---------- Init ----------
  function initEnhancements(){
    startAutoSave();
    buildSettingsCard();
    maybeAddArchiveMenu();
    maybeRequestNotifPermission();
    setInterval(pollDueTasks, 60_000);
  }

  if(document.readyState === 'loading'){
    document.addEventListener('DOMContentLoaded', initEnhancements);
  } else {
    initEnhancements();
  }
})();
