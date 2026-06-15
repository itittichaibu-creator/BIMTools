import clr
import sys
import os
import time

# Import WPF/Windows API for UI
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("System.Xml")
clr.AddReference("System.Windows.Forms")

from System.Windows.Markup import XamlReader
from System.IO import StringReader
from System.Xml import XmlReader
from System.Windows.Controls import CheckBox
from System.Windows.Forms import DialogResult, FolderBrowserDialog, OpenFileDialog, MessageBox, MessageBoxButtons, MessageBoxIcon

# Import Revit API
clr.AddReference('RevitAPI')
from Autodesk.Revit.DB import *

# Import Revit Services
clr.AddReference('RevitServices')
import RevitServices
from RevitServices.Persistence import DocumentManager

# Import COM for Excel
import System
from System import Array
import System.Type
clr.AddReference("Microsoft.Office.Interop.Excel")
import Microsoft.Office.Interop.Excel as Excel

app = DocumentManager.Instance.CurrentUIApplication.Application
current_doc = DocumentManager.Instance.CurrentDBDocument

# Global Error Log
error_log = []
skipped_2d = []

# ==========================================
# 0. UI XAML Definitions
# ==========================================
XAML_MAIN_UI = """
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="Revit 3D Family Exporter - Select Mode" Width="430" Height="320"
        Background="#F5F5F5" Topmost="True" WindowStartupLocation="CenterScreen">
    <StackPanel Margin="20">
        <Label Content="Please select the extraction mode:" FontWeight="Bold" FontSize="14" Margin="0,0,0,10"/>
        
        <RadioButton Name="rbActiveFam" Content="1. Active Project: Select by Family" IsChecked="True" Margin="5"/>
        <RadioButton Name="rbActiveCat" Content="2. Active Project: Select by Category" Margin="5"/>
        <RadioButton Name="rbBatchFolder" Content="3. External Files: Batch process Folder (.rfa)" Margin="5"/>
        <RadioButton Name="rbSingleFile" Content="4. External Files: Select Multiple Files (.rfa)" Margin="5,5,5,20"/>
        
        <StackPanel Orientation="Horizontal" HorizontalAlignment="Stretch" Margin="0,10,0,0">
            <Button Name="btnGuide" Content="📖 อ่านคู่มือ (Manual)" Height="40" Width="150" Margin="0,0,10,0" Background="#E0E0E0" FontWeight="Bold"/>
            <Button Name="btnContinue" Content="CONTINUE" Height="40" Width="190" Background="#212121" Foreground="#FFFFFF" FontWeight="Bold"/>
        </StackPanel>
    </StackPanel>
</Window>
"""

