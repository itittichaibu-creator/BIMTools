# Auto Project Info

เครื่องมือนี้นำข้อมูลบุคลากรและเลขใบอนุญาตจาก Excel ไปอัปเดต `Project Information` ใน Revit ผู้ใช้งานทั่วไปให้เปิด `Manuals\Auto_Project_Info_Manual.html`

## โครงสร้างโฟลเดอร์

```text
auto_project_info\
|-- Dynamo\                 Dynamo graph ที่ใช้เรียก Python และข้อมูล Excel
|-- Python\                 Script แยกตาม Revit version
|-- Manuals\                คู่มือ End User
|-- WI\                     Work Instruction หรือเอกสารประกอบ
`-- README.md
```

## ความแตกต่างของเวอร์ชัน

- Revit 2024: Python เปิด Excel ผ่าน Microsoft Office Interop และให้ผู้ใช้เลือกไฟล์/Sheet
- Revit 2026: Dynamo อ่าน Excel ก่อน แล้วส่ง List เข้า Python ทาง `IN[0]`

ห้ามแทนที่ Script ข้ามเวอร์ชันโดยไม่ทดสอบ เพราะ Python engine และวิธีอ่าน Excel ต่างกัน

## จุดที่ผู้ดูแลอาจต้องแก้

- `[USER CONFIG]` แถวเริ่มอ่านและ Column mapping ของ Excel
- `[USER CONFIG]` ชื่อ Sheet เริ่มต้น เช่น `Eng name`
- `[USER CONFIG]` รูปแบบชื่อ Parameter และ suffix ` License No.`
- Dynamo graph: Path ของ Excel, Python engine และการต่อ Input/Output

ไฟล์ `.dyn` เป็น JSON ห้ามใส่คอมเมนต์ลงไฟล์โดยตรง ให้เขียน Note node ใน Dynamo หรือบันทึกใน README

## ขั้นตอนแก้ไข

1. สำรอง Script และ Dynamo graph ก่อนแก้
2. ตรวจโครงสร้าง Excel โดยเฉพาะ Header, แถวเริ่มต้น และ Column A/C/D
3. แก้ Script ของแต่ละ Revit version ที่ได้รับผลกระทบ
4. ใช้ไฟล์ Revit และ Excel สำเนาทดสอบก่อน
5. ตรวจค่าทั้งชื่อภาษาไทยและเลขใบอนุญาตใน Project Information
6. อัปเดต Manual หากหน้าจอหรือโครงสร้าง Excel เปลี่ยน

## ข้อควรระวัง

- Script เขียนค่าลงโมเดลจริง ควร Sync/Backup ก่อนใช้งาน
- ชื่อ Parameter ใน Excel ต้องตรงกับ Parameter ใน Revit
- Revit 2024 ต้องมี Microsoft Excel ติดตั้งเพื่อใช้ Interop
- อย่าทดสอบกับ Central Model ฉบับหลักเป็นครั้งแรก

## ป้ายคอมเมนต์

ค้นหา `[USER CONFIG]`, `[PATH]`, `[VERSION]`, `[DEPENDENCY]` และ `[DO NOT EDIT]` เพื่อดูจุดที่ตั้งใจให้ผู้รับช่วงต่อปรับ
