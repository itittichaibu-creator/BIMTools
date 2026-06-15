# Changelog

## 2026-06-15

### Renamed

- เปลี่ยนชื่อเครื่องมือจาก `RevitProjectFamilyExtractor` เป็น `RevitFamilyFileExporter` เพื่อแยกหน้าที่จากเครื่องมือตรวจ Parameter, รูป, LOD และ LOI
- เก็บโปรเจกต์เดิมไว้ที่ `RevitProjectFamilyExtractor` เป็น backup และสร้างโปรเจกต์ใหม่ที่ `RevitFamilyFileExporter`
- เปลี่ยนชื่อ root folder, C# namespaces, assemblies, project files, `.addin`, Python scripts, Dynamo graph, Handover manual และข้อความใน Markdown/HTML/UI ทั้งหมด
- เปลี่ยน Ribbon button id เป็น `cmdRevitFamilyFileExporter` และชื่อปุ่มเป็น `Family File Exporter`
- เปลี่ยน manager class จาก `RevitExtractorManager` เป็น `FamilyFileExporterManager`
- คง AddInId `74E444AA-DDC6-40B4-BE85-FC1FF507A63E` เพื่อรักษา identity ของ Add-in เดิมหลัง rename

### Fixed

- คืนการติดตั้ง `RevitFamilyCombinedExtractor` ตัวเดิมสำหรับ Revit 2024
- เปลี่ยน ClientId ของ `RevitProjectFamilyExtractor` เป็น `74E444AA-DDC6-40B4-BE85-FC1FF507A63E` เพื่อให้เครื่องมือเก่าและใหม่โหลดพร้อมกันได้
- อัปเดต manifest ใน C# source, Release 2024-2026 และ Addins 2024 ให้ใช้ GUID ใหม่ตรงกัน
- เปลี่ยน Ribbon button id ของเครื่องมือใหม่จาก `cmdRevitFamilyExtractor` เป็น `cmdRevitProjectFamilyExtractor` เพื่อไม่ชนกับเครื่องมือเดิมเมื่อโหลดพร้อมกัน
- เปลี่ยนข้อความปุ่มของเครื่องมือใหม่เป็น `Project Family Extractor` เพื่อแยกจากเครื่องมือเดิมอย่างชัดเจน
- นำ element `SuppressedWarning` ที่ไม่อยู่ใน manifest มาตรฐานออก เพราะทำให้ Revit 2024 ข้ามการโหลด Add-in ใหม่โดยไม่เรียก `App.OnStartup`

### Verified

- C# Add-in build Release สำเร็จสำหรับ Revit 2024, 2025 และ 2026 โดยไม่มี warning หรือ error
- ติดตั้ง DLL ที่ build ใหม่สำหรับ Revit 2024 และตรวจสอบ SHA-256 ตรงกับไฟล์ Release
- ตรวจสอบ manifest ที่ติดตั้งและ manifest ใน Source/Release 2024-2026 ว่า parse ได้และไม่มี `SuppressedWarning` เหลืออยู่
- หลัง rename ได้ build Revit 2024, 2025 และ 2026 ใหม่สำเร็จ โดยแต่ละเวอร์ชันมี `0 warnings` และ `0 errors`
- ตรวจ active source และ Release แล้วไม่พบชื่อ `RevitProjectFamilyExtractor` เหลืออยู่ ยกเว้นประวัติใน Changelog/Codex log และ backup ที่ตั้งใจเก็บไว้
- ตรวจ manifest XML, Dynamo JSON และ Python syntax ทั้งสามเวอร์ชันผ่าน
- ติดตั้ง `RevitFamilyFileExporter` สำหรับ Revit 2024 แล้ว พร้อมสำรองและนำไฟล์ติดตั้ง `RevitProjectFamilyExtractor` ออกจาก Addins โดยคง `RevitFamilyCombinedExtractor` ไว้ครบ

## 2026-06-12

### Fixed

- ปรับ Python ทุก Revit version ให้ตรวจสิทธิ์เขียนด้วย temporary filename แบบสุ่มและ exclusive create
- เพิ่ม filename sanitization สำหรับชื่อว่าง trailing dots/spaces และ Windows reserved names
- ป้องกัน Family หลายรายการใช้ output path เดียวกันด้วย suffix `_1`, `_2` และลำดับถัดไป
- รับประกันว่า Family document ถูกปิดใน `finally` โดยไม่หยุด batch เมื่อการปิดเกิด exception
- อัปเดต embedded Python code ภายใน Dynamo graphs ทั้ง Revit 2024, 2025 และ 2026
- เปลี่ยน Dynamo node description ให้ตรงกับการบันทึก Family ลงโฟลเดอร์
- เขียน Guide window, README, user manual, project manual และ handover document ใหม่ให้ตรงกับ workflow สองโหมด

### Verified

- Dynamo graph ทั้งสามไฟล์ผ่านการ parse JSON
- ไม่พบข้อความหรือ dependency จาก workflow เดิมใน active source และ documentation
- C# Add-in build Release สำเร็จสำหรับ Revit 2024, 2025 และ 2026 โดยไม่มี warning หรือ error

### Remaining

- ต้องทดสอบ Mode 1, Mode 2 และ collision policies ภายใน Revit จริง
