# [DEPENDENCY] Install with:
# python -m pip install customtkinter openpyxl xlwings pillow beautifulsoup4
# Microsoft Excel is also required because this script uses xlwings.
import customtkinter as ctk
from tkinter import filedialog, messagebox
import openpyxl
import xlwings as xw 
from PIL import Image as PILImage
from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET
import os
import glob
import shutil
import re
from html import unescape

ctk.set_appearance_mode("Light")

def local_name(tag):
    """Return an XML tag name without its optional namespace."""
    return tag.rsplit('}', 1)[-1]

def normalize_title(title):
    """Match the C# title normalization: decode entities and collapse whitespace."""
    if not title:
        return ""
    return re.sub(r'\s+', ' ', unescape(str(title))).strip()

def loose_title(title):
    """Fallback key used by C#: letters and digits only."""
    return ''.join(char for char in normalize_title(title) if char.isalnum())

def get_buildings_from_xml(xml_path):
    """Read the outermost Navisworks view folders used as building names."""
    tree = ET.parse(xml_path)
    viewpoints_node = next(
        (element for element in tree.getroot().iter() if local_name(element.tag) == 'viewpoints'),
        None
    )
    if viewpoints_node is None:
        return []

    buildings = []
    for child in viewpoints_node:
        if local_name(child.tag) == 'viewfolder':
            name = child.get('name', '').strip()
            if name:
                buildings.append(name)
    return buildings

def open_manual():
    manual_window = ctk.CTkToplevel(root)
    manual_window.title("คู่มือการใช้งาน (Manual)")
    manual_window.geometry("550x450")
    manual_window.configure(fg_color="#FFF0F0")
    
    # Make it modal
    manual_window.transient(root)
    manual_window.grab_set()

    lbl_title = ctk.CTkLabel(manual_window, text="คู่มือการใช้งานแบบย่อ", font=ctk.CTkFont(size=18, weight="bold"), text_color="#4A4A4A")
    lbl_title.pack(pady=10)
    
    manual_text = """
โหมดการทำงาน: นำเข้าจากไฟล์ XML และรูปภาพ HTML

ขั้นตอนที่ 1: ส่งออก Clash Report จากโปรแกรม Navisworks ให้เป็นรูปแบบ XML
ขั้นตอนที่ 2: ส่งออก Clash Report จากโปรแกรม Navisworks อีกครั้งให้เป็นรูปแบบ HTML (Tabular)
ขั้นตอนที่ 3: เปิดโปรแกรมนี้ แล้วทำตามขั้นตอนต่อไปนี้:
  - เลือกไฟล์ Excel ที่ต้องการบันทึกข้อมูล
  - เลือก Sheet ที่จะให้โปรแกรมเขียนข้อมูลลงไป
  - เลือกไฟล์ XML ที่ส่งออกมาในขั้นตอนที่ 1
  - เลือก 'โฟลเดอร์' ที่เก็บไฟล์ HTML ในขั้นตอนที่ 2
  - เลือกอาคารจาก Root Folder ชั้นนอกสุด
ขั้นตอนที่ 4: กด "อัปเดตข้อมูลลง Excel" และรอจนเสร็จสิ้น
"""
    
    textbox = ctk.CTkTextbox(manual_window, width=500, height=300, font=ctk.CTkFont(size=14), fg_color="#FFE8E8", text_color="#4A4A4A", border_width=1, border_color="#FFC1C1")
    textbox.pack(pady=10, padx=20)
    textbox.insert("0.0", manual_text)
    textbox.configure(state="disabled") # Read-only
    
    btn_close = ctk.CTkButton(manual_window, text="ปิด", command=manual_window.destroy, fg_color="#FF9E9E", hover_color="#FF8080", text_color="white", font=ctk.CTkFont(weight="bold"))
    btn_close.pack(pady=10)


def browse_excel():
    """เปิดหน้าต่างเลือกไฟล์ Excel"""
    filepath = filedialog.askopenfilename(
        title="เลือกไฟล์ Excel Clash Report",
        filetypes=(("Excel files", "*.xlsx"), ("All files", "*.*"))
    )
    if filepath:
        lbl_excel_path.configure(text=filepath)
        excel_path_var.set(filepath)
        
        try:
            wb = openpyxl.load_workbook(filepath, read_only=True)
            sheets = wb.sheetnames
            if sheets:
                sheet_combo.configure(values=sheets)
                sheet_combo.set(sheets[0])
        except Exception as e:
            messagebox.showerror("Error", f"ไม่สามารถอ่านไฟล์ Excel ได้:\n{e}")

