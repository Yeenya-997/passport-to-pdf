import streamlit as st
import json
from google import genai
from google.genai import types
from PIL import Image
from weasyprint import HTML
import pandas as pd

# ตั้งค่าหน้าเว็บสำหรับมือถือ
st.set_page_config(page_title="Scanner Passport to PDF", layout="centered", page_icon="📱")

st.title("📲 ระบบสร้างใบประกันภัยอัตโนมัติ")
st.caption("อัปโหลดรูปพาสปอร์ตจากมือถือเพื่อดึงข้อมูลและแปลงเป็น PDF")

# แถบตั้งค่า Sidebar
with st.sidebar:
    st.header("⚙️ ตั้งค่าระบบ")
    api_key = st.text_input("ใส่ Gemini API Key:", type="password")
    theme_color = st.selectbox("เลือกธีมสี PDF:", ["ส้ม-ขาว (Orange/White)", "น้ำเงิน-ขาว (Blue/White)", "เขียว-ขาว (Green/White)"])
    policy_type = st.text_input("ประเภทประกัน:", "ประกันอุบัติเหตุและเดินทาง")

color_map = {
    "ส้ม-ขาว (Orange/White)": {"primary": "#e65100", "secondary": "#f57c00", "bg": "#fff8f0"},
    "น้ำเงิน-ขาว (Blue/White)": {"primary": "#0d47a1", "secondary": "#1976d2", "bg": "#e3f2fd"},
    "เขียว-ขาว (Green/White)": {"primary": "#1b5e20", "secondary": "#388e3c", "bg": "#e8f5e9"}
}
selected_color = color_map[theme_color]

# ปุ่มอัปโหลดรูป
uploaded_files = st.file_uploader("เลือกรูปถ่ายพาสปอร์ต:", type=["jpg", "jpeg", "png"], accept_multiple_files=True)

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
                    "native_name": "Name in native character if any, else empty",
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

            # สร้าง HTML สำหรับแปลงเป็น PDF
            rows_html = ""
            for item in extracted_data:
                gender_str = "ชาย (M)" if item.get('gender') == 'M' else "หญิง (F)"
                rows_html += f"""
                <tr>
                    <td style="text-align:center;">{item.get('no')}</td>
                    <td><strong>{item.get('fullname')}</strong><br><span style="color:#666; font-size:9pt;">{item.get('native_name', '')}</span></td>
                    <td><strong style="color:{selected_color['primary']}; font-family:monospace; font-size:11pt;">{item.get('passport_no')}</strong></td>
                    <td style="text-align:center;">{gender_str}</td>
                    <td>{item.get('dob')}</td>
                    <td style="text-align:center;">{item.get('nationality')}</td>
                </tr>
                """

            html_template = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <style>
                    @page {{ size: A4 portrait; margin: 12mm; }}
                    body {{ font-family: Arial, sans-serif; color: #333; font-size: 10pt; }}
                    .header {{ background: {selected_color['primary']}; color: white; padding: 15px; border-radius: 6px; margin-bottom: 15px; }}
                    .header h1 {{ margin: 0; font-size: 16pt; }}
                    table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
                    th {{ background-color: {selected_color['secondary']}; color: white; padding: 8px; font-size: 9pt; text-align: left; }}
                    td {{ padding: 8px; border-bottom: 1px solid #ddd; font-size: 9.5pt; }}
                    tr:nth-child(even) {{ background-color: {selected_color['bg']}; }}
                </style>
            </head>
            <body>
                <div class="header">
                    <h1>แบบฟอร์มรายชื่อผู้ขอเอาประกันภัย</h1>
                    <div>ประเภท: {policy_type} | จำนวน: {len(extracted_data)} ท่าน</div>
                </div>
                <table>
                    <thead>
                        <tr>
                            <th width="8%">ลำดับ</th>
                            <th width="35%">ชื่อ-นามสกุล</th>
                            <th width="20%">เลขพาสปอร์ต</th>
                            <th width="12%">เพศ</th>
                            <th width="15%">วันเกิด</th>
                            <th width="10%">สัญชาติ</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
            </body>
            </html>
            """

            pdf_bytes = HTML(string=html_template).write_pdf()

            # ปุ่มดาวน์โหลด
            st.download_button(
                label="📥 กดเพื่อดาวน์โหลด PDF",
                data=pdf_bytes,
                file_name="insurance_member_list.pdf",
                mime="application/pdf",
                use_container_width=True
            )

elif not api_key:
    st.info("💡 กรุณากรอก Gemini API Key ในแถบตั้งค่าก่อนใช้งาน")
