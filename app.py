"""
MultiThread File Processor — v3 (Sentiment Removed)
====================================================
* Removed Sentiment Analysis tab completely
* Clean 3-tab interface: Search, Statistics, Merge to JSON
"""

import streamlit as st
import pandas as pd
import os
import io
import json
import time
import logging
import collections
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

# ── Optional imports with graceful fallback ───────────────────────────────────
try:
    import pdfplumber
    PDF_BACKEND = "pdfplumber"
except ImportError:
    pdfplumber = None
    PDF_BACKEND = None

try:
    import fitz  # PyMuPDF
    if PDF_BACKEND is None:
        PDF_BACKEND = "pymupdf"
except ImportError:
    fitz = None

try:
    import plotly.express as px
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("MTFP")

MAX_WORKERS = min(12, (os.cpu_count() or 2) * 4)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="MultiThread File Processor",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════════════════════
# CSS (unchanged)
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Syne:wght@400;700;800&display=swap');

:root {
    --bg:      #0d0f14;
    --surface: #13161e;
    --card:    #1a1e2a;
    --border:  #252a38;
    --accent:  #00e5ff;
    --purple:  #7c3aed;
    --amber:   #f59e0b;
    --text:    #e2e8f0;
    --muted:   #64748b;
    --red:     #ef4444;
    --green:   #22c55e;
}

html, body, .stApp { background: var(--bg) !important; color: var(--text); font-family: 'Syne', sans-serif; }

[data-testid="stSidebar"] { background: var(--surface) !important; border-right: 1px solid var(--border); }
[data-testid="stSidebar"] * { color: var(--text) !important; }

