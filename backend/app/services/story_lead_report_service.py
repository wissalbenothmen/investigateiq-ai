"""Phase C — Story-lead PDF report for InvestigateIQ.

Compiles a single-page report combining the source-interview transcript,
case-document corpus references, and ranked story leads with verbatim
voice + document quotes — the artefact a journalism editor would review
before greenlighting a story.
"""
from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)


_STYLES = getSampleStyleSheet()
_BODY = _STYLES["BodyText"]
_H1 = ParagraphStyle("H1", parent=_STYLES["Heading1"], spaceAfter=10)
_H2 = ParagraphStyle("H2", parent=_STYLES["Heading2"], spaceBefore=14, spaceAfter=6)
_META = ParagraphStyle("Meta", parent=_BODY, textColor=colors.HexColor("#555555"), fontSize=9)


def _confidence_color(c: float) -> colors.Color:
    if c >= 0.8:
        return colors.HexColor("#15803d")
    if c >= 0.6:
        return colors.HexColor("#65a30d")
    if c >= 0.4:
        return colors.HexColor("#a16207")
    return colors.HexColor("#b91c1c")


def render_story_lead_pdf(
    case: Dict[str, Any],
    transcript: Optional[str],
    documents: List[Dict[str, Any]],
    entities: Dict[str, List[str]],
    corroborations: List[Dict[str, Any]],
    uncorroborated: List[Dict[str, Any]],
    story_leads: List[Dict[str, Any]],
    generated_by: str,
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=LETTER,
        leftMargin=0.6 * inch, rightMargin=0.6 * inch,
        topMargin=0.6 * inch, bottomMargin=0.6 * inch,
        title=f"InvestigateIQ AI — Story Lead ({case.get('title','case')})",
    )

    story: List[Any] = []
    story.append(Paragraph("InvestigateIQ AI — Story-Lead Report", _H1))
    story.append(Paragraph(
        f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · by {generated_by}",
        _META,
    ))
    story.append(Spacer(1, 8))

    # Case summary
    story.append(Paragraph("Case", _H2))
    pol_rows = [
        ["Title", case.get("title", "—"),
         "Classification", case.get("classification", "—")],
        ["Status", case.get("status", "—"),
         "Documents", str(len(documents))],
    ]
    info_tbl = Table(pol_rows, colWidths=[1.1*inch, 2.6*inch, 1.2*inch, 1.9*inch])
    info_tbl.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Helvetica", 9),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#6b7280")),
        ("TEXTCOLOR", (2, 0), (2, -1), colors.HexColor("#6b7280")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f9fafb")),
        ("BOX", (0, 0), (-1, -1), 0.25, colors.HexColor("#e5e7eb")),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#e5e7eb")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(info_tbl)

    # Source-interview transcript
    story.append(Paragraph("Source-interview transcript", _H2))
    if transcript:
        story.append(Paragraph(transcript[:1800], _BODY))
    else:
        story.append(Paragraph("<i>No source-interview transcript on file for this case.</i>", _BODY))

    # Entities extracted from the transcript
    story.append(Paragraph("Entities extracted from transcript", _H2))
    if any(entities.values()):
        for etype, names in entities.items():
            if not names:
                continue
            story.append(Paragraph(
                f"<b>{etype.title()}</b>: " + ", ".join(names[:10]),
                _BODY,
            ))
    else:
        story.append(Paragraph("<i>No entities extracted.</i>", _BODY))

    # Story leads (ranked)
    story.append(Paragraph("Story leads (ranked by confidence)", _H2))
    if story_leads:
        for lead in story_leads[:8]:
            conf = float(lead.get("confidence") or 0)
            clr = _confidence_color(conf)
            story.append(Paragraph(
                f"<font color='{clr.hexval()}'><b>[{conf*100:.0f}%]</b></font> "
                f"<b>{lead.get('lead','')}</b>",
                _BODY,
            ))
            if lead.get("voice_quote"):
                story.append(Paragraph(
                    f"<i>Voice:</i> &ldquo;{lead['voice_quote']}&rdquo;",
                    _META,
                ))
            for dq in (lead.get("document_quotes") or [])[:3]:
                quote = dq.get("quote", "")
                fname = dq.get("filename", "")
                story.append(Paragraph(
                    f"<i>Document ({fname}):</i> &ldquo;{quote}&rdquo;",
                    _META,
                ))
            story.append(Spacer(1, 6))
    else:
        story.append(Paragraph(
            "<i>No story leads with confidence ≥ 0.6 yet — corroborate more entities to surface leads.</i>",
            _BODY,
        ))

    # Uncorroborated entities — these are watch-list items the journalist
    # should chase down before publishing.
    story.append(Paragraph("Uncorroborated transcript entities (chase-list)", _H2))
    if uncorroborated:
        for u in uncorroborated[:10]:
            story.append(Paragraph(
                f"<b>{u['entity']}</b> ({u['type']}) — mentioned by source, "
                f"not yet found in any case document.",
                _BODY,
            ))
            for snip in u.get("transcript_snippets", [])[:1]:
                story.append(Paragraph(f"&ldquo;{snip}&rdquo;", _META))
    else:
        story.append(Paragraph(
            "<i>Every entity the source mentioned has at least one document hit.</i>",
            _BODY,
        ))

    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "Generated by InvestigateIQ AI — Source-corroboration surface (Phase B). "
        "Treat as editorial work-product; redact before external distribution.",
        _META,
    ))
    doc.build(story)
    return buf.getvalue()


def safe_pdf_filename(case_title: Optional[str]) -> str:
    base = (case_title or "case").replace("/", "_").replace("\\", "_").replace(" ", "_")[:80]
    return f"investigateiq-story-lead-{base}.pdf"
