# Local API

ให้สคริปต์, n8n หรือ pipeline อื่นบนเครื่องเดียวกันส่ง URL เข้าคิวดาวน์โหลดของ Wavrik ได้โดยไม่ต้องกดหน้าจอ งานที่ส่งเข้ามาจะขึ้นในหน้า Downloads เหมือนงานที่เพิ่มเอง และเริ่มดาวน์โหลดเองเมื่ออ่านข้อมูลคลิปเสร็จ

## เปิดใช้งาน

ปิดไว้เป็นค่าเริ่มต้น เปิดโดยแก้ `settings.json` ในโฟลเดอร์ข้อมูลของแอป แล้วเปิด Wavrik ใหม่

```json
{ "localApiEnabled": true, "localApiPort": 47821 }
```

ครั้งแรกที่เปิด แอปจะสร้าง token ไว้ที่ `local_api_token.txt` ในโฟลเดอร์เดียวกัน ทุกคำขอต้องแนบ `Authorization: Bearer <token>`

## ความปลอดภัย

- ฟังเฉพาะ `127.0.0.1` เครื่องอื่นในเครือข่ายเรียกไม่ได้
- ปฏิเสธคำขอที่มี header `Origin` (มาจากเบราว์เซอร์) และคำขอที่ `Host` ไม่ใช่ `127.0.0.1` หรือ `localhost` เพื่อกันเว็บไซต์สั่งดาวน์โหลดแทน
- รับเฉพาะ URL `http`/`https` ผ่านตัวตรวจ URL เดียวกับหน้าจอ งานละไม่เกิน 100 URL และ body ไม่เกิน 64 KB
- ไม่รับโฟลเดอร์ปลายทางจากคำขอ ไฟล์ไปที่ save location ที่ตั้งไว้ในแอปเสมอ
- ไม่ log token หรือ URL ของคำขอ

## Endpoints

| Method | Path | ใช้ทำอะไร |
|---|---|---|
| `GET` | `/health` | เช็คว่าแอปเปิดอยู่ และดูรายชื่อ preset |
| `POST` | `/jobs` | ส่ง URL เข้าคิว body: `{"urls": [...], "preset": "audio_mp3_320"}` (preset ไม่ใส่ก็ได้) ตอบ `202` พร้อม `job_id`, `accepted`, `rejected` |
| `GET` | `/jobs/{job_id}` | สถานะรายURL (`queued`, `fetching`, `ready`, `downloading`, `processing`, `completed`, `failed`, `cancelled`, `rejected`, `removed`), `file_path` เมื่อเสร็จ และ `done: true` เมื่อทุกรายการจบแล้ว |

ตัวอย่าง (PowerShell):

```powershell
$t = Get-Content "$env:APPDATA\Wavrik\local_api_token.txt"
Invoke-RestMethod -Method Post http://127.0.0.1:47821/jobs -Headers @{Authorization="Bearer $t"} -ContentType 'application/json' -Body '{"urls":["https://www.youtube.com/watch?v=..."]}'
```

URL ที่อยู่ในคิวอยู่แล้วจะได้สถานะ `rejected` (`already_in_queue`) ลิงก์ playlist จะถูกเอาออกจากคิวเป็น `removed` เพราะ API ยังไม่ขยาย playlist ให้ ประวัติงานเก็บในหน่วยความจำ 500 งานล่าสุด และหายเมื่อปิดแอป

## Watch folder

วางไฟล์ `*.urls.txt` ไว้ในโฟลเดอร์ `inbox` ของโฟลเดอร์ข้อมูลแอป แอปตรวจทุก 3 วินาที หนึ่งไฟล์เป็นหนึ่งงาน บรรทัดละหนึ่ง URL บรรทัดที่ขึ้นต้นด้วย `#` เป็นหมายเหตุ ยกเว้น `# preset: <key>` ที่ใช้เลือก preset ไฟล์ที่ทำแล้วจะถูกเปลี่ยนชื่อเป็น `<ชื่อ>.urls.txt.<job_id>.done` (หรือ `.error.done` ถ้าไม่มี URL ที่ใช้ได้) จึงไม่ถูกดาวน์โหลดซ้ำ

ใช้ API นี้กับเนื้อหาที่คุณมีสิทธิ์ดาวน์โหลดเท่านั้น เหมือนเงื่อนไขการใช้งานใน README
