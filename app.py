import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_session import Session
from dotenv import load_dotenv
import os
import tempfile
import plotly
import plotly.express as px
import json
import plotly.graph_objects as go
from ai_analyst import generate_auto_summary, chat_with_data, AI_ERROR_SENTINEL
import markdown as md
from anomaly_detector import detect_anomalies
from predictor import predict_trends
from pdf_generator import generate_pdf
from flask import send_file
import io
from ai_analyst import generate_auto_summary, chat_with_data, generate_cleaning_suggestions, AI_ERROR_SENTINEL

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", os.urandom(24))

# dedicated session folder — avoids Windows temp folder permission issues
SESSION_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flask_session")
os.makedirs(SESSION_DIR, exist_ok=True)

app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_FILE_DIR"] = SESSION_DIR
app.config["SESSION_PERMANENT"] = False
Session(app)

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"csv"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max upload
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    """Check if uploaded file is a CSV."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def generate_charts(df, numeric_cols, text_cols):
    charts = []

    dark_layout = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.03)",
        font=dict(color="#e2e8f0", family="Segoe UI"),
        xaxis=dict(
            gridcolor="rgba(255,255,255,0.06)",
            linecolor="rgba(255,255,255,0.1)",
            automargin=True
        ),
        yaxis=dict(
            gridcolor="rgba(255,255,255,0.06)",
            linecolor="rgba(255,255,255,0.1)",
            automargin=True
        ),
        margin=dict(l=40, r=20, t=60, b=40),
        autosize=True
    )

    # exclude date columns
    date_cols = [col for col in df.columns
                 if "date" in col.lower() or "time" in col.lower()]
    non_date_numeric = [col for col in numeric_cols if col not in date_cols]
    clean_text_cols = [col for col in text_cols if col not in date_cols]

    # 1. Histograms for numeric columns
    for col in non_date_numeric[:4]:
        values = df[col].dropna().tolist()
        fig = go.Figure(data=[
            go.Histogram(
                x=values,
                marker_color="#6366f1",
                marker_line_color="rgba(99,102,241,0.3)",
                marker_line_width=1
            )
        ])
        fig.update_layout(title=f"Distribution of {col}", **dark_layout)
        charts.append({
            "title": f"Distribution of {col}",
            "type": "histogram",
            "json": json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
        })

    # 2. Bar charts for text columns
    for col in clean_text_cols[:3]:
        value_counts = df[col].value_counts()
        fig = go.Figure(data=[
            go.Bar(
                x=value_counts.index.tolist(),
                y=value_counts.values.tolist(),
                marker_color="#a78bfa"
            )
        ])
        fig.update_layout(title=f"{col} Distribution", **dark_layout)
        charts.append({
            "title": f"{col} Distribution",
            "type": "bar",
            "json": json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
        })

    # 3. Donut chart for rating/score columns
    rating_cols = [col for col in numeric_cols
                   if "rating" in col.lower() or "score" in col.lower()]
    for col in rating_cols[:1]:
        value_counts = df[col].round(0).astype(int).value_counts().sort_index()
        fig = go.Figure(data=[
            go.Pie(
                labels=[f"⭐ {v}" for v in value_counts.index.tolist()],
                values=value_counts.values.tolist(),
                hole=0.5,
                marker=dict(
                    colors=["#6366f1", "#a78bfa", "#38bdf8", "#34d399", "#fbbf24"]
                ),
                textinfo="percent+label",
                textfont=dict(color="#e2e8f0")
            )
        ])
        fig.update_layout(
            title=f"{col} Distribution",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.03)",
            font=dict(color="#e2e8f0", family="Segoe UI"),
            margin=dict(l=20, r=20, t=60, b=20),
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#e2e8f0")),
            autosize=True
        )
        charts.append({
            "title": f"{col} Distribution",
            "type": "donut",
            "json": json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
        })

    # 4. Scatter plot
    if len(non_date_numeric) >= 2:
        fig = go.Figure(data=[
            go.Scatter(
                x=df[non_date_numeric[0]].tolist(),
                y=df[non_date_numeric[1]].tolist(),
                mode="markers",
                marker=dict(color="#38bdf8", opacity=0.7, size=6)
            )
        ])
        fig.update_layout(
            title=f"Correlation: {non_date_numeric[0]} vs {non_date_numeric[1]}",
            xaxis_title=non_date_numeric[0],
            yaxis_title=non_date_numeric[1],
            **dark_layout
        )
        charts.append({
            "title": f"Correlation: {non_date_numeric[0]} vs {non_date_numeric[1]}",
            "type": "scatter",
            "json": json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
        })

    # 5. Correlation heatmap
    if len(non_date_numeric) >= 3:
        corr_matrix = df[non_date_numeric].corr().round(2)
        cols = corr_matrix.columns.tolist()
        z_values = corr_matrix.values.tolist()
        text_values = [[str(val) for val in row] for row in z_values]
        fig = go.Figure(data=[
            go.Heatmap(
                z=z_values,
                x=cols,
                y=cols,
                text=text_values,
                texttemplate="%{text}",
                textfont=dict(color="#e2e8f0", size=11),
                colorscale=[
                    [0.0, "#1e1b4b"],
                    [0.25, "#3730a3"],
                    [0.5, "#4f46e5"],
                    [0.75, "#818cf8"],
                    [1.0, "#c7d2fe"]
                ],
                zmin=-1, zmax=1,
                showscale=True,
                colorbar=dict(
                    tickfont=dict(color="#e2e8f0"),
                    bgcolor="rgba(0,0,0,0)"
                )
            )
        ])
        fig.update_layout(
            title="Correlation Heatmap",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.03)",
            font=dict(color="#e2e8f0", family="Segoe UI"),
            margin=dict(l=60, r=20, t=60, b=60),
            xaxis=dict(gridcolor="rgba(255,255,255,0.06)", tickfont=dict(color="#e2e8f0")),
            yaxis=dict(gridcolor="rgba(255,255,255,0.06)", tickfont=dict(color="#e2e8f0")),
            autosize=True
        )
        charts.append({
            "title": "Correlation Heatmap",
            "type": "heatmap",
            "json": json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
        })

        # 6. Box plots for numeric columns (shows distribution + outliers beautifully)
        if len(non_date_numeric) >= 2:
            fig = go.Figure()
            for col in non_date_numeric[:4]:
                fig.add_trace(go.Box(
                    y=df[col].tolist(),
                    name=col,
                    marker_color="#6366f1",
                    line_color="#a78bfa",
                    fillcolor="rgba(99,102,241,0.2)",
                    boxmean=True   # show mean as dashed line
                ))
            fig.update_layout(
                title="Distribution Comparison (Box Plot)",
                showlegend=True,
                **dark_layout
            )
            charts.append({
                "title": "Distribution Comparison",
                "type": "boxplot",
                "json": json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
            })

        # 7. Grouped bar chart — category vs numeric (if both exist)
        if clean_text_cols and non_date_numeric:
            cat_col = clean_text_cols[0]
            num_col = non_date_numeric[0]
            grouped = df.groupby(cat_col)[num_col].mean().round(2).reset_index()
            fig = go.Figure(data=[
                go.Bar(
                    x=grouped[cat_col].tolist(),
                    y=grouped[num_col].tolist(),
                    marker=dict(
                        color=grouped[num_col].tolist(),
                        colorscale=[[0, "#4f46e5"], [0.5, "#a78bfa"], [1, "#38bdf8"]],
                        showscale=False
                    )
                )
            ])
            fig.update_layout(
                title=f"Average {num_col} by {cat_col}",
                xaxis_title=cat_col,
                yaxis_title=f"Avg {num_col}",
                **dark_layout
            )
            charts.append({
                "title": f"Average {num_col} by {cat_col}",
                "type": "grouped_bar",
                "json": json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
            })

    # 8. Line chart for date + numeric
    if date_cols and non_date_numeric:
        try:
            df_sorted = df.copy()
            df_sorted[date_cols[0]] = pd.to_datetime(df_sorted[date_cols[0]])
            df_sorted = df_sorted.sort_values(date_cols[0])
            fig = go.Figure(data=[
                go.Scatter(
                    x=df_sorted[date_cols[0]].astype(str).tolist(),
                    y=df_sorted[non_date_numeric[0]].tolist(),
                    mode="lines",
                    line=dict(color="#34d399", width=2)
                )
            ])
            fig.update_layout(
                title=f"{non_date_numeric[0]} Over Time",
                **dark_layout
            )
            charts.append({
                "title": f"{non_date_numeric[0]} Over Time",
                "type": "line",
                "json": json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
            })
        except Exception:
            pass

    return charts

@app.route("/")
def index():
    error = request.args.get("error")
    return render_template("index.html", error=error)


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return redirect(url_for("index", error="no_file"))

    file = request.files["file"]

    if file.filename == "":
        return redirect(url_for("index", error="no_file"))
    
    if not allowed_file(file.filename):
        return redirect(url_for("index", error="wrong_type"))

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
    file.save(filepath)
    session["filepath"] = filepath
    session["filename"] = file.filename
    return redirect(url_for("dashboard"))

@app.route("/dashboard")
def dashboard():
    if "filepath" not in session:
        return redirect(url_for("index"))

    filepath = session["filepath"]

    try:
        df = pd.read_csv(filepath)

        file_size_bytes = os.path.getsize(filepath)
        if file_size_bytes < 1024:
            file_size = f"{file_size_bytes} B"
        elif file_size_bytes < 1024 * 1024:
            file_size = f"{file_size_bytes / 1024:.1f} KB"
        else:
            file_size = f"{file_size_bytes / (1024 * 1024):.1f} MB"

        stats = {
            "filename": session["filename"],
            "file_size": file_size,
            "rows": df.shape[0],
            "columns": df.shape[1],
            "column_names": df.columns.tolist(),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "missing_values": df.isnull().sum().to_dict(),
            "preview": df.head(5).to_dict(orient="records"),
        }

        numeric_cols = df.select_dtypes(include="number").columns.tolist()
        date_cols = [col for col in df.columns
                     if "date" in col.lower() or "time" in col.lower()]
        text_cols = [col for col in df.select_dtypes(
            include=["object", "str"]).columns.tolist()
                     if col not in date_cols]

        if numeric_cols:
            stats["numeric_summary"] = df[numeric_cols].describe().round(2).to_dict()
        else:
            stats["numeric_summary"] = {}

        # generate charts
        charts = generate_charts(df, numeric_cols, text_cols)

        # detect anomalies
        anomaly_results = detect_anomalies(df)

        # predict trends
        prediction_results = predict_trends(df)

        # generate AI summary (cache in session so it doesn't regenerate every refresh)
        if "ai_summary" not in session or session.get("summary_file") != session["filename"]:
            df_sample = df.head(10).to_string(index=False)
            raw_summary = generate_auto_summary(stats, df_sample)
            if raw_summary != AI_ERROR_SENTINEL:
                session["ai_summary"] = md.markdown(raw_summary, extensions=["nl2br"])
            else:
                session["ai_summary"] = '<p style="color:#f87171">⚠️ AI summary unavailable. Please try again.</p>'
            session["summary_file"] = session["filename"]
            session.modified = True

        ai_summary = session.get("ai_summary", "")

        # generate cleaning suggestions (cached like summary)
        if "cleaning_suggestions" not in session or session.get("summary_file") != session["filename"]:
            df_sample = df.head(10).to_string(index=False)
            raw_suggestions = generate_cleaning_suggestions(stats, df_sample)
            if raw_suggestions != AI_ERROR_SENTINEL:
                session["cleaning_suggestions"] = md.markdown(raw_suggestions, extensions=["nl2br"])
            else:
                session["cleaning_suggestions"] = '<p style="color:#f87171">⚠️ Suggestions unavailable.</p>'
            session.modified = True

        cleaning_suggestions = session.get("cleaning_suggestions", "")

        # initialize chat history for this file
        if "data_chat" not in session or session.get("chat_file") != session["filename"]:
            session["data_chat"] = []
            session["chat_file"] = session["filename"]
            session.modified = True

    except Exception as e:
        stats = {"error": str(e)}
        charts = []
        ai_summary = ""

    return render_template("dashboard.html",
                        stats=stats,
                        charts=charts,
                        ai_summary=ai_summary,
                        cleaning_suggestions=cleaning_suggestions,
                        chat_history=session.get("data_chat", []),
                        anomaly_results=anomaly_results,
                        prediction_results=prediction_results)

@app.route("/chat", methods=["POST"])
def chat():
    """Handle chat message about the data."""
    if "filepath" not in session:
        return redirect(url_for("index"))

    question = request.form.get("question", "").strip()
    if not question:
        return redirect(url_for("dashboard"))

    filepath = session["filepath"]
    df = pd.read_csv(filepath)

    file_size_bytes = os.path.getsize(filepath)
    file_size = f"{file_size_bytes / 1024:.1f} KB"

    stats = {
        "filename": session["filename"],
        "file_size": file_size,
        "rows": df.shape[0],
        "columns": df.shape[1],
        "column_names": df.columns.tolist(),
        "dtypes": df.dtypes.astype(str).to_dict(),
        "missing_values": df.isnull().sum().to_dict(),
        "preview": df.head(5).to_dict(orient="records"),
    }

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if numeric_cols:
        stats["numeric_summary"] = df[numeric_cols].describe().round(2).to_dict()
    else:
        stats["numeric_summary"] = {}

    df_sample = df.head(10).to_string(index=False)
    chat_history = session.get("data_chat", [])

    # get AI response
    response = chat_with_data(question, stats, df_sample, chat_history)

    if response == AI_ERROR_SENTINEL:
        formatted = '<span style="color:#f87171">⚠️ AI unavailable. Please try again.</span>'
    else:
        formatted = md.markdown(response, extensions=["nl2br"])

    # save to chat history
    chat_history.append({"role": "user", "content": question})
    chat_history.append({"role": "assistant", "content": formatted})
    session["data_chat"] = chat_history
    session.modified = True

    return redirect(url_for("dashboard") + "#chat-section")

@app.route("/reset")
def reset():
    """Clear session and start over."""
    session.clear()
    return redirect(url_for("index"))

@app.route("/simple")
def simple():
    return '''
    <form action="/upload" method="POST" enctype="multipart/form-data">
        <input type="file" name="file">
        <button type="submit">Upload</button>
    </form>
    '''
@app.route("/export-pdf")
def export_pdf():
    """Generate and download PDF report."""
    if "filepath" not in session:
        return redirect(url_for("index"))

    filepath = session["filepath"]

    try:
        df = pd.read_csv(filepath)

        file_size_bytes = os.path.getsize(filepath)
        file_size = f"{file_size_bytes / 1024:.1f} KB"

        stats = {
            "filename": session["filename"],
            "file_size": file_size,
            "rows": df.shape[0],
            "columns": df.shape[1],
            "column_names": df.columns.tolist(),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "missing_values": df.isnull().sum().to_dict(),
            "preview": df.head(5).to_dict(orient="records"),
        }

        numeric_cols = df.select_dtypes(include="number").columns.tolist()
        if numeric_cols:
            stats["numeric_summary"] = df[numeric_cols].describe().round(2).to_dict()
        else:
            stats["numeric_summary"] = {}

        anomaly_results = detect_anomalies(df)
        prediction_results = predict_trends(df)
        ai_summary = session.get("ai_summary", "AI summary not available.")


        pdf_bytes = generate_pdf(stats, anomaly_results,
                                  prediction_results, ai_summary)

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"datasense_report_{stats['filename'].replace('.csv', '')}.pdf"
        )

    except Exception as e:
        print(f"PDF generation error: {e}")
        return redirect(url_for("dashboard"))

if __name__ == "__main__":
    app.run(debug=False, port=8080)