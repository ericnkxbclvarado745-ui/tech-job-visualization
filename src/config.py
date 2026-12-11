"""全局配置模块：统一管理项目路径、出版级配色方案与业务常量。"""

from pathlib import Path

# =============================================================================
# 1. 路径配置（全部基于项目根目录动态解析，跨机器可移植）
# =============================================================================
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
DATA_RAW_DIR: Path = PROJECT_ROOT / "data" / "raw"
DATA_CLEANED_DIR: Path = PROJECT_ROOT / "data" / "cleaned"
OUTPUTS_DIR: Path = PROJECT_ROOT / "outputs"
CHARTS_DIR: Path = OUTPUTS_DIR / "charts"
SCREENSHOTS_DIR: Path = OUTPUTS_DIR / "screenshots"
DOCS_DIR: Path = PROJECT_ROOT / "docs"

RAW_DATA_PATH: Path = DATA_RAW_DIR / "tech_jobs_raw.csv"
CLEANED_DATA_PATH: Path = DATA_CLEANED_DIR / "tech_jobs_cleaned.csv"
SKILL_EXPLODED_PATH: Path = DATA_CLEANED_DIR / "skill_exploded.csv"
CLEANING_REPORT_PATH: Path = DATA_CLEANED_DIR / "cleaning_report.json"

PYECHARTS_HTML_PATH: Path = OUTPUTS_DIR / "dashboard_pyecharts.html"
GITEE_PAGES_HTML_PATH: Path = DOCS_DIR / "index.html"
PPTX_OUTPUT_PATH: Path = DOCS_DIR / "互联网与AI软件技术岗位可视化分析_答辩汇报.pptx"

# 自动创建必要目录
for _d in [DATA_RAW_DIR, DATA_CLEANED_DIR, OUTPUTS_DIR, CHARTS_DIR, SCREENSHOTS_DIR, DOCS_DIR]:
    _d.mkdir(parents=True, exist_ok=True)

# =============================================================================
# 2. 出版级统一视觉配色规范（色盲友好、教室投影高对比清晰）
# =============================================================================
PALETTE = {
    "navy": "#0F172A",       # 主标题与深色强调
    "slate": "#475569",      # 次级说明文字
    "muted": "#94A3B8",      # 网格线与弱辅助文字
    "bg": "#F4F7FB",         # 页面浅灰蓝底色
    "card": "#FFFFFF",       # 卡片纯白背景
    "border": "#E2E8F0",     # 卡片细边框
    "primary": "#2563EB",    # 核心主色（科技蓝）
    "teal": "#0D9488",       # 辅色（青碧绿：AI/高增长）
    "amber": "#D97706",      # 警示/亮点（琥珀金）
    "coral": "#E11D48",      # 负面/异常/警戒（珊瑚红）
    "violet": "#7C3AED",     # 高级/研发（深紫）
    "sky": "#0284C7",        # 次主色（晴空蓝）
    "emerald": "#059669",    # 正向增长（翡翠绿）
    "indigo": "#4F46E5",     # 靛蓝
}

# 多分类序列色板（严格控制 8 色以内，避免视觉杂乱）
CATEGORICAL_COLORS = [
    "#2563EB",  # 科技蓝
    "#0D9488",  # 青碧绿
    "#7C3AED",  # 紫罗兰
    "#D97706",  # 琥珀金
    "#E11D48",  # 珊瑚红
    "#0284C7",  # 晴空蓝
    "#059669",  # 翡翠绿
    "#EA580C",  # 活力橙
    "#4F46E5",  # 靛蓝
    "#64748B",  # 中性岩灰
]

# 连续渐变色带（地图/热力图）
SEQUENTIAL_BLUE_TEAL = [
    "#EFF6FF", "#DBEAFE", "#93C5FD", "#3B82F6", "#1D4ED8", "#0F172A"
]

# =============================================================================
# 3. 业务维度顺序与地理坐标配置
# =============================================================================
EDU_ORDER = ["不限", "大专", "本科", "硕士", "博士"]
EXP_ORDER = ["应届/在校", "1年以内", "1-3年", "3-5年", "5-10年", "10年以上"]
COMPANY_SIZE_ORDER = ["0-20人", "20-99人", "100-499人", "500-999人", "1000-9999人", "10000人以上"]

# 城市地理元数据：省份、城市能级、经纬度、参考月生活成本（千元/月，用于计算城市净留存性价比）
CITY_META = {
    "北京": {"province": "北京市", "tier": "一线城市", "lon": 116.4074, "lat": 39.9042, "living_cost_k": 7.8},
    "上海": {"province": "上海市", "tier": "一线城市", "lon": 121.4737, "lat": 31.2304, "living_cost_k": 7.6},
    "深圳": {"province": "广东省", "tier": "一线城市", "lon": 114.0579, "lat": 22.5431, "living_cost_k": 7.0},
    "广州": {"province": "广东省", "tier": "一线城市", "lon": 113.2644, "lat": 23.1291, "living_cost_k": 5.6},
    "杭州": {"province": "浙江省", "tier": "新一线城市", "lon": 120.1551, "lat": 30.2741, "living_cost_k": 5.8},
    "成都": {"province": "四川省", "tier": "新一线城市", "lon": 104.0665, "lat": 30.5723, "living_cost_k": 4.2},
    "南京": {"province": "江苏省", "tier": "新一线城市", "lon": 118.7969, "lat": 32.0603, "living_cost_k": 5.0},
    "武汉": {"province": "湖北省", "tier": "新一线城市", "lon": 114.3055, "lat": 30.5928, "living_cost_k": 4.3},
    "苏州": {"province": "江苏省", "tier": "新一线城市", "lon": 120.5853, "lat": 31.2989, "living_cost_k": 5.1},
    "西安": {"province": "陕西省", "tier": "新一线城市", "lon": 108.9398, "lat": 34.3416, "living_cost_k": 4.0},
    "重庆": {"province": "重庆市", "tier": "新一线城市", "lon": 106.5516, "lat": 29.5630, "living_cost_k": 3.9},
    "长沙": {"province": "湖南省", "tier": "新一线城市", "lon": 112.9388, "lat": 28.2282, "living_cost_k": 3.8},
    "合肥": {"province": "安徽省", "tier": "新一线城市", "lon": 117.2272, "lat": 31.8206, "living_cost_k": 4.1},
    "郑州": {"province": "河南省", "tier": "新一线城市", "lon": 113.6253, "lat": 34.7466, "living_cost_k": 3.8},
    "青岛": {"province": "山东省", "tier": "新一线城市", "lon": 120.3826, "lat": 36.0671, "living_cost_k": 4.4},
    "厦门": {"province": "福建省", "tier": "二线城市", "lon": 118.0894, "lat": 24.4798, "living_cost_k": 4.9},
    "大连": {"province": "辽宁省", "tier": "二线城市", "lon": 121.6147, "lat": 38.9140, "living_cost_k": 4.0},
    "珠海": {"province": "广东省", "tier": "二线城市", "lon": 113.5767, "lat": 22.2707, "living_cost_k": 4.8},
}

# 数据来源统一标注
DATA_SOURCE_NOTE = (
    "数据口径：参考2024–2026智联招聘/拉勾/BOSS直聘公开行业薪资报告构建的"
    "中国互联网与AI软件技术岗位多维样本集（清洗后有效样本量动态计算）"
)
