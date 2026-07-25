import streamlit as st
import json
from google import genai
from google.genai import types
from PIL import Image
from fpdf import FPDF
import pandas as pd

# ตั้งค่าหน้าเว็บสำหรับมือถือ
st.set_page_config(page_title="Scanner Passport to PDF", layout="centered", page_icon="📱")

st.title("📲 ระบบสร้างใบประกันภัยอัตโนมัติ")
st.caption("อัปโหลดรูปพาสปอร์ตจากมือถือเพื่อดึงข้อมูลและแปลงเป็น PDF")

# แถบตั้งค่า Sidebar
with st.sidebar:
    st.header("⚙️ ตั้งค่าระบบ")
    api_key = st.text_input("ใส่ Gemini API Key:", type="password")
    policy_type = st.text_input("ประเภทประกัน:", "ประกันอุบัติเหตุและเดินทาง")

# ปุ่มอัปโหลดรูป
uploaded_files = st.file_uploader("เลือกรูปถ่ายพาสปอร์ต:", type=["jpg", "jpeg", "png"], accept_multiple_files=True)

class PDF(FPDF):
    def header(self):
        self.set_font('Helvetica', 'B', 16)
        self.set_fill_color(230, 81, 0)
        self.set_text_color(255, 255, 255)
        self.cell(0, 12, ' Insurance Member List', fill=True, ln=True, align='L')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f'Page {self.page_no()}', align='C')

if uploaded_files and api_key:
    if st.button("🚀 ประมวลผลและสร้าง PDF", type="primary", use_container_width=True):
        client = genai.Client(api_key=api_key)
        extracted_data = []

        with st.spinner("AI กำลังอ่านข้อมูลพาสปอร์ต..."):
            for idx, file in enumerate(uploaded_files, start=1):
                image = Image.open(file)
                prompt = """
                Extract passport details from this image. Return strictly JSON with:
                {
                    "fullname": "LAST NAME, FIRST NAME",
                    "passport_no": "Passport Number",
                    "gender": "M or F",
                    "dob": "Date of birth (e.g. 02 AUG 1995)",
                    "nationality": "3-letter country code (e.g. CHN)"
                }
                """
                response = client.models.generate_content(
                    model='gemini-1.5-flash',
                    contents=[image, prompt],
                    config=types.GenerateContentConfig(response_mime_type="application/json")
                )
                try:
                    data = json.loads(response.text)
                    data['no'] = idx
                    extracted_data.append(data)
                except Exception as e:
                    st.error(f"รูปที่ {idx} มีปัญหา: {e}")

        if extracted_data:
            st.success("✅ อ่านข้อมูลสำเร็จ!")
            
            # แสดงตารางบนมือถือ
            df = pd.DataFrame(extracted_data)
            st.dataframe(df[['no', 'fullname', 'passport_no', 'gender']], use_container_width=True)

            # สร้าง PDF
            pdf = PDF()
            pdf.add_page()
            
            # ข้อมูลหัวกระดาษ
            pdf.set_font('Helvetica', '', 10)
            pdf.set_text_color(0, 0, 0)
            pdf.cell(0, 6, f"Policy Type: {policy_type}", ln=True)
            pdf.cell(0, 6, f"Total Members: {len(extracted_data)}", ln=True)
            pdf.ln(5)

            # ตาราง
            pdf.set_font('Helvetica', 'B', 9)
            pdf.set_fill_color(245, 124, 0)
            pdf.set_text_color(255, 255, 255)
            
            # หัวข้อตาราง
            pdf.cell(12, 8, 'No.', border=1, fill=True, align='C')
            pdf.cell(65, 8, 'Full Name', border=1, fill=True, align='L')
            pdf.cell(35, 8, 'Passport No.', border=1, fill=True, align='C')
            pdf.cell(18, 8, 'Gender', border=1, fill=True, align='C')
            pdf.cell(30, 8, 'DOB', border=1, fill=True, align='C')
            pdf.cell(20, 8, 'Nation', border=1, fill=True, align='C')
            pdf.ln()

            # แถวข้อมูล
            pdf.set_font('Helvetica', '', 9)
            pdf.set_text_color(0, 0, 0)
            
            for item in extracted_data:
                pdf.cell(12, 8, str(item.get('no', '')), border=1, align='C')
                pdf.cell(65, 8, str(item.get('fullname', '')), border=1, align='L')
                pdf.cell(35, 8, str(item.get('passport_no', '')), border=1, align='C')
                pdf.cell(18, 8, str(item.get('gender', '')), border=1, align='C')
                pdf.cell(30, 8, str(item.get('dob', '')), border=1, align='C')
                pdf.cell(20, 8, str(item.get('nationality', '')), border=1, align='C')
                pdf.ln()

            pdf_bytes = pdf.output()

            # ปุ่มดาวน์โหลด
            st.download_button(
                label="📥 กดเพื่อดาวน์โหลด PDF",
                data=bytes(pdf_bytes),
                file_name="insurance_member_list.pdf",
                mime="application/pdf",
                use_container_width=True
            )

elif not api_key:
    st.info("💡 กรุณากรอก Gemini API Key ในแถบตั้งค่าก่อนใช้งาน")
