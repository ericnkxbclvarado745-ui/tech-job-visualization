/* 全局多页面共享引擎：导航渲染、跨页暗/亮主题持久化、统计工具与 CSV 导出 */

(function () {
  const saved = localStorage.getItem('techjob_portal_theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
})();

window.PortalCommon = {
  PAGES: [
    { id: 'index', href: './index.html', label: '项目首页' },
    { id: 'dashboard', href: './dashboard.html', label: '交互 BI 大屏' },
    { id: 'cities', href: './cities.html', label: '18城与赛道榜' },
    { id: 'career', href: './career.html', label: '大专求职模拟器' },
    { id: 'gallery', href: './gallery.html', label: '300DPI 图集展厅' },
    { id: 'methodology', href: './methodology.html', label: '清洗审计与方法论' },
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
      };
    }
    return {
      title: '#0F172A', sub: '#64748B', axis: '#64748B', axisLabel: '#334155',
      axisLine: '#CBD5E1', splitLine: 'rgba(15,23,42,0.08)',
      tooltipBg: 'rgba(255, 255, 255, 0.97)', tooltipBorder: '#CBD5E1', tooltipText: '#0F172A',
      mapArea: '#E2E8F0', mapBorder: '#FFFFFF', mapRange: ['#DBEAFE', '#60A5FA', '#2563EB', '#1E3A8A'],
      sunBorder: '#FFFFFF',
      wcColors: ['#1D4ED8', '#0D9488', '#7C3AED', '#D97706', '#0284C7', '#059669', '#E11D48', '#334155'],
    };
  },

  mountChrome(activePageId, onThemeChange) {
    const navEl = document.getElementById('siteNav');
    const footerEl = document.getElementById('siteFooter');
    const linksHtml = this.PAGES.map(
      (p) => `<a class="nav-link ${p.id === activePageId ? 'active' : ''}" href="${p.href}">${p.label}</a>`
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
          <nav class="nav-links" aria-label="主站多页导航">${linksHtml}</nav>
          <div class="nav-right">
            <button class="nav-btn" id="globalThemeBtn" title="切换暗夜曜石 / 投影亮色双主题">
              <span id="globalThemeLabel">${this.getTheme() === 'dark' ? '☀ 投影亮色' : '☾ 暗夜曜石'}</span>
            </button>
          </div>
        </div>
      `;

      document.getElementById('globalThemeBtn').addEventListener('click', () => {
        const next = this.getTheme() === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        localStorage.setItem('techjob_portal_theme', next);
        const meta = document.getElementById('metaTheme');
        if (meta) meta.setAttribute('content', next === 'dark' ? '#070B14' : '#F1F5F9');
        document.getElementById('globalThemeLabel').textContent = next === 'dark' ? '☀ 投影亮色' : '☾ 暗夜曜石';
        if (typeof onThemeChange === 'function') onThemeChange(next);
      });
    }

    if (footerEl) {
      footerEl.className = 'site-footer';
      footerEl.innerHTML = `
        <div class="site-footer-inner">
          <div>天府新区通用航空职业学院 · 2025软件技术1-3班 ·《数据可视化（CC010067）》期末实践作品（有效样本 n=5,927 · 7 大可视化类型全覆盖）</div>
          <div class="footer-links">
            ${this.PAGES.map((p) => `<a href="${p.href}">${p.label}</a>`).join('')}
          </div>
        </div>
      `;
    }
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
