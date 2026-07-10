# 📊 DataSense AI

> **Intelligent Data Analysis Platform** — Upload any CSV and get instant AI-powered insights, interactive charts, anomaly detection, trend predictions, and downloadable PDF reports.

🌐 **Live Demo:** [datasense-ai-v0ou.onrender.com](https://datasense-ai-v0ou.onrender.com)

![Python](https://img.shields.io/badge/Python-3.11-blue?style=flat-square&logo=python)
![Flask](https://img.shields.io/badge/Flask-3.1-black?style=flat-square&logo=flask)
![Groq](https://img.shields.io/badge/AI-Groq%20%2B%20Llama%203.3-orange?style=flat-square)
![Plotly](https://img.shields.io/badge/Charts-Plotly-purple?style=flat-square)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Visit%20App-brightgreen?style=flat-square)](https://datasense-ai-v0ou.onrender.com)
---

## ✨ Features

| Feature | Description |
|---|---|
| 📁 **CSV Upload** | Drag & drop any CSV file with instant validation |
| 📈 **Auto Charts** | 12 intelligent chart types auto-selected based on data |
| 🤖 **AI Analysis** | Groq + Llama 3.3 generates a full analyst-style report |
| 🧹 **Cleaning Suggestions** | AI reviews data quality and suggests specific fixes |
| 💬 **Chat with Data** | Ask questions in plain English, get data-specific answers |
| 🚨 **Anomaly Detection** | IQR-based statistical outlier detection |
| 📉 **Trend Prediction** | Auto model selection (Linear Regression / Random Forest / XGBoost) |
| 📄 **PDF Export** | Download a complete professional report |
| 🌙 **Dark Mode** | Glassmorphism dark UI |

---

## 🖥️ Screenshots

### Upload Page
Clean drag-and-drop interface with feature overview.
![Upload Page](static/screenshots/screenshot_upload.png)

### Dashboard
12 auto-generated interactive Plotly charts with dark theme.
![Dashboard](static/screenshots/screenshot_dashboard.png)

### AI Analysis
Full analyst-style report with dataset overview, key statistics, patterns, and insights.
![AI Analysis](static/screenshots/screenshot_ai.png)


### PDF Report
Professional downloadable report with tables, anomaly results, predictions, and AI summary.
![PDF Report](static/screenshots/screenshot_pdf1.png)
![PDF Report](static/screenshots/screenshot_pdf2.png)
![PDF Report](static/screenshots/screenshot_pdf3.png)

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- A [Groq API key](https://console.groq.com) (free tier available)

### Installation

**1. Clone the repository**
```bash
git clone https://github.com/Viraj-2006/datasense_ai.git
cd datasense_ai
```

**2. Create and activate virtual environment**
```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Mac/Linux
source .venv/bin/activate
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Set up environment variables**

Create a `.env` file in the project root:
```
GROQ_API_KEY=your-groq-api-key-here
SECRET_KEY=your-random-secret-key-here
```

Generate a secret key:
```bash
python -c "import os; print(os.urandom(24).hex())"
```

**5. Run the app**
```bash
python app.py
```

Visit `http://127.0.0.1:8080` in your browser.

---

## 📁 Project Structure

```
datasense_ai/
│
├── app.py                  # Flask web server & routes
├── ai_analyst.py           # Groq AI integration (summary, chat, suggestions)
├── anomaly_detector.py     # IQR-based anomaly detection
├── predictor.py            # ML trend prediction (Linear/RF/XGBoost)
├── pdf_generator.py        # ReportLab PDF generation
│
├── templates/
│   ├── index.html          # Upload page
│   └── dashboard.html      # Main dashboard
│
├── uploads/                # Uploaded CSV files (gitignored)
├── flask_session/          # Server-side sessions (gitignored)
│
├── requirements.txt
├── Procfile                # For Render deployment
└── .env                    # API keys (gitignored)
```

---

## 🧠 Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python, Flask, Flask-Session |
| **AI** | Groq API, Llama 3.3-70b-versatile |
| **Data Analysis** | pandas, NumPy |
| **Machine Learning** | scikit-learn (Linear Regression, Random Forest) |
| **Charts** | Plotly (interactive, dark-themed) |
| **PDF Generation** | ReportLab |
| **Frontend** | HTML, CSS, JavaScript, Jinja2 |
| **Deployment** | Render + Gunicorn |

---

## 📊 Chart Types Generated

DataSense AI automatically selects the most appropriate chart for each column:

- **Histograms** — numeric column distributions
- **Bar Charts** — categorical column value counts
- **Donut Chart** — rating/score columns
- **Scatter Plot** — correlation between two numeric columns
- **Correlation Heatmap** — relationships across all numeric columns
- **Box Plot** — distribution comparison across columns
- **Grouped Bar** — average numeric value by category
- **Line Chart** — trends over time (auto-detected date columns)

---

## 🤖 AI Features in Detail

### Auto Summary
Groq reads your dataset stats and generates a structured report covering:
- Dataset overview
- Key statistics
- Notable patterns
- Data quality assessment
- Top 3 actionable insights

### Chat with Data
Ask natural language questions about your data:
- *"Which product has the highest average revenue?"*
- *"What are the key trends?"*
- *"Are there any anomalies in the pricing data?"*

### Cleaning Suggestions
AI reviews your data and recommends:
- Missing value treatment strategies
- Outlier handling approaches
- Data type conversions
- New features to engineer
- Data quality score (1-10)

---

## 🚨 Anomaly Detection

Uses the **IQR (Interquartile Range)** method:

```
Lower fence = Q1 - (1.5 × IQR)
Upper fence = Q3 + (1.5 × IQR)
Any value outside these fences = anomaly
```

Same statistical method used in box plots and Excel.

---

## 📈 Trend Prediction

Auto-selects the best model based on dataset size:

| Rows | Model |
|---|---|
| < 200 | Linear Regression |
| 200 – 5,000 | Random Forest |
| > 5,000 | XGBoost |

Reports R² score and MAE with confidence rating (High/Medium/Low).

---

## 🌐 Deployment

### Deploy to Render (Free)

1. Push your code to GitHub
2. Go to [render.com](https://render.com) → New Web Service
3. Connect your GitHub repository
4. Set these environment variables in Render dashboard:
   - `GROQ_API_KEY`
   - `SECRET_KEY`
5. Build command: `pip install -r requirements.txt`
6. Start command: `gunicorn app:app`

---

## 🔒 Security Notes

- API keys stored in `.env` (never committed to Git)
- Flask sessions use cryptographic signing
- File uploads validated (CSV only, 16MB max)
- Server-side session storage (no sensitive data in cookies)

---

## 📝 License

MIT License — feel free to use, modify, and distribute.

---

## 👨‍💻 Author

Built by **Viraj** as a Python learning project.

*From Python tutorial → deployed full-stack AI web app in one mentorship arc.*

---

## 🙏 Acknowledgements

- [Groq](https://groq.com) — blazing fast LLM inference
- [Plotly](https://plotly.com) — beautiful interactive charts
- [ReportLab](https://www.reportlab.com) — PDF generation
- [Flask](https://flask.palletsprojects.com) — lightweight web framework
