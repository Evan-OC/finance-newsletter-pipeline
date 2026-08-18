"""Full pipeline runner — run this manually to generate and send one newsletter."""

import json
import sys
from datetime import datetime
from config import DATA_OUTPUTS_DIR, SENDGRID_API_KEY, NEWSLETTER_FROM_EMAIL, NEWSLETTER_TO_EMAIL

from agents.orchestrator import run as run_orchestrator
from agents.writer import run as run_writer
from agents.editor import run as run_editor


def send_email(subject: str, html_body: str) -> bool:
    if not SENDGRID_API_KEY:
        print("[delivery] SENDGRID_API_KEY not set — skipping email send.")
        print(f"[delivery] Newsletter would have been sent to: {NEWSLETTER_TO_EMAIL}")
        return False

    try:
        import sendgrid
        from sendgrid.helpers.mail import Mail

        sg = sendgrid.SendGridAPIClient(api_key=SENDGRID_API_KEY)
        message = Mail(
            from_email=NEWSLETTER_FROM_EMAIL,
            to_emails=NEWSLETTER_TO_EMAIL,
            subject=subject,
            html_content=html_body,
        )
        response = sg.client.mail.send.post(request_body=message.get())
        if response.status_code in (200, 202):
            print(f"[delivery] Email sent to {NEWSLETTER_TO_EMAIL} ✓")
            return True
        else:
            print(f"[delivery] SendGrid returned status {response.status_code}")
            return False
    except Exception as e:
        detail = e.body.decode() if hasattr(e, "body") else str(e)
        print(f"[delivery] Email send failed: {detail}")
        return False


