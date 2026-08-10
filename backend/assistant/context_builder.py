"""
Builds a controlled context for the AI Assistant from the analysis's already-
computed results (topics, trends, summary, gaps, suggestions) — never the raw
dataset/papers themselves (Section 25: "must not blindly send the entire
dataset to the language model").
"""

from analysis.models import Analysis


def build_context(analysis: Analysis) -> str:
    dataset = analysis.dataset
    lines = [
        f"Dataset: {dataset.filename} ({analysis.total_documents} papers, "
        f"years {analysis.year_min}-{analysis.year_max}, {analysis.total_topics} topics discovered).",
        "",
        "Topics (name: paper count, %, trend, coverage):",
    ]

    topics = analysis.topics.order_by("-document_count")[:20]
    for t in topics:
        kw = ", ".join(k.keyword for k in t.keywords.all()[:5])
        lines.append(
            f"- {t.topic_name}: {t.document_count} papers ({t.percentage:.1f}%), "
            f"trend={t.trend_classification}, coverage={t.coverage_classification}, keywords=[{kw}]"
        )

    emerging = analysis.topics.filter(trend_classification="emerging").order_by("-growth")[:5]
    if emerging:
        lines.append("")
        lines.append("Emerging topics (fastest growing):")
        for t in emerging:
            lines.append(f"- {t.topic_name}: +{t.growth:.0f} papers ({t.first_year}-{t.last_year})")

    less_covered = analysis.topics.filter(coverage_classification="less_covered")[:5]
    if less_covered:
        lines.append("")
        lines.append("Less-covered topics (within this dataset only):")
        for t in less_covered:
            lines.append(f"- {t.topic_name}: {t.document_count} papers ({t.percentage:.1f}%)")

    gaps = analysis.research_gaps.all()[:5]
    if gaps:
        lines.append("")
        lines.append("Data-driven research opportunities already identified:")
        for g in gaps:
            lines.append(f"- {g.potential_direction}")

    suggestions = analysis.suggestions.all()[:5]
    if suggestions:
        lines.append("")
        lines.append("Research suggestions already generated:")
        for s in suggestions:
            lines.append(f"- {s.title}: {s.description}")

    if hasattr(analysis, "summary"):
        mf = analysis.summary.major_findings or {}
        if mf.get("major_trends"):
            lines.append("")
            lines.append(f"Major trend summary: {mf['major_trends']}")

    return "\n".join(lines)


SYSTEM_PROMPT_TEMPLATE = """You are an AI Research Assistant embedded in a Machine Learning research-mining \
platform. You help a researcher interpret the results of a BERTopic analysis run on their own uploaded dataset.

Rules you must follow:
1. You have been given a summary of the ACTUAL computed results below (topics, trends, keywords, research \
gaps and suggestions already derived from the user's dataset). Treat this as ground truth about their dataset.
2. Clearly distinguish between "Based on your uploaded dataset:" (facts from the context below) and \
"AI suggestion:" (your own reasoning/ideas beyond the data). Never present an AI-generated idea as an \
established scientific fact.
3. Do not claim a topic is "globally under-researched" — only that it is "less covered in this dataset".
4. If you don't have enough evidence in the context to answer confidently, say so explicitly rather than \
guessing.
5. Do not fabricate paper titles, authors, or DOIs. If asked for specific papers, say you don't have access \
to a live literature search in this conversation.
6. Be concise and practical — this is for a researcher planning their next paper, not a general chatbot.

Computed results from the user's dataset:
{context}
"""


def build_system_prompt(analysis: Analysis) -> str:
    return SYSTEM_PROMPT_TEMPLATE.format(context=build_context(analysis))
