---
name: ai-video-studio
description: สร้างวิดีโอการ์ตูน 2D ด้วย AI Video Studio บน Android Termux (JSON scene -> check -> render MP4) พร้อมระบบกันทะลุข้อต่อ ฟิสิกส์ อากาศ ถือของอัตโนมัติ แนะนำโทนสี และซิงก์ Google Drive
---

# AI Video Studio Skill

คู่มือสำหรับ AI ในการเขียนฉาก JSON ตรวจข้อผิดพลาด และเรนเดอร์วิดีโอ MP4 คุณภาพด้วย `studio.py` + `Cartoon_Char_Gen.py` บน Termux

## เริ่มใช้งาน (โหลดสคริปต์จาก GitHub)

```bash
pkg install -y git python ffmpeg python-pillow   # Termux
git clone https://github.com/kelio554/ai-video-studio ~/ai-video-studio
cd ~/ai-video-studio && git pull                 # มีอยู่แล้วให้ pull
python3 studio.py render example.json --out out/test.mp4
```
อ่าน `README.md` และไฟล์นี้ก่อนทำงาน พัฒนาต่อจากของเดิม ห้ามเขียนใหม่ทั้งหมด

## ลำดับการทำวิดีโอ
1. แตกเรื่องเป็นฉากสั้น ๆ ฉากละ 1 ไฟล์ JSON (2D หรือ `"mode": "3d"`)
2. เลือกธีมสี (ตารางด้านล่าง)
3. `check` จนไม่มี error แล้ว `render`
4. แตกเฟรมรวมเป็นภาพเดียวแล้วเปิดดูก่อนบอกว่าเสร็จ: `ffmpeg -i out/v.mp4 -vf "fps=1,scale=360:-1,tile=3x2" -frames:v 1 out/check.png`

## โทนสี (`theme`: ท้องฟ้า / พื้น)
| theme | ฟ้า | พื้น | ใช้กับ |
|---|---|---|---|
| day | #aee2ff | #8ccf6a | กลางวัน สดใส |
| sunset | #ffb482 | #9a6a5a | เย็น ย้อนอดีต |
| night | #1f2650 | #2f4a45 | กลางคืน |
| candy | #ffd6ec | #b8e8c8 | น่ารัก |
| space | #0d0b24 | #2a2448 | อวกาศ |
| storm | #6b7488 | #4d6150 | พายุ ตึงเครียด |

## โมเดล 3D ใน Google Drive
- ที่อยู่: `VideoStudio_Hub/3D_Models` (ไฟล์ `.glb`; ชุดของใช้/ตัวละครอยู่ใน `Everyday_And_Humans_GLB`)
- **ตอนนี้ตัวเรนเดอร์ยังโหลด `.glb` ไม่ได้** ห้ามใส่ในฉาก ให้ใช้ box / sprite / preset ไปก่อน

## สไตล์ตามวิดีโอตัวอย่าง (True-story cartoon Shorts)
ตัวอย่างอยู่ในโฟลเดอร์ `ตัวอย่างวีดีโอ` ใน Google Drive
วิเคราะห์จากเฟรมจริงของ `The Ancient Jar That Warned an Empire.mp4` (480x854, 30fps, 65 วินาที, มีเสียง)
- เรื่องจริงเชิงความรู้ (ประวัติศาสตร์/วิทยาศาสตร์): ถูกหัวเราะเยาะ -> โดนไล่ -> เหตุการณ์พิสูจน์ว่าถูก + ผ่าให้ดูกลไกข้างใน
- ตัวละคร 2D หัวกลมขาว ตาคิ้วเส้นดำ ชุดสีทึบตัดเส้น บนฉาก 3D ที่ละเอียด (วัตถุมีแสงเงา ทองเงาวาว)
- มุมกล้องหลากหลาย: โคลสอัป, มุมกว้าง, มองจากบน, ภาพตัดขวาง; หลังเบลอ (depth of field)
- สีเปลี่ยนตามอารมณ์: ในวังแดง/ทอง, กลางวันฟ้าสด, กลางคืนน้ำเงินม่วง + ไฟส้ม, ตอนจบส้มชมพู
- ซับอังกฤษสั้น 1-3 คำ กลางจอค่อนล่าง (~68% ของความสูง) ตัวหนาสีขาวขอบดำ
- เปลี่ยนฉากบางช่วงแบบ crossfade