def browse_html_folder():
    """เปิดหน้าต่างเลือกโฟลเดอร์ HTML"""
    folderpath = filedialog.askdirectory(title="เลือกโฟลเดอร์ที่เก็บไฟล์ HTML")
    if folderpath:
        lbl_html_folder.configure(text=folderpath)
        html_folder_var.set(folderpath)

def browse_xml():
    """เปิดหน้าต่างเลือกไฟล์ XML"""
    filepath = filedialog.askopenfilename(
        title="เลือกไฟล์ XML Navisworks Viewpoints",
        filetypes=(("XML files", "*.xml"), ("All files", "*.*"))
    )
    if filepath:
        lbl_xml_path.configure(text=filepath)
        xml_path_var.set(filepath)
        try:
            buildings = get_buildings_from_xml(filepath)
            building_combo.configure(values=buildings or ["ไม่พบ Root Folder"])
            building_combo.set(buildings[0] if buildings else "ไม่พบ Root Folder")
        except Exception as e:
            building_combo.configure(values=["ไม่สามารถอ่าน XML"])
            building_combo.set("ไม่สามารถอ่าน XML")
            messagebox.showerror("Error", f"ไม่สามารถอ่านรายชื่ออาคารจาก XML ได้:\n{e}")

def parse_navisworks_xml(xml_path, target_building=None):
    """
    ฟังก์ชันสำหรับอ่านและวิเคราะห์ข้อมูลจากไฟล์ XML ของ Navisworks
    ดึงข้อมูลสถานะ วันที่ และชื่อโฟลเดอร์ของแต่ละ Viewpoint
    """
    try:
        tree = ET.parse(xml_path)
        view_data = {}
        loose_view_data = {}
        
        def traverse(element, current_path):
            for child in element:
                child_name = local_name(child.tag)
                if child_name == 'viewfolder':
                    folder_name = child.get('name', '').strip()
                    if not current_path and target_building and folder_name != target_building:
                        continue
                    traverse(child, current_path + [folder_name])
                elif child_name == 'view':
                    # Match C#: ignore views placed directly under <viewpoints>.
                    if not current_path:
                        continue

                    view_name = normalize_title(child.get('name', ''))
                    if not view_name:
                        continue
                    
                    # [USER CONFIG] Change this folder name only if the status-folder convention changes.
                    is_resolved = any(f.upper() == "RESOLVED" for f in current_path)
                    
                    date_found = ""
                    for f in reversed(current_path):
                        # [USER CONFIG] Date folders are expected in YYYYMMDD format (8 digits).
                        if f.isdigit() and len(f) == 8:
                            date_found = f
                            break
                            
                    main_folder = current_path[0] if current_path else ""
                    
                    view_data[view_name] = {
                        'title': view_name,
                        'main_folder': main_folder,
                        'is_resolved': is_resolved,
                        'date_found': date_found,
                        'path': current_path,
                        'image_path': ""
                    }

                    loose_name = loose_title(view_name)
                    if loose_name and loose_name not in loose_view_data:
                        loose_view_data[loose_name] = view_name
        
        viewpoints_node = next(
            (element for element in tree.getroot().iter() if local_name(element.tag) == 'viewpoints'),
            None
        )
        if viewpoints_node is not None:
            traverse(viewpoints_node, [])
            
        valid_dates = [data['date_found'] for data in view_data.values() if data['date_found']]
        max_date = max(valid_dates) if valid_dates else "99999999"
        
        for v_name, data in view_data.items():
            if data['is_resolved']:
                data['computed_status'] = "RESOLVED"
            else:
                date_str = data['date_found']
                if not date_str:
                    data['computed_status'] = "ACTIVE"
                elif date_str == max_date:
                    data['computed_status'] = "NEW"
                else:
                    data['computed_status'] = "ACTIVE"
                    
        return view_data, loose_view_data
    except Exception as e:
        print(f"XML Parse Error: {e}")
        return {}, {}

def attach_html_images(view_data, loose_view_data, html_folder):
    """Use HTML only to attach images to viewpoints already present in XML."""
    html_files = glob.glob(os.path.join(html_folder, "*.html"))
    for html_file in html_files:
        html_dir = os.path.dirname(html_file)
        with open(html_file, 'r', encoding='utf-8') as file:
            soup = BeautifulSoup(file, 'html.parser')

        for viewpoint in soup.find_all('div', class_='viewpoint'):
            title_tag = viewpoint.find('h2')
            title = normalize_title(title_tag.get_text() if title_tag else "")
            if not title:
                continue

            matched_title = None
            if title in view_data:
                matched_title = title
            else:
                matched_title = loose_view_data.get(loose_title(title))

            # HTML is not allowed to create a new clash.
            if matched_title is None:
                continue

            image_tag = viewpoint.find('img')
            image_src = image_tag.get('src', '') if image_tag else ''
            if image_src:
                view_data[matched_title]['image_path'] = os.path.join(html_dir, image_src)

    return view_data

