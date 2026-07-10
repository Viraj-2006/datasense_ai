from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                 Table, TableStyle, HRFlowable)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
import io
import re

PURPLE = HexColor("#6366f1")
LIGHT_PURPLE = HexColor("#a78bfa")
DARK_BG = HexColor("#1e1b4b")
LIGHT_BG = HexColor("#f8f9ff")
TEXT_DARK = HexColor("#1f2937")
TEXT_MUTED = HexColor("#6b7280")
GREEN = HexColor("#059669")
RED = HexColor("#dc2626")
BORDER = HexColor("#e5e7eb")


def clean_html(text):
    """Strip HTML tags from AI-generated markdown content."""
    clean = re.sub(r'<[^>]+>', '', text)
    clean = clean.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    return clean.strip()


def generate_pdf(stats, anomaly_results, prediction_results, ai_summary):
    """Generate a complete PDF report and return as bytes."""
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20*mm,
        leftMargin=20*mm,
        topMargin=20*mm,
        bottomMargin=20*mm
    )

    styles = getSampleStyleSheet()
    elements = []

    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=26,
        textColor=PURPLE,
        spaceAfter=4,
        fontName="Helvetica-Bold"
    )

    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=12,
        textColor=TEXT_MUTED,
        spaceAfter=16
    )

    h2_style = ParagraphStyle(
        "H2",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=PURPLE,
        spaceBefore=16,
        spaceAfter=14,
        fontName="Helvetica-Bold"
    )

    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        textColor=TEXT_DARK,
        spaceAfter=6,
        leading=16
    )

    muted_style = ParagraphStyle(
        "Muted",
        parent=styles["Normal"],
        fontSize=9,
        textColor=TEXT_MUTED,
        spaceAfter=4
    )

    # ── HEADER ──
    elements.append(Paragraph("DataSense AI", title_style))
    elements.append(Paragraph("Automated Data Analysis Report", subtitle_style))
    elements.append(HRFlowable(width="100%", thickness=2, color=PURPLE))
    elements.append(Spacer(1, 12))

    # ── DATASET OVERVIEW ──
    elements.append(Paragraph("Dataset Overview", h2_style))

    overview_data = [
        ["Metric", "Value"],
        ["Filename", stats.get("filename", "N/A")],
        ["File Size", stats.get("file_size", "N/A")],
        ["Total Rows", str(stats.get("rows", "N/A"))],
        ["Total Columns", str(stats.get("columns", "N/A"))],
        ["Missing Values", str(sum(stats.get("missing_values", {}).values()))],
    ]

    overview_table = Table(overview_data, colWidths=[60*mm, 110*mm])
    overview_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PURPLE),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("BACKGROUND", (0, 1), (-1, -1), LIGHT_BG),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, LIGHT_BG]),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("TEXTCOLOR", (0, 1), (0, -1), TEXT_MUTED),
        ("TEXTCOLOR", (1, 1), (1, -1), TEXT_DARK),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("ROWPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(overview_table)
    elements.append(Spacer(1, 12))

    # ── MISSING VALUES ──
    elements.append(Spacer(1, 14))
    elements.append(Paragraph("Missing Values per Column", h2_style))

    missing_data = [["Column", "Missing Count", "Status"]]
    for col, count in stats.get("missing_values", {}).items():
        if count == 0:
            status = "Clean"
        elif count < 10:
            status = "Few missing"
        else:
            status = "Many missing"
        missing_data.append([col, str(count), status])

    missing_table = Table(missing_data, colWidths=[70*mm, 45*mm, 55*mm])
    missing_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PURPLE),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, LIGHT_BG]),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("ROWPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TEXTCOLOR", (2, 1), (2, -1), GREEN),
    ]))
    elements.append(missing_table)
    elements.append(Spacer(1, 12))

    # ── NUMERIC SUMMARY ──
    if stats.get("numeric_summary"):
        elements.append(Spacer(1, 14))
        elements.append(Paragraph("Numeric Summary", h2_style))

        numeric_cols = list(stats["numeric_summary"].keys())
        stat_rows_keys = ["count", "mean", "std", "min", "25%", "50%", "75%", "max"]

        header_row = ["Stat"] + numeric_cols
        data_rows = []
        for stat_key in stat_rows_keys:
            row = [stat_key]
            for col in numeric_cols:
                val = stats["numeric_summary"][col].get(stat_key, "N/A")
                row.append(str(val) if val != "N/A" else "N/A")
            data_rows.append(row)

        numeric_data = [header_row] + data_rows
        col_width = 160*mm / (len(numeric_cols) + 1)
        numeric_table = Table(numeric_data,
                               colWidths=[col_width] * (len(numeric_cols) + 1))
        numeric_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PURPLE),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("FONTSIZE", (0, 1), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, LIGHT_BG]),
            ("TEXTCOLOR", (0, 1), (0, -1), LIGHT_PURPLE),
            ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("ROWPADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        elements.append(numeric_table)
        elements.append(Spacer(1, 12))

    # ── ANOMALY DETECTION ──
        elements.append(Spacer(1, 16))
        elements.append(Paragraph("Anomaly Detection", h2_style))
        elements.append(Paragraph("&nbsp;", body_style))

    if anomaly_results.get("total_anomalies", 0) == 0:
        elements.append(Paragraph(
            "No anomalies detected — data looks clean!",
            ParagraphStyle("Green", parent=body_style, textColor=GREEN)
        ))
    else:
        elements.append(Paragraph(
            f"Warning: Found {anomaly_results['total_anomalies']} anomalous rows "
            f"out of {anomaly_results['total_rows']} total.",
            ParagraphStyle("Red", parent=body_style, textColor=RED)
        ))

        if anomaly_results.get("summary"):
            anomaly_header = ["Column", "Outliers", "Normal Range", "Outlier Range"]
            anomaly_rows_data = []
            for item in anomaly_results["summary"]:
                anomaly_rows_data.append([
                    item["column"],
                    str(item["count"]),
                    f"{item['lower_fence']} to {item['upper_fence']}",
                    f"{item['min_outlier']} to {item['max_outlier']}"
                ])

            anomaly_table_data = [anomaly_header] + anomaly_rows_data
            anomaly_table = Table(anomaly_table_data,
                                   colWidths=[40*mm, 25*mm, 50*mm, 50*mm])
            anomaly_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), PURPLE),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("FONTSIZE", (0, 1), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("ROWPADDING", (0, 0), (-1, -1), 6),
                ("TEXTCOLOR", (3, 1), (3, -1), RED),
            ]))
            elements.append(anomaly_table)

    elements.append(Spacer(1, 12))

    # ── TREND PREDICTIONS ──
    elements.append(Spacer(1, 14))
    elements.append(Paragraph("Trend Predictions", h2_style))
    elements.append(Paragraph(
        f"Model: {prediction_results.get('model_name', 'N/A')} "
        f"({prediction_results.get('rows_used', 0)} rows analyzed)",
        muted_style
    ))

    if prediction_results.get("predictions"):
        pred_header = ["Column", "Current Avg", "Next Predicted",
                       "Trend", "R2 Score", "Confidence"]
        pred_rows_data = []
        for pred in prediction_results["predictions"]:
            trend = pred["trend"]
            trend = trend.replace("📈 ", "").replace("📉 ", "").replace("➡️ ", "")
            trend = re.sub(r'[^\x00-\x7F]', '', trend).strip()
            # remove any remaining emoji
            trend = re.sub(r'[^\x00-\x7F]', '', trend).strip()
            pred_rows_data.append([
                pred["column"],
                str(pred["current_mean"]),
                str(pred["next_predicted"]),
                trend,
                str(pred["r2_score"]),
                pred["confidence"]
            ])

        pred_table_data = [pred_header] + pred_rows_data
        pred_table = Table(pred_table_data,
                            colWidths=[35*mm, 28*mm, 30*mm, 22*mm, 20*mm, 25*mm])
        pred_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PURPLE),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("FONTSIZE", (0, 1), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, LIGHT_BG]),
            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("ROWPADDING", (0, 0), (-1, -1), 6),
            ("TEXTCOLOR", (2, 1), (2, -1), GREEN),
        ]))
        elements.append(pred_table)

    elements.append(Spacer(1, 12))

    # ── AI SUMMARY ──
    elements.append(Spacer(1, 16))
    elements.append(HRFlowable(width="100%", thickness=1, color=BORDER))
    elements.append(Spacer(1, 8))
    elements.append(Paragraph("AI Analysis Summary", h2_style))

    summary_heading_style = ParagraphStyle(
        "SummaryHeading",
        parent=body_style,
        fontSize=11,
        textColor=PURPLE,
        spaceBefore=12,
        spaceAfter=4,
        fontName="Helvetica-Bold"
    )

    # parse HTML tags directly since markdown already converted the content
    if ai_summary:
        # split by HTML tags to process each element
        tag_pattern = re.compile(r'<(/?)(h[123456]|p|li|ul|ol|br)[^>]*>')
        parts = tag_pattern.split(ai_summary)

        # simpler approach — use regex to extract content by tag type
        # extract h2 headings
        h2_matches = re.findall(r'<h[123456][^>]*>(.*?)</h[123456]>', ai_summary, re.DOTALL)
        # extract paragraphs
        p_matches = re.findall(r'<p[^>]*>(.*?)</p>', ai_summary, re.DOTALL)
        # extract list items
        li_matches = re.findall(r'<li[^>]*>(.*?)</li>', ai_summary, re.DOTALL)

        # rebuild in order by processing the raw HTML sequentially
        # split into chunks by opening tags
        chunks = re.split(r'(</?h[123456][^>]*>|<p[^>]*>|</p>|<li[^>]*>|</li>|<ul[^>]*>|<ol[^>]*>)', ai_summary)
        current_type = "p"
        for chunk in chunks:
            chunk = chunk.strip()
            if not chunk:
                continue

            # detect tag type
            if re.match(r'<h[123456][^>]*>', chunk):
                current_type = "heading"
                continue
            elif re.match(r'<p[^>]*>', chunk):
                current_type = "p"
                continue
            elif re.match(r'<li[^>]*>', chunk):
                current_type = "li"
                continue
            elif re.match(r'<ul[^>]*>', chunk) or re.match(r'<ol[^>]*>', chunk):
                current_type = "list_start"
                elements.append(Spacer(1, 4))
                continue
            elif re.match(r'</h[123456]>', chunk) or re.match(r'</li>', chunk):
                elements.append(Spacer(1, 2))
                continue
            elif re.match(r'</p>', chunk):
                elements.append(Spacer(1, 4))
                continue

            # clean the content
            clean = re.sub(r'<[^>]+>', '', chunk)
            clean = clean.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>').replace('&#39;', "'")
            clean = re.sub(r'[^\x00-\x7F]', '', clean).strip()

            if not clean:
                continue

            if current_type == "heading":
                elements.append(Spacer(1, 10))
                elements.append(Paragraph(f"<b>{clean}</b>", summary_heading_style))
            elif current_type == "li":
                elements.append(Paragraph(f"- {clean}", body_style))
            else:
                elements.append(Paragraph(clean, body_style))
    else:
        elements.append(Paragraph("AI summary not available.", body_style))

    # ── FOOTER ──
    elements.append(Spacer(1, 20))
    elements.append(HRFlowable(width="100%", thickness=1, color=BORDER))
    elements.append(Spacer(1, 6))
    elements.append(Paragraph(
        "Generated by DataSense AI  |  Powered by Groq + Llama 3.3",
        ParagraphStyle("Footer", parent=muted_style, alignment=TA_CENTER)
    ))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()