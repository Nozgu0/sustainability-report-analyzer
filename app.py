import re
from io import BytesIO
from datetime import datetime

import fitz  # PyMuPDF
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Greenwashing Avcısı",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- THEME ---------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: linear-gradient(135deg,#f4fbf8 0%,#f3f8fc 100%); color:#173b3b; }
.block-container { padding-top: 2rem; max-width: 1180px; }
.hero {
  background: linear-gradient(115deg,#0d6b57 0%,#167f91 100%);
  padding: 2rem 2.2rem; border-radius: 22px; color: white; margin-bottom: 1.4rem;
  box-shadow: 0 12px 32px rgba(16,104,95,.16);
}
.hero h1 { color:white; font-size:2.25rem; margin:0 0 .45rem 0; font-weight:800; }
.hero p { color:#e1f6f1; font-size:1rem; margin:0; }
.metric-card {
 background:white; border:1px solid #dcece7; border-radius:16px; padding:1rem 1.1rem;
 box-shadow:0 5px 18px rgba(23,75,76,.05); min-height:112px;
}
.metric-label { color:#64817d; font-size:.82rem; font-weight:600; }
.metric-value { color:#126b5b; font-size:1.8rem; font-weight:800; margin-top:.2rem; }
.section-title { color:#145e58; font-size:1.2rem; font-weight:800; margin:1rem 0 .6rem; }
.claim {
 background:white; border:1px solid #dcece7; border-left:5px solid #159b83;
 border-radius:12px; padding:1rem 1.1rem; margin:.65rem 0;
}
.claim small { color:#6b8580; }
.tag { display:inline-block; padding:.2rem .55rem; border-radius:99px; font-size:.75rem; font-weight:700; }
.high { background:#ffe9e5; color:#a83d2e; }
.medium { background:#fff4d9; color:#8a6414; }
.low { background:#e1f5ec; color:#18734f; }
div.stButton > button { background:#137d70; color:white; border:0; border-radius:10px; font-weight:700; }
div.stButton > button:hover { background:#0d6259; color:white; }
[data-testid="stFileUploader"] { background:white; border:1px dashed #8abdb0; border-radius:14px; padding:1rem; }
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

CLAIM_TERMS = [
    "sürdürülebilir", "karbon nötr", "net sıfır", "net-zero", "net zero",
    "doğa dostu", "çevre dostu", "yeşil", "ekolojik", "geri dönüştürülebilir",
    "sıfır atık", "emisyonlarımızı azalt", "karbon ayak izi", "iklim pozitif",
    "yenilenebilir", "biyobozunur", "organik", "responsible", "eco-friendly",
    "carbon neutral", "climate positive", "zero waste", "environmentally friendly",
    "sustainable", "recyclable", "renewable"
]
VAGUE_TERMS = [
    "önemli ölçüde", "büyük ölçüde", "olabildiğince", "daha yeşil", "daha temiz",
    "doğaya katkı", "gezegen için", "geleceğe yatırım", "kararlıyız", "hedefliyoruz",
    "taahhüt ediyoruz", "çalışıyoruz", "önceliğimiz", "duyarlı", "sorumlu",
    "significant", "where possible", "committed", "we aim", "working towards",
    "planet-friendly", "better for the planet"
]
BUDGET_TERMS = ["bütçe", "yatırım", "milyon tl", "milyar tl", "milyon dolar", "million", "investment", "funding", "allocated"]
VERIFY_TERMS = ["bağımsız denetim", "üçüncü taraf", "güvence denetimi", "assurance", "verified", "independently audited", "doğrulandı"]
BASELINE_TERMS = ["baz yıl", "referans yıl", "2019 seviyesine", "2020 seviyesine", "baseline", "base year", "referans dönem"]
SCOPE_TERMS = ["kapsam 1", "kapsam 2", "kapsam 3", "scope 1", "scope 2", "scope 3"]
NUMBER_RE = re.compile(r"(?<!\w)(?:%\s*)?\d+(?:[.,]\d+)?\s*(?:%|yüzde|ton|kg|kwh|mwh|gwh|tl|₺|usd|dolar|euro|€)?", re.I)
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")

def extract_pdf_text(file_bytes: bytes) -> tuple[str, int]:
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    pages = []
    for page in doc:
        pages.append(page.get_text("text"))
    return "\n".join(pages), len(doc)

def contains_any(text: str, terms: list[str]) -> bool:
    t = text.lower()
    return any(term in t for term in terms)

def analyze_sentence(sentence: str) -> dict:
    s = " ".join(sentence.split())
    low = s.lower()
    quantified = bool(NUMBER_RE.search(s))
    dated = bool(YEAR_RE.search(s))
    budget = contains_any(s, BUDGET_TERMS)
    verified = contains_any(s, VERIFY_TERMS)
    baseline = contains_any(s, BASELINE_TERMS)
    scope = contains_any(s, SCOPE_TERMS)
    vague = contains_any(s, VAGUE_TERMS)

    # Risk is a transparent rule-based screening score, not a factual verdict.
    risk = 18
    if not quantified: risk += 22
    if not dated: risk += 16
    if not budget: risk += 8
    if not verified: risk += 12
    if not baseline: risk += 10
    if not scope: risk += 6
    if vague: risk += 8
    risk = min(100, risk)

    checks = [
        ("Sayısal hedef", quantified),
        ("Tarih / yıl", dated),
        ("Bütçe / yatırım", budget),
        ("Bağımsız doğrulama", verified),
        ("Baz yıl", baseline),
        ("Emisyon kapsamı", scope),
    ]
    missing = [name for name, ok in checks if not ok]
    if risk >= 70:
        level = "Yüksek"
    elif risk >= 45:
        level = "Orta"
    else:
        level = "Düşük"
    return {
        "İddia": s, "Risk Skoru": risk, "Risk Düzeyi": level,
        "Sayısal hedef": "Var" if quantified else "Yok",
        "Tarih": "Var" if dated else "Yok",
        "Bütçe": "Var" if budget else "Yok",
        "Doğrulama": "Var" if verified else "Yok",
        "Baz yıl": "Var" if baseline else "Yok",
        "Kapsam": "Var" if scope else "Yok",
        "Eksik kanıtlar": ", ".join(missing) if missing else "Belirgin eksik yok",
    }

def find_claims(text: str) -> list[dict]:
    # Sentence segmentation with punctuation and line breaks.
    raw_sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    results = []
    seen = set()
    for sentence in raw_sentences:
        clean = " ".join(sentence.split())
        if len(clean) < 25:
            continue
        if contains_any(clean, CLAIM_TERMS):
            key = clean.lower()
            if key not in seen:
                seen.add(key)
                results.append(analyze_sentence(clean))
    return results

def risk_color(level: str) -> str:
    return {"Yüksek": "high", "Orta": "medium", "Düşük": "low"}.get(level, "low")

def make_report(df: pd.DataFrame, filename: str, pages: int) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="İddia Analizi")
        summary = pd.DataFrame({
            "Metrik": ["Dosya", "Sayfa sayısı", "Tespit edilen iddia", "Ortalama risk skoru", "Yüksek riskli iddia"],
            "Değer": [filename, pages, len(df), round(df["Risk Skoru"].mean(), 1), int((df["Risk Düzeyi"] == "Yüksek").sum())]
        })
        summary.to_excel(writer, index=False, sheet_name="Özet")
    return output.getvalue()

# ----------------------------- SIDEBAR ---------------------------------
with st.sidebar:
    st.markdown("## 🌱 Sürdürülebilirlik Raporu Analiz ve Risk Değerlendirme Platformu")
    st.caption("Kurumsal sürdürülebilirlik raporu ön inceleme aracı")
    st.markdown("---")
    st.markdown("**Nasıl çalışır?**")
    st.markdown("1. PDF raporunu yükle.\n2. Metin içindeki çevresel iddialar taransın.\n3. İddiaların kanıt unsurları kontrol edilsin.\n4. Risk puanını ve eksik kanıtları incele.")
    st.markdown("---")
    st.caption("Prototip · Kural tabanlı NLP taraması")

st.markdown("""
<div class="hero">
  <h1>🌿 Sürdürülebilirlik Raporu Analiz ve Risk Değerlendirme Platformu</h1>
  <p>Sürdürülebilirlik raporlarını veriye dayalı analizlerle daha şeffaf ve anlaşılır hâle getirin.</p>
</div>
""", unsafe_allow_html=True)

left, right = st.columns([1.25, .75], gap="large")
with left:
    st.markdown('<div class="section-title">Raporunu yükle</div>', unsafe_allow_html=True)
    uploaded = st.file_uploader("PDF formatındaki sürdürülebilirlik raporunu seç", type=["pdf"], help="Metin tabanlı PDF dosyaları desteklenir. Taranmış görseller OCR olmadan okunamayabilir.")
with right:
    st.markdown('<div class="section-title">Analiz kapsamı</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="metric-card">
      <b style="color:#146b60">6 kanıt kontrolü</b><br>
      <span style="color:#66817c;font-size:.9rem">Sayısal hedef · tarih · bütçe · bağımsız doğrulama · baz yıl · emisyon kapsamı</span>
    </div>
    """, unsafe_allow_html=True)

if uploaded:
    try:
        with st.spinner("PDF okunuyor ve çevresel iddialar taranıyor..."):
            text, page_count = extract_pdf_text(uploaded.getvalue())
            claims = find_claims(text)
        if not text.strip():
            st.error("PDF içinden metin çıkarılamadı. Dosya taranmış görüntülerden oluşuyor olabilir; OCR desteği bu prototipte bulunmuyor.")
        elif not claims:
            st.warning("Belirlenen anahtar kelimelerle eşleşen bir çevresel iddia bulunamadı. Rapor farklı terminoloji kullanıyor olabilir.")
        else:
            df = pd.DataFrame(claims).sort_values("Risk Skoru", ascending=False).reset_index(drop=True)
            avg_risk = round(df["Risk Skoru"].mean())
            high_count = int((df["Risk Düzeyi"] == "Yüksek").sum())
            medium_count = int((df["Risk Düzeyi"] == "Orta").sum())
            low_count = int((df["Risk Düzeyi"] == "Düşük").sum())

            st.markdown('<div class="section-title">Raporun genel görünümü</div>', unsafe_allow_html=True)
            m1, m2, m3, m4 = st.columns(4)
            metrics = [
                (m1, "Ortalama risk skoru", f"{avg_risk}/100"),
                (m2, "Tespit edilen iddia", str(len(df))),
                (m3, "Yüksek riskli iddia", str(high_count)),
                (m4, "PDF sayfa sayısı", str(page_count)),
            ]
            for col, label, value in metrics:
                with col:
                    st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div></div>', unsafe_allow_html=True)

            st.markdown('<div class="section-title">Risk dağılımı</div>', unsafe_allow_html=True)
            c1, c2 = st.columns([1, 1.4])
            with c1:
                chart_df = pd.DataFrame({"Risk düzeyi": ["Yüksek", "Orta", "Düşük"], "İddia sayısı": [high_count, medium_count, low_count]}).set_index("Risk düzeyi")
                st.bar_chart(chart_df, height=220)
            with c2:
                st.info("**Skor nasıl yorumlanır?**\n\n0–44: Düşük risk sinyali\n\n45–69: Orta risk sinyali\n\n70–100: Yüksek risk sinyali\n\nSkor, iddianın doğruluğunu değil; rapor metninde kanıt unsurlarının ne ölçüde görünür olduğunu değerlendirir.")

            st.markdown('<div class="section-title">Tespit edilen çevresel iddialar</div>', unsafe_allow_html=True)
            levels = ["Tümü", "Yüksek", "Orta", "Düşük"]
            selected = st.selectbox("Risk düzeyine göre filtrele", levels)
            view = df if selected == "Tümü" else df[df["Risk Düzeyi"] == selected]
            for _, row in view.iterrows():
                css = risk_color(row["Risk Düzeyi"])
                st.markdown(f"""
                <div class="claim">
                  <div style="display:flex;justify-content:space-between;gap:1rem;align-items:center">
                    <b style="color:#174e4a">{row['Risk Skoru']}/100 risk skoru</b>
                    <span class="tag {css}">{row['Risk Düzeyi']} risk</span>
                  </div>
                  <p style="margin:.65rem 0;color:#284b49">{row['İddia']}</p>
                  <small><b>Eksik kanıtlar:</b> {row['Eksik kanıtlar']}</small>
                </div>
                """, unsafe_allow_html=True)
                with st.expander("Kanıt kontrolünün ayrıntıları"):
                    checks_cols = ["Sayısal hedef", "Tarih", "Bütçe", "Doğrulama", "Baz yıl", "Kapsam"]
                    st.dataframe(pd.DataFrame({"Kontrol": checks_cols, "Durum": [row[x] for x in checks_cols]}), hide_index=True, use_container_width=True)

            st.markdown('<div class="section-title">Dışa aktar</div>', unsafe_allow_html=True)
            report_bytes = make_report(df, uploaded.name, page_count)
            st.download_button(
                "⬇️ Excel analiz raporunu indir",
                data=report_bytes,
                file_name=f"greenwashing_analizi_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            st.caption("Analiz, PDF metninde bulunan iddialar üzerinden yapılır. Sayısal hedef, tarih veya bütçe başka sayfalarda açıklanmışsa cümle bazlı tarama bunları ilişkilendiremeyebilir.")
    except Exception as exc:
        st.error(f"Dosya analiz edilirken bir hata oluştu: {exc}")

st.markdown("---")
st.caption("⚠️ Önemli: Bu araç bir ön tarama prototipidir; greenwashing tespiti, hukuki görüş veya bağımsız sürdürülebilirlik denetimi yerine geçmez. Puanlama şeffaf, kural tabanlı bir heuristiktir; gerçek iddialar belge ve bağlamla ayrıca doğrulanmalıdır.")
