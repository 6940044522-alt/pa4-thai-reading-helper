# ผู้ช่วยอ่านภาษาไทย (Thai Reading Assistant) · PA4

วางบทความภาษาไทย → Gemini สรุปใจความ + ประเด็นหลัก และเลือกคำยากตามระดับผู้อ่าน
แสดงเป็นตาราง pandas (คำศัพท์ ชนิดคำ ความหมาย ตัวอย่างประโยค ความยาก 1-5) เรียงจากง่ายไปยาก
ไฮไลต์คำยากในบทความ มีกราฟสถิติ และดาวน์โหลดเป็น CSV ได้

## Run locally
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # ใส่ key จริงในไฟล์นี้
streamlit run app.py