XAML_GUIDE_UI = """
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="คู่มือการใช้งาน (User Manual)" Width="750" Height="650"
        Background="#F9F9F9" Topmost="True" WindowStartupLocation="CenterScreen">
    <Grid>
        <Grid.RowDefinitions>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="*"/>
            <RowDefinition Height="60"/>
        </Grid.RowDefinitions>
        
        <Border Grid.Row="0" Background="#212121" Padding="20">
            <TextBlock Text="คู่มือการใช้งาน (Revit 3D Family Exporter)" Foreground="White" FontSize="20" FontWeight="Bold" HorizontalAlignment="Center"/>
        </Border>
        
        <ScrollViewer Grid.Row="1" VerticalScrollBarVisibility="Auto" Padding="25">
            <StackPanel>
                <TextBlock Text="โปรแกรมนี้จะช่วยคุณดึงรูปภาพ 3D จากไฟล์ Revit Family ออกมาจัดเรียงลงในตาราง Excel โดยอัตโนมัติ เพื่อนำไปประเมิน LOD (Level of Development) ได้อย่างสะดวกและรวดเร็ว" FontSize="14" TextWrapping="Wrap" Margin="0,0,0,20"/>
                
                <Border Background="#E8F4F8" BorderBrush="#B3D9DF" BorderThickness="1" Padding="15" Margin="0,0,0,20" CornerRadius="5">
                    <StackPanel>
                        <TextBlock Text="ระบบการทำงานของรูป 3D" FontWeight="Bold" FontSize="16" Foreground="#1F4E79" Margin="0,0,0,10"/>
                        <TextBlock Text="โปรแกรมจะเข้าไปเปิดไฟล์ Family (แบบซ่อนอยู่เบื้องหลัง) และจัดการดังนี้:" FontSize="13" TextWrapping="Wrap" Margin="0,0,0,10"/>
                        <StackPanel Margin="10,0,0,0">
                            <TextBlock FontSize="13" Margin="0,2"><Run Foreground="#1F497D" FontWeight="Bold">1. ค้นหา View 3D:</Run><Run> โปรแกรมจะพยายามหา View 3D ที่ตั้งชื่อไว้ว่า '{3D}' ก่อน ถ้าไม่เจอก็จะนำ View 3D อื่นๆ ในไฟล์มาใช้</Run></TextBlock>
                            <TextBlock FontSize="13" Margin="0,2"><Run Foreground="#1F497D" FontWeight="Bold">2. สร้างใหม่เมื่อไม่พบ:</Run><Run> หาก Family นั้นไม่มี 3D View อยู่เลย โปรแกรมจะทำการสร้าง View ใหม่ขึ้นมาให้โดยอัตโนมัติ</Run></TextBlock>
                            <TextBlock FontSize="13" Margin="0,2"><Run Foreground="#1F497D" FontWeight="Bold">3. ปรับมุมมอง:</Run><Run> หมุนมุมกล้องไปที่มุม Isometric พร้อมกับปรับการแสดงผลเป็นแบบ Shaded และปรับ Detail Level เป็น Fine</Run></TextBlock>
                        </StackPanel>
                    </StackPanel>
                </Border>

                <TextBlock Text="รูปแบบการดึงข้อมูลทั้ง 4 โหมด" FontWeight="Bold" FontSize="18" Foreground="#333333" Margin="0,0,0,15"/>
                
                <TextBlock Text="1. Active Project: Select by Family" FontWeight="Bold" FontSize="15" Foreground="#0078D7" Margin="0,0,0,5"/>
                <TextBlock TextWrapping="Wrap" Margin="15,0,0,15" FontSize="13">
                    <Run FontWeight="Bold">เหมาะสำหรับ:</Run><Run> ต้องการดึงรูป 3D ของ Family ที่โหลดเข้ามาในโปรเจกต์ปัจจุบันแล้ว</Run><LineBreak/>
                    <Run FontWeight="Bold">การทำงาน:</Run><Run> จะมีหน้าต่างขึ้นมาให้เลือกติ๊กรายชื่อ Family ที่ต้องการ</Run>
                </TextBlock>

                <TextBlock Text="2. Active Project: Select by Category" FontWeight="Bold" FontSize="15" Foreground="#0078D7" Margin="0,0,0,5"/>
                <TextBlock TextWrapping="Wrap" Margin="15,0,0,15" FontSize="13">
                    <Run FontWeight="Bold">เหมาะสำหรับ:</Run><Run> ต้องการดึงรูปแบบเหมารวมตามหมวดหมู่ (เช่น เอาเฉพาะ Doors หรือ Windows ทั้งหมดในโปรเจกต์)</Run><LineBreak/>
                    <Run FontWeight="Bold">การทำงาน:</Run><Run> จะมีหน้าต่างขึ้นมาให้เลือกติ๊ก Category แทน</Run>
                </TextBlock>

                <TextBlock Text="3. External Files: Batch process Folder (.rfa)" FontWeight="Bold" FontSize="15" Foreground="#0078D7" Margin="0,0,0,5"/>
                <TextBlock TextWrapping="Wrap" Margin="15,0,0,15" FontSize="13">
                    <Run FontWeight="Bold">เหมาะสำหรับ:</Run><Run> ดึงข้อมูลเหมาทั้งโฟลเดอร์ (รวมถึงซับโฟลเดอร์) โดยไฟล์ .rfa อยู่ในเครื่องของคุณ ไม่ต้องโหลดเข้าโปรเจกต์</Run><LineBreak/>
                    <Run FontWeight="Bold">การทำงาน:</Run><Run> เลือกโฟลเดอร์หลักเพียงโฟลเดอร์เดียว โปรแกรมจะค้นหาไฟล์ทั้งหมดให้เอง</Run>
                </TextBlock>

                <TextBlock Text="4. External Files: Select Multiple Files (.rfa)" FontWeight="Bold" FontSize="15" Foreground="#0078D7" Margin="0,0,0,5"/>
                <TextBlock TextWrapping="Wrap" Margin="15,0,0,15" FontSize="13">
                    <Run FontWeight="Bold">เหมาะสำหรับ:</Run><Run> ต้องการจิ้มเลือกไฟล์ .rfa เฉพาะบางไฟล์แบบเจาะจง (กด Ctrl/Shift เพื่อเลือกหลายตัวได้)</Run>
                </TextBlock>
                
            </StackPanel>
        </ScrollViewer>
        
        <Border Grid.Row="2" Background="#EEEEEE" BorderBrush="#DDDDDD" BorderThickness="0,1,0,0">
            <Button Name="btnClose" Content="CLOSE" Width="120" Height="35" Background="#212121" Foreground="#FFFFFF" FontWeight="Bold" HorizontalAlignment="Center" VerticalAlignment="Center" Cursor="Hand"/>
        </Border>
    </Grid>
</Window>
"""

