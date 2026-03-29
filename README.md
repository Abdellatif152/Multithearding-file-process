# ⚡ MultiThread File Processor

A full-stack Streamlit web application that processes CSV, TXT, and PDF files
in parallel using `concurrent.futures.ThreadPoolExecutor`.

---

## 📁 Project Structure

```
multithread_file_processor/
│
├── app.py               ← Main Streamlit application
├── requirements.txt     ← Python dependencies
├── .streamlit/
│   └── config.toml      ← Streamlit theme config
├── sample_data/
│   ├── sample.txt
│   ├── sample.csv
│   └── README_samples.md
└── README.md            ← This file
```

---

## 🚀 Quick Start

### 1. Create a virtual environment (recommended)
```bash
python -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the app
```bash
streamlit run app.py
```

The app will open automatically at **http://localhost:8501**

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `streamlit` | Web UI framework |
| `pandas` | CSV reading & data manipulation |
| `plotly` | Interactive charts |
| `pdfplumber` | PDF text extraction |
| `vaderSentiment` | Sentiment analysis |
| `tqdm` | Progress tracking |
| `openpyxl` | Excel support (optional) |

> **Alternative PDF backend:** You can also use `PyMuPDF` (`pip install PyMuPDF`).
> The app auto-detects whichever is installed.

---

## 🧩 Features

### Tab 1 — 🔍 Text Search
- Search a keyword/phrase across all files simultaneously
- Case-sensitive toggle
- Returns: File, Type, Line number, Context snippet, Occurrence count
- Export results as CSV

### Tab 2 — 📊 File Statistics
- Word count, character count, line count, paragraph count, file size
- Interactive Plotly bar charts and scatter plots
- Export statistics as CSV

### Tab 3 — 💬 Sentiment Analysis
- VADER-powered sentiment scoring (Compound / Positive / Neutral / Negative)
- Optional keyword filtering
- Pie chart + Box plot distribution
- Top most frequent words
- Export results as CSV

### Tab 4 — 🗃️ Merge to JSON
- Converts any number of CSV + TXT + PDF files into one unified JSON
- CSV → records array, TXT → lines array, PDF → pages array
- Configurable indentation and metadata
- Download the merged JSON file

---

## ⚙️ Configuration

Edit `.streamlit/config.toml` to change theme or server settings.

### Max Workers
By default: `min(12, os.cpu_count() * 4)`
To change it, edit line near top of `app.py`:
```python
MAX_WORKERS = 12  # or any number you prefer
```

---

## 🗂️ Sample Data

The `sample_data/` folder contains example files you can use to test the app immediately.

---

## 🛠️ Troubleshooting

| Problem | Solution |
|---|---|
| PDF not reading | Install `pdfplumber`: `pip install pdfplumber` |
| Sentiment tab disabled | Install VADER: `pip install vaderSentiment` |
| Charts not showing | Install Plotly: `pip install plotly` |
| Port already in use | Run: `streamlit run app.py --server.port 8502` |

---

## 📄 License
MIT — free to use and modify.
