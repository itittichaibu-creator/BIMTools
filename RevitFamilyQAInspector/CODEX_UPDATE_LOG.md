# บันทึกการทำงานของ Codex

บันทึกข้อเท็จจริงเกี่ยวกับการทำงานของ Codex โดยไม่รวมข้อมูลลับและกระบวนการให้เหตุผลภายใน

## 2026-06-15 10:38:03 +07:00 | STARTED

**งาน:** เปลี่ยนชื่อเครื่องมือตรวจ Parameter รูป LOD และ LOI จาก RevitFamilyCombinedExtractor เป็น RevitFamilyQAInspector

**สิ่งที่ดำเนินการ:**
- ยืนยัน source root และเริ่มสำรวจโครงสร้างก่อนเก็บ root เดิมเป็น backup แล้วสร้างโปรเจกต์ชื่อใหม่

**ไฟล์ที่เกี่ยวข้อง:**
- `ทั้งโปรเจกต์`

---


---
**วันที่:** 2026-06-15
**หัวข้อ:** Cleanup & Sync โครงสร้างโปรเจกต์ (Build script, Legacy files, File naming)
**ผู้ดำเนินการ:** Antigravity Agent
**รายละเอียดการเปลี่ยนแปลง:**
- ย้ายโฟลเดอร์ Archive และ legacy_standalone ออกไปเก็บที่ G:\It Ex\Handover\BIM Tools\Archive พร้อมเขียน README อธิบายเพื่อป้องกัน End User สับสน
- สร้าง build_all.bat และ build_202X.bat แยกรายเวอร์ชันในโฟลเดอร์ CSharp เพื่อให้ Developer ใช้งานง่ายขึ้น
- แก้ไข build.bat ให้รองรับ dotnet จากระบบโดยไม่ต้อง Hardcode path ป้องกัน error บนเครื่องอื่น
- ปรับปรุงคู่มือ user_manual.html เพิ่มส่วน Developer Guide และแก้ไขชื่อไฟล์อ้างอิงของ Dynamo/Python ให้ตรงกับชื่อไฟล์จริง
- อัปเดต Custom Tools.html เพื่อแยกระหว่าง File Exporter และ QA Inspector
