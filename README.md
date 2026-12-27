# ระบบสร้างวิดีโอ (AI Video Studio)

ให้ AI สร้างวิดีโอการ์ตูนด้วยคำสั่งได้ง่ายและมีคุณภาพ รันบน Android ผ่าน Termux (Python + Pillow + ffmpeg)

## วิธีทำงาน
AI เขียนไฟล์ฉาก JSON -> `studio.py check` (ตรวจข้อผิดพลาดและการชน/ทะลุ) -> `studio.py render` -> ได้ MP4 (ใช้ `ffmpeg`)
ถ้าผิด ระบบคืน JSON error ที่บอกเฟรม เวลา คู่วัตถุ/ตัวละคร และข้อต่อที่ชน (`hand_left`, `hand_right`, `shoulder_left`, `shoulder_right`, `elbow_left`, `elbow_right`, `head`, `torso`)

## คำสั่งที่ใช้ได้
```bash
python3 studio.py assets
python3 studio.py check example.json
python3 studio.py render example.json --out out/test.mp4
python3 studio.py save my_asset.json
python3 studio.py palette reference.mp4
python3 studio.py drive pull   # หรือ push (ต้องตั้ง rclone remote ชื่อ gdrive ก่อน)
python3 studio.py serve --port 8765
```

ดูคู่มือเต็มสำหรับ AI ได้ที่ `SKILL.md`

## สถานะฟังก์ชัน
1. **กันทะลุข้อต่อ/ตัวละคร**: เสร็จและทดสอบแล้ว (คืน error บอกเฟรม คู่ที่ชน และข้อต่อครบ 8 จุด)
2. **ฟิสิกส์และแรงโน้มถ่วงเปิดเป็นค่าเริ่มต้น**: เสร็จและทดสอบแล้ว (`physics: true`, `gravity: 1800`, 4 substeps/frame, แก้ลำดับ static box ให้วัตถุตกทับกันถูก)
3. **สภาพอากาศ**: เสร็จและทดสอบแล้ว (`none`, `rain`, `storm`, `wind`, `snow` โดยลมมีผลกับวัตถุเคลื่อนที่)
4. **ถือของอัตโนมัติ**: เสร็จและทดสอบแล้ว (ใส่ชื่อวัตถุ จับ 1 หรือ 2 มืออัตโนมัติผ่าน `hands` และ `joints` ใน `Cartoon_Char_Gen.py`)
5. **แอนิเมชัน**: เสร็จและทดสอบแล้ว (`stand`, `walk`, `run`, `march`, `wave`, `point`, `sit`, `jump`, `fall`, `fly`, `swim`, น้ำเคลื่อนไหว, ของตก)
6. **แนะนำโทนสีจากวิดีโอตัวอย่าง**: เสร็จและทดสอบแล้ว (`palette` คืนทั้ง hex colors + `suggested_theme` + `suggested_sky_ground`)
7. **คลังวัตถุพื้นฐาน + Google Drive**: วัตถุพื้นฐาน 12 ชิ้น (ปรับรายละเอียดเส้นสีพลัม/แสงเงาแล้ว) + คำสั่ง `save` / `drive` พร้อมใช้ (**ยังรอตั้งค่า OAuth `rclone config` เพื่อทดสอบซิงก์ Google Drive จริง**)
8. **ระบบดูวิดีโอ**: เสร็จและทดสอบแล้ว (`serve` รองรับ HTTP Range สำหรับเล่น/เลื่อน/วนซ้ำบนมือถือ)
9. **UI ใช้บนมือถือ**: เสร็จแล้ว (แท็บตัวช่วยจัดฉาก + JSON ดิบ, ปุ่มใหญ่กดง่าย, แสดงผลตรวจ/error และตัวเล่นวิดีโอ)
10. **Skill สำหรับ AI**: เสร็จแล้ว (`SKILL.md`)

## ที่ยังรอจากผู้ใช้
- ไฟล์ `Cartoon_Char_Gen.py` ต้นฉบับ เพื่อเรนเดอร์เทียบภาพกับเวอร์ชันปัจจุบันว่าไม่แย่ลง
- รัน `rclone config` (ล็อกอิน Google Drive ตั้งชื่อ remote ว่า `gdrive`) เพื่อทดสอบ `drive push/pull`
