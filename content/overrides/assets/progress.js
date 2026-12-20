// 學習進度：只存在這台電腦的瀏覽器（localStorage），不會上傳到任何地方。
(function () {
  const KEY = "owasp-zh-read";
  const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };
  const save = (v) => localStorage.setItem(KEY, JSON.stringify(v));
  const sheetOf = (href) => { const m = href && href.match(/([^\/]+_Cheat_Sheet)\.html/); return m ? m[1] + ".md" : null; };

  function init() {
    const read = load();

    // 1. 文件頁：已讀按鈕
    const meta = document.querySelector(".sheet-meta[data-sheet]");
    if (meta && !meta.querySelector(".read-toggle")) {
      const id = meta.dataset.sheet;
      const btn = document.createElement("button");
      const paint = () => {
        btn.className = "read-toggle" + (read[id] ? " done" : "");
        btn.textContent = read[id] ? "✅ 已讀完" : "☐ 標記為已讀";
      };
      btn.onclick = () => { if (read[id]) delete read[id]; else read[id] = Date.now(); save(read); paint(); };
      paint();
      meta.appendChild(btn);
    }

    // 2. 列表與側欄：已讀的加上 ✅
    document.querySelectorAll("a[href]").forEach((a) => {
      const id = sheetOf(a.getAttribute("href"));
      if (id) a.classList.toggle("is-read", !!read[id]);
    });

    // 3. 檢查清單勾選狀態記住
    const page = location.pathname;
    document.querySelectorAll(".task-list-control input[type=checkbox]").forEach((cb, i) => {
      const k = "owasp-zh-task:" + page + ":" + i;
      cb.disabled = false;
      cb.checked = localStorage.getItem(k) === "1";
      cb.onchange = () => localStorage.setItem(k, cb.checked ? "1" : "0");
    });

    // 4. 全部清單篩選
    const filter = document.getElementById("sheet-filter");
    if (filter) {
      filter.oninput = () => {
        const q = filter.value.trim().toLowerCase();
        document.querySelectorAll(".md-typeset table tbody tr").forEach((tr) => {
          tr.style.display = !q || tr.textContent.toLowerCase().includes(q) ? "" : "none";
        });
      };
    }

    // 5. 首頁進度條
    const box = document.getElementById("progress-box");
    if (box) {
      const total = Number(box.dataset.total || 0);
      const n = Object.keys(read).length;
      const pct = total ? Math.round((n / total) * 100) : 0;
      box.innerHTML = `📈 你的學習進度：已讀 <b>${n}</b> / ${total} 份（${pct}%）` +
        `<div class="progress-bar"><div style="width:${pct}%"></div></div>`;
    }
  }

  if (window.document$) window.document$.subscribe(init);
  else document.addEventListener("DOMContentLoaded", init);
})();
