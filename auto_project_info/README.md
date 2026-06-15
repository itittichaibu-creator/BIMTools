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
- Revit 2025: Graph ส่ง File Path และ Sheet Name เข้า Python โดยตรง; Python อ่าน `.xlsx` ด้วย OpenXML ภายใน Script
- Revit 2026: ใช้ `Data.OpenXMLImportExcel` เช่นเดียวกับ 2025 แล้วส่ง List เข้า Python ทาง `IN[0]`

ห้ามแทนที่ Script ข้ามเวอร์ชันโดยไม่ทดสอบ เพราะ Python engine และวิธีอ่าน Excel ต่างกัน

## จุดที่ผู้ดูแลอาจต้องแก้

- `[USER CONFIG]` แถวเริ่มอ่านและ Column mapping ของ Excel
- `[USER CONFIG]` ชื่อ Sheet เริ่มต้น เช่น `Eng name`
- `[USER CONFIG]` รูปแบบชื่อ Parameter และ suffix ` License No.`
- Dynamo graph: Path ของ Excel, Python engine และการต่อ Input/Output

## หมายเหตุสำหรับ Revit 2025

Python `auto_project_info_revit2025.py` ใช้กับ Dynamo CPython3 ของ Revit 2025 และอ่าน Excel โดยตรงด้วย ZIP/XML มาตรฐาน จึงไม่ต้องใช้ Node Excel ภายนอก

ใช้ Graph สำหรับ Revit 2025 ซึ่งต่อสายดังนี้:

```text
File Path  -> Python Script IN[0]
Sheet Name -> Python Script IN[1]
Python OUT -> Watch
```

Graph 2025 ไม่ใช้ทั้ง `Data.ImportExcel` และ `Data.OpenXMLImportExcel` เพราะ Workbook บางชุดทำให้ Node เหล่านี้เกิด `NoOverloadMethodResolutionError` หรือ `Object reference not set to an instance of an object`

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
