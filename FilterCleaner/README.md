# MTC Filter Cleaner

เครื่องมือนี้ช่วยค้นหา เลือก และส่งรายการ Filter/Element ไปยังขั้นตอนลบใน Dynamo โดยให้ผู้ใช้ยืนยันก่อน ผู้ใช้งานทั่วไปให้เปิด `Manuals\MTC_FilterCleaner_Manual.html`

## โครงสร้างโฟลเดอร์

```text
FilterCleaner\
|-- Dynamo\                 Graph หลักและขั้นตอน Delete
|-- Python\                 UI เลือกรายการ แยกตาม Revit version
|-- Manuals\                คู่มือ End User
`-- README.md
```

## Input และ Output

- `IN[0]`: List ของ Element/Filter ที่ Dynamo เตรียมไว้
- `IN[1]`: Boolean เปิดหรือข้ามการแสดง UI
- `OUT`: รายการที่ผู้ใช้ยืนยันให้ Dynamo ดำเนินการต่อ

Python script ไม่ได้เป็นผู้ลบโดยตรงในทุก workflow จุด Delete จริงอาจอยู่ใน Dynamo graph จึงต้องตรวจทั้งสองส่วนก่อนแก้

## จุดที่ผู้ดูแลอาจต้องแก้

- `[USER CONFIG]` ตำแหน่ง Input, ขนาดหน้าต่าง, ข้อความปุ่ม และสี UI
- Dynamo graph: Node ที่รวบรวม Filter, Boolean Run และ Node Delete
- `[VERSION]` วิธีสร้าง UI ของ IronPython/Revit 2024 กับ CPython3/Revit 2026

ไฟล์ `.dyn` เป็น JSON ห้ามเพิ่มคอมเมนต์ข้อความลงใน Source JSON ให้ใช้ Note node ใน Dynamo หรือ README

## ขั้นตอนทดสอบที่ปลอดภัย

1. ใช้โมเดลสำเนา
2. ตรวจว่า `IN[0]` มีเฉพาะรายการที่ต้องการให้เลือก
3. ทดสอบ Cancel และตรวจว่า `OUT` เป็น List ว่าง
4. ทดสอบเลือกรายการเดียว รายการชื่อซ้ำ และ Select All
5. ตรวจ Dynamo graph ว่า Delete ทำงานเฉพาะรายการใน `OUT`
6. ตรวจ Undo และผลกระทบกับ View Template

## ข้อควรระวัง

- การลบ Filter อาจกระทบ View และ View Template จำนวนมาก
- ห้ามเปลี่ยน `OUT` ให้ส่งรายการทั้งหมดเมื่อผู้ใช้กด Cancel
- อย่าคัดลอก UI implementation ข้าม Python engine โดยไม่ทดสอบ

## ป้ายคอมเมนต์

ค้นหา `[USER CONFIG]`, `[VERSION]`, `[DEPENDENCY]` และ `[DO NOT EDIT]` เพื่อดูจุดที่ตั้งใจให้ผู้รับช่วงต่อปรับ
