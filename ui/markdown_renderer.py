"""Markdown parser and HTML formatter for rich AI responses."""

import html
import re
from typing import List, Tuple


def render_markdown_html(text: str) -> str:
    """Format markdown text into rich HTML for PySide6 QLabel with custom styling."""
    if not text:
        return ""

    # Escape raw HTML
    safe_text = html.escape(text)

    # 1. Inline code: `code`
    safe_text = re.sub(
        r'`([^`\n]+)`',
        r'<span style="background-color: #222230; color: #38bdf8; padding: 1px 5px; border-radius: 4px; font-family: Consolas, \'Cascadia Code\', monospace; font-size: 8.5pt;">\1</span>',
        safe_text,
    )

    # 2. Bold and Italic
    safe_text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', safe_text)
    safe_text = re.sub(r'___(.+?)___', r'<b><i>\1</i></b>', safe_text)
    safe_text = re.sub(r'__(.+?)__', r'<b>\1</b>', safe_text)
    safe_text = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<i>\1</i>', safe_text)
    safe_text = re.sub(r'(?<!_)_(?!_)(.+?)(?<!_)_(?!_)', r'<i>\1</i>', safe_text)

    # 3. Headings
    safe_text = re.sub(
        r'^###\s+(.+)$',
        r'<div style="font-weight: bold; font-size: 9.5pt; color: #93c5fd; margin-top: 6px; margin-bottom: 2px;">\1</div>',
        safe_text,
        flags=re.MULTILINE,
    )
    safe_text = re.sub(
        r'^##\s+(.+)$',
        r'<div style="font-weight: bold; font-size: 10pt; color: #60a5fa; margin-top: 8px; margin-bottom: 3px;">\1</div>',
        safe_text,
        flags=re.MULTILINE,
    )
    safe_text = re.sub(
        r'^#\s+(.+)$',
        r'<div style="font-weight: bold; font-size: 10.5pt; color: #3b82f6; margin-top: 9px; margin-bottom: 4px;">\1</div>',
        safe_text,
        flags=re.MULTILINE,
    )

    # 4. Bullet lists
    safe_text = re.sub(
        r'^\s*[-*•]\s+(.+)$',
        r'<div style="margin-left: 8px; margin-bottom: 2px;"><span style="color: #60a5fa; margin-right: 4px;">•</span>\1</div>',
        safe_text,
        flags=re.MULTILINE,
    )

    # 5. Numbered lists
    safe_text = re.sub(
        r'^\s*(\d+)\.\s+(.+)$',
        r'<div style="margin-left: 8px; margin-bottom: 2px;"><span style="color: #93c5fd; font-weight: bold; margin-right: 4px;">\1.</span>\2</div>',
        safe_text,
        flags=re.MULTILINE,
    )

    # 6. Paragraphs and line breaks
    paragraphs = safe_text.split("\n\n")
    styled_paras = []
    for p in paragraphs:
        p_clean = p.replace("\n", "<br>")
        if p_clean.strip():
            styled_paras.append(f'<div style="margin-bottom: 4px; line-height: 1.35;">{p_clean}</div>')

    return "".join(styled_paras) if styled_paras else safe_text.replace("\n", "<br>")


def parse_message_segments(raw_text: str) -> List[Tuple[str, str, str]]:
    """
    Split text into alternating content segments:
    - ('text', text_content, '')
    - ('code', code_content, language)
    """
    segments: List[Tuple[str, str, str]] = []
    pattern = r"```([a-zA-Z0-9_\-\+]*)\n(.*?)```"
    last_end = 0

    for match in re.finditer(pattern, raw_text, flags=re.DOTALL):
        start, end = match.span()
        # Text before code block
        if start > last_end:
            before_text = raw_text[last_end:start]
            if before_text.strip():
                segments.append(("text", before_text, ""))

        lang = match.group(1).strip() or "code"
        code_body = match.group(2)
        segments.append(("code", code_body, lang))
        last_end = end

    # Remaining text after last code block (or unclosed block)
    if last_end < len(raw_text):
        remaining = raw_text[last_end:]
        # Check if there is an unclosed code block during active streaming
        if remaining.strip().startswith("```"):
            lines = remaining.strip().split("\n", 1)
            first_line = lines[0][3:].strip()
            code_tail = lines[1] if len(lines) > 1 else ""
            segments.append(("code", code_tail, first_line or "code"))
        else:
            if remaining.strip():
                segments.append(("text", remaining, ""))

    if not segments and raw_text:
        segments.append(("text", raw_text, ""))

    return segments
