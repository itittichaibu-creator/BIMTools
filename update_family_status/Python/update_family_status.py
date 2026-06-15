import win32com.client
import win32process
import pythoncom  
import pathlib
import datetime
import os
import re
import shutil 
import gc
import subprocess
import argparse

# ==========================================
# PHASE 1: Configuration
# ==========================================
class Config:
    """[USER CONFIG] Edit deployment-specific values in this block only."""

    # [PATH] Source workbook and generated workbook.
    FILE_PATH = r"C:\Users\ittichai.b\OneDrive - Metric Consulting Engineers & Architects Co.,Ltd\BIM Technical Support - ICB\ME_Revit Family Control.xlsx"
    OUTPUT_PATH = r"C:\Users\ittichai.b\OneDrive - Metric Consulting Engineers & Architects Co.,Ltd\BIM Technical Support - ICB\ME_Revit Family Control_Automated.xlsx"

    # [USER CONFIG] Excel worksheet names must match the workbook exactly.
    SHEET_NAME = "MTC_Library ME_R24"
    LOG_SHEET_NAME = "Update Log"

    # [PATH] Main Library files become "In Main Library"; Dev files become "Under Dev".
    MAIN_LIB_PATH = r"R:\01_MTC_Library\MTC R24 (Update)\03_ME_Library"
    DEV_LIB_PATH = r"R:\05_MTC_Library Development\MTC R24\03_ME_Library"

    # [USER CONFIG] File types included in the recursive scan.
    ALLOWED_EXTENSIONS = (".rfa", ".rvt", ".csv")


def parse_runtime_arguments():
    """Allow deployment defaults to be overridden without editing the Python file."""
    parser = argparse.ArgumentParser(description="MTC Revit Family Status Tracker")
    parser.add_argument("--input", dest="file_path", help="Source Excel workbook")
    parser.add_argument("--output", dest="output_path", help="Output Excel workbook")
    parser.add_argument("--main-lib", dest="main_lib_path", help="Main Library folder")
    parser.add_argument("--dev-lib", dest="dev_lib_path", help="Development Library folder")
    parser.add_argument(
        "--select-paths",
        action="store_true",
        help="Open Windows dialogs instead of using the paths in class Config",
    )
    return parser.parse_args()


def select_runtime_paths():
    """Ask a normal user for all machine-specific paths using Windows dialogs."""
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
    except ImportError as error:
        raise RuntimeError(
            "Python installation does not include tkinter. "
            "Install the standard Python distribution or use command-line path arguments."
        ) from error

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    try:
        messagebox.showinfo(
            "MTC Family Status Tracker",
            "โปรดเลือกไฟล์ Excel และโฟลเดอร์ Library ตามลำดับ\n\n"
            "Path ที่เลือกจะใช้เฉพาะการทำงานรอบนี้\n"
            "ค่ามาตรฐานยังอยู่ใน class Config ของไฟล์ Python",
            parent=root,
        )

        file_path = filedialog.askopenfilename(
            parent=root,
            title="1/4 เลือกไฟล์ Excel ต้นฉบับ",
            filetypes=(("Excel Workbook", "*.xlsx"), ("All files", "*.*")),
        )
        if not file_path:
            return None

        input_path = pathlib.Path(file_path)
        output_path = filedialog.asksaveasfilename(
            parent=root,
            title="2/4 ตั้งชื่อไฟล์ Excel ผลลัพธ์",
            initialdir=str(input_path.parent),
            initialfile=f"{input_path.stem}_Automated.xlsx",
            defaultextension=".xlsx",
            filetypes=(("Excel Workbook", "*.xlsx"),),
        )
        if not output_path:
            return None

        main_lib_path = filedialog.askdirectory(
            parent=root,
            title="3/4 เลือกโฟลเดอร์ Main Library",
            mustexist=True,
        )
        if not main_lib_path:
            return None

        dev_lib_path = filedialog.askdirectory(
            parent=root,
            title="4/4 เลือกโฟลเดอร์ Development Library",
            mustexist=True,
        )
        if not dev_lib_path:
            return None

        return {
            "file_path": file_path,
            "output_path": output_path,
            "main_lib_path": main_lib_path,
            "dev_lib_path": dev_lib_path,
        }
    finally:
        root.destroy()


