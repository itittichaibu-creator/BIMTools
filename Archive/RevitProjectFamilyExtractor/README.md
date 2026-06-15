# RevitProjectFamilyExtractor

เครื่องมือสำหรับบันทึก editable Revit Family จาก Active Project ออกเป็นไฟล์ `.rfa` ลงในโฟลเดอร์ที่ผู้ใช้เลือก รองรับ Revit 2024, 2025 และ 2026 ทั้ง C# Add-in และ Python/Dynamo

## Workflow

1. เปิดโปรเจกต์ใน Revit และเรียกใช้เครื่องมือ
2. เลือกโฟลเดอร์ปลายทาง
3. เลือก Mode 1: Select by Family หรือ Mode 2: Select by Category
4. เลือก Family หรือ Category ที่ต้องการ
5. หากมีไฟล์เดิม ให้เลือก Overwrite All, Skip Existing หรือ Cancel
6. โปรแกรมบันทึกแต่ละ Family เป็น `.rfa` และแสดงสรุปผล

## โครงสร้าง

```text
RevitProjectFamilyExtractor\
|-- CSharp\      Add-in แยก Revit 2024/2025/2026
|-- Python\      Python script แยก Revit version
|-- Dynamo\      Dynamo graph แยก Revit version
|-- Manuals\     คู่มือผู้ใช้และเอกสารส่งมอบ
|-- Release\     Package พร้อมติดตั้ง
`-- Archive\     Source เดิมเพื่ออ้างอิงเท่านั้น
```

## การติดตั้ง C# Add-in

คัดลอกไฟล์ `.addin` และโฟลเดอร์ `RevitProjectFamilyExtractor` จาก `Release\Revit20XX` ไปยัง:

```text
%AppData%\Autodesk\Revit\Addins\20XX\
```

ใช้ package ให้ตรงกับ Revit version เสมอ

## ข้อกำหนดการบันทึก

- บันทึกเฉพาะ Family ที่ `IsEditable` และไม่ใช่ In-place Family
- ชื่อไฟล์ที่ Windows ไม่รองรับจะถูกปรับอัตโนมัติ
- ชื่อซ้ำภายในการเลือกเดียวกันจะเติม `_1`, `_2` ต่อท้าย
- Family document จะถูกปิดหลังบันทึกหรือเมื่อเกิดข้อผิดพลาด
- โฟลเดอร์ `Archive` ไม่ใช่ active distribution และไม่ควรนำไปติดตั้ง

## Build

รัน `build.bat Release` ภายใน `CSharp\Revit20XX` จากนั้นตรวจ package ใน `Release\Revit20XX`

รายละเอียดเพิ่มเติม: `Manuals\user_manual.html` และ `Manuals\RevitProjectFamilyExtractor_Handover.md`
