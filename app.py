import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Skills-to-Jobs Matcher",
    page_icon="🎯",
    layout="wide",
)


def parse_skills_string(skills_val) -> set[str]:
    """Converts comma- or pipe-separated skills into a normalized lowercase set."""
    if skills_val is None or pd.isna(skills_val):
        return set()
    raw_items = str(skills_val).replace("|", ",").split(",")
    return {item.strip().lower() for item in raw_items if item.strip()}


def match_skills_to_jobs(
    candidate_skills: list[str] | set[str],
    jobs_df: pd.DataFrame,
    min_match_pct: float = 0.0,
) -> pd.DataFrame:
    """Scores and ranks job postings against a candidate's skills."""
    if jobs_df.empty:
        raise ValueError("jobs_df is empty. Provide at least one job record.")
    if "skills" not in jobs_df.columns:
        raise ValueError("jobs_df must contain a 'skills' column.")

    cand_set = {
        str(s).strip().lower() for s in candidate_skills if str(s).strip()
    }

    rows = []
    for idx, row in jobs_df.iterrows():
        req_set = parse_skills_string(row.get("skills"))
        matched = sorted(req_set.intersection(cand_set))
        missing = sorted(req_set.difference(cand_set))

        if len(req_set) == 0:
            match_pct = 0.0
        else:
            match_pct = round((len(matched) / len(req_set)) * 100.0, 2)

        if match_pct < min_match_pct:
            continue

        rows.append(
            {
                "job_id": row.get("job_id", idx + 1),
                "job_title": row.get("job_title", "Unspecified Role"),
                "location": row.get("location", "Unspecified"),
                "work_mode": row.get("work_mode", "Unspecified"),
                "salary_annual": row.get("salary_annual", None),
                "match_pct": match_pct,
                "matched_count": len(matched),
                "required_count": len(req_set),
                "matched_skills": ", ".join(matched),
                "missing_skills": ", ".join(missing),
            }
        )

    result_df = pd.DataFrame(rows)
    if result_df.empty:
        return pd.DataFrame(
            columns=[
                "job_id",
                "job_title",
                "location",
                "work_mode",
                "salary_annual",
                "match_pct",
                "matched_count",
                "required_count",
                "matched_skills",
                "missing_skills",
            ]
        )

    return result_df.sort_values(
        by=["match_pct", "matched_count"], ascending=[False, False]
    ).reset_index(drop=True)


def get_sample_jobs_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "job_id": "J101",
                "job_title": "Data Analyst",
                "location": "Remote",
                "work_mode": "Remote",
                "salary_annual": 48000,
                "skills": "Python, SQL, Pandas, Power BI",
            },
            {
                "job_id": "J102",
                "job_title": "Junior Python Developer",
                "location": "Remote",
                "work_mode": "Remote",
                "salary_annual": 45000,
                "skills": "Python, Git, REST APIs, SQL",
            },
            {
                "job_id": "J103",
                "job_title": "Business Intelligence Analyst",
                "location": "Algiers",
                "work_mode": "Hybrid",
                "salary_annual": 52000,
                "skills": "SQL, Power BI, DAX, Data Modeling",
            },
            {
                "job_id": "J104",
                "job_title": "Data & Analytics Engineer",
                "location": "Remote",
                "work_mode": "Remote",
                "salary_annual": 60000,
                "skills": "Python, SQL, Pandas, Git, Docker, Airflow",
            },
        ]
    )


st.title("🎯 Skills-to-Jobs Matcher")
st.write(
    "أدخل مهاراتك وارفع ملف الوظائف (`CSV` أو `Excel`) لترتيب الفرص حسب نسبة التطابق ومعرفة المهارات الناقصة لكل وظيفة."
)

# إعدادات المهارات والحد الأدنى للتطابق
with st.sidebar:
    st.header("🧠 ملف المهارات والفلترة")
    skills_input = st.text_area(
        "مهاراتك (افصل بينها بفاصلة أو |)",
        value="Python, SQL, Pandas, Git",
        height=110,
    )
    min_match_pct = st.slider(
        "الحد الأدنى لنسبة التطابق (%)",
        min_value=0.0,
        max_value=100.0,
        value=25.0,
        step=5.0,
    )

# رفع ملف الوظائف
uploaded_file = st.file_uploader(
    "ارفع ملف الوظائف (يجب أن يحتوي على عمود skills)",
    type=["csv", "xlsx", "xls"],
)

if uploaded_file is not None:
    if uploaded_file.name.endswith(".csv"):
        jobs_df = pd.read_csv(uploaded_file)
    else:
        jobs_df = pd.read_excel(uploaded_file)
else:
    st.info("يتم حالياً استخدام بيانات وظائف تجريبية. يمكنك رفع ملفك الخاص في أي وقت.")
    jobs_df = get_sample_jobs_df()

if "skills" not in jobs_df.columns:
    st.error("الملف المرفوع لا يحتوي على عمود باسم 'skills'.")
    st.stop()

candidate_skills = [
    s.strip() for s in skills_input.replace("|", ",").split(",") if s.strip()
]

matches_df = match_skills_to_jobs(
    candidate_skills=candidate_skills,
    jobs_df=jobs_df,
    min_match_pct=float(min_match_pct),
)

# ملخص النتائج
m1, m2, m3 = st.columns(3)
m1.metric("عدد مهاراتك", len({s.lower() for s in candidate_skills}))
m2.metric("الوظائف المطابقة", len(matches_df))
top_score = f"{matches_df.iloc[0]['match_pct']}%" if not matches_df.empty else "0%"
m3.metric("أعلى نسبة تطابق", top_score)

st.markdown("---")
st.subheader("🏆 ترتيب الوظائف حسب التطابق")

if matches_df.empty:
    st.warning("لا توجد وظائف تحقق الحد الأدنى لنسبة التطابق المحدد.")
else:
    display_cols = [
        col
        for col in [
            "job_title",
            "location",
            "work_mode",
            "salary_annual",
            "match_pct",
            "matched_count",
            "required_count",
            "matched_skills",
            "missing_skills",
        ]
        if col in matches_df.columns
    ]
    st.dataframe(matches_df[display_cols], use_container_width=True)

    st.subheader("📊 نسبة التطابق لكل وظيفة (%)")
    chart_df = matches_df.set_index("job_title")["match_pct"]
    st.bar_chart(chart_df)

# تحميل النتائج بصيغة CSV
csv_bytes = matches_df.to_csv(index=False).encode("utf-8")
st.download_button(
    label="📥 تحميل نتائج التطابق (CSV)",
    data=csv_bytes,
    file_name="skills_to_jobs_matches.csv",
    mime="text/csv",
)