def get_runtime_paths(arguments):
    if arguments.select_paths:
        selected = select_runtime_paths()
        if not selected:
            raise RuntimeError("ยกเลิกการเลือก Path โดยผู้ใช้")
        return selected

    values = {
        "file_path": arguments.file_path,
        "output_path": arguments.output_path,
        "main_lib_path": arguments.main_lib_path,
        "dev_lib_path": arguments.dev_lib_path,
    }
    supplied = [bool(value) for value in values.values()]
    if any(supplied) and not all(supplied):
        raise ValueError(
            "การรันแบบ command line ต้องระบุ --input, --output, --main-lib และ --dev-lib ให้ครบ"
        )
    if all(supplied):
        return values
    return {
        "file_path": Config.FILE_PATH,
        "output_path": Config.OUTPUT_PATH,
        "main_lib_path": Config.MAIN_LIB_PATH,
        "dev_lib_path": Config.DEV_LIB_PATH,
    }


def initialize_configuration(runtime_paths):

    def configured_path(value):
        return os.path.abspath(os.path.expandvars(os.path.expanduser(value)))

    Config.FILE_PATH = configured_path(runtime_paths["file_path"])
    Config.OUTPUT_PATH = configured_path(runtime_paths["output_path"])
    Config.MAIN_LIB_PATH = configured_path(runtime_paths["main_lib_path"])
    Config.DEV_LIB_PATH = configured_path(runtime_paths["dev_lib_path"])
    Config.ALLOWED_EXTENSIONS = tuple(extension.lower() for extension in Config.ALLOWED_EXTENSIONS)


def validate_configuration():
    errors = []

    if not os.path.isfile(Config.FILE_PATH):
        errors.append(f"ไม่พบไฟล์ Excel ต้นฉบับ: {Config.FILE_PATH}")

    if os.path.normcase(Config.FILE_PATH) == os.path.normcase(Config.OUTPUT_PATH):
        errors.append("ไฟล์ Output ต้องไม่ใช่ไฟล์เดียวกับ Excel ต้นฉบับ")

    output_parent = os.path.dirname(Config.OUTPUT_PATH)
    if not os.path.isdir(output_parent):
        errors.append(f"ไม่พบโฟลเดอร์สำหรับไฟล์ Output: {output_parent}")

    for label, directory in (
        ("Main Library", Config.MAIN_LIB_PATH),
        ("Development Library", Config.DEV_LIB_PATH),
    ):
        if not os.path.isdir(directory):
            errors.append(f"ไม่พบ {label}: {directory}")

    if errors:
        print("[ข้อผิดพลาด] ค่าใน class Config หรือ command-line arguments ไม่พร้อมใช้งาน:")
        for error in errors:
            print(f" - {error}")
        return False

    return True

# ==========================================
# 🧹 HELPER FUNCTIONS (ทำความสะอาดข้อความ)
# ==========================================
def normalize_date(date_str):
    if not date_str: return ""
    date_str = str(date_str).strip()
    match = re.search(r'^(\d{4}-\d{2}-\d{2})', date_str)
    if match: date_str = match.group(1) 
    else: date_str = date_str.split(" ")[0]
            
    for fmt in ['%d-%b-%y', '%d-%b-%Y', '%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d', '%y-%m-%d']:
        try: return datetime.datetime.strptime(date_str, fmt).strftime('%d-%b-%y')
        except ValueError: continue
    return date_str.lstrip('0')

def clean_text(text):
    """ลบช่องว่างส่วนเกิน ป้องกันปัญหาพิมพ์ Spacebar เบิ้ลใน Excel"""
    if not text: return ""
    return re.sub(r'\s+', ' ', str(text)).strip().lower()

