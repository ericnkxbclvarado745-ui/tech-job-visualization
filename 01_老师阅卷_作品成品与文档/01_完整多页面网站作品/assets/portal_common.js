/* 全局多页面共享引擎：导航渲染、移动端折叠菜单、演播快捷键、跨页暗/亮主题、数字动效与 CSV 导出 */

(function () {
  const saved = localStorage.getItem('techjob_portal_theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
})();

window.PortalCommon = {
  PAGES: [
    { id: 'index', href: './index.html', label: '项目首页', key: '1' },
    { id: 'dashboard', href: './dashboard.html', label: '交互 BI 大屏', key: '2' },
    { id: 'cities', href: './cities.html', label: '18城与赛道榜', key: '3' },
    { id: 'career', href: './career.html', label: '大专求职模拟器', key: '4' },
    { id: 'gallery', href: './gallery.html', label: '300DPI 图集展厅', key: '5' },
    { id: 'methodology', href: './methodology.html', label: '清洗审计与方法论', key: '6' },
  ],

  getTheme() {
    return document.documentElement.getAttribute('data-theme') || 'dark';
  },

  themeTokens() {
    if (this.getTheme() === 'dark') {
      return {
        title: '#F8FAFC', sub: '#94A3B8', axis: '#94A3B8', axisLabel: '#CBD5E1',
        axisLine: '#334155', splitLine: 'rgba(148,163,184,0.12)',
        tooltipBg: 'rgba(15, 23, 42, 0.96)', tooltipBorder: 'rgba(59,130,246,0.42)', tooltipText: '#F8FAFC',
        mapArea: '#121C32', mapBorder: '#28395C', mapRange: ['#1E3A5F', '#0284C7', '#38BDF8', '#2DD4BF'],
        sunBorder: '#0B1221',
        wcColors: ['#60A5FA', '#2DD4BF', '#A78BFA', '#FBBF24', '#38BDF8', '#34D399', '#FB7185', '#E2E8F0'],
        heatRange: ['#111C33', '#1D4ED8', '#0EA5E9', '#14B8A6', '#F59E0B'],
        corrRange: ['#1E3A8A', '#1E293B', '#0D9488', '#38BDF8', '#F59E0B'],
      };
    }
    return {
      title: '#0F172A', sub: '#64748B', axis: '#64748B', axisLabel: '#334155',
      axisLine: '#CBD5E1', splitLine: 'rgba(15,23,42,0.08)',
      tooltipBg: 'rgba(255, 255, 255, 0.97)', tooltipBorder: '#CBD5E1', tooltipText: '#0F172A',
      mapArea: '#E2E8F0', mapBorder: '#FFFFFF', mapRange: ['#DBEAFE', '#60A5FA', '#2563EB', '#1E3A8A'],
      sunBorder: '#FFFFFF',
      wcColors: ['#1D4ED8', '#0D9488', '#7C3AED', '#D97706', '#0284C7', '#059669', '#E11D48', '#334155'],
      heatRange: ['#EFF6FF', '#93C5FD', '#3B82F6', '#0D9488', '#D97706'],
      corrRange: ['#DBEAFE', '#F8FAFC', '#99F6E4', '#38BDF8', '#2563EB'],
    };
  },

  toggleTheme(onThemeChange) {
    const next = this.getTheme() === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('techjob_portal_theme', next);
    const meta = document.getElementById('metaTheme');
    if (meta) meta.setAttribute('content', next === 'dark' ? '#070B14' : '#F1F5F9');
    const lbl = document.getElementById('globalThemeLabel');
    if (lbl) lbl.textContent = next === 'dark' ? '☀ 投影亮色' : '☾ 暗夜曜石';
    if (typeof onThemeChange === 'function') onThemeChange(next);
  },

  toggleFullscreen() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen && document.documentElement.requestFullscreen().catch(() => {});
    } else {
      document.exitFullscreen && document.exitFullscreen().catch(() => {});
    }
  },

  animateCountUps() {
    const els = document.querySelectorAll('[data-countup]');
    if (!els.length) return;
    els.forEach((el) => {
      const target = parseFloat(el.getAttribute('data-countup'));
      const decimals = parseInt(el.getAttribute('data-decimals') || '0', 10);
      const prefix = el.getAttribute('data-prefix') || '';
      const suffix = el.getAttribute('data-suffix') || '';
      const useComma = el.getAttribute('data-comma') === '1';
      if (Number.isNaN(target)) return;
      const start = performance.now();
      const dur = 680;
      const tick = (now) => {
        const p = Math.min(1, (now - start) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        const val = target * eased;
        const formatted = useComma
          ? Math.round(val).toLocaleString('en-US')
          : val.toFixed(decimals);
        el.textContent = `${prefix}${formatted}${suffix}`;
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  },

  mountChrome(activePageId, onThemeChange) {
    const navEl = document.getElementById('siteNav');
    const footerEl = document.getElementById('siteFooter');
    const linksHtml = this.PAGES.map(
      (p) => `<a class="nav-link ${p.id === activePageId ? 'active' : ''}" href="${p.href}" title="快捷键 ${p.key}">${p.label}</a>`
    ).join('');

    if (navEl) {
      navEl.className = 'site-nav';
      navEl.innerHTML = `
        <div class="site-nav-inner">
          <a class="nav-brand" href="./index.html">
            <div class="nav-logo" aria-hidden="true">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                <rect x="3" y="12" width="4.5" height="9" rx="1.5" fill="#3B82F6"/>
                <rect x="9.75" y="7" width="4.5" height="14" rx="1.5" fill="#38BDF8"/>
                <rect x="16.5" y="3" width="4.5" height="18" rx="1.5" fill="#14B8A6"/>
              </svg>
            </div>
            <div>
              <div class="nav-brand-title">AI 与软件技术岗位洞察平台</div>
              <div class="nav-brand-sub">CC010067 数据可视化 · 2025软件技术1-3班</div>
            </div>
          </a>
          <nav class="nav-links" id="mobileNavLinks" aria-label="主站多页导航">${linksHtml}</nav>
          <div class="nav-right">
            <button class="nav-btn" id="globalFsBtn" title="切换全屏答辩演播模式 (快捷键 F)">
              <span>⛶</span><span class="btn-txt-hide-sm">全屏演播</span>
            </button>
            <button class="nav-btn" id="globalThemeBtn" title="切换暗夜曜石 / 投影亮色双主题 (快捷键 T)">
              <span id="globalThemeLabel">${this.getTheme() === 'dark' ? '☀ 投影亮色' : '☾ 暗夜曜石'}</span>
            </button>
            <button class="nav-hamburger" id="mobileMenuBtn" aria-label="展开页面导航">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
            </button>
          </div>
        </div>
      `;

      document.getElementById('globalThemeBtn').addEventListener('click', () => this.toggleTheme(onThemeChange));
      document.getElementById('globalFsBtn').addEventListener('click', () => this.toggleFullscreen());
      document.getElementById('mobileMenuBtn').addEventListener('click', () => {
        document.getElementById('mobileNavLinks').classList.toggle('mobile-open');
      });
    }

    if (footerEl) {
      footerEl.className = 'site-footer';
      footerEl.innerHTML = `
        <div class="site-footer-inner">
          <div>天府新区通用航空职业学院 · 2025软件技术1-3班 · 林天磊（253020043）·《数据可视化（CC010067）》期末作品（n=5,927 · 7 大类型 11 交互图）｜答辩快捷键：<kbd>1</kbd>–<kbd>6</kbd> 切页 · <kbd>T</kbd> 换肤 · <kbd>F</kbd> 全屏</div>
          <div class="footer-links">
            ${this.PAGES.map((p) => `<a href="${p.href}">${p.label}</a>`).join('')}
          </div>
        </div>
      `;
    }

    // 绑定答辩键盘快捷键（输入框聚焦时自动忽略）
    // 隐藏快捷键：按 H 切换当前页完整口语提词卡（页面上零可见按钮，Esc 或再按 H 秒关）
    const CUE_MAP = {
      index: {
        title: '第 1 页 · 项目首页（约 45 秒 · 直接照着念）',
        say: [
          '「方老师好，各位同学好，我是 2025 软件技术班的林天磊，学号 253020043。我这次期末做的是《中国互联网与 AI 软件技术岗位招聘薪资及技能图谱分析平台》。」',
          '「选这个题目挺实在的：我们学软件技术的，平时刷手机经常看到很多焦虑，比如“不去北上深就没发展”“大专不好找工作”“简历技能写得越多越好”。我就想用真实数据验证一下，到底是不是这样。」',
          '「所以我整理了 2024 到 2026 年全国 18 个主要科技城市的 6,398 条招聘数据，清洗完保留 5,927 条干净数据。大家可以看屏幕中间这 6 个核心指标：全国软件岗中位月薪 17K，AI 相关岗位已经涨到 40.5%，对大专开放的岗位超过三分之一，咱们本地成都扣掉生活费每个月还能攒下 10.3K，甚至比广州还高一点。」',
        ],
        act: '👉 鼠标动作：说话时顺手指一下中间 6 个数字卡片即可。说完按键盘【2】键进入第 2 页「交互 BI 大屏」。',
      },
      dashboard: {
        title: '第 2 页 · 交互 BI 大屏（约 60 秒 · 边点边念）',
        say: [
          '「接下来看核心的交互 BI 数据大屏。我在这里一共做了 11 张交互图表，把考核要求的地图、时间趋势、对比、分布、热力图、层级旭日图和技能词云这 7 种类型全部覆盖了。」',
          '「而且这些图不是死的，全都可以联动筛选。比如我现在点一下地图里的【四川】（或点上方【成都/新一线】预设按钮），大家看——上面这排 KPI 数字、旁边的月度趋势和岗位薪资排行都会跟着实时刷新，马上就能看到成都本地的数据。」',
          '「另外我点一下上面第 4 个标签【相关性与热力矩阵】，这里有个特别反常识的发现：大家看左边这张相关性热力图，工作经验跟薪资的相关系数是 0.54，影响最大；而“岗位要求写的技能数量”跟薪资的相关性只有 0.03，几乎没关系！这说明简历上堆十几个名词没用，把一两项核心技能学深才真正涨薪。」',
        ],
        act: '👉 鼠标动作：① 点地图「四川」或点预设看数字联动；② 切到第 4 个 Tab「相关性与热力矩阵」指一下 0.54 和 0.03。说完按键盘【3】键。',
      },
      cities: {
        title: '第 3 页 · 18 城与赛道榜（约 35 秒 · 边点边念）',
        say: [
          '「很多同学纠结毕业去不去北上深，所以我专门做了这个 18 城对比页，内置了一个双城 6 维雷达 PK 器。」',
          '「默认对比的就是咱们本地的【成都】和一线城市【广州】。大家看雷达图：虽然广州名义月薪稍微高一点，但房租和生活成本也贵；扣掉日常开销之后，成都每个月净留存 10.3K，反而超过广州的 10.15K，薪资生活成本比高达 3.45 倍。所以对软件技术同学来说，留成都发展性价比非常高。」',
          '「这个下拉框还可以随时切换北京、上海、杭州、武汉任意两个城市实时对比。」',
        ],
        act: '👉 鼠标动作：指一下雷达图里蓝绿两条线，可顺手点一下右侧下拉框换成「北京」展示动态切换。说完按键盘【4】键。',
      },
      career: {
        title: '第 4 页 · 大专求职模拟器（约 45 秒 · 现场演示涨薪）',
        say: [
          '「为了解决咱们软件技术专业同学“不知道学什么最值钱”这个真实问题，我做了一个个人求职薪资预估模拟器。它不是拍脑袋算的，而是直接拿 5,927 条真实清洗数据，按你选的城市、学历和经验算出基准薪资，再叠加不同技能在真实市场里的涨薪幅度。」',
          '「我现在现场试一下：选【大专】、【应届/1年以内】、【成都】，可以看到基础预估月薪大概在 11.8K 左右。如果我顺手勾选下面两个高溢价技能，比如【RAG】或者【LangChain/Agent】——大家看右边，预估月薪立刻往上跳，一下子涨了好几千！」',
          '「往下滑我还整理了 4 条最适合大专同学突围的路线：测试开发、DevOps、Python 全栈和 AI 应用工程，每条路线都写好了学习步骤。」',
        ],
        act: '👉 鼠标动作：先指一下右侧默认预估月薪，再现场点选「RAG」「LangChain/Agent」标签，让老师亲眼看数字跳涨！说完按键盘【5】或【6】键。',
      },
      gallery: {
        title: '第 5 页 · 300DPI 图集展厅（约 15 秒 · 快速带过）',
        say: [
          '「这一页是高清图集展厅，放了我用 Python Matplotlib 导出的 6 张 300DPI 出版级高清统计图，和 10 张系统实机运行截图。点任意一张图都能全屏放大，这些高清图也全部排版放进了提交的 Word 报告和答辩 PPT 里。」',
        ],
        act: '👉 鼠标动作：随便点开 1 张图放大看 2 秒再点关闭，马上按键盘【6】键进入最后一页。',
      },
      methodology: {
        title: '第 6 页 · 清洗审计与 Git 迭代（约 35 秒 · 收尾前奏）',
        say: [
          '「最后一页展示的是整个项目的严谨过程：上面这个 5 步清洗漏斗能清楚看到数据怎么从原始的 6,398 条一步步去重、统一“15-25K·14薪”和“面议”这些杂乱格式、剔掉异常值，最后得到 5,927 条零缺失的干净数据。」',
          '「我滚到页面最下面——这里直接记录了我整个开发过程中提交的 Git 版本迭代记录，从最开始建工程、写清洗、画图、做双引擎看板到上线部署，每一步都有规范记录，完整源码也已经公开上传到了 GitHub。」',
        ],
        act: '👉 鼠标动作：滚到页面最底部展示 Git 迭代记录。说完按 Alt+Tab 切回 PPT 第 12 页亮二维码收尾！',
      },
    };

    const toggleCueCard = (forceHide = false) => {
      let box = document.getElementById('__secretCueCard');
      if (forceHide || box) {
        if (box) box.remove();
        return;
      }
      const cfg = CUE_MAP[activePageId] || CUE_MAP.index;
      box = document.createElement('div');
      box.id = '__secretCueCard';
      box.style.cssText = [
        'position:fixed;left:14px;bottom:14px;z-index:99999;width:min(460px, calc(100vw - 28px));max-height:72vh;overflow-y:auto;',
        'background:rgba(15,23,42,0.93);color:#F1F5F9;border:1px solid rgba(56,189,248,0.45);',
        'border-radius:12px;padding:13px 15px;font-size:13.5px;line-height:1.7;',
        'backdrop-filter:blur(10px);box-shadow:0 12px 32px rgba(0,0,0,0.45);pointer-events:auto;',
      ].join('');
      box.innerHTML =
        `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;padding-bottom:6px;border-bottom:1px solid rgba(148,163,184,0.2);color:#38BDF8;font-weight:700;font-size:12.5px;">`
        + `<span>${cfg.title}</span><span style="opacity:.8;cursor:pointer;font-weight:400" id="__closeCue">按 H / Esc 隐藏</span></div>`
        + cfg.say.map((t) => `<p style="margin:0 0 8px 0;">${t}</p>`).join('')
        + `<div style="margin-top:6px;padding:7px 10px;border-radius:8px;background:rgba(45,212,191,0.12);color:#5EEAD4;font-size:12.5px;font-weight:600;">${cfg.act}</div>`;
      document.body.appendChild(box);
      const btn = document.getElementById('__closeCue');
      if (btn) btn.onclick = () => toggleCueCard(true);
    };

    document.addEventListener('keydown', (e) => {
      const tag = (e.target && e.target.tagName) || '';
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(tag) || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key >= '1' && e.key <= '6') {
        const target = this.PAGES[Number(e.key) - 1];
        if (target && target.id !== activePageId) window.location.href = target.href;
      } else if (e.key === 't' || e.key === 'T') {
        this.toggleTheme(onThemeChange);
      } else if (e.key === 'f' || e.key === 'F') {
        this.toggleFullscreen();
      } else if (e.key === 'h' || e.key === 'H') {
        toggleCueCard(false);
      } else if (e.key === 'Escape') {
        toggleCueCard(true);
      }
    });

    this.animateCountUps();
  },

  median(arr) {
    if (!arr.length) return 0;
    const s = [...arr].sort((a, b) => a - b);
    const mid = Math.floor(s.length / 2);
    return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
  },

  mean(arr) {
    return arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0;
  },

  quantile(sorted, q) {
    if (!sorted.length) return 0;
    const pos = (sorted.length - 1) * q;
    const base = Math.floor(pos);
    const rest = pos - base;
    return sorted[base + 1] !== undefined
      ? sorted[base] + rest * (sorted[base + 1] - sorted[base])
      : sorted[base];
  },

  exportCSV(rows, filename) {
    const headers = ['岗位ID','发布月份','技术大类','赛道方向','城市','城市能级','月薪中位(K)','估算年包(万)','月生活成本(K)','月净留存(K)','薪资成本比','经验要求','学历要求','企业规模','核心技能栈'];
    const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const lines = [headers.join(',')].concat(rows.map((r) =>
      [r.id, r.ym, r.rg, r.rc, r.ct, r.tr, r.sm, r.an, r.lc, r.nt, r.cr, r.ex, r.ed, r.cs, r.sk].map(esc).join(',')
    ));
    const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename || `软件技术岗位数据_${rows.length}条.csv`;
    a.click();
    URL.revokeObjectURL(a.href);
  },
};
