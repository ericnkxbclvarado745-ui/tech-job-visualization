"""一键注入个人姓名、学号与公网访问二维码工具。

用法示例：
    python -m src.update_personal_info --name 张三 --id 20250101 --url https://yourname.gitee.io/tech-job-viz/

功能：
    1. 自动批量替换 PPTX 封面、Word 综合报告封面、答辩稿中的【请填写姓名】【请填写学号】占位符；
    2. 如传入 --url，自动将公网在线链接写入 PPTX 封底（若本机已安装 qrcode 库，同时生成高清扫码二维码贴图）。
"""

from __future__ import annotations

import argparse
from pathlib import Path

from docx import Document
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from src.config import DOCS_DIR, PROJECT_ROOT

BUNDLE_DIR = PROJECT_ROOT / "01_老师阅卷_作品成品与文档"


def _replace_docx_placeholders(path: Path, name: str, stu_id: str) -> bool:
    if not path.exists():
        return False
    doc = Document(str(path))
    changed = False
    for p in doc.paragraphs:
        for run in p.runs:
            for old, new in [("【请填写姓名】", name), ("【请填写学号】", stu_id), ("【姓名】", name)]:
                if old in run.text:
                    run.text = run.text.replace(old, new)
                    changed = True
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for run in p.runs:
                        for old, new in [("【请填写姓名】", name), ("【请填写学号】", stu_id), ("【姓名】", name)]:
                            if old in run.text:
                                run.text = run.text.replace(old, new)
                                changed = True
    if changed:
        try:
            doc.save(str(path))
            print(f"[OK] 已更新 Word 个人信息: {path.name}")
        except PermissionError:
            print(f"[WARN] {path.name} 正被 Word/WPS 打开占用，请关闭后重试")
    return changed


def _update_pptx(path: Path, name: str, stu_id: str, url: str | None) -> None:
    if not path.exists():
        return
    prs = Presentation(str(path))
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    for run in p.runs:
                        run.text = run.text.replace("【请填写姓名】", name).replace("【请填写学号】", stu_id)

    if url and len(prs.slides) >= 12:
        last = prs.slides[-1]
        tb = last.shapes.add_textbox(Inches(1.2), Inches(5.48), Inches(10.9), Inches(0.45))
        p = tb.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = f"公网在线交互访问地址：{url}"
        r.font.name = "Microsoft YaHei"
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = RGBColor(56, 189, 248)

        try:
            import qrcode  # type: ignore

            qr_path = DOCS_DIR / "images" / "public_url_qr.png"
            qrcode.make(url).save(str(qr_path))
            last.shapes.add_picture(str(qr_path), Inches(11.35), Inches(5.15), width=Inches(1.45))
            print(f"[OK] 已生成公网扫码二维码并嵌入 PPTX 封底: {qr_path.name}")
        except ImportError:
            print("[INFO] 未安装 qrcode 库，已在 PPTX 封底写入可点击公网 URL（如需二维码可执行 pip install qrcode[pil] 后重跑）")

    try:
        prs.save(str(path))
        print(f"[OK] 已更新 PPTX 个人信息: {path.name}")
    except PermissionError:
        print(f"[WARN] {path.name} 正被 PowerPoint/WPS 打开占用，请关闭后重试")


def main() -> None:
    parser = argparse.ArgumentParser(description="批量更新 Word / PPTX 中的个人姓名、学号与公网访问链接")
    parser.add_argument("--name", required=True, help="学生姓名")
    parser.add_argument("--id", required=True, dest="stu_id", help="学生学号")
    parser.add_argument("--url", default="", help="可选：Gitee Pages / GitHub Pages 公网访问链接")
    args = parser.parse_args()

    for docx_path in [
        BUNDLE_DIR / "02_课程实践综合报告（含数据清洗与设计洞察）.docx",
        BUNDLE_DIR / "02_课程实践综合报告（v3最新版_含6页网站与热力图）.docx",
        BUNDLE_DIR / "05_现场演示与答辩逐字稿及15题QA.docx",
    ]:
        _replace_docx_placeholders(docx_path, args.name, args.stu_id)

    for pptx_path in [
        DOCS_DIR / "互联网与AI软件技术岗位可视化分析_答辩汇报.pptx",
        BUNDLE_DIR / "03_答辩汇报演示文稿.pptx",
    ]:
        _update_pptx(pptx_path, args.name, args.stu_id, args.url.strip() or None)


if __name__ == "__main__":
    main()