def hunt_existing_zombie(filepath):
    """🕵️‍♂️ ภารกิจตามล่า: ปลดล็อคไฟล์เป้าหมายจาก Excel ซอมบี้ที่ค้างอยู่เบื้องหลัง"""
    try:
        wb = win32com.client.GetObject(filepath)
        if wb:
            app = wb.Application
            wb.Close(SaveChanges=False)
            if not app.Visible or app.Workbooks.Count == 0:
                app.Quit()
    except Exception:
        pass

# ==========================================
# 🔍 PHASE 2: File Scanning Module
# ==========================================
def scan_library_files(whitelist):
    found_files = {}

    def scan_directory(root_path, default_status):
        root = pathlib.Path(root_path)
        if not root.exists():
            print(f"[ข้อผิดพลาด] ไม่พบเส้นทาง: {root_path}")
            return
        
        print(f"Scanning {root_path} ...")
        
        def safe_scan(current_dir):
            try:
                for entry in os.scandir(current_dir):
                    if entry.is_dir(follow_symlinks=False):
                        depth = len(pathlib.Path(entry.path).relative_to(root).parts)
                        if depth in (1, 2) and not re.match(r'^\d{2}(?!\d)', entry.name):
                            continue 
                        yield from safe_scan(entry.path)
                    elif entry.is_file() and entry.name.lower().endswith(Config.ALLOWED_EXTENSIONS):
                        yield pathlib.Path(entry.path)
            except Exception: pass

        for file_path in safe_scan(root_path):
            if re.search(r'\.\d+\.(rfa|rvt|csv)$', file_path.name, re.IGNORECASE):
                if file_path.name.lower() not in whitelist:
                    continue 
            
            rel_path = file_path.relative_to(root)
            dir_parts = rel_path.parent.parts 
            
            if len(dir_parts) == 0:
                if re.match(r'^\d{2}(?!\d)', root.name): fam_cat, sub_cat = root.name, ""
                else: fam_cat, sub_cat = "", ""
            elif len(dir_parts) == 1: fam_cat, sub_cat = dir_parts[0], ""
            else: fam_cat, sub_cat = dir_parts[0], dir_parts[1]
            
            is_cancelled = any(part.lower() == 'cancel' for part in file_path.parts)
            status = "Cancelled" if is_cancelled else default_status
            
            try:
                mtime = os.path.getmtime(file_path)
                mod_date = datetime.datetime.fromtimestamp(mtime).strftime('%d-%b-%y')
            except Exception: mod_date = ""
                
            info = {
                "Name": file_path.name,
                "Status": status,
                "Latest Issue Date": mod_date,
                "Family Category": fam_cat,
                "Sub Category": sub_cat,
                "Processed": False
            }
            found_files[file_path.name.lower()] = info

    scan_directory(Config.MAIN_LIB_PATH, "In Main Library")
    scan_directory(Config.DEV_LIB_PATH, "Under Dev")
    return found_files

# ==========================================
# 🎨 PHASE 3: Formatting Module
# ==========================================
def apply_conditional_formatting(rng, is_log_sheet=False):
    rng.FormatConditions.Delete()  
    rules = {
        '="In Main Library"': (14348258, None, False),
        '="Under Dev"': (15917529, None, False),
        '="Waiting for Review"': (13431551, None, False),
        '="File Not Found"': (14079743, 393372, False),
        '="Cancelled"': (15921906, 8421504, True),
        '="Approve"': (13037518, 24832, False),
        '="Approved"': (13037518, 24832, False),
        '="To be Created"': (16772300, 8421504, False)
    }
    for formula, (bg_color, font_color, strike) in rules.items():
        fc = rng.FormatConditions.Add(1, 3, formula)
        fc.Interior.Color = bg_color
        if font_color is not None: fc.Font.Color = font_color
        if strike: fc.Font.Strikethrough = True
        
    if is_log_sheet:
        action_rules = {'="Updated"': 15856352, '="Missing"': 13953791, '="Added"': 15332840}
        for formula, bg_color in action_rules.items():
            fc = rng.FormatConditions.Add(1, 3, formula)
            fc.Interior.Color = bg_color

