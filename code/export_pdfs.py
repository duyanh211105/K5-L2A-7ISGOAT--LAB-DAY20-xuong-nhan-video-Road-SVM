"""Xuat guideline_v0.pdf, guideline_v1.pdf va present.pdf bang Edge/Chrome headless."""

import html
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def find_browser() -> str:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    raise FileNotFoundError("Khong tim thay Edge hoac Chrome de xuat PDF.")


def md_inline_to_html(text: str) -> str:
    s = html.escape(text)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    return s


def md_to_html_body(md_text: str, slide_mode: bool = False) -> str:
    lines = md_text.splitlines()
    out: list[str] = []
    in_ul = False
    in_ol = False
    in_table = False
    table_rows: list[list[str]] = []

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    def flush_table() -> None:
        nonlocal in_table, table_rows
        if not in_table:
            return
        out.append("<table>")
        for r_idx, row in enumerate(table_rows):
            if r_idx == 1 and all(set(c.strip()) <= set(":-") for c in row):
                continue
            tag = "th" if r_idx == 0 else "td"
            cells = "".join(f"<{tag}>{md_inline_to_html(c.strip())}</{tag}>" for c in row)
            out.append(f"<tr>{cells}</tr>")
        out.append("</table>")
        in_table = False
        table_rows = []

    if slide_mode:
        slides = re.split(r"(?m)^---\s*\n+(?=##\s+Slide\s+[2-9])", md_text)
        slide_blocks: list[str] = []
        for idx, blk in enumerate(slides):
            blk_clean = re.sub(r"(?m)^---\s*$", "", blk)
            body = md_to_html_body(blk_clean, slide_mode=False)
            slide_blocks.append(f'<section class="slide">{body}</section>')
        return "\n".join(slide_blocks)

    img_buf: list[str] = []

    def flush_imgs() -> None:
        nonlocal img_buf
        if not img_buf:
            return
        out.append('<div class="img-grid">')
        out.extend(img_buf)
        out.append("</div>")
        img_buf = []

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            close_lists()
            flush_table()
            flush_imgs()
            continue

        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", line.strip())
        if m_img:
            close_lists()
            flush_table()
            alt, rel = m_img.group(1), m_img.group(2)
            img_uri = (ROOT / rel).resolve().as_uri()
            img_buf.append(f'<figure><img src="{img_uri}" alt="{html.escape(alt)}"><figcaption>{html.escape(alt)}</figcaption></figure>')
            continue

        flush_imgs()

        if line.strip().startswith("|") and line.strip().endswith("|"):
            close_lists()
            in_table = True
            cols = line.strip().strip("|").split("|")
            table_rows.append(cols)
            continue
        flush_table()

        if line.startswith("# "):
            close_lists()
            out.append(f"<h1>{md_inline_to_html(line[2:])}</h1>")
        elif line.startswith("## "):
            close_lists()
            out.append(f"<h2>{md_inline_to_html(line[3:])}</h2>")
        elif line.startswith("> "):
            close_lists()
            out.append(f"<blockquote>{md_inline_to_html(line[2:])}</blockquote>")
        elif re.match(r"^\d+\.\s+", line):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            item = re.sub(r"^\d+\.\s+", "", line)
            out.append(f"<li>{md_inline_to_html(item)}</li>")
        elif line.startswith("- "):
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{md_inline_to_html(line[2:])}</li>")
        else:
            close_lists()
            out.append(f"<p>{md_inline_to_html(line)}</p>")

    close_lists()
    flush_table()
    flush_imgs()
    return "\n".join(out)


DOC_CSS = """
@page { size: A4; margin: 14mm 15mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #1f2937; font-size: 10.5pt; line-height: 1.42; }
h1 { font-size: 15.5pt; color: #0f172a; border-bottom: 2px solid #2563eb; padding-bottom: 4px; margin: 0 0 8px 0; }
h2 { font-size: 11.5pt; color: #1e40af; margin: 11px 0 4px 0; }
p, li { margin: 2px 0; }
ul, ol { margin: 3px 0 6px 18px; padding: 0; }
blockquote { margin: 6px 0; padding: 6px 10px; background: #eff6ff; border-left: 3px solid #2563eb; font-size: 9.8pt; }
code { background: #f1f5f9; padding: 1px 4px; border-radius: 3px; font-family: Consolas, monospace; font-size: 9.2pt; }
table { width: 100%; border-collapse: collapse; margin: 6px 0; font-size: 9.5pt; }
th, td { border: 1px solid #cbd5e1; padding: 4px 6px; text-align: left; }
th { background: #f8fafc; }
"""

SLIDE_CSS = """
@page { size: 297mm 167mm; margin: 10mm 14mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #0f172a; font-size: 12pt; line-height: 1.45; margin: 0; }
.slide { page-break-after: always; }
.slide:last-child { page-break-after: auto; }
.cover { padding-top: 18mm; }
h1 { font-size: 22pt; color: #1e3a8a; border-bottom: 3px solid #2563eb; padding-bottom: 8px; margin-bottom: 12px; }
h2 { font-size: 17pt; color: #1d4ed8; border-bottom: 2px solid #dbeafe; padding-bottom: 5px; margin: 0 0 12px 0; }
ul, ol { margin: 6px 0 10px 22px; }
li { margin: 5px 0; }
blockquote { background: #eff6ff; border-left: 4px solid #2563eb; padding: 10px 14px; font-size: 11.5pt; }
code { background: #f1f5f9; padding: 1px 5px; border-radius: 3px; font-family: Consolas, monospace; font-size: 10.5pt; }
table { width: 100%; border-collapse: collapse; margin: 10px 0; font-size: 11pt; }
th, td { border: 1px solid #cbd5e1; padding: 7px 10px; text-align: left; }
th { background: #eff6ff; color: #1e3a8a; }
.img-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 10px; }
figure { margin: 0; text-align: center; }
figure img { width: 100%; border: 1px solid #cbd5e1; border-radius: 4px; }
figcaption { font-size: 9pt; color: #475569; margin-top: 3px; }
"""


def render_pdf(browser: str, md_path: Path, pdf_path: Path, slide_mode: bool = False) -> None:
    md_text = md_path.read_text(encoding="utf-8")
    body = md_to_html_body(md_text, slide_mode=slide_mode)
    css = SLIDE_CSS if slide_mode else DOC_CSS
    full_html = f"<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>"
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(full_html)
        tmp_path = Path(tmp.name)
    try:
        subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                f"--print-to-pdf={pdf_path}",
                "--no-pdf-header-footer",
                tmp_path.resolve().as_uri(),
            ],
            check=True,
            capture_output=True,
        )
        print(f"OK {pdf_path} ({pdf_path.stat().st_size} bytes)")
    finally:
        tmp_path.unlink(missing_ok=True)


def main() -> None:
    browser = find_browser()
    render_pdf(browser, ROOT / "guideline_v0.md", ROOT / "guideline_v0.pdf", slide_mode=False)
    render_pdf(browser, ROOT / "guideline_v1.md", ROOT / "guideline_v1.pdf", slide_mode=False)
    render_pdf(browser, ROOT / "present.md", ROOT / "present.pdf", slide_mode=True)


if __name__ == "__main__":
    main()