def run_process():
    """ฟังก์ชันหลักสำหรับทำงาน อัปเดตข้อมูลและเขียนลง Excel"""
    excel_path = excel_path_var.get()
    html_folder = html_folder_var.get()
    xml_path = xml_path_var.get()
    target_sheet = sheet_combo.get()
    target_building = building_combo.get()

    if not excel_path or not os.path.exists(excel_path):
        messagebox.showwarning("คำเตือน", "กรุณาเลือกไฟล์ Excel ที่ถูกต้อง")
        return
    if not target_sheet or target_sheet == "ยังไม่ได้เลือกไฟล์ Excel":
        messagebox.showwarning("คำเตือน", "กรุณาเลือก Sheet")
        return
    if not html_folder or not os.path.exists(html_folder):
        messagebox.showwarning("คำเตือน", "กรุณาเลือกโฟลเดอร์ HTML")
        return
    if not xml_path or not os.path.exists(xml_path):
        messagebox.showwarning("คำเตือน", "กรุณาเลือกไฟล์ XML")
        return
    if not target_building or target_building in ["ยังไม่ได้เลือก XML", "ไม่พบ Root Folder", "ไม่สามารถอ่าน XML"]:
        messagebox.showwarning("คำเตือน", "กรุณาเลือกอาคารจาก Root Folder")
        return

    try:
        # XML is the source of truth; HTML only contributes image paths.
        xml_data, loose_xml_data = parse_navisworks_xml(xml_path, target_building)
        if not xml_data:
            messagebox.showwarning("คำเตือน", "ไม่พบ Viewpoint ภายใต้อาคารที่เลือก")
            return

        html_files = glob.glob(os.path.join(html_folder, "*.html"))
        if html_files:
            attach_html_images(xml_data, loose_xml_data, html_folder)

        # 3. เตรียมไฟล์ Excel สำหรับเซฟ (สร้างไฟล์ Backup)
        base, ext = os.path.splitext(excel_path)
        # [USER CONFIG] Change "_Updated" only when the output naming convention changes.
        save_path = f"{base}_Updated{ext}"
        shutil.copy(excel_path, save_path)

        # 4. เปิด Excel แบบซ่อนหน้าต่าง
        app = xw.App(visible=False) 
        
        try:
            app.screen_updating = False
            wb = app.books.open(save_path)
            ws = wb.sheets[target_sheet]

            max_row = ws.range('C' + str(ws.cells.last_cell.row)).end('up').row
            
            existing_titles = set()
            updated_count = 0
            
            for row in range(1, max_row + 1):
                val = ws.range(f'C{row}').value
                if val:
                    # Match C#: Excel titles are trimmed but otherwise unchanged.
                    title = str(val).strip()
                    existing_titles.add(title)
                    
                    if title in xml_data:
                        current_status = ws.range(f'H{row}').value
                        new_status = xml_data[title].get('computed_status', 'NEW')
                        # Match C#: preserve manually reviewed Pending rows.
                        if str(current_status).strip().lower() != "pending" and current_status != new_status:
                            ws.range(f'H{row}').value = new_status
                            updated_count += 1

            item_no = 1
            for row in range(max_row, 0, -1):
                val = ws.range(f'A{row}').value
                if isinstance(val, (int, float)):
                    item_no = int(val) + 1
                    break

            new_clashes_to_add = [
                data for title, data in xml_data.items()
                if title not in existing_titles
            ]
            added_count = len(new_clashes_to_add)
            
            if added_count > 0:
                start_row = max_row + 1
                end_row = max_row + added_count
                
                batch_data = []
                for clash in new_clashes_to_add:
                    title = clash['title']
                    
                    # ✅ บังคับใช้กฎตัวอักษรนำหน้าเป็นหลัก
                    # [USER CONFIG] Title prefixes determine the report folder/category.
                    if title.startswith('C'): 
                        folder_name = "CLASH CHECK"
                    elif title.startswith('V'): 
                        folder_name = "VISUAL CHECK"
                    else: 
                        folder_name = "ETC" 
                    
                    # ✅ ปรับ Format วันที่ (จาก YYYYMMDD เป็น DD/MM/YYYY)
                    raw_date = clash.get('date_found', "")
                    if len(raw_date) == 8 and raw_date.isdigit():
                        date_found = f"{raw_date[6:8]}/{raw_date[4:6]}/{raw_date[0:4]}"
                    else:
                        date_found = raw_date
                        
                    clash_status = clash.get('computed_status', "NEW")
                    
                    parts = title.split('_')
                    resp_by = parts[1] if len(parts) > 1 else ""
                    # ไม่ดึงตัวแปร discipline แล้ว
                    priority = parts[3] if len(parts) > 3 else "Minor"
                    
                    # จัดเรียงคอลัมน์ (ใส่ "" แทน Discipline เพื่อไม่ให้คอลัมน์อื่นเลื่อน)
                    # [USER CONFIG] Excel template mapping:
                    # A Item, B Folder, C Title, D Priority, E Discipline,
                    # F Date, G Image, H Status, I Responsible By.
                    row_data = [
                        item_no, 
                        folder_name, 
                        title, 
                        priority, 
                        "",  # <--- เว้นว่างในคอลัมน์ Discipline 
                        date_found, 
                        None, 
                        clash_status, 
                        resp_by
                    ]
                    batch_data.append(row_data)
                    item_no += 1
                    existing_titles.add(title)

                if max_row > 1:
                    ws.range(f'{max_row}:{max_row}').copy()
                    ws.range(f'{start_row}:{end_row}').paste(paste='formats')
                
                ws.range(f'A{start_row}').value = batch_data
                
                # แทรกรูปภาพ
                for i, clash in enumerate(new_clashes_to_add):
                    current_row = start_row + i
                    if clash.get('image_path') and os.path.exists(clash['image_path']):
                        try:
                            abs_image_path = os.path.normpath(os.path.abspath(clash['image_path']))
                            with PILImage.open(abs_image_path) as pil_img:
                                orig_width, orig_height = pil_img.size
                            
                            # [OPTIONAL] Larger images increase row height and workbook size.
                            target_height_px = 250 
                            ratio = orig_width / orig_height
                            target_height_pt = target_height_px * 0.75
                            target_width_pt = target_height_pt * ratio
                            
                            ws.range(f'{current_row}:{current_row}').row_height = target_height_pt + 10
                            
                            needed_width = ((target_height_px * ratio) - 5) / 7
                            current_width = ws.range('G:G').column_width
                            if needed_width > current_width:
                                ws.range('G:G').column_width = needed_width + 2

                            cell_left = ws.range(f'G{current_row}').left + 5
                            cell_top = ws.range(f'G{current_row}').top + 5
                            
                            pic = ws.pictures.add(
                                abs_image_path,
                                left=cell_left,
                                top=cell_top,
                                width=target_width_pt,
                                height=target_height_pt
                            )
                            pic.api.Placement = 1 

                        except Exception as img_err:
                            filename = os.path.basename(clash['image_path'])
                            ws.range(f'G{current_row}').value = f"{filename} (Err: {str(img_err)})"
                            ws.range(f'{current_row}:{current_row}').row_height = 15
                    else:
                        ws.range(f'{current_row}:{current_row}').row_height = 15

            wb.save()
            wb.close()
        
        finally:
            app.quit()
            
        messagebox.showinfo("สำเร็จ", f"อัปเดตเรียบร้อย!\n\nอัปเดตสถานะของเดิม: {updated_count} รายการ\nเพิ่ม Clash ใหม่พร้อมฝังรูป: {added_count} รายการ\nไฟล์ถูกบันทึกที่:\n{save_path}")

    except Exception as e:
        messagebox.showerror("Error", f"เกิดข้อผิดพลาดระหว่างทำงาน:\n{e}")

