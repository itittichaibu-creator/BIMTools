# RevitProjectFamilyExtractor Handover

## Purpose

บันทึก editable Revit Family จาก Active Project เป็นไฟล์ `.rfa` ลงในโฟลเดอร์ที่ผู้ใช้เลือก ไม่มีการสร้างรายงานหรือไฟล์ประกอบอื่น

## Supported Versions

| Revit | C# Target | Package |
|---|---|---|
| 2024 | .NET Framework 4.8 | `Release\Revit2024` |
| 2025 | .NET 8 Windows | `Release\Revit2025` |
| 2026 | .NET 8 Windows | `Release\Revit2026` |

## Active Components

- `CSharp\Revit20XX`: Add-in source, UI, manifest และ build script
- `Python\Revit20XX`: Python implementation สำหรับ Dynamo
- `Dynamo`: Graph แยกตาม Revit version
- `Release`: ชุดติดตั้งที่สร้างจาก build ล่าสุด
- `Archive`: source รุ่นเดิมเพื่ออ้างอิง ไม่รวมในการตรวจ active distribution

## Processing Flow

1. ตรวจ Active Project และโฟลเดอร์ปลายทาง
2. ตรวจสิทธิ์เขียนด้วย temporary file ชื่อสุ่ม
3. เลือก Family หรือ Category
4. สร้าง output path แบบหนึ่ง Family ต่อหนึ่ง path
5. ขอ collision policy เมื่อมีไฟล์อยู่แล้ว
6. ใช้ `EditFamily`, `SaveAs` และปิด Family document ใน `finally`
7. แสดง Selected, Saved, Overwritten, Skipped และ Failed

## Filename Rules

- แทนอักขระต้องห้ามของ Windows
- ตัดช่องว่างและจุดท้ายชื่อ
- ป้องกัน reserved names เช่น `CON`, `PRN`, `AUX`, `NUL`, `COM1` และ `LPT1`
- เติม `_1`, `_2` เมื่อหลาย Family ให้ชื่อไฟล์เดียวกัน

## Build And Release

1. ตรวจว่า Revit API ใน `CSharp\Revit20XX\lib\RevitAPI` ตรงเวอร์ชัน
2. รัน `build.bat Release`
3. ตรวจ `.addin`, DLL และไฟล์ runtime ใน `Release\Revit20XX`
4. ห้ามคัดลอก DLL ข้าม Revit version

## Runtime Test Checklist

- Mode 1 เลือกหลาย Family
- Mode 2 เลือก Category
- Overwrite All, Skip Existing และ Cancel
- ชื่อ Family ที่มีอักขระต้องห้ามหรือชื่อซ้ำ
- Family ที่เปิดหรือบันทึกไม่ได้
- ยืนยันว่า Family document ทุกไฟล์ถูกปิดหลังจบงาน
