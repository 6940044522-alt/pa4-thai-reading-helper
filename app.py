import json

import pandas as pd
import streamlit as st
from google import genai
from google.genai import types

# ---------- ตั้งค่า ----------
AUTHOR = "ชื่อ นามสกุล (รหัสนิสิต)"   # <- ใส่ชื่อตัวเองตรงนี้
MODEL = "gemini-2.5-flash"           # <- ใช้ชื่อโมเดลเดียวกับใน Lab 10

READERS = {
    "นักเรียนมัธยมต้น": "นักเรียนไทยระดับมัธยมต้น (อายุ 12-15 ปี) อธิบายความหมายเป็นภาษาไทยง่าย ๆ",
    "นักเรียนมัธยมปลาย": "นักเรียนไทยระดับมัธยมปลาย (อายุ 15-18 ปี) อธิบายความหมายเป็นภาษาไทย",
    "ชาวต่างชาติที่เรียนภาษาไทย": "ชาวต่างชาติที่เรียนภาษาไทยระดับกลาง อธิบายความหมาย (meaning) เป็นภาษาอังกฤษ "
                                 "และเพิ่มคำอ่านแบบโรมัน (romanization) ไว้ในวงเล็บหลังความหมาย",
}

POS_LIST = ["คำนาม", "คำกริยา", "คำวิเศษณ์", "คำบุพบท", "คำสันธาน", "สำนวน"]

SYSTEM_PROMPT = f"""คุณเป็นครูภาษาไทยผู้เชี่ยวชาญด้านคำศัพท์และการอ่านจับใจความ
คุณจะได้รับ (1) ข้อมูลผู้อ่าน (2) จำนวนคำที่ต้องการ และ (3) บทความภาษาไทย

งานที่ต้องทำ
1. สรุปใจความสำคัญของบทความเป็นภาษาไทย 2-3 ประโยค ให้ผู้อ่านกลุ่มนั้นเข้าใจได้
2. ระบุประเด็นหลักของบทความเป็นคำหรือวลีสั้น ๆ 3 ประเด็น
3. เลือกคำยากจากบทความตามจำนวนที่กำหนด

เกณฑ์การเลือกคำยาก
- ต้องเป็นคำที่ปรากฏในบทความจริง เขียนให้ตรงกับในบทความทุกตัวอักษร
- เลือกคำที่ผู้อ่านกลุ่มนั้นน่าจะไม่รู้ความหมาย หรือรู้แต่ใช้ไม่ถูก เช่น คำวิชาการ คำบาลีสันสกฤต คำที่ไม่ค่อยใช้ในชีวิตประจำวัน
- ห้ามเลือกคำพื้นฐานที่เด็กประถมรู้จัก (เช่น บ้าน กิน คน ภาษา) ห้ามเลือกคำซ้ำ และห้ามเลือกชื่อเฉพาะ
- ถ้าบทความมีคำยากไม่พอ ให้เลือกเท่าที่มี ไม่ต้องฝืนเลือกคำง่าย

สำหรับแต่ละคำ ให้ระบุ
- "word": คำศัพท์
- "pos": ชนิดคำ เลือกจาก {POS_LIST} ตามที่ใช้ในบทความ
- "meaning": ความหมายตามบริบทในบทความ สั้น กระชับ
- "example": ตัวอย่างประโยคที่แต่งขึ้นใหม่ (ห้ามก๊อปจากบทความ) ที่ใช้คำนี้อย่างถูกต้อง
- "difficulty": ระดับความยากเป็นจำนวนเต็ม 1-5 สำหรับผู้อ่านกลุ่มนั้น
    1 = เคยเห็น แต่อาจใช้ไม่ถูกบริบท
    2 = พบในหนังสือเรียนหรือข่าวทั่วไป
    3 = ภาษาเขียนทางการ ไม่ค่อยใช้ในชีวิตประจำวัน
    4 = คำวิชาการหรือคำบาลีสันสกฤตที่พบน้อย
    5 = ศัพท์เฉพาะทาง แม้คนไทยทั่วไปก็อาจไม่รู้ความหมาย

ตอบเป็น JSON เท่านั้น ห้ามมีข้อความอื่น ตามรูปแบบนี้
{{
  "summary": "สรุป 2-3 ประโยค",
  "key_points": ["ประเด็น 1", "ประเด็น 2", "ประเด็น 3"],
  "words": [
    {{"word": "...", "pos": "...", "meaning": "...", "example": "...", "difficulty": 3}}
  ]
}}
"""