XAML_LIST_UI = """
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="{Binding WindowTitle}" Width="450" Height="550"
        Background="#F5F5F5" Topmost="True" WindowStartupLocation="CenterScreen">
    <StackPanel Margin="15">
        <Label Name="lblHeader" Content="1. เลือกรายการที่ต้องการดึงรูป 3D:" FontWeight="Bold" Background="#E0E0E0" Padding="5"/>
        <TextBlock Name="tbSearch" Text="พิมพ์ค้นหา:" Margin="0,8,0,2"/>
        <TextBox Name="txtSearch" Height="25" Margin="0,0,0,5" />
        <StackPanel Orientation="Horizontal" Margin="0,0,0,5">
            <Button Name="btnSelectAll" Content="Select All" Width="80" Height="22" Margin="0,0,5,0"/>
            <Button Name="btnClearAll"  Content="Clear All"  Width="80" Height="22"/>
        </StackPanel>
        <ListBox Name="lbItems" Height="300" Margin="0,0,0,10"/>
        
        <Button Name="btnRun" Content="EXTRACT TO EXCEL" Height="45" Background="#212121" Foreground="#FFFFFF" FontWeight="Bold"/>
    </StackPanel>
</Window>
"""

# ==========================================
# 1. UI Controllers
# ==========================================
class MainSelectionUI(object):
    def __init__(self):
        self.selected_mode = 1
        self.window = XamlReader.Load(XmlReader.Create(StringReader(XAML_MAIN_UI)))
        
        self.rbActiveFam = self.window.FindName("rbActiveFam")
        self.rbActiveCat = self.window.FindName("rbActiveCat")
        self.rbBatchFolder = self.window.FindName("rbBatchFolder")
        self.rbSingleFile = self.window.FindName("rbSingleFile")
        
        self.btnContinue = self.window.FindName("btnContinue")
        self.btnGuide = self.window.FindName("btnGuide")
        
        self.btnContinue.Click += self.on_continue
        self.btnGuide.Click += self.on_guide
        
    def on_continue(self, sender, e):
        if self.rbActiveFam.IsChecked: self.selected_mode = 1
        elif self.rbActiveCat.IsChecked: self.selected_mode = 2
        elif self.rbBatchFolder.IsChecked: self.selected_mode = 3
        elif self.rbSingleFile.IsChecked: self.selected_mode = 4
            
        self.window.DialogResult = True
        self.window.Close()
        
    def on_guide(self, sender, e):
        guide_window = XamlReader.Load(XmlReader.Create(StringReader(XAML_GUIDE_UI)))
        btnClose = guide_window.FindName("btnClose")
        def close_guide(s, ev): guide_window.Close()
        btnClose.Click += close_guide
        guide_window.ShowDialog()

