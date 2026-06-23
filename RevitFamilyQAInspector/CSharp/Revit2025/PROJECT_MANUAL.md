# Revit Family QA Inspector (C# Add-in)

โปรแกรมสำหรับดึงรูปภาพ 3D และข้อมูลพารามิเตอร์ของ Revit Family ออกมาเป็นตาราง Excel แบบอัตโนมัติ ซึ่งถูกออกแบบมาเพื่อลดความซ้ำซ้อนของการทำตารางข้อมูลแบบเก่า และช่วยให้การรีวิวข้อมูล Family หรือเช็คพารามิเตอร์ทำได้ง่ายขึ้นมาก

## ฟีเจอร์หลัก (Key Features)
1. **ดึงเฉพาะ 3D Images:** ได้ตาราง Excel ที่มีรูป 3D พร้อมชื่อ Family/Category 
2. **ดึงเฉพาะ Parameters:** ได้ตาราง Excel สรุปพารามิเตอร์ของทุก Type โดยมีสีแยกประเภทพารามิเตอร์อย่างชัดเจน
3. **ดึงแบบผสม (Both 3D & Params):** ได้ตารางที่มีทั้งภาพ 3D และพารามิเตอร์ในหน้าเดียวกัน 
4. **ไม่ต้องพึ่งพา Excel ในเครื่อง:** ระบบประมวลผลด้วย EPPlus ทำงานได้ไวมากและไม่ต้องเปิดโปรแกรม Excel ทิ้งไว้
5. **Standalone Add-in:** ใช้งานง่ายๆ ผ่าน Ribbon Menu ใน Revit ไม่ต้องรันผ่าน Dynamo

---

## รูปแบบการทำงาน 4 โหมด และตัวอย่างผลลัพธ์ (Simulated Results)

### โหมดที่ 1 & 2: Active Project
**การทำงาน:** ดึงข้อมูลจากไฟล์ Revit ที่เปิดอยู่ สามารถดึงแบบเจาะจงราย Family (Mode 1) หรือดึงเหมาตามหมวดหมู่ (Mode 2)
**ผลลัพธ์ (ตารางจำลอง):** 
- ดึง "ทุก Type" ของ Family นั้นๆ มาลงบรรทัดใหม่
- คอลัมน์ภาพ 3D จะถูกขยายครอบคลุม (Merge) บรรทัดของทุก Type ใน Family นั้นๆ

| Family Name | Type Name | 3D Image | Category | Width | Height | Material |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Door_01** | 900x2000 | 🚪<br>*(รูป 3D ของ Door_01)* | Doors | 900 | 2000 | Wood |
| **Door_01** | 800x2000 | ^ | Doors | 800 | 2000 | Wood |
| | | | | | | |
| **Window_01**| 1200x1200 | 🪟<br>*(รูป 3D ของ Window_01)*| Windows | 1200 | 1200 | Glass |

### โหมดที่ 3 & 4: External Files (.rfa)
**การทำงาน:** ดึงข้อมูลข้ามไฟล์โดยตรง (Batch Process) เลือกว่าจะดึงทั้งโฟลเดอร์ (Mode 3) หรือจิ้มเลือกไฟล์เองทีละไฟล์ (Mode 4) 
**ผลลัพธ์ (ตารางจำลอง):** 
- ดึงข้อมูลแบบ "ตารางเดี่ยว" (Unified Table) ทอดยาวลงมา
- ดึงเฉพาะ Type ปัจจุบัน (Default Type) ของแต่ละไฟล์ 
- ซ่อนคอลัมน์ "Type Name"
- พารามิเตอร์ไหนที่ Family นั้นไม่มี จะแสดงผลเป็นเซลล์สีเทา (Missing)

| Family Name | 3D Image | Category | Width | Height | Fire Rating | Manufacturer |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **Door_01** | 🚪 *(รูป 3D)* | Doors | 900 | 2000 | 1 hr | *[สีเทา]* |
| **Window_01** | 🪟 *(รูป 3D)* | Windows | 1200 | 1200 | *[สีเทา]* | GlassCorp |
| **Table_01** | 🪑 *(รูป 3D)* | Furniture | 1500 | *[สีเทา]*| *[สีเทา]* | IKEA |

---

## ความหมายของสีหัวตาราง (Parameter Colors)
ในตาราง Excel พารามิเตอร์จะถูกแบ่งตามสีหัวตารางดังนี้:
- 🟦 **สีน้ำเงิน (Dark Blue):** Built-in / System Parameter
- 🟩 **สีเขียว (Dark Green):** Family Parameter
- 🟧 **สีส้ม (Dark Orange):** Shared Parameter
- ⬛ **สีเทา/ดำ:** ข้อมูลทั่วไป (Family Name, Type Name, File Path)

---

## วิธีการติดตั้ง
1. เลือกชุดติดตั้งจาก `Release\Revit20XX` ที่ตรงกับ Revit version และผ่านการ Build แล้ว
2. คัดลอกไฟล์ `.addin` ชั้นนอก พร้อมโฟลเดอร์ชื่อเครื่องมือทั้งโฟลเดอร์จาก Release package ไปวางคู่กันที่โฟลเดอร์ Add-ins ของ Revit:
   - `%AppData%\Autodesk\Revit\Addins\[Year]`
3. ตรวจสอบว่าไฟล์ `RevitFamilyQAInspector.addin` อยู่คู่กับโฟลเดอร์ `RevitFamilyQAInspector` และค่า `<Assembly>` ชี้ไปที่ `RevitFamilyQAInspector\\RevitFamilyQAInspector.dll`
4. เปิดโปรแกรม Revit จะมีแท็บคำว่า **MTC Tools** ปรากฏขึ้นมา

## วิธีการใช้งานเบื้องต้น
1. เปิดโปรแกรม Revit ไปที่แท็บ **MTC Tools**
2. คลิกปุ่ม **Data Extractor** 
3. เมื่อหน้าต่างเด้งขึ้นมา ให้เลือก **โหมดการดึงข้อมูล (1 ถึง 4)**
4. ติ๊กเลือกว่าจะเอาภาพ 3D และ/หรือ Parameters
5. หากใช้โหมด 3 หรือ 4 จะมีให้เลือกว่า "Include 2D Families" ด้วยหรือไม่
6. กดปุ่ม `CONTINUE` 
7. รอโปรแกรมประมวลผล เมื่อเสร็จสิ้นหน้าต่างบันทึกไฟล์ (Save File Dialog) จะปรากฏขึ้นเพื่อให้คุณเลือกที่เซฟตาราง Excel

---
<div align="center">
  <b>&copy; 2026 METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD | Developed by ittichai.b</b>
</div>