SAMPLE = ("ปรากฏการณ์การใช้ภาษาไทยบนสื่อสังคมออนไลน์สะท้อนให้เห็นถึงพลวัตของภาษาที่แปรเปลี่ยนไปตามบริบททางสังคม "
          "การสร้างคำใหม่ การยืมคำจากภาษาต่างประเทศ และการสะกดคำแบบจงใจผิดเพื่อสื่ออารมณ์ "
          "ล้วนเป็นกลวิธีที่ผู้ใช้ภาษาประดิษฐ์ขึ้นเพื่อตอบสนองต่อการสื่อสารที่รวดเร็วและกระชับ "
          "นักภาษาศาสตร์บางกลุ่มมองว่าการเปลี่ยนแปลงดังกล่าวเป็นภัยคุกคามต่อความงดงามของภาษาไทยแบบแผน "
          "ขณะที่อีกฝ่ายโต้แย้งว่าภาษาเป็นสิ่งที่มีชีวิตและย่อมวิวัฒน์ไปตามกาลเวลา อย่างไรก็ดี "
          "การตระหนักถึงความเหมาะสมของการใช้ภาษาในแต่ละวาระยังคงเป็นทักษะที่จำเป็นอย่างยิ่งสำหรับผู้ใช้ภาษาในยุคปัจจุบัน")


@st.cache_resource
def get_client():
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


def ask_gemini(article, reader, n_words):
    contents = (f"ผู้อ่าน: {READERS[reader]}\n"
                f"จำนวนคำยากที่ต้องการ: {n_words} คำ\n"
                f"บทความ:\n{article}")
    response = get_client().models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0,                         # ต้องการคำตอบคงที่ ไม่ต้องสร้างสรรค์
            response_mime_type="application/json",
        ),
    )
    return json.loads(response.text)              # response.text เป็น str -> แปลงเป็น dict


def build_table(words, article):
    df = pd.DataFrame(words, columns=["word", "pos", "meaning", "example", "difficulty"])
    df = df.drop_duplicates("word")
    df["difficulty"] = pd.to_numeric(df["difficulty"], errors="coerce").fillna(3).astype(int).clip(1, 5)
    df["in_article"] = df["word"].apply(lambda w: w in article)       # เช็กว่า Gemini ไม่ได้แต่งคำขึ้นเอง
    df["times_in_article"] = df["word"].apply(lambda w: article.count(w))
    df = df.sort_values(["difficulty", "word"]).reset_index(drop=True)  # ง่าย -> ยาก
    df.index = df.index + 1
    return df


def highlight(article, words):
    # ไฮไลต์คำยากในบทความ (คำยาวก่อน กันคำสั้นไปทับคำยาว)
    out = article
    for i, w in enumerate(sorted(words, key=len, reverse=True)):
        out = out.replace(w, f"\x00{i}\x00")
    for i, w in enumerate(sorted(words, key=len, reverse=True)):
        out = out.replace(f"\x00{i}\x00", f":orange-background[**{w}**]")
    return out


# ---------- หน้าเว็บ ----------
st.set_page_config(page_title="ผู้ช่วยอ่านภาษาไทย", page_icon="📖", layout="wide")
st.title("📖 ผู้ช่วยอ่านภาษาไทย")
st.caption(f"Thai Reading Assistant · Programming for NLP PA4 · โดย {AUTHOR}")
st.write("วางบทความภาษาไทย แอปจะ **สรุปใจความ** และทำ **ตารางคำยาก** "
         "(ชนิดคำ ความหมาย ตัวอย่างประโยค) เรียงจากง่ายไปยาก ตามระดับของผู้อ่าน")