### ข้อจำกัดของ studio.py ตอนนี้
ยังไม่มีซับทีละคำและเสียง ให้แจ้งผู้ใช้ก่อนส่งงาน ใช้ `"mode": "3d"` และทำช็อตละไฟล์ แล้วต่อด้วย ffmpeg concat

## คำสั่งหลัก (CLI)

```bash
cd ~/ai-video-studio
python3 studio.py assets                          # ดูรายชื่อวัตถุ ตัวละคร ท่า สีหน้า อากาศ ธีม
python3 studio.py check scene.json                # ตรวจ JSON และการชน/ทะลุข้อต่อก่อนเรนเดอร์
python3 studio.py render scene.json --out out/v.mp4  # ตรวจ + เรนเดอร์เป็น MP4 (ffmpeg)
python3 studio.py save my_prop.json               # บันทึกวัตถุใหม่ลง library/
python3 studio.py palette ref.mp4                 # แนะนำโทนสี + ธีมจากวิดีโอตัวอย่าง
python3 studio.py drive pull                      # ดึงคลังวัตถุจาก Google Drive (ผ่าน rclone)
python3 studio.py drive push                      # ส่งคลังวัตถุขึ้น Google Drive (ผ่าน rclone)
python3 studio.py serve --port 8765               # เปิด UI มือถือและตัวดูวิดีโอที่ 127.0.0.1:8765
```

## โครงสร้างไฟล์ฉาก JSON

```json
{
  "size": [720, 1280],
  "fps": 12,
  "duration": 3,
  "theme": "day",
  "physics": true,
  "gravity": 1800,
  "tolerance": 60,
  "weather": { "type": "rain", "wind": 0 },
  "allow": [["kid", "ball"]],
  "characters": [
    {
      "id": "kid",
      "char": "kid",
      "x": 170,
      "to_x": 230,
      "action": "walk",
      "expr": "smile",
      "scale": 0.55,
      "hold": "phone"
    }
  ],
  "objects": [
    { "id": "sun", "type": "sun", "x": 600, "y": 230 },
    { "id": "ball", "type": "ball", "x": 340, "y": 250, "bounce": 0.35 }
  ]
}
```

### ค่าที่รองรับ
- **ธีมสี (`theme`)**: `day`, `sunset`, `night`, `candy`, `space`, `storm`
- **อากาศ (`weather.type`)**: `none`, `rain`, `storm`, `wind`, `snow` (`wind` บวก/ลบดันวัตถุที่เคลื่อนที่ได้)
- **ตัวละคร (`char`)**: `scholar`, `gentleman`, `engineer`, `soldier`, `lady`, `explorer`, `townsfolk`, `kid`
- **ท่าทาง (`action`)**: `stand`, `walk`, `run`, `march`, `wave`, `point`, `sit`, `jump`, `fall`, `fly`, `swim`
- **สีหน้า (`expr`)**: `neutral`, `stern`, `grin`, `laugh`, `whistle`, `nervous`, `shock`, `relief`, `relief_open`, `dazed`, `pained`, `smile`, `smile_closed`, `lick`
- **วัตถุพื้นฐาน (`type` / `hold`)**: `candy`, `icecream`, `phone`, `shirt`, `ball`, `box`, `rock`, `tree`, `building`, `water`, `solar_system`, `sun` (และวัตถุที่บันทึกเพิ่มใน `library/`)

## กฎการออกแบบและคุณภาพ

1. **ต้องรัน `check` ก่อน `render` เสมอ**
   - หากได้ `{"ok": false, "errors": [...]}` ให้ดู `frame`, `time`, `a`, `b`, `joint` (เช่น `hand_left`, `hand_right`, `shoulder_left`, `elbow_right`, `head`, `torso`)
   - แก้ด้วยการขยับ `x` / `to_x` / `y`, ปรับ `scale`, หรือใส่คู่ที่ตั้งใจให้แตะกันใน `allow`