def markdown_to_html(md: str) -> str:
    """
    Convert newsletter markdown to premium editorial HTML email.
    Design system: Lora serif for editorial content, DM Sans for data/labels.
    Palette: zinc neutrals, single blue accent, semantic green/red for market data.
    """
    import re

    FONTS = (
        "https://fonts.googleapis.com/css2?"
        "family=Lora:ital,wght@0,400;0,600;0,700;1,400"
        "&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600"
        "&display=swap"
    )

    # Zinc-based palette — one blue accent, semantic market colors
    INK       = "#18181B"   # zinc-950
    MUTED     = "#71717A"   # zinc-500
    GHOST     = "#A1A1AA"   # zinc-400
    BORDER    = "#E4E4E7"   # zinc-200
    SUBTLE    = "#F4F4F5"   # zinc-100
    CANVAS    = "#F8F8F6"   # warm off-white
    SURFACE   = "#FFFFFF"
    ACCENT    = "#1D4ED8"   # blue-700
    ACCENT_BG = "#EFF6FF"   # blue-50
    POSITIVE  = "#15803D"   # green-700
    NEGATIVE  = "#B91C1C"   # red-700
    AMBER     = "#B45309"   # amber-700
    AMBER_BG  = "#FFFBEB"   # amber-50
    GREEN_BG  = "#F0FDF4"   # green-50

    SERIF = f"font-family:'Lora',Georgia,'Times New Roman',serif"
    SANS  = f"font-family:'DM Sans','Helvetica Neue',Arial,sans-serif"

    out = []
    in_list = False
    past_first_section = False  # tracks whether we've passed the opener into sections

    def close_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    def inline(text: str) -> str:
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
        return text

    def colorize_change(cell: str) -> str:
        """Apply green/red to market change cells. Handles +/-X.X% and ▲/▼ X.X%."""
        c = cell.strip()
        # Strip triangle symbols for display but use them for color detection
        is_positive = bool(re.search(r'[+]\d', c) or '▲' in c)
        is_negative = bool((re.search(r'(?<!\d)-\d', c) and '%' in c) or '▼' in c)
        c_display = c.replace('▲ ', '+').replace('▼ ', '-').replace('▲', '+').replace('▼', '-')
        if is_positive:
            return f'<span style="color:{POSITIVE};font-weight:600;">{inline(c_display)}</span>'
        if is_negative:
            return f'<span style="color:{NEGATIVE};font-weight:600;">{inline(c_display)}</span>'
        return inline(c_display)

    def render_table(block_lines: list) -> str:
        h = (
            f'<table style="width:100%;border-collapse:collapse;'
            f'margin:18px 0 24px;{SANS};font-size:13px;">'
        )
        header_done = False
        for row in block_lines:
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            if all(re.match(r'^[-: ]+$', c) for c in cells if c.strip()):
                continue
            if not header_done:
                h += "<tr>"
                for cell in cells:
                    h += (
                        f'<th style="{SANS};font-size:9px;letter-spacing:2.5px;'
                        f'text-transform:uppercase;color:{GHOST};font-weight:600;'
                        f'padding:0 8px 10px 0;border-bottom:1px solid {BORDER};text-align:left;">'
                        f'{inline(cell)}</th>'
                    )
                h += "</tr>"
                header_done = True
            else:
                h += "<tr>"
                for j, cell in enumerate(cells):
                    content = colorize_change(cell) if j > 0 else inline(cell)
                    h += (
                        f'<td style="{SANS};font-size:14px;color:{INK};'
                        f'padding:11px 8px 11px 0;border-bottom:1px solid {SUBTLE};">'
                        f'{content}</td>'
                    )
                h += "</tr>"
        h += "</table>"
        return h

    ANALYSIS_STYLES = {
        "Why it matters:": (ACCENT,    ACCENT_BG, ACCENT),
        "Yes, but:":        (AMBER,     AMBER_BG,  AMBER),
        "The bottom line:": (POSITIVE,  GREEN_BG,  POSITIVE),
    }

    def render_analysis(line: str):
        for label, (text_color, bg, border) in ANALYSIS_STYLES.items():
            pattern = re.compile(rf'\*\*{re.escape(label)}\*\*(.*)', re.DOTALL)
            m = pattern.search(line)
            if m:
                body_text = inline(m.group(1).strip())
                label_display = label.rstrip(":")
                return (
                    f'<div style="border-left:3px solid {border};padding:10px 16px;'
                    f'margin:14px 0 18px;background:{bg};border-radius:0 4px 4px 0;">'
                    f'<div style="{SANS};font-size:9px;letter-spacing:2px;text-transform:uppercase;'
                    f'font-weight:700;color:{text_color};margin-bottom:6px;">{label_display}</div>'
                    f'<div style="{SERIF};font-size:14px;color:#3F3F46;line-height:1.65;">{body_text}</div>'
                    f'</div>'
                )
        return None

    lines = md.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]

        # Horizontal rule
        if re.match(r'^---+$', line.strip()):
            close_list()
            out.append(f'<div style="border-top:1px solid {BORDER};margin:30px 0;"></div>')
            i += 1
            continue

        # Table block
        if line.startswith("|") and i + 1 < len(lines) and re.match(r'^\|[-| :]+\|', lines[i + 1]):
            close_list()
            block = [line]
            i += 1
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i])
                i += 1
            out.append(render_table(block))
            continue

        # Section headers: ## becomes small-caps label (strip leading emoji if any)
        if line.startswith("## "):
            close_list()
            past_first_section = True
            text = re.sub(r'^[^\x00-\x7F]+\s*', '', line[3:].strip())
            out.append(
                f'<div style="{SANS};font-size:9px;letter-spacing:3px;text-transform:uppercase;'
                f'font-weight:700;color:{MUTED};border-bottom:1px solid {BORDER};'
                f'padding-bottom:9px;margin:40px 0 20px;">{text}</div>'
            )
            i += 1
            continue

        # Story headline: ### becomes editorial serif h3
        if line.startswith("### "):
            close_list()
            text = inline(line[4:].strip())
            out.append(
                f'<div style="{SERIF};font-size:20px;font-weight:700;color:{INK};'
                f'line-height:1.3;margin:28px 0 12px;">{text}</div>'
            )
            i += 1
            continue

        # Newsletter masthead line: **Daily Finance Brief** | DATE (may have leading emoji)
        if re.search(r'\*\*Daily Finance Brief\*\*', line):
            parts = line.split("|", 1)
            date_part = parts[1].strip() if len(parts) > 1 else ""
            out.append(
                f'<table style="width:100%;border-collapse:collapse;'
                f'border-bottom:2px solid {INK};padding-bottom:14px;margin-bottom:36px;">'
                f'<tr>'
                f'<td style="{SANS};font-size:9px;letter-spacing:3px;text-transform:uppercase;'
                f'font-weight:700;color:{MUTED};padding-bottom:14px;">Daily Finance Brief</td>'
                f'<td style="{SANS};font-size:9px;letter-spacing:2px;text-transform:uppercase;'
                f'color:{GHOST};text-align:right;padding-bottom:14px;">{date_part}</td>'
                f'</tr></table>'
            )
            i += 1
            continue

        # "Today:" teaser bullets line
        if re.match(r'^\*\*Today:\*\*', line):
            close_list()
            content = inline(line)
            out.append(
                f'<div style="{SANS};font-size:12px;color:{MUTED};'
                f'border-top:1px solid {BORDER};padding:12px 0 0;'
                f'margin:0 0 32px;letter-spacing:0.3px;">{content}</div>'
            )
            i += 1
            continue

        # Footer line
        if re.match(r'^\*.+min read.+\*$', line):
            close_list()
            content = inline(line.strip("*"))
            out.append(
                f'<div style="{SANS};font-size:10px;color:{GHOST};'
                f'text-align:center;margin-top:12px;">{content}</div>'
            )
            i += 1
            continue

        # Bullet list
        if line.startswith("- ") or line.startswith("* "):
            if not in_list:
                out.append(f'<ul style="list-style:none;padding:0;margin:8px 0 18px;">')
                in_list = True
            content = inline(line[2:])
            out.append(
                f'<li style="{SANS};font-size:14px;color:#3F3F46;padding:9px 0;'
                f'border-bottom:1px solid {SUBTLE};line-height:1.55;">'
                f'<span style="color:{GHOST};margin-right:10px;font-size:10px;">&#9632;</span>'
                f'{content}</li>'
            )
            i += 1
            continue

        # Empty line
        if not line.strip():
            close_list()
            i += 1
            continue

        # Analysis callout blocks
        close_list()
        analysis = render_analysis(line)
        if analysis:
            out.append(analysis)
            i += 1
            continue

        # Data meta lines: Rates, sector, F&G
        if re.match(r'^\*\*(Rates|Best sector|Worst|Fear)', line):
            content = inline(line)
            out.append(
                f'<div style="{SANS};font-size:13px;color:{MUTED};'
                f'margin:8px 0 6px;line-height:1.6;">{content}</div>'
            )
            i += 1
            continue

        # On the Radar — Today/This week labels
        if re.match(r'^\*\*(Today|This week):\*\*', line):
            content = inline(line)
            out.append(
                f'<div style="{SANS};font-size:14px;color:#3F3F46;'
                f'margin:10px 0;line-height:1.6;">{content}</div>'
            )
            i += 1
            continue

        # Caption line: *text* — entire line is italic, not the footer
        if re.match(r'^\*[^*]+\*$', line) and 'min read' not in line:
            content = line.strip('*')
            out.append(
                f'<div style="{SANS};font-size:10px;color:{GHOST};'
                f'margin:-12px 0 18px;letter-spacing:0.3px;"><em>{content}</em></div>'
            )
            i += 1
            continue

        # Standalone bold line (One Thing to Watch topic)
        if re.match(r'^\*\*.+\*\*$', line.strip()):
            text = inline(line)
            out.append(
                f'<div style="{SERIF};font-size:17px;font-weight:700;color:{INK};'
                f'margin:18px 0 10px;">{text}</div>'
            )
            i += 1
            continue

        # Body paragraph — hook gets larger treatment before first section
        content = inline(line)
        if not past_first_section:
            out.append(
                f'<p style="{SERIF};font-size:19px;color:{INK};'
                f'line-height:1.65;margin:0 0 18px;font-weight:400;">{content}</p>'
            )
        else:
            out.append(
                f'<p style="{SERIF};font-size:15px;color:#3F3F46;'
                f'line-height:1.8;margin:0 0 14px;">{content}</p>'
            )
        i += 1

    close_list()
    body = "\n".join(out)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<meta name="color-scheme" content="light">