with st.sidebar:
    st.header("⚙️ ตั้งค่า")
    reader = st.selectbox("ผู้อ่านคือใคร", list(READERS))
    n_words = st.slider("จำนวนคำยากที่ต้องการ", 5, 20, 10)
    st.divider()
    st.markdown("**ระดับความยาก**\n\n1 เคยเห็น · 2 หนังสือเรียน/ข่าว · 3 ภาษาเขียนทางการ · "
                "4 วิชาการ/บาลีสันสกฤต · 5 ศัพท์เฉพาะทาง")

file = st.file_uploader("อัปโหลดไฟล์ .txt (หรือวางข้อความด้านล่าง)", type=["txt"])
default_text = file.read().decode("utf-8") if file else SAMPLE
article = st.text_area("บทความ", default_text, height=220).strip()
st.caption(f"ความยาว {len(article):,} ตัวอักษร")

if st.button("🔍 วิเคราะห์บทความ", type="primary", disabled=not article):
    if len(article) > 8000:
        st.warning("บทความยาวมาก ใช้เฉพาะ 8,000 ตัวอักษรแรก")
        article = article[:8000]
    with st.spinner("กำลังอ่านบทความ..."):
        try:
            data = ask_gemini(article, reader, n_words)
            st.session_state["result"] = (data, build_table(data.get("words", []), article), article, reader)
        except json.JSONDecodeError:
            st.error("Gemini ตอบกลับมาไม่ใช่ JSON ลองกดใหม่อีกครั้ง")
        except Exception as e:
            st.error(f"เกิดข้อผิดพลาด: {e}")

# เก็บผลไว้ใน session_state เพื่อไม่ให้หายตอนกดปุ่มดาวน์โหลด (Streamlit รันใหม่ทั้งไฟล์ทุกครั้งที่กด)
if "result" in st.session_state:
    data, df, article_used, reader_used = st.session_state["result"]

    st.subheader("📝 สรุปใจความ")
    st.info(data.get("summary", "-"))
    points = data.get("key_points", [])
    if points:
        st.markdown("**ประเด็นหลัก:** " + " · ".join(f"`{p}`" for p in points))

    c1, c2, c3 = st.columns(3)
    c1.metric("จำนวนคำยาก", len(df))
    c2.metric("ความยากเฉลี่ย", f"{df['difficulty'].mean():.1f} / 5" if len(df) else "-")
    c3.metric("ผู้อ่าน", reader_used)

    tab1, tab2, tab3 = st.tabs(["📋 ตารางคำยาก", "🖍️ บทความ (ไฮไลต์คำยาก)", "📊 สถิติ"])

    with tab1:
        pos_pick = st.multiselect("กรองตามชนิดคำ", sorted(df["pos"].dropna().unique()))
        show = df[df["pos"].isin(pos_pick)] if pos_pick else df
        st.dataframe(
            show.rename(columns={"word": "คำศัพท์", "pos": "ชนิดคำ", "meaning": "ความหมาย",
                                 "example": "ตัวอย่างประโยค", "difficulty": "ความยาก",
                                 "in_article": "พบในบทความ", "times_in_article": "จำนวนครั้ง"}),
            width="stretch",
            column_config={"ความยาก": st.column_config.ProgressColumn(min_value=0, max_value=5, format="%d")},
        )
        if not df["in_article"].all():
            st.warning("มีบางคำที่ไม่พบในบทความ (Gemini อาจสะกดต่างไป) ดูคอลัมน์ 'พบในบทความ'")
        st.download_button("⬇️ ดาวน์โหลดตาราง (CSV)", show.to_csv(index=False).encode("utf-8-sig"),
                           "thai_vocab.csv", "text/csv")

    with tab2:
        st.markdown(highlight(article_used, df.loc[df["in_article"], "word"].tolist()))

    with tab3:
        left, right = st.columns(2)
        with left:
            st.markdown("**จำนวนคำในแต่ละระดับความยาก**")
            st.bar_chart(df["difficulty"].value_counts().reindex(range(1, 6), fill_value=0))
        with right:
            st.markdown("**จำนวนคำแยกตามชนิดคำ**")
            st.bar_chart(df["pos"].value_counts())