class ListSelectionUI(object):
    def __init__(self, item_names, title="Selection", header_text="Select Items:"):
        self.checkbox_map = {}
        self.sorted_names = sorted(list(item_names))
        self.selected_items = []
        
        self.window = XamlReader.Load(XmlReader.Create(StringReader(XAML_LIST_UI)))
        self.window.Title = title
        self.window.FindName("lblHeader").Content = header_text
        
        self.txtSearch = self.window.FindName("txtSearch")
        self.lbItems = self.window.FindName("lbItems")
        self.btnSelectAll = self.window.FindName("btnSelectAll")
        self.btnClearAll = self.window.FindName("btnClearAll")
        self.btnRun = self.window.FindName("btnRun")
        
        self.txtSearch.TextChanged += self.on_search_changed
        self.btnSelectAll.Click += self.on_select_all
        self.btnClearAll.Click += self.on_clear_all
        self.btnRun.Click += self.on_submit
        
        self.refresh_list("")

    def refresh_list(self, search_text):
        self.lbItems.Items.Clear()
        search_text = search_text.lower()
        for name in self.sorted_names:
            if search_text in name.lower():
                prev_checked = self.checkbox_map[name].IsChecked if name in self.checkbox_map else False
                cb = CheckBox()
                cb.Content = name
                cb.IsChecked = prev_checked
                self.checkbox_map[name] = cb
                self.lbItems.Items.Add(cb)

    def on_search_changed(self, sender, e): self.refresh_list(self.txtSearch.Text)
    def on_select_all(self, sender, e):
        for cb in self.checkbox_map.values(): cb.IsChecked = True
    def on_clear_all(self, sender, e):
        for cb in self.checkbox_map.values(): cb.IsChecked = False
    def on_submit(self, sender, e):
        self.selected_items = [name for name, cb in self.checkbox_map.items() if cb.IsChecked]
        self.window.DialogResult = True
        self.window.Close()


# ==========================================
# 2. Shared Utilities
# ==========================================
def rgb_to_excel(r, g, b):
    return r + (g * 256) + (b * 65536)

def get_family_category_name(fam_doc):
    try:
        if fam_doc.IsFamilyDocument:
            owner_fam = fam_doc.OwnerFamily
            if owner_fam and owner_fam.FamilyCategory:
                return owner_fam.FamilyCategory.Name
    except: pass
    return "Unknown Category"