<link href="{FONTS}" rel="stylesheet">
<title>Daily Finance Brief</title>
</head>
<body style="background:{CANVAS};margin:0;padding:40px 16px;-webkit-font-smoothing:antialiased;">
<div style="max-width:620px;margin:0 auto;background:{SURFACE};padding:52px 56px;border:1px solid {BORDER};">
{body}
<div style="margin-top:52px;padding-top:20px;border-top:1px solid {BORDER};
  {SANS};font-size:10px;color:{GHOST};text-align:center;letter-spacing:0.5px;">
  Daily Finance Brief &nbsp;&middot;&nbsp; Not financial advice
  &nbsp;&middot;&nbsp; <a href="#" style="color:{GHOST};text-decoration:none;">Unsubscribe</a>
</div>
</div>
</body>
</html>"""


def run_pipeline(send: bool = True) -> None:
    date_str = datetime.utcnow().strftime("%Y-%m-%d")
    print(f"\n{'='*60}")
    print(f" Daily Finance Brief Pipeline — {date_str}")
    print(f"{'='*60}\n")

    # Step 1 & 2: Specialists + Orchestrator
    print("[pipeline] Step 1/3 — Running specialist agents + orchestrator...")
    orchestrator_output = run_orchestrator()

    # Step 3: Writer
    print("[pipeline] Step 2/3 — Writing newsletter draft...")
    writer_output = run_writer(orchestrator_output)

    # Step 4: Editor / QA
    print("[pipeline] Step 3/3 — Fact-checking and editing...")
    editor_output = run_editor(writer_output, orchestrator_output)

    final_markdown = editor_output.get("markdown", "")
    print(f"\n[pipeline] Newsletter complete ({len(final_markdown)} chars)")

    if editor_output.get("flags"):
        print(f"[pipeline] ⚠️  {len(editor_output['flags'])} unverified items flagged")

    if send:
        subject = f"Daily Finance Brief — {date_str}"
        html = markdown_to_html(final_markdown)
        send_email(subject, html)
    else:
        print(f"\n[pipeline] Dry run — newsletter saved to {DATA_OUTPUTS_DIR / 'newsletter_final.md'}")

    print("\n[pipeline] Done.\n")


if __name__ == "__main__":
    dry_run = "--dry-run" in sys.argv or "-n" in sys.argv
    run_pipeline(send=not dry_run)