.app-header {
    text-align: center; padding: 2rem 0 1.5rem;
    border-bottom: 1px solid var(--border); margin-bottom: 1.5rem;
}
.app-header h1 {
    font-family: 'Syne', sans-serif; font-weight: 800; font-size: 2.6rem; margin: 0;
    background: linear-gradient(90deg, var(--accent), var(--purple));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.app-header p { color: var(--muted); font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; margin-top: 0.4rem; }

[data-testid="stTabs"] [role="tablist"] {
    gap: 0.4rem; background: var(--surface);
    padding: 0.4rem; border-radius: 10px; border: 1px solid var(--border);
}
[data-testid="stTabs"] [role="tab"] {
    background: transparent !important; color: var(--muted) !important;
    border-radius: 7px !important; font-family: 'Syne',sans-serif !important; font-weight: 700 !important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
    background: linear-gradient(135deg, var(--purple), var(--accent)) !important; color: #fff !important;
}

.m-row { display: grid; grid-template-columns: repeat(auto-fit,minmax(150px,1fr)); gap: 0.8rem; margin: 1rem 0; }
.m-card {
    background: var(--card); border: 1px solid var(--border); border-radius: 10px;
    padding: 1rem; text-align: center; transition: border-color .2s;
}
.m-card:hover { border-color: var(--accent); }
.m-card .v { font-size: 1.6rem; font-weight: 800; font-family: 'JetBrains Mono',monospace; color: var(--accent); }
.m-card .l { font-size: 0.72rem; color: var(--muted); margin-top: 0.25rem; }

.box-info { background: rgba(0,229,255,.07); border-left: 3px solid var(--accent); border-radius: 0 8px 8px 0; padding: .7rem 1rem; margin: .7rem 0; font-size: .86rem; }
.box-warn { background: rgba(245,158,11,.07); border-left: 3px solid var(--amber); border-radius: 0 8px 8px 0; padding: .7rem 1rem; margin: .7rem 0; font-size: .86rem; color: var(--amber); }
.box-err  { background: rgba(239,68,68,.07);  border-left: 3px solid var(--red);   border-radius: 0 8px 8px 0; padding: .7rem 1rem; margin: .7rem 0; font-size: .86rem; color: var(--red); }

.tc-wrap { display:flex; gap:.8rem; margin:1rem 0; flex-wrap:wrap; }
.tc-card { flex:1; min-width:170px; background:var(--card); border:1px solid var(--border); border-radius:10px; padding:1rem; text-align:center; }
.tc-card.s { border-color: var(--amber); }
.tc-card.m { border-color: var(--green); }
.tc-val { font-size:1.5rem; font-weight:800; font-family:'JetBrains Mono',monospace; }
.tc-card.s .tc-val { color: var(--amber); }
.tc-card.m .tc-val { color: var(--green); }
.tc-lbl { font-size: .72rem; color: var(--muted); margin-top:.25rem; }
.speedup { background: linear-gradient(135deg,var(--purple),var(--accent)); border-radius:8px; padding:.5rem 1rem; font-weight:700; color:#fff; text-align:center; margin-top:.5rem; }

.sec { font-family:'Syne',sans-serif; font-weight:800; font-size:1rem; color:var(--accent); margin:1.2rem 0 .6rem; display:flex; align-items:center; gap:.5rem; }
.sec::after { content:''; flex:1; height:1px; background:var(--border); }

.stButton>button {
    background: linear-gradient(135deg,var(--purple),var(--accent)) !important;
    color: #fff !important; border: none !important; border-radius: 8px !important;
    font-family: 'Syne',sans-serif !important; font-weight: 700 !important;
}
.stDownloadButton>button {
    background: var(--card) !important; color: var(--accent) !important;
    border: 1px solid var(--accent) !important; border-radius: 8px !important;
    font-family: 'Syne',sans-serif !important; font-weight: 700 !important;
}
.stProgress > div > div { background: var(--accent) !important; }
.stTextInput input, .stSelectbox select, .stNumberInput input {
    background: var(--card) !important; border: 1px solid var(--border) !important;
    color: var(--text) !important; border-radius: 8px !important;
}
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# HEADER
# ══════════════════════════════════════════════════════════════════════════════
st.markdown(f"""
<div class="app-header">
  <h1>⚡ MultiThread File Processor</h1>
  <p>concurrent.futures.ThreadPoolExecutor · max_workers={MAX_WORKERS} · CSV · TXT · PDF</p>
</div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════════════════════════
if "file_store" not in st.session_state:
    st.session_state.file_store = {}   # { filename: bytes }

# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR (updated - removed VADER status)
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## ⚙️ Configuration")
    st.markdown("---")

    mode = st.radio("Input Mode", ["📁 Upload Files", "📂 Folder Path"], index=0)

    if mode == "📁 Upload Files":
        uploads = st.file_uploader(
            "Upload Files (CSV, TXT, PDF)",
            type=["csv", "txt", "pdf"],
            accept_multiple_files=True,
        )
        if uploads:
            store = {}
            for f in uploads:
                store[f.name] = f.read()
            st.session_state.file_store = store
            st.success(f"✅ {len(store)} file(s) ready")
            for name in store:
                sz = len(store[name]) / 1024
                st.markdown(f"<small>• {name} ({sz:.1f} KB)</small>", unsafe_allow_html=True)
    else:
        folder = st.text_input("Folder Path", placeholder="/path/to/folder")
        if folder and os.path.isdir(folder):
            store = {}
            for fname in os.listdir(folder):
                if fname.lower().endswith((".csv", ".txt", ".pdf")):
                    try:
                        with open(os.path.join(folder, fname), "rb") as fh:
                            store[fname] = fh.read()
                    except Exception as e:
                        logger.warning(f"Cannot read {fname}: {e}")
            st.session_state.file_store = store
            st.success(f"✅ {len(store)} file(s) found")
            for name in list(store)[:10]:
                st.markdown(f"<small>• {name}</small>", unsafe_allow_html=True)
        elif folder:
            st.error("❌ Folder not found")

    st.markdown("---")
    n_files = len(st.session_state.file_store)
    st.markdown(f"""
    <div style='font-size:.76rem;color:#64748b;font-family:"JetBrains Mono",monospace;'>
    <b>Status</b><br>
    Files loaded : <code>{n_files}</code><br>
    Workers      : <code>{MAX_WORKERS}</code><br>
    PDF backend  : <code>{PDF_BACKEND or 'none — pip install pdfplumber'}</code><br>
    Plotly       : <code>{'✅' if PLOTLY_AVAILABLE else '❌  pip install plotly'}</code>
    </div>
    """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# MODULE-LEVEL WORKER FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def _extract_text(name: str, raw: bytes) -> str:
    ext = name.lower().rsplit(".", 1)[-1]
    try:
        if ext == "txt":
            return raw.decode("utf-8", errors="replace")
        elif ext == "csv":
            df = pd.read_csv(io.BytesIO(raw), on_bad_lines="skip")
            return df.to_string(index=False)
        elif ext == "pdf":
            if PDF_BACKEND == "pdfplumber":
                pages = []
                with pdfplumber.open(io.BytesIO(raw)) as pdf:
                    for page in pdf.pages:
                        t = page.extract_text()
                        if t:
                            pages.append(t)
                return "\n".join(pages)
            elif PDF_BACKEND == "pymupdf":
                doc = fitz.open(stream=raw, filetype="pdf")
                return "\n".join(p.get_text() for p in doc)
            else:
                return "[No PDF backend — pip install pdfplumber]"
    except Exception as e:
        logger.error(f"_extract_text({name}): {e}")
        return ""
    return ""


def _worker_search(name: str, raw: bytes, query: str, case_sensitive: bool) -> list:
    rows = []
    try:
        text = _extract_text(name, raw)
        ext  = name.lower().rsplit(".", 1)[-1].upper()
        q    = query if case_sensitive else query.lower()
        for idx, line in enumerate(text.splitlines(), start=1):
            hay   = line if case_sensitive else line.lower()
            count = hay.count(q)
            if count:
                rows.append({
                    "File"       : name,
                    "Type"       : ext,
                    "Line/Row"   : idx,
                    "Context"    : line.strip()[:150],
                    "Occurrences": count,
                })
    except Exception as e:
        logger.error(f"_worker_search({name}): {e}")
    return rows


def _worker_stats(name: str, raw: bytes) -> dict:
    try:
        text       = _extract_text(name, raw)
        lines      = text.splitlines()
        words      = text.split()
        paragraphs = [p for p in text.split("\n\n") if p.strip()]
        return {
            "File"      : name,
            "Type"      : name.lower().rsplit(".", 1)[-1].upper(),
            "Words"     : len(words),
            "Characters": len(text),
            "Lines"     : len(lines),
            "Paragraphs": max(1, len(paragraphs)),
            "Size (KB)" : round(len(raw) / 1024, 2),
        }
    except Exception as e:
        logger.error(f"_worker_stats({name}): {e}")
        return {"File": name, "Type": "?", "Words": 0, "Characters": 0,
                "Lines": 0, "Paragraphs": 0, "Size (KB)": 0}


def _worker_json(name: str, raw: bytes, include_meta: bool) -> dict:
    ext   = name.lower().rsplit(".", 1)[-1]
    entry = {"filename": name, "type": ext.upper()}
    if include_meta:
        entry["size_bytes"]   = len(raw)
        entry["processed_at"] = datetime.now().isoformat()
    try:
        if ext == "csv":
            df = pd.read_csv(io.BytesIO(raw), on_bad_lines="skip")
            entry["row_count"] = len(df)
            entry["columns"]   = list(df.columns)
            entry["data"]      = df.where(df.notna(), None).to_dict(orient="records")

        elif ext == "txt":
            lines = [l for l in raw.decode("utf-8", errors="replace").splitlines() if l.strip()]
            entry["line_count"] = len(lines)
            entry["data"]       = lines

        elif ext == "pdf":
            if PDF_BACKEND == "pdfplumber":
                pages = []
                with pdfplumber.open(io.BytesIO(raw)) as pdf:
                    for i, page in enumerate(pdf.pages):
                        pages.append({"page": i + 1, "text": page.extract_text() or ""})
                entry["page_count"] = len(pages)
                entry["data"]       = pages
            elif PDF_BACKEND == "pymupdf":
                doc = fitz.open(stream=raw, filetype="pdf")
                pages = [{"page": i + 1, "text": p.get_text()} for i, p in enumerate(doc)]
                entry["page_count"] = len(pages)
                entry["data"]       = pages
            else:
                entry["data"] = ["[No PDF backend — pip install pdfplumber]"]

    except Exception as e:
        logger.error(f"_worker_json({name}): {e}")
        entry["error"] = str(e)
        entry["data"]  = []
    return entry


# ══════════════════════════════════════════════════════════════════════════════
# SHARED HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _no_files():
    st.markdown('<div class="box-warn">⚠️ No files loaded. Use the Sidebar to upload files or specify a folder path.</div>', unsafe_allow_html=True)


def _render_timing(single_t: float, multi_t: float):
    speedup = single_t / multi_t if multi_t > 0 else 0
    saved   = max(0.0, single_t - multi_t)
    st.markdown(f"""
    <div class="tc-wrap">
      <div class="tc-card s">
        <div class="tc-val">{single_t:.3f}s</div>
        <div class="tc-lbl">🐌 Single Thread (sequential)</div>
      </div>
      <div class="tc-card m">
        <div class="tc-val">{multi_t:.3f}s</div>
        <div class="tc-lbl">⚡ MultiThread ({MAX_WORKERS} workers)</div>
      </div>
    </div>
    <div class="speedup">🚀 Speedup {speedup:.2f}× — saved {saved:.3f}s</div>
    """, unsafe_allow_html=True)


def _run_parallel(fn, tasks: list, label: str, prog_placeholder) -> list:
    results = []
    total   = len(tasks)
    if total == 0:
        return results
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_map = {executor.submit(fn, *t): t[0] for t in tasks}
        done = 0
        for future in as_completed(future_map):
            try:
                results.append(future.result())
            except Exception as e:
                logger.error(f"Future error [{future_map[future]}]: {e}")
            done += 1
            prog_placeholder.progress(done / total, text=f"{label}: {done}/{total} files")
    return results


def _run_sequential(fn, tasks: list) -> list:
    out = []
    for t in tasks:
        try:
            out.append(fn(*t))
        except Exception as e:
            logger.error(f"Sequential error: {e}")
    return out


def _csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def _dark(fig):
    fig.update_layout(
        plot_bgcolor  = "rgba(0,0,0,0)",
        paper_bgcolor = "rgba(0,0,0,0)",
        font_family   = "Syne",
        font_color    = "#e2e8f0",
    )
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# TABS (Now 3 tabs only)
# ══════════════════════════════════════════════════════════════════════════════
tab1, tab2, tab4 = st.tabs([
    "🔍  Text Search",
    "📊  File Statistics",
    "🗃️  Merge to JSON",
])

# ╔══════════════════════════════════════════════════════════════════════════════
# TAB 1 — TEXT SEARCH
# ╚══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown('<div class="sec">🔍 Search Text Across Files</div>', unsafe_allow_html=True)
    st.markdown('<div class="box-info">Search a keyword or phrase across all loaded files in parallel using ThreadPoolExecutor.</div>', unsafe_allow_html=True)

    col_q, col_cs = st.columns([4, 1])
    with col_q:
        query = st.text_input("Search Query", placeholder="Enter keyword or phrase…", key="t1_q")
    with col_cs:
        case_sen = st.checkbox("Case Sensitive", value=False, key="t1_cs")

    if st.button("⚡ Search All Files", key="t1_run"):
        store = st.session_state.file_store
        if not store:
            _no_files()
        elif not query.strip():
            st.warning("Please enter a search query.")
        else:
            tasks = [(name, raw, query, case_sen) for name, raw in store.items()]

            t0 = time.perf_counter()
            _run_sequential(_worker_search, tasks)
            single_t = time.perf_counter() - t0

            prog = st.progress(0, text="Searching…")
            t0 = time.perf_counter()
            nested  = _run_parallel(_worker_search, tasks, "Searched", prog)
            multi_t = time.perf_counter() - t0
            prog.empty()

            all_rows = [row for batch in nested for row in batch]

            _render_timing(single_t, multi_t)
            st.markdown("---")

            if not all_rows:
                st.markdown(f'<div class="box-warn">No matches found for "<b>{query}</b>" in {len(tasks)} file(s).</div>', unsafe_allow_html=True)
            else:
                df = pd.DataFrame(all_rows)
                total_hits = int(df["Occurrences"].sum())
                files_hit  = df["File"].nunique()

                st.markdown(f"""
                <div class="m-row">
                  <div class="m-card"><div class="v">{total_hits:,}</div><div class="l">Total Hits</div></div>
                  <div class="m-card"><div class="v">{files_hit}</div><div class="l">Files Matched</div></div>
                  <div class="m-card"><div class="v">{len(all_rows):,}</div><div class="l">Match Locations</div></div>
                </div>""", unsafe_allow_html=True)

                st.markdown('<div class="sec">📋 Results</div>', unsafe_allow_html=True)
                st.dataframe(df, use_container_width=True, height=420)
                st.download_button(
                    "⬇️ Download Results CSV",
                    _csv_bytes(df),
                    f"search_{datetime.now():%Y%m%d_%H%M%S}.csv",
                    "text/csv",
                    key="t1_dl",
                )


# ╔══════════════════════════════════════════════════════════════════════════════
# TAB 2 — FILE STATISTICS
# ╚══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown('<div class="sec">📊 File Statistics Analyzer</div>', unsafe_allow_html=True)
    st.markdown('<div class="box-info">Computes word, character, line, paragraph counts and file size for every file in parallel.</div>', unsafe_allow_html=True)

    if st.button("⚡ Analyze All Files", key="t2_run"):
        store = st.session_state.file_store
        if not store:
            _no_files()
        else:
            tasks = [(name, raw) for name, raw in store.items()]

            t0 = time.perf_counter()
            _run_sequential(_worker_stats, tasks)
            single_t = time.perf_counter() - t0

            prog = st.progress(0, text="Analyzing…")
            t0 = time.perf_counter()
            results = _run_parallel(_worker_stats, tasks, "Analyzed", prog)
            multi_t = time.perf_counter() - t0
            prog.empty()

            _render_timing(single_t, multi_t)
            st.markdown("---")

            df = pd.DataFrame(results).sort_values("Words", ascending=False).reset_index(drop=True)

            st.markdown(f"""
            <div class="m-row">
              <div class="m-card"><div class="v">{len(df)}</div><div class="l">Files</div></div>
              <div class="m-card"><div class="v">{df['Words'].sum():,}</div><div class="l">Total Words</div></div>
              <div class="m-card"><div class="v">{df['Lines'].sum():,}</div><div class="l">Total Lines</div></div>
              <div class="m-card"><div class="v">{df['Characters'].sum():,}</div><div class="l">Total Characters</div></div>
              <div class="m-card"><div class="v">{df['Size (KB)'].sum():.1f} KB</div><div class="l">Total Size</div></div>
            </div>""", unsafe_allow_html=True)

            st.markdown('<div class="sec">📋 Statistics Table</div>', unsafe_allow_html=True)
            st.dataframe(df, use_container_width=True)

            st.markdown('<div class="sec">📈 Charts</div>', unsafe_allow_html=True)

            if PLOTLY_AVAILABLE and len(df) > 0:
                c1, c2 = st.columns(2)
                colors = ["#00e5ff", "#7c3aed", "#f59e0b", "#22c55e", "#ef4444"]

                with c1:
                    fig = px.bar(df, x="File", y="Words", color="Type",
                                 title="Word Count per File", template="plotly_dark",
                                 color_discrete_sequence=colors)
                    st.plotly_chart(_dark(fig), use_container_width=True)

                with c2:
                    fig2 = px.bar(df, x="File", y="Lines", color="Type",
                                  title="Line Count per File", template="plotly_dark",
                                  color_discrete_sequence=colors)
                    st.plotly_chart(_dark(fig2), use_container_width=True)

                c3, c4 = st.columns(2)
                with c3:
                    fig3 = px.pie(df, values="Words", names="File",
                                  title="Word Share per File", template="plotly_dark",
                                  color_discrete_sequence=colors)
                    st.plotly_chart(_dark(fig3), use_container_width=True)

                with c4:
                    fig4 = px.scatter(df, x="Characters", y="Lines",
                                      size="Size (KB)", color="Type",
                                      hover_data=["File"],
                                      title="Characters vs Lines",
                                      template="plotly_dark",
                                      color_discrete_sequence=colors)
                    st.plotly_chart(_dark(fig4), use_container_width=True)
            else:
                st.bar_chart(df.set_index("File")[["Words", "Lines"]])

            st.download_button(
                "⬇️ Download Statistics CSV",
                _csv_bytes(df),
                f"stats_{datetime.now():%Y%m%d_%H%M%S}.csv",
                "text/csv",
                key="t2_dl",
            )


# ╔══════════════════════════════════════════════════════════════════════════════
# TAB 4 — MERGE TO JSON (renamed from tab4)
# ╚══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown('<div class="sec">🗃️ Merge All Files → Single JSON</div>', unsafe_allow_html=True)
    st.markdown('<div class="box-info">Converts every file (CSV → records, TXT → lines, PDF → pages) into one unified JSON document using ThreadPoolExecutor.</div>', unsafe_allow_html=True)

    c_ind, c_meta = st.columns(2)
    with c_ind:
        indent   = st.selectbox("JSON Indentation", [2, 4, 0], index=0, key="t4_indent")
    with c_meta:
        inc_meta = st.checkbox("Include file metadata", value=True, key="t4_meta")

    if st.button("⚡ Merge to JSON", key="t4_run"):
        store = st.session_state.file_store
        if not store:
            _no_files()
        else:
            tasks = [(name, raw, inc_meta) for name, raw in store.items()]

            t0 = time.perf_counter()
            _run_sequential(_worker_json, tasks)
            single_t = time.perf_counter() - t0

            prog = st.progress(0, text="Converting…")
            t0 = time.perf_counter()
            entries = _run_parallel(_worker_json, tasks, "Converted", prog)
            multi_t = time.perf_counter() - t0
            prog.empty()

            _render_timing(single_t, multi_t)
            st.markdown("---")

            entries.sort(key=lambda x: x["filename"])

            final = {
                "generated_at": datetime.now().isoformat(),
                "total_files" : len(entries),
                "workers_used": MAX_WORKERS,
                "files"       : entries,
            }

            json_str   = json.dumps(final, ensure_ascii=False, indent=indent if indent else None)
            json_bytes = json_str.encode("utf-8")
            total_items = sum(len(e.get("data", [])) for e in entries)
            size_kb     = len(json_bytes) / 1024

            st.markdown(f"""
            <div class="m-row">
              <div class="m-card"><div class="v">{len(entries)}</div><div class="l">Files Merged</div></div>
              <div class="m-card"><div class="v">{total_items:,}</div><div class="l">Data Items</div></div>
              <div class="m-card"><div class="v">{size_kb:.1f} KB</div><div class="l">Output Size</div></div>
            </div>""", unsafe_allow_html=True)

            if PLOTLY_AVAILABLE:
                type_counts = collections.Counter(e["type"] for e in entries)
                fig_t = px.pie(
                    values=list(type_counts.values()),
                    names=list(type_counts.keys()),
                    title="Merged Files by Type",
                    template="plotly_dark",
                    color_discrete_sequence=["#00e5ff", "#7c3aed", "#f59e0b"],
                )
                col_chart, _ = st.columns([1, 2])
                with col_chart:
                    st.plotly_chart(_dark(fig_t), use_container_width=True)

            st.markdown('<div class="sec">👁️ JSON Preview (first 4000 chars)</div>', unsafe_allow_html=True)
            preview = json_str[:4000] + ("\n\n… [truncated]" if len(json_str) > 4000 else "")
            st.code(preview, language="json")

            st.download_button(
                "⬇️ Download Merged JSON",
                data=json_bytes,
                file_name=f"merged_{datetime.now():%Y%m%d_%H%M%S}.json",
                mime="application/json",
                key="t4_dl",
            )


# ══════════════════════════════════════════════════════════════════════════════
# FOOTER
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown(f"""
<div style='text-align:center;color:#64748b;font-size:.73rem;font-family:"JetBrains Mono",monospace;padding:.8rem;'>
⚡ MultiThread File Processor v3 · 3 Tabs Only · concurrent.futures.ThreadPoolExecutor
</div>
""", unsafe_allow_html=True)