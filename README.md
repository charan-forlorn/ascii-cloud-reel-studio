# ASCII Cloud Reel Studio (Zero-Disk, 100% Free Cloud Stack)

ระบบผลิตวิดีโอสั้น 9:16 (60 fps) แบบ Split-Screen (ASCII Art + Synchronized Code Pane) ที่ทำงานบนคลาวด์ทั้งหมดโดยไม่ใช้พื้นที่ฮาร์ดดิสก์เครื่อง

## โครงสร้างโปรเจกต์
- `engine/` — โมดูลเรนเดอร์แยก 4 ส่วน (`timeline.py`, `renderer.py`, `code_pane.py`, `exporter.py`)
- `render_from_json.py` — ตัวรับ JSON Payload เพื่อเรนเดอร์บนคลาวด์
- `scenes/` — ตัวอย่าง Scene JSON (`demo_ai_agent_flow.json`, `demo_midnight_cat.json`)
- `.github/workflows/render_reel.yml` — GitHub Actions เรนเดอร์ MP4 และส่งเข้า Telegram / Google Drive
- `cloud/apps_script_trigger.gs` — Google Apps Script สำหรับสั่งเรนเดอร์จาก Google Sheets
- `web/index.html` — เวอร์ชัน Interactive สำหรับโฮสต์ฟรีบน GitHub Pages

## ขั้นตอนเปิดใช้งานบนคลาวด์ฟรี (3 ขั้นตอน)
1. **GitHub:** สร้าง Repository ใหม่แล้วอัปโหลดไฟล์ทั้งหมดในชุดนี้ขึ้นไป
   - เปิด **GitHub Pages** (Settings -> Pages -> Deploy from branch `main`, folder `/web` หรือ root) เพื่อใช้งาน `web/index.html` ฟรี
   - ใส่ Secrets ใน Repo (`Settings -> Secrets -> Actions`): `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (และ `RCLONE_CONF_B64` หากต้องการส่งเข้า Google Drive อัตโนมัติ)
2. **Google Sheets (ตัวคุมคิวงาน):** สร้าง Sheet ที่มีคอลัมน์ A–G (`handle`, `theme_mode`, `title_top`, `title_bottom`, `speech_text`, `filename`, `status`)
3. **Apps Script:** เปิด `Extensions -> Apps Script` วางโค้ดจาก `cloud/apps_script_trigger.gs` แก้ `GITHUB_OWNER` / `GITHUB_REPO` และเพิ่ม `GITHUB_PAT` ใน Script Properties จากนั้นใส่คำว่า `READY` ในคอลัมน์ G แล้วกดเมนู **ASCII Reel Cloud -> Render READY Rows on GitHub**