# ==========================================
# 📊 PHASE 4: Excel Operations Module
# ==========================================
def execute_workflow():
    print("Creating backup and opening Excel in background...")
    
    # 🕵️‍♂️ สั่งปลดล็อคไฟล์จากรอบก่อนหน้า (ถ้ามีค้างอยู่)
    hunt_existing_zombie(Config.OUTPUT_PATH)
    
    try: shutil.copy2(Config.FILE_PATH, Config.OUTPUT_PATH)
    except Exception as e:
        print(f"[ข้อผิดพลาด] เกิดปัญหาในการ Backup ไฟล์: {e}")
        return

    excel = wb = None
    excel_pid = None  # 🎯 ตัวแปรเก็บเป้าหมายสังหาร Process ID

    try:
        excel = win32com.client.DispatchEx("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False
        
        # 🎯 ล็อคเป้า! ดึงรหัส PID ของ Excel ตัวที่บอทสร้างขึ้นมาเพื่อ Kill ตอนจบ
        hwnd = excel.Hwnd
        _, excel_pid = win32process.GetWindowThreadProcessId(hwnd)
        
        try: wb = excel.Workbooks.Open(Config.OUTPUT_PATH)
        except pythoncom.com_error as e:
            if e.hresult == -2147418111 or "rejected by callee" in str(e):
                print("\n[🚨 ตรวจพบโปรแกรมซอมบี้!] Excel ปฏิเสธการเชื่อมต่อ (Call was rejected by callee)")
                print("วิธีแก้ไข: เปิด Task Manager -> แถบ Details -> End Task โปรแกรม EXCEL.EXE ให้หมด แล้วรันใหม่ครับ")
            else: print(f"[ข้อผิดพลาด] ไม่สามารถเปิดไฟล์ Excel ได้: {e}")
            return

        ws = wb.Sheets(Config.SHEET_NAME)
        cat_col, sub_cat_col, name_col, date_col, status_col = 2, 3, 4, 7, 8
        last_row = max(5, ws.Cells(ws.Rows.Count, name_col).End(-4162).Row)
        range_data = ws.Range(ws.Cells(5, 1), ws.Cells(last_row, status_col)).Value
        
        if not range_data:
            print("[แจ้งเตือน] ไม่พบข้อมูลใน Worksheet")
            return

        excel_names = set()
        for row_data in range_data:
            name_val = row_data[name_col - 1]
            if name_val and str(name_val).strip():
                excel_names.add(str(name_val).strip().lower())
                
        found_files = scan_library_files(excel_names)
        if not found_files:
            print("[แจ้งเตือน] ไม่พบไฟล์ที่เข้าเงื่อนไขเลยครับ")
            return

        category_map = {}
        log_entries = []
        updated_count = not_found_count = inserted_count = 0
        run_timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        current_cat = current_sub_cat = ""
        for i, row_data in enumerate(range_data):
            row = i + 5 
            cat_val, sub_cat_val, name_val = row_data[cat_col - 1], row_data[sub_cat_col - 1], row_data[name_col - 1]
            
            if cat_val and str(cat_val).strip(): 
                current_cat = str(cat_val).strip()
                current_sub_cat = "" 
            if sub_cat_val and str(sub_cat_val).strip(): 
                current_sub_cat = str(sub_cat_val).strip()
            
            # 🚀 หัวใจสำคัญ: ใช้ clean_text ล้างช่องว่างก่อนบันทึก Map
            cat_key = clean_text(current_cat)
            sub_cat_key = clean_text(current_sub_cat)
            category_map[(cat_key, sub_cat_key)] = row
            
            if name_val and str(name_val).strip():
                fname = str(name_val).strip()
                search_name = fname.lower()
                old_status = str(row_data[status_col - 1] or "").strip()
                old_date_raw = row_data[date_col - 1]
                
                if hasattr(old_date_raw, 'strftime'): old_date_str = old_date_raw.strftime('%d-%b-%y')
                else: old_date_str = str(old_date_raw or "").strip()
                old_date = normalize_date(old_date_str) 
                
                info = found_files.get(search_name) or found_files.get(f"{search_name}.rfa")
                
                if info:
                    new_status, new_date = info["Status"], info["Latest Issue Date"]
                    if old_status == "Waiting for Review" and new_status == "Under Dev": new_status = "Waiting for Review"
                    if old_status in ["Approve", "Approved"] and new_status == "Under Dev": new_status = old_status 
                    
                    if old_status != new_status or old_date != new_date:
                        ws.Cells(row, status_col).Value = new_status
                        ws.Cells(row, date_col).Value = new_date
                        log_entries.append([current_cat, current_sub_cat, fname, "Updated", old_status, new_status, old_date, new_date, run_timestamp])
                        updated_count += 1
                    info["Processed"] = True
                else:
                    if old_status not in ["To be Created", "Cancelled", "File Not Found"]:
                        ws.Cells(row, status_col).Value = "File Not Found"
                        log_entries.append([current_cat, current_sub_cat, fname, "Missing", old_status, "File Not Found", old_date, "", run_timestamp])
                        not_found_count += 1

        new_files_by_group = {}
        for info in found_files.values():
            if not info["Processed"]:
                new_files_by_group.setdefault((info["Family Category"], info["Sub Category"]), []).append(info)

        sorted_groups = sorted(
            new_files_by_group.keys(), 
            key=lambda k: category_map.get((clean_text(k[0]), clean_text(k[1])), last_row + 1), 
            reverse=True
        )
        
        for group in sorted_groups:
            files = sorted(new_files_by_group[group], key=lambda x: x["Name"])
            
            # 🚀 ค้นหาโดยใช้ clean_text ป้องกันปัญหา Spacebar เบิ้ล
            search_key = (clean_text(group[0]), clean_text(group[1]))
            insert_idx = category_map.get(search_key)
            
            if not insert_idx:
                target_cat = clean_text(group[0])
                matches = [r for (c, s), r in category_map.items() if c == target_cat]
                fallback_idx = max(matches) if matches else last_row
                insert_idx = fallback_idx + 1
            else:
                insert_idx += 1
            
            for info in files:
                ws.Rows(insert_idx).Insert(Shift=-4121, CopyOrigin=0) 
                ws.Cells(insert_idx, name_col).Value = info["Name"]
                ws.Cells(insert_idx, status_col).Value = info["Status"]
                ws.Cells(insert_idx, date_col).Value = info["Latest Issue Date"]
                
                # พิมพ์ชื่อหมวดหมู่ให้เห็นชัดเจน
                ws.Cells(insert_idx, cat_col).Value = info["Family Category"]
                ws.Cells(insert_idx, sub_cat_col).Value = info["Sub Category"]
                
                log_entries.append([info["Family Category"], info["Sub Category"], info["Name"], "Added", "", info["Status"], "", info["Latest Issue Date"], run_timestamp])
                insert_idx += 1
                inserted_count += 1

        log_ws = next((sheet for sheet in wb.Sheets if sheet.Name == Config.LOG_SHEET_NAME), None)
        if not log_ws:
            ws.Copy(After=wb.Sheets(wb.Sheets.Count))
            log_ws = wb.Sheets(wb.Sheets.Count)
            log_ws.Name = Config.LOG_SHEET_NAME
            log_ws.Rows("1:4").UnMerge()
            headers = ["Category", "Sub Category", "Family Name", "Action", "Old Status", "New Status", "Old Date", "New Date", "Timestamp"]
            log_ws.Cells(2, 2).Copy()
            log_ws.Range(log_ws.Cells(2, 1), log_ws.Cells(2, len(headers))).PasteSpecial(Paste=8) 
            log_ws.Cells(4, 2).Copy()
            log_ws.Range(log_ws.Cells(4, 1), log_ws.Cells(4, len(headers))).PasteSpecial(Paste=8) 
            excel.Application.CutCopyMode = False
            for i, h in enumerate(headers, 1):
                log_ws.Cells(2, i).Value = h
                log_ws.Cells(2, i).Font.Bold = True
                log_ws.Cells(2, i).HorizontalAlignment = -4108
                log_ws.Cells(4, i).Value = ""
            if log_ws.UsedRange.Rows.Count >= 5: log_ws.Rows(f"5:{log_ws.UsedRange.Rows.Count}").Delete()
        
        try: log_ws.Outline.SummaryRow = 0
        except Exception: pass

        if log_entries:
            log_last_row = max(4, log_ws.Cells(log_ws.Rows.Count, 3).End(-4162).Row)
            log_last_row += 1
            # 🌟 ป้องกัน Error สูตรคำนวณด้วยเครื่องหมาย '
            log_ws.Cells(log_last_row, 1).Value = f"'=== 🕒 รอบการอัปเดต: {run_timestamp} ==="
            log_ws.Range(log_ws.Cells(log_last_row, 1), log_ws.Cells(log_last_row, 9)).Merge()
            log_ws.Cells(log_last_row, 1).Font.Bold = True
            log_ws.Cells(log_last_row, 1).Interior.Color = 14277081  
            log_ws.Cells(log_last_row, 1).HorizontalAlignment = -4108 
            
            start_group_row = log_last_row + 1
            for entry in log_entries:
                log_last_row += 1
                for col_idx, val in enumerate(entry, 1):
                    log_ws.Cells(log_last_row, col_idx).Value = val
            if start_group_row <= log_last_row: log_ws.Rows(f"{start_group_row}:{log_last_row}").Group()

        log_ws.Columns.AutoFit()
        
        main_final = max(5, ws.Cells(ws.Rows.Count, name_col).End(-4162).Row)
        apply_conditional_formatting(ws.Range(ws.Cells(5, status_col), ws.Cells(main_final, status_col)))
        log_final = max(5, log_ws.Cells(log_ws.Rows.Count, 3).End(-4162).Row)
        apply_conditional_formatting(log_ws.Range(log_ws.Cells(5, 4), log_ws.Cells(log_final, 6)), is_log_sheet=True)
        
        wb.Save()
        print(f"✅ สำเร็จ! Updated {updated_count} | Added {inserted_count} | Missing {not_found_count}")

    except Exception as e: 
        print(f"\n[ข้อผิดพลาด] เกิดข้อผิดพลาดระหว่างรัน: {e}")

    finally:
        # ปิดไฟล์และโปรแกรมแบบปกติก่อน
        try:
            if 'wb' in locals() and wb: wb.Close(SaveChanges=False) 
        except Exception: pass 
        try:
            if 'excel' in locals() and excel: excel.Quit()
        except Exception: pass
        try:
            if 'ws' in locals(): del ws
            if 'wb' in locals(): del wb
            if 'excel' in locals(): del excel
        except Exception: pass
        gc.collect()

        # 🎯 ท่าไม้ตาย (Sniper Kill): ยิงทำลายเฉพาะ Excel ที่บอทสร้างขึ้นแบบถอนรากถอนโคน!
        if excel_pid:
            try:
                # สั่ง Kill Process ตามรหัส PID (ไม่กระทบ Excel ที่คนเปิดไว้)
                subprocess.call(['taskkill', '/F', '/T', '/PID', str(excel_pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass

def main():
    print("--- Revit Family Tracker (Ultimate Patched Version) ---")
    try:
        arguments = parse_runtime_arguments()
        runtime_paths = get_runtime_paths(arguments)
        initialize_configuration(runtime_paths)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"[ข้อผิดพลาด] ไม่สามารถโหลดการตั้งค่า: {error}")
        return 1
    if not validate_configuration():
        return 1
    execute_workflow()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
