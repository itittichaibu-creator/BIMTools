# RevitProjectFamilyExtractor 2025

## การทำงาน

Add-in นี้บันทึก editable Family จาก Active Project เป็นไฟล์ `.rfa`

1. เลือกโฟลเดอร์ปลายทาง
2. เลือกตาม Family หรือ Category
3. เลือกรายการและกด `SAVE TO FOLDER`
4. เลือกวิธีจัดการไฟล์เดิม: Overwrite All, Skip Existing หรือ Cancel
5. ตรวจสรุป Saved, Overwritten, Skipped และ Failed

System Family, In-place Family และ Family ที่แก้ไขไม่ได้จะไม่ถูกนำมาประมวลผล ชื่อไฟล์ที่ไม่ถูกต้องจะถูกปรับ และชื่อซ้ำจะเติมเลขต่อท้าย

## Build

รัน `build.bat Release` แล้วตรวจ package ที่ `Release\Revit2025`