def extract_3d_image_from_doc(fam_doc, base_name, temp_dir):
    """ Extracts the 3D Image from an opened family document. Returns image path or None. """
    t = Transaction(fam_doc, "Create Clean 3D View")
    t.Start()
    
    # 1. ALWAYS create a brand new 3D view to avoid any locked settings or templates
    viewFamilyTypes = FilteredElementCollector(fam_doc).OfClass(ViewFamilyType).ToElements()
    vft_id = None
    for vft in viewFamilyTypes:
        if vft.ViewFamily == ViewFamily.ThreeDimensional:
            vft_id = vft.Id
            break
            
    if not vft_id:
        t.RollBack()
        error_log.append("{}: No 3D ViewFamilyType found".format(base_name))
        return None
        
    try:
        view3d = View3D.CreateIsometric(fam_doc, vft_id)
        view3d.Name = "Clean_Export_" + str(time.time()).replace(".", "")
        fam_doc.Regenerate() # Regenerate immediately after creation
    except Exception as e:
        t.RollBack()
        err_str = str(e)
        if "3D view creation is not allowed" in err_str:
            skipped_2d.append(base_name)
        else:
            error_log.append("{}: Failed to create new 3D view - {}".format(base_name, err_str))
        return None

    # 2. Set clean properties on the brand new view safely
    try: view3d.DetailLevel = ViewDetailLevel.Fine
    except: pass
    try: view3d.DisplayStyle = DisplayStyle.Shaded
    except: pass
    try: view3d.Scale = 5
    except: pass
    
    try: view3d.AreAnnotationCategoriesHidden = True
    except: pass
    try: view3d.AreAnalyticalModelCategoriesHidden = True
    except: pass
    try: view3d.AreImportCategoriesHidden = True
    except: pass
    
    try: view3d.CropBoxActive = False
    except: pass
    try: view3d.IsSectionBoxActive = False
    except: pass
    
    cat_names = [
        "OST_Lines",
        "OST_ReferenceLines",
        "OST_ReferencePlanes",
        "OST_CLines",
        "OST_Levels",
        "OST_ConnectorElem",
        "OST_ModelText",
        "OST_GenericAnnotation",
        "OST_TextNotes",
        "OST_Dimensions"
    ]
    for cat_name in cat_names:
        b_cat = getattr(BuiltInCategory, cat_name, None)
        if b_cat is not None:
            try:
                cat = Category.GetCategory(fam_doc, b_cat)
                if cat: view3d.SetCategoryHidden(cat.Id, True)
            except: pass

    eye = XYZ(1, -1, 1)
    up = XYZ(0, 0, 1)
    forward = XYZ(-1, 1, -1)
    try: view3d.SetOrientation(ViewOrientation3D(eye, up, forward))
    except: pass
    
    try:
        fam_doc.Regenerate()
        t.Commit()
    except Exception as e:
        t.RollBack()
        error_log.append("{}: Transaction commit failed - {}".format(base_name, str(e)))
        return None
        
    if not view3d or not view3d.IsValidObject:
        return None
            
    if not view3d: return None
    
    unique_id = str(time.time()).replace(".", "")
    prefix_search = "img_" + unique_id
    img_prefix = os.path.join(temp_dir, prefix_search)
    
    options = ImageExportOptions()
    options.ExportRange = ExportRange.SetOfViews
    view_list = System.Collections.Generic.List[ElementId]()
    view_list.Add(view3d.Id)
    options.SetViewsAndSheets(view_list)
    options.FilePath = img_prefix
    options.FitDirection = FitDirectionType.Horizontal
    options.HLRandWFViewsFileType = ImageFileType.PNG
    options.ShadowViewsFileType = ImageFileType.PNG
    options.ImageResolution = ImageResolution.DPI_150
    options.PixelSize = 512
    
    fam_doc.ExportImage(options)
    
    actual_img_path = None
    for file in os.listdir(temp_dir):
        if file.startswith(prefix_search):
            actual_img_path = os.path.join(temp_dir, file)
            break
            
    if not actual_img_path:
        error_log.append("{}: ExportImage produced no file".format(base_name))
        
    return actual_img_path


