# Archive / Legacy Files

โฟลเดอร์นี้ใช้สำหรับเก็บไฟล์เก่า โค้ดต้นฉบับดั้งเดิม (Legacy) หรือเวอร์ชันเก่าที่เคยถูกพัฒนาแยกกันเป็น Standalone Scripts แบบไม่มี UI หรือใช้หน้าต่าง Command Prompt ก่อนที่จะถูกควบรวมและพัฒนามาเป็น C# Add-in / Python UI แบบปัจจุบัน 

**จุดประสงค์ในการเก็บไว้ที่นี่:**
1. เพื่อกันความสับสนของ End User ไม่ให้เผลอไปกดรันไฟล์เก่าในโปรเจกต์หลัก
2. เก็บไว้เป็นประวัติอ้างอิง หรือใช้เพื่อศึกษา Logic เดิม หากมีความจำเป็นต้องย้อนกลับไปดู

### โฟลเดอร์ที่ถูกเก็บ:
- **RevitFamilyFileExporter_Legacy**: โค้ดเก่าของ File Exporter ที่เคยแยกสคริปต์เป็นโหมดๆ (เช่น ByFamily, ByCategory, Batch)
- **RevitFamilyQAInspector_Legacy**: โค้ดเก่าของ QA Inspector ที่เคยแยกโหมดคล้ายกัน
- **RevitFamilyCombinedExtractor** / **RevitProjectFamilyExtractor**: โฟลเดอร์ของ Agent ชุดก่อนหน้าที่พยายามรวมเครื่องมือแต่โครงสร้างยังไม่เรียบร้อย
