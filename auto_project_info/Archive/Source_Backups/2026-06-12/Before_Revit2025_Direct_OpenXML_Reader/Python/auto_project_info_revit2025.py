import clr
import sys

# 1. Import Revit API & Services
clr.AddReference('RevitAPI')
from Autodesk.Revit.DB import *

clr.AddReference("RevitServices")
import RevitServices
from RevitServices.Persistence import DocumentManager
from RevitServices.Transactions import TransactionManager

# เตรียมข้อมูลเบื้องต้น
doc = DocumentManager.Instance.CurrentDBDocument
project_info = doc.ProjectInformation

# [DEPENDENCY] Revit 2025 Dynamo must pass the table from Data.OpenXMLImportExcel into IN[0].
# Do not use the legacy Data.ImportExcel node; its input signature is incompatible with this graph.
# รับค่า List ของข้อมูล Excel ที่ถูกอ่านมาแล้วจากโหนด Data.OpenXMLImportExcel
excel_data = IN[0]

# ตรวจสอบว่ามีข้อมูลส่งเข้ามาจริงไหม
if not excel_data or not isinstance(excel_data, list):
    OUT = "ไม่มีข้อมูลส่งมาจาก Excel"
    sys.exit()

results = []

# เริ่ม Transaction ใน Revit เพื่อเตรียมเขียนข้อมูล
TransactionManager.Instance.EnsureInTransaction(doc)

try:
    # [USER CONFIG] Index 3 and columns 0/2/3 must match the current Excel template.
    # ใน Python List จะเริ่มนับจาก 0 
    # แถวที่ 4 ของ Excel จะตรงกับ Index ที่ 3 ของ List
    # เราจะทำการสไลด์เอาตั้งแต่ Index ที่ 3 เป็นต้นไปจนจบไฟล์
    for row_data in excel_data[3:]:
        
        # ตรวจสอบความปลอดภัยว่าแถวนั้นมีคอลัมน์ครบตามที่ต้องการไหม
        if len(row_data) < 4:
            continue
            
        # การจับคู่คอลัมน์ (Excel เป็น 1-based, Python เป็น 0-based)
        # Col A (1) -> Index 0: Parameter Name
        param_name = row_data[0]
        # Col C (3) -> Index 2: Id / License No.
        license_id = row_data[2]
        # Col D (4) -> Index 3: Thai Name
        thai_name = row_data[3]
        
        # ถ้าชื่อตำแหน่ง (Parameter Name) ว่างให้ข้ามแถวนั้น
        if not param_name or str(param_name).strip() == "":
            continue 
            
        # 1. กรอกชื่อภาษาไทย (Thai Name)
        p1 = project_info.LookupParameter(str(param_name).strip())
        if p1:
            p1.Set(str(thai_name).strip() if thai_name else "")
            
        # 2. กรอกเลขใบอนุญาต (License No.)
        license_param_name = f"{str(param_name).strip()} License No."
        p2 = project_info.LookupParameter(license_param_name)
        if p2:
            p2.Set(str(license_id).strip() if license_id else "")
            
        results.append(f"Updated: {str(param_name).strip()}")

    # บันทึกการเปลี่ยนแปลงใน Revit
    TransactionManager.Instance.TransactionTaskDone()
    OUT = results

except Exception as ex:
    # หากเกิดข้อผิดพลาดให้พ่น Error ออกมาดู
    OUT = f"เกิดข้อผิดพลาดภายในระบบ: {str(ex)}"