def process_image_data_to_excel(image_data):
    if not image_data:
        err_msg = "No images were exported. Check if families have 3D views.\n\n"
        if error_log:
            err_msg += "Errors encountered:\n" + "\n".join(error_log[:15])
        MessageBox.Show(err_msg, "Warning", MessageBoxButtons.OK, MessageBoxIcon.Warning)
        return
        
    try:
        excel = System.Activator.CreateInstance(System.Type.GetTypeFromProgID("Excel.Application"))
        excel.Visible = True 
        excel.ScreenUpdating = False
        excel.Interactive = False
        excel.DisplayAlerts = False
        
        workbook = excel.Workbooks.Add()
        worksheet = workbook.Worksheets[1]
        worksheet.Name = "LOD Assessment"
        
        worksheet.Cells[1, 1].Value = "Family Name"
        worksheet.Cells[1, 2].Value = "3D Image"
        worksheet.Cells[1, 3].Value = "Category"
        worksheet.Cells[1, 4].Value = "Source Path"
        worksheet.Cells[1, 5].Value = "LOD Score"
        worksheet.Cells[1, 6].Value = "Comments"
        
        header_range = worksheet.Range["A1:F1"]
        header_range.Font.Bold = True
        header_range.Font.Color = rgb_to_excel(255, 255, 255)
        header_range.Interior.Color = rgb_to_excel(33, 33, 33)
        header_range.HorizontalAlignment = Excel.XlHAlign.xlHAlignCenter
        
        worksheet.Columns[1].ColumnWidth = 35
        worksheet.Columns[2].ColumnWidth = 40
        worksheet.Columns[3].ColumnWidth = 25
        worksheet.Columns[4].ColumnWidth = 50
        worksheet.Columns[5].ColumnWidth = 15
        worksheet.Columns[6].ColumnWidth = 30
        
        row = 2
        for name, img_path, cat, file_dir in image_data:
            worksheet.Cells[row, 1].Value = name
            worksheet.Cells[row, 3].Value = cat
            worksheet.Cells[row, 4].Value = file_dir
            worksheet.Rows[row].RowHeight = 155
            
            left = worksheet.Cells[row, 2].Left
            top = worksheet.Cells[row, 2].Top
            width, height = 150, 150
            
            if os.path.exists(img_path):
                worksheet.Shapes.AddPicture(img_path, False, True, left + 5, top + 2, width, height)
                try: os.remove(img_path)
                except: pass
            else:
                worksheet.Cells[row, 2].Value = "Image file missing"
                
            row += 1
            
        excel.ScreenUpdating = True
        excel.Interactive = True
        try:
            excel.WindowState = Excel.XlWindowState.xlMinimized
            excel.WindowState = Excel.XlWindowState.xlMaximized
        except: pass
        
        msg = "Exported {} families to Excel.".format(len(image_data))
        if skipped_2d:
            msg += "\n\nSkipped {} 2D Families (Tags/Symbols) automatically.".format(len(skipped_2d))
        if error_log:
            msg += "\n\nErrors encountered ({}):\n".format(len(error_log)) + "\n".join(error_log[:10])
            
        MessageBox.Show(msg, "Completed", MessageBoxButtons.OK, MessageBoxIcon.Information)
    except Exception as e:
        try:
            if 'excel' in locals():
                excel.ScreenUpdating = True
                excel.Interactive = True
        except: pass
        MessageBox.Show("Excel Error: " + str(e), "Error", MessageBoxButtons.OK, MessageBoxIcon.Error)


# ==========================================
# 3. Processing Modes
# ==========================================
temp_dir = os.path.join(os.environ.get("TEMP"), "RevitFamilyExports")
if not os.path.exists(temp_dir):
    os.makedirs(temp_dir)

def mode1_active_project_families():
    families = FilteredElementCollector(current_doc).OfClass(Family).ToElements()
    editable_families = {fam.Name: fam for fam in families if fam.IsEditable}
    if not editable_families:
        MessageBox.Show("No editable families found in the active project.", "Warning", MessageBoxButtons.OK, MessageBoxIcon.Warning)
        return
        
    ui = ListSelectionUI(editable_families.keys(), "Active Project - By Family", "1. เลือก Family ที่ต้องการดึงรูป:")
    if not ui.window.ShowDialog(): return
    
    selected_fam_names = ui.selected_items
    if not selected_fam_names: return
    
    image_data = []
    for fam_name in selected_fam_names:
        fam = editable_families[fam_name]
        try:
            fam_doc = current_doc.EditFamily(fam)
            if fam_doc and fam_doc.IsFamilyDocument:
                cat_name = get_family_category_name(fam_doc)
                img_path = extract_3d_image_from_doc(fam_doc, fam_name, temp_dir)
                if img_path:
                    image_data.append((fam_name, img_path, cat_name, "Active Project"))
                fam_doc.Close(False)
        except Exception as e:
            err_msg_short = str(e).split('\n')[0][:80]
            error_log.append("{}: {}".format(fam_name, err_msg_short))
            
    process_image_data_to_excel(image_data)


