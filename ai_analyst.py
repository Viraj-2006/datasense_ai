import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
AI_ERROR_SENTINEL = "__AI_ERROR__"


def build_data_context(stats, df_sample):
    """Build a rich context string about the dataset for the AI."""
    context = f"""
Dataset: {stats['filename']}
Size: {stats['rows']} rows × {stats['columns']} columns
File size: {stats['file_size']}

Columns and types:
{chr(10).join([f"  - {col}: {dtype}" for col, dtype in stats['dtypes'].items()])}

Missing values:
{chr(10).join([f"  - {col}: {count} missing" for col, count in stats['missing_values'].items()])}

Numeric summary:
"""
    if stats.get('numeric_summary'):
        for col, summary in stats['numeric_summary'].items():
            context += f"\n  {col}:"
            context += f"\n    mean={summary.get('mean', 'N/A')}"
            context += f"\n    min={summary.get('min', 'N/A')}"
            context += f"\n    max={summary.get('max', 'N/A')}"
            context += f"\n    std={summary.get('std', 'N/A')}"

    context += f"\n\nFirst 5 rows sample:\n{df_sample}"
    return context

def generate_cleaning_suggestions(stats, df_sample):
    """Generate AI-powered data cleaning suggestions."""
    
    # build a focused context about data quality issues
    issues = []
    
    for col, count in stats.get("missing_values", {}).items():
        if count > 0:
            pct = round(count / stats["rows"] * 100, 1)
            issues.append(f"- {col}: {count} missing values ({pct}%)")
    
    missing_text = "\n".join(issues) if issues else "No missing values found."
    
    dtypes_text = "\n".join([f"- {col}: {dtype}" 
                              for col, dtype in stats["dtypes"].items()])
    
    numeric_text = ""
    if stats.get("numeric_summary"):
        for col, summary in stats["numeric_summary"].items():
            numeric_text += f"\n- {col}: min={summary.get('min')}, max={summary.get('max')}, mean={summary.get('mean')}, std={summary.get('std')}"

    prompt = f"""You are an expert data scientist reviewing a dataset for quality issues.

Dataset: {stats['filename']}
Rows: {stats['rows']}, Columns: {stats['columns']}

Column types:
{dtypes_text}

Missing values:
{missing_text}

Numeric ranges:
{numeric_text}

Sample data:
{df_sample}

Provide specific, actionable data cleaning suggestions. Focus on:
1. **Missing Value Treatment** — how to handle any missing data
2. **Outlier Treatment** — based on the numeric ranges, flag suspicious values
3. **Data Type Issues** — any columns that might need type conversion
4. **Feature Engineering** — 2-3 new columns that could be derived from existing ones
5. **Data Quality Score** — rate this dataset from 1-10 and explain why

Be specific and use actual column names. Use ## for section headings and - for bullet points."""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are an expert data scientist who gives specific, actionable data cleaning advice."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=800
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"⚠️ Cleaning suggestions error: {e}")
        return AI_ERROR_SENTINEL

def generate_auto_summary(stats, df_sample):
    """Generate an AI analyst summary of the dataset."""
    data_context = build_data_context(stats, df_sample)

    prompt = f"""You are an expert data analyst. Analyze this dataset and provide a clear, 
insightful summary report. Be specific with numbers and findings.

{data_context}

Write a structured analysis using these EXACT markdown headings (use ## for each section):

## Dataset Overview
What this data appears to be about.

## Key Statistics
Most important numbers and what they mean. Use bullet points with - for each stat.

## Notable Patterns
Trends, distributions, or interesting findings. Use bullet points with -.

## Data Quality
Any concerns about missing values or anomalies.

## Top Insights
3 bullet points (using -) of the most actionable findings.

IMPORTANT: Use ## for section headings. Use - for bullet points. Keep it concise."""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are an expert data analyst who provides clear, accurate, and insightful analysis of datasets."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"⚠️ AI summary error: {e}")
        return AI_ERROR_SENTINEL


def chat_with_data(question, stats, df_sample, chat_history):
    """Answer a user's question about their data."""
    data_context = build_data_context(stats, df_sample)

    system_prompt = f"""You are an expert data analyst assistant. The user has uploaded a CSV dataset 
and wants to ask questions about it. Answer based on the data context provided.
Be specific, use actual numbers from the data, and keep answers concise.

DATA CONTEXT:
{data_context}"""

    messages = [{"role": "system", "content": system_prompt}]

    # include chat history for context
    for msg in chat_history[-6:]:   # last 6 messages to stay within token limits
        messages.append({
            "role": msg["role"],
            "content": msg["content"]
        })

    messages.append({"role": "user", "content": question})

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            max_tokens=500
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"⚠️ AI chat error: {e}")
        return AI_ERROR_SENTINEL