# --- หน้าต่าง GUI ---
root = ctk.CTk()
root.title("MTC Clash Reporter")
root.geometry("650x640")
root.resizable(False, False)
root.configure(fg_color="#FFF0F0")

excel_path_var = ctk.StringVar()
xml_path_var = ctk.StringVar()
html_folder_var = ctk.StringVar()

btn_manual = ctk.CTkButton(root, text="📖 คู่มือการใช้งาน", command=open_manual, fg_color="#FF9E9E", hover_color="#FF8080", text_color="white", font=ctk.CTkFont(size=14, weight="bold"), width=120)
btn_manual.pack(pady=(15, 0), padx=20, anchor="e")

frame = ctk.CTkFrame(root, fg_color="#FFE8E8", border_width=1, border_color="#FFC1C1", corner_radius=6)
frame.pack(pady=(10, 10), padx=20, fill="both", expand=True)

# 1. Excel
lbl_step1 = ctk.CTkLabel(frame, text="1. เลือกไฟล์ Excel Report:", font=ctk.CTkFont(size=14, weight="bold"), text_color="#4A4A4A")
lbl_step1.grid(row=0, column=0, padx=20, pady=(20, 5), sticky="w")
btn_excel = ctk.CTkButton(frame, text="Browse Excel", command=browse_excel, width=120, fg_color="#FF9E9E", hover_color="#FF8080", text_color="white", font=ctk.CTkFont(weight="bold"))
btn_excel.grid(row=0, column=1, padx=20, pady=(20, 5), sticky="w")
lbl_excel_path = ctk.CTkLabel(frame, text="ยังไม่ได้เลือกไฟล์...", text_color="#4A4A4A")
lbl_excel_path.grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 10), sticky="w")

# 2. Sheet
lbl_step2 = ctk.CTkLabel(frame, text="2. เลือก Sheet เป้าหมาย:", font=ctk.CTkFont(size=14, weight="bold"), text_color="#4A4A4A")
lbl_step2.grid(row=2, column=0, padx=20, pady=5, sticky="w")
sheet_combo = ctk.CTkOptionMenu(frame, values=["ยังไม่ได้เลือกไฟล์ Excel"], width=250, fg_color="#FF9E9E", button_color="#FF8080", button_hover_color="#FF9E9E", text_color="white")
sheet_combo.grid(row=2, column=1, padx=20, pady=5, sticky="w")

# 3. XML
lbl_step3 = ctk.CTkLabel(frame, text="3. เลือกไฟล์ XML Viewpoints:", font=ctk.CTkFont(size=14, weight="bold"), text_color="#4A4A4A")
lbl_step3.grid(row=3, column=0, padx=20, pady=5, sticky="w")
btn_xml = ctk.CTkButton(frame, text="Browse XML", command=browse_xml, width=120, fg_color="#FF9E9E", hover_color="#FF8080", text_color="white", font=ctk.CTkFont(weight="bold"))
btn_xml.grid(row=3, column=1, padx=20, pady=5, sticky="w")
lbl_xml_path = ctk.CTkLabel(frame, text="ยังไม่ได้เลือกไฟล์...", text_color="#4A4A4A")
lbl_xml_path.grid(row=4, column=0, columnspan=2, padx=20, pady=(0, 10), sticky="w")

# 4. HTML
lbl_step4 = ctk.CTkLabel(frame, text="4. เลือกโฟลเดอร์ HTML:", font=ctk.CTkFont(size=14, weight="bold"), text_color="#4A4A4A")
lbl_step4.grid(row=5, column=0, padx=20, pady=5, sticky="w")
btn_html = ctk.CTkButton(frame, text="Browse Folder", command=browse_html_folder, width=120, fg_color="#FF9E9E", hover_color="#FF8080", text_color="white", font=ctk.CTkFont(weight="bold"))
btn_html.grid(row=5, column=1, padx=20, pady=5, sticky="w")
lbl_html_folder = ctk.CTkLabel(frame, text="ยังไม่ได้เลือกโฟลเดอร์...", text_color="#4A4A4A")
lbl_html_folder.grid(row=6, column=0, columnspan=2, padx=20, pady=(0, 15), sticky="w")

# 5. Building
lbl_step5 = ctk.CTkLabel(frame, text="5. เลือกอาคาร (Root Folder):", font=ctk.CTkFont(size=14, weight="bold"), text_color="#4A4A4A")
lbl_step5.grid(row=7, column=0, padx=20, pady=5, sticky="w")
building_combo = ctk.CTkOptionMenu(frame, values=["ยังไม่ได้เลือก XML"], width=250, fg_color="#FF9E9E", button_color="#FF8080", button_hover_color="#FF9E9E", text_color="white")
building_combo.grid(row=7, column=1, padx=20, pady=5, sticky="w")

btn_run = ctk.CTkButton(frame, text="อัปเดตข้อมูลลง Excel", command=run_process, 
                        fg_color="#FF9E9E", hover_color="#FF8080", text_color="white",
                        font=ctk.CTkFont(size=15, weight="bold"), height=40)
btn_run.grid(row=8, column=0, columnspan=2, padx=20, pady=(10, 20), sticky="ew")

lbl_copyright = ctk.CTkLabel(root, text="© METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD", font=ctk.CTkFont(size=10, weight="bold"), text_color="#FF9E9E")
lbl_copyright.pack(side="bottom", pady=(0, 10))

root.mainloop()