def mode2_active_project_categories():
    families = FilteredElementCollector(current_doc).OfClass(Family).ToElements()
    category_family_map = {}
    for fam in families:
        if fam.IsEditable:
            cat = fam.FamilyCategory
            if cat is not None:
                cat_name = cat.Name
                if cat_name not in category_family_map:
                    category_family_map[cat_name] = []
                category_family_map[cat_name].append(fam)
                
    if not category_family_map:
        MessageBox.Show("No editable families found in the active project.", "Warning", MessageBoxButtons.OK, MessageBoxIcon.Warning)
        return
        
    ui = ListSelectionUI(category_family_map.keys(), "Active Project - By Category", "1. เลือก Category ที่ต้องการดึงรูป:")
    if not ui.window.ShowDialog(): return
    
    selected_cats = ui.selected_items
    if not selected_cats: return
    
    image_data = []
    for cat_name in selected_cats:
        fams_in_cat = category_family_map[cat_name]
        fams_in_cat.sort(key=lambda x: x.Name)
        for fam in fams_in_cat:
            fam_name = fam.Name
            try:
                fam_doc = current_doc.EditFamily(fam)
                if fam_doc and fam_doc.IsFamilyDocument:
                    img_path = extract_3d_image_from_doc(fam_doc, fam_name, temp_dir)
                    if img_path:
                        image_data.append((fam_name, img_path, cat_name, "Active Project"))
                    fam_doc.Close(False)
            except Exception as e:
                err_msg_short = str(e).split('\n')[0][:80]
                error_log.append("{}: {}".format(fam_name, err_msg_short))
                
    process_image_data_to_excel(image_data)


def process_external_files(rfa_files):
    if not rfa_files: return
    image_data = []
    
    for rfa in rfa_files:
        doc = None
        base_name = os.path.basename(rfa).replace('.rfa', '')
        try:
            doc = app.OpenDocumentFile(rfa)
            if doc:
                cat_name = get_family_category_name(doc)
                img_path = extract_3d_image_from_doc(doc, base_name, temp_dir)
                if img_path:
                    file_dir = os.path.dirname(rfa)
                    image_data.append((base_name, img_path, cat_name, file_dir))
                try: doc.Close(False)
                except: pass
        except Exception as e:
            err_msg_short = str(e).split('\n')[0][:80]
            error_log.append("{}: {}".format(base_name, err_msg_short))
            if doc:
                try: doc.Close(False)
                except: pass
                
    process_image_data_to_excel(image_data)


def mode3_external_folder():
    dialog = FolderBrowserDialog()
    dialog.Description = "Select a folder containing Revit Family (.rfa) files"
    if dialog.ShowDialog() == DialogResult.OK:
        root_folder_path = dialog.SelectedPath
        folders_with_rfa = {}
        for root, dirs, files in os.walk(root_folder_path):
            rfa_list = [f for f in files if f.lower().endswith('.rfa')]
            if rfa_list:
                folders_with_rfa[root] = [os.path.join(root, f) for f in rfa_list]
                
        if not folders_with_rfa:
            MessageBox.Show("No .rfa files found in " + root_folder_path, "Warning", MessageBoxButtons.OK, MessageBoxIcon.Warning)
            return
            
        folder_names = list(folders_with_rfa.keys())
        ui = ListSelectionUI(folder_names, "Select Folders", "เลือกโฟลเดอร์ย่อยที่ต้องการ (พบ {} โฟลเดอร์):".format(len(folder_names)))
        if ui.window.ShowDialog():
            selected_folders = ui.selected_items
            if not selected_folders: return
            
            selected_rfa_files = []
            for folder in selected_folders:
                selected_rfa_files.extend(folders_with_rfa[folder])
                
            process_external_files(selected_rfa_files)


def mode4_external_files():
    dialog = OpenFileDialog()
    dialog.Title = "Select Multiple .rfa files"
    dialog.Filter = "Revit Family Files (*.rfa)|*.rfa"
    dialog.Multiselect = True
    
    if dialog.ShowDialog() == DialogResult.OK:
        selected_rfa_files = dialog.FileNames
        process_external_files(selected_rfa_files)

# ==========================================
# 4. App Entry Point
# ==========================================
run_it = IN[0] if 'IN' in globals() else True

if run_it:
    try:
        app_ui = MainSelectionUI()
        if app_ui.window.ShowDialog():
            mode = app_ui.selected_mode
            if mode == 1: mode1_active_project_families()
            elif mode == 2: mode2_active_project_categories()
            elif mode == 3: mode3_external_folder()
            elif mode == 4: mode4_external_files()
        OUT = "Done"
    except Exception as e:
        MessageBox.Show("Startup Error: " + str(e), "Error", MessageBoxButtons.OK, MessageBoxIcon.Error)
        OUT = str(e)
else:
    OUT = "Set IN[0] to True to run"
