"""
Section 24: Export Summary as PDF — professional academic-report layout
covering dataset info, topic summary, emerging/less-covered topics, research
opportunities/suggestions, a topic-distribution chart, and the final summary.
"""

import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# Matches the app's teal/amber theme (frontend/tailwind.config.ts brand/accent
# scales) -- amber is darkened to amber-700 here rather than the UI's
# amber-600 since this is small subtitle text on a white page and needs the
# extra contrast a screen badge doesn't.
PRIMARY = colors.HexColor("#115e59")  # brand-800
ACCENT = colors.HexColor("#b45309")   # amber-700
LIGHT_BG = colors.HexColor("#eefaf7")  # light teal tint

TABLE_STYLE = TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
])


def _topic_distribution_chart(topics):
    if not topics:
        return None
    names = [t.topic_name[:30] for t in topics][:10][::-1]
    counts = [t.document_count for t in topics][:10][::-1]

    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    ax.barh(names, counts, color="#0d9488")  # brand-600
    ax.set_xlabel("Papers")
    ax.tick_params(axis="y", labelsize=7)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf


def generate_summary_pdf(analysis) -> io.BytesIO:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        topMargin=0.9 * inch, bottomMargin=0.75 * inch,
        leftMargin=0.75 * inch, rightMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleCustom", parent=styles["Title"], fontSize=17, textColor=PRIMARY, spaceAfter=2)
    subtitle_style = ParagraphStyle("Subtitle", parent=styles["Normal"], fontSize=11, textColor=ACCENT, spaceAfter=10)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, textColor=PRIMARY, spaceBefore=16, spaceAfter=6)
    body = ParagraphStyle("BodyCustom", parent=styles["BodyText"], fontSize=9.5, leading=13)
    meta = ParagraphStyle("Meta", parent=styles["Normal"], fontSize=9, textColor=colors.grey)
    cell = ParagraphStyle("Cell", parent=styles["BodyText"], fontSize=8.5, leading=11)
    cell_header = ParagraphStyle("CellHeader", parent=styles["BodyText"], fontSize=9, leading=11, textColor=colors.white, fontName="Helvetica-Bold")

    def p(text):
        return Paragraph(str(text), cell)

    def ph(text):
        return Paragraph(str(text), cell_header)

    dataset = analysis.dataset
    summary = getattr(analysis, "summary", None)
    ov = summary.dataset_overview if summary else {}

    elements = [
        Paragraph("Research Mining: Emerging Trends in Machine Learning", title_style),
        Paragraph("Using BERTopic and Explainable AI — Analysis Report", subtitle_style),
        Paragraph(f"Analysis: {analysis.code}", meta),
        Paragraph(f"Dataset: {dataset.filename}", meta),
        Paragraph(f"Generated: {timezone.now().strftime('%Y-%m-%d %H:%M UTC')}", meta),
        Spacer(1, 14),
    ]

    elements.append(Paragraph("Dataset Overview", h2))
    overview_rows = [
        [p("Total Papers"), p(ov.get("total_records", "-"))],
        [p("Valid Records"), p(ov.get("valid_records", "-"))],
        [p("Duplicate Records"), p(ov.get("duplicate_records", "-"))],
        [p("Missing Abstracts"), p(ov.get("missing_abstracts", "-"))],
        [p("Year Range"), p(ov.get("year_range", "-"))],
        [p("Topics Discovered"), p(analysis.total_topics)],
    ]
    elements.append(Table(overview_rows, colWidths=[180, 280], style=TABLE_STYLE))

    topics = list(analysis.topics.order_by("-document_count"))
    chart_buf = _topic_distribution_chart(topics)
    if chart_buf:
        elements.append(Paragraph("Topic Distribution", h2))
        elements.append(Image(chart_buf, width=460, height=230))

    elements.append(Paragraph("Major Topics", h2))
    topic_rows = [[ph("Topic"), ph("Papers"), ph("%"), ph("Top Keywords")]]
    for t in topics[:10]:
        kw = ", ".join(k.keyword for k in t.keywords.all()[:5])
        topic_rows.append([p(t.topic_name), p(t.document_count), p(f"{t.percentage:.1f}%"), p(kw)])
    elements.append(Table(topic_rows, colWidths=[140, 45, 40, 235], style=TABLE_STYLE))

    emerging = [t for t in topics if t.trend_classification == "emerging"][:8]
    if emerging:
        elements.append(Paragraph("Emerging Topics", h2))
        rows = [[ph("Topic"), ph("Growth"), ph("Papers"), ph("First -> Last Year")]]
        for t in emerging:
            rows.append([p(t.topic_name), p(f"+{t.growth:.0f}"), p(t.document_count), p(f"{t.first_year} - {t.last_year}")])
        elements.append(Table(rows, colWidths=[190, 60, 55, 155], style=TABLE_STYLE))

    less_covered = [t for t in topics if t.coverage_classification == "less_covered"][:8]
    if less_covered:
        elements.append(Paragraph("Less-Covered Topics (within this dataset)", h2))
        rows = [[ph("Topic"), ph("Papers"), ph("%")]]
        for t in less_covered:
            rows.append([p(t.topic_name), p(t.document_count), p(f"{t.percentage:.1f}%")])
        elements.append(Table(rows, colWidths=[300, 80, 80], style=TABLE_STYLE))

    gaps = list(analysis.research_gaps.all()[:5])
    if gaps:
        elements.append(Paragraph("Research Opportunities (data-driven, not guaranteed gaps)", h2))
        for g in gaps:
            elements.append(Paragraph(f"&bull; {g.potential_direction}", body))
            elements.append(Spacer(1, 4))

    suggestions = list(analysis.suggestions.all()[:6])
    if suggestions:
        elements.append(Paragraph("Research Suggestions", h2))
        for s in suggestions:
            elements.append(Paragraph(f"<b>{s.title}</b> — {s.description}", body))
            if s.research_question:
                elements.append(Paragraph(f"<i>Research question:</i> {s.research_question}", body))
            elements.append(Spacer(1, 6))

    if summary:
        elements.append(Paragraph("Final Summary", h2))
        mf = summary.major_findings or {}
        if mf.get("major_trends"):
            elements.append(Paragraph(mf["major_trends"], body))
        ti = summary.topic_insights or {}
        if ti.get("topic_relationships_summary"):
            elements.append(Paragraph(ti["topic_relationships_summary"], body))

    doc.build(elements)
    buffer.seek(0)
    return buffer