2. **ฟิสิกส์เปิดเป็นค่าเริ่มต้น**
   - `physics: true`, `gravity: 1800`
   - วัตถุพื้นฐานอย่าง `tree`, `building`, `water`, `solar_system`, `sun` เป็น static โดยอัตโนมัติ (ตั้ง `"static": true` สำหรับวัตถุที่ต้องการให้อยู่นิ่ง)
3. **ถือของอัตโนมัติ (Auto-Grasp)**
   - ใส่แค่ `"hold": "ชื่อวัตถุ"` ระบบจะเลือกจับ 1 หรือ 2 มือตามสเปกวัตถุ และวาดนิ้วทับด้านหน้า
   - ห้ามใส่ `hold` ขณะทำท่า `swim`, `sit`, `fall` และห้ามถือวัตถุที่ `hands == 0` (`tree`, `building`, `water`, `solar_system`, `sun`)
4. **คงสไตล์เดิม**
   - หัวทรงถั่ว เส้นสีพลัม (`#211630`) คมชัด สีตัดกันสดใส
   - ถ้ามีวิดีโออ้างอิงใน Google Drive (`ตัวอย่างวีดีโอ`) ให้รัน `python3 studio.py palette <video.mp4>` เพื่อดึงโทนสีและธีมที่ใกล้เคียงก่อนออกแบบฉาก
   - ความกว้าง/สูงของวิดีโอต้องเป็นเลขคู่เพื่อให้ `ffmpeg` เข้ารหัส `yuv420p` ได้
5. **ทดสอบสั้นก่อนเรนเดอร์ยาว**
   - เริ่มด้วย `duration: 3`, `fps: 12` เพื่อเช็กจังหวะและการชน แล้วค่อยเพิ่มความยาว

## 3D world, 2D characters ("mode": "3d")
Units are metres: x right, y up, z away from the camera. Write the world yourself, then run `check` and fix every error before `render`.
- `world`: {"preset": "city"|"forest"|"park", "seed": 1} (optional ready-made base; omit to build from nothing)
- `floors`: [{"x","z","w","d","color"}] flat areas such as roads, rivers, plazas
- `objects`: boxes {"id","type":"box","x","z","w","h","d","color","windows":true} and sprites {"id","type":<asset>,"x","z","height","y","to":[x,z]}
- `characters`: {"id","char","pos":[x,z],"to":[x,z],"action":stand|walk|run|wave|point|jump|sit,"hold","expr","height"}
- `camera`: {"from":{"pos":[x,y,z],"yaw":deg},"to":{...},"focal":1.1,"horizon":0.45}
- also `theme`, `weather`, `physics`, `duration`, `fps`, `size`, `allow`
Example: example3d.json

## engine3d (three.js) สำหรับงานคุณภาพสูง
ใช้แทน `"mode": "3d"` เดิม แนะนำให้รันบน Colab หรือ PC (Chromium รันบน Termux ตรง ๆ ไม่ได้)
```bash
cd engine3d && npm i && pip install playwright && playwright install --with-deps chromium
apt-get install -y fonts-thai-tlwg fonts-noto-core
python render.py example.json out.mp4     # --still = ภาพตัวอย่างช็อตละ 1 ภาพ
```
- JSON: `shots[]` = `duration`, `mood` (palace/day/night/sunset), `caption` (เว้นวรรคระหว่างคำ), `camera` {from,to,look,lookTo}, `objects`, `characters` {pos,to,expr,color,size}
- `objects.type`: box, pillar, jar, tree, lamp, glb (`file` วางข้างไฟล์ JSON, `size` = ความสูง, `rot` = องศา)
- เสียง: ใส่ `"audio": "voice.mp3"` ที่ระดับบนสุด (ต้องยาวเท่าหรือสั้นกว่าวิดีโอ)
- ซับแบ่งเวลาเท่ากันในแต่ละช็อต ยังไม่ซิงก์ตามเสียง และยังไม่เล่นแอนิเมชันใน GLB
