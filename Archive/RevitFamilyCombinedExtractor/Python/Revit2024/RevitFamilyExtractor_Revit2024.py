import clr
import System
import os
import re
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
from System import Array
import System.Type
clr.AddReference("Microsoft.Office.Interop.Excel")
import Microsoft.Office.Interop.Excel as Excel

# ==========================================
# 1. Configuration & Constants
# ==========================================
# [USER CONFIG] Temporary folder and report appearance constants are maintained here.
class Config:
    # [PATH] Uses Windows TEMP by default; change only when machine policy requires it.
    TEMP_DIR = os.path.join(os.environ.get("TEMP", "C:\\Temp"), "RevitFamilyCombinedExports")
    
    # Colors (Excel RGB format)
    COLOR_BUILTIN = 153 + (51 * 256) + (51 * 65536)  # RGB(51, 51, 153)
    COLOR_FAMILY = 34 + (139 * 256) + (34 * 65536)   # RGB(34, 139, 34)
    COLOR_SHARED = 0 + (140 * 256) + (255 * 65536)   # RGB(255, 140, 0)
    COLOR_DEFAULT = 70 + (70 * 256) + (70 * 65536)   # RGB(70, 70, 70)
    COLOR_MISSING = 150 + (150 * 256) + (150 * 65536)# RGB(150, 150, 150)
    COLOR_TEXT = 255 + (255 * 256) + (255 * 65536)   # RGB(255, 255, 255)

    @staticmethod
    def rgb(r, g, b):
        return r + (g * 256) + (b * 65536)

# ==========================================
# 2. UI Layer
# ==========================================
class UIManager:
    XAML_MAIN_UI = """
    <Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
            xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
            Title="MTC Family Extractor" Width="450" Height="400"
            Background="#FFF0F0" Topmost="True" WindowStartupLocation="CenterScreen">
        <StackPanel Margin="20">
            <Label Content="1. Please select the extraction mode:" FontWeight="Bold" FontSize="14" Margin="0,0,0,5"/>
            <RadioButton Name="rbActiveFam" Content="1. Active Project: Select by Family" IsChecked="True" Margin="5"/>
            <RadioButton Name="rbActiveCat" Content="2. Active Project: Select by Category" Margin="5"/>
            <RadioButton Name="rbBatchFolder" Content="3. External Files: Batch process Folder (.rfa)" Margin="5"/>
            <RadioButton Name="rbSingleFile" Content="4. External Files: Select Multiple Files (.rfa)" Margin="5,5,5,15"/>
            
            <Label Content="2. Select output types:" FontWeight="Bold" FontSize="14" Margin="0,0,0,5"/>
            <StackPanel Orientation="Horizontal" Margin="5,0,0,10">
                <CheckBox Name="chkExtract3D" Content="Extract 3D Images" IsChecked="True" Margin="0,0,20,0"/>
                <CheckBox Name="chkExtractParam" Content="Extract Parameters" IsChecked="True"/>
            </StackPanel>
            
            <CheckBox Name="chkInclude2D" Content="Include 2D Families (Mode 3 &amp; 4)" IsChecked="False" Margin="5,0,0,20" Foreground="#555555" />
            
            <StackPanel Orientation="Horizontal" HorizontalAlignment="Stretch" Margin="0,5,0,0">
                <Button Name="btnGuide" Content="📖 อ่านคู่มือ (Manual)" Height="40" Width="150" Margin="0,0,10,0" Background="#FFE8E8" Foreground="#4A4A4A" FontWeight="Bold"/>
                <Button Name="btnContinue" Content="CONTINUE" Height="40" Width="220" Background="#FF9E9E" Foreground="#FFFFFF" FontWeight="Bold"/>
            </StackPanel>
            
            <TextBlock Text="© METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD" Foreground="#FF9E9E" FontSize="10" FontWeight="SemiBold" HorizontalAlignment="Center" Margin="0,20,0,0"/>
        </StackPanel>
    </Window>
    """

    XAML_GUIDE_UI = """
    <Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
            xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
            Title="คู่มือการใช้งาน (User Manual)" Width="750" Height="650"
            Background="#FFF0F0" Topmost="True" WindowStartupLocation="CenterScreen">
        <Grid>
            <Grid.RowDefinitions>
                <RowDefinition Height="Auto"/>
                <RowDefinition Height="*"/>
                <RowDefinition Height="60"/>
            </Grid.RowDefinitions>
            
            <Border Grid.Row="0" Background="#FF9E9E" Padding="20">
                <TextBlock Text="คู่มือการใช้งาน (Combined Extractor)" Foreground="White" FontSize="20" FontWeight="Bold" HorizontalAlignment="Center"/>
            </Border>
            
            <ScrollViewer Grid.Row="1" VerticalScrollBarVisibility="Auto" Padding="25">
                <StackPanel>
                    <TextBlock Text="โปรแกรมนี้รวมระบบดึงภาพ 3D และดึงข้อมูล Parameter ของ Revit Family เข้าไว้ด้วยกัน เพื่อลดความซ้ำซ้อนในการทำงานและได้ตาราง Excel ที่อ่านง่ายที่สุด" FontSize="14" TextWrapping="Wrap" Margin="0,0,0,20"/>
                    
                    <TextBlock Text="ตัวเลือกรูปแบบการดึงข้อมูล (Output Types)" FontWeight="Bold" FontSize="18" Foreground="#333333" Margin="0,0,0,10"/>
                    <TextBlock Text="หน้าต่างเริ่มต้นจะมี Checkbox ให้คุณเลือกว่าต้องการข้อมูลส่วนไหนบ้าง:" FontSize="13" TextWrapping="Wrap" Margin="0,0,0,10"/>
                    <StackPanel Margin="10,0,0,20">
                        <TextBlock FontSize="13" Margin="0,2"><Run Foreground="#1F497D" FontWeight="Bold">• เลือกเฉพาะ "3D Images":</Run><Run> จะได้ตาราง Excel ที่มีรูป 3D พร้อมชื่อ Family/Category เหมาะสำหรับรีวิวตัวโมเดล</Run></TextBlock>
                        <TextBlock FontSize="13" Margin="0,2"><Run Foreground="#1F497D" FontWeight="Bold">• เลือกเฉพาะ "Parameters":</Run><Run> จะได้ตาราง Excel สรุปพารามิเตอร์แบบแยก Sheet หรือรวม Sheet โดยมีสีกำกับหัวตาราง</Run></TextBlock>
                        <TextBlock FontSize="13" Margin="0,2"><Run Foreground="#1F497D" FontWeight="Bold">• เลือก "ทั้งสองอย่าง" (Both):</Run><Run> จะได้ตารางเดียว (Sheet เดียว) ที่จัดกลุ่ม Header แยกแต่ละ Family ให้โดยอัตโนมัติ โดยมีรูป 3D ขนาดใหญ่ 1 รูปต่อ Family วางทาบคลุมไว้</Run></TextBlock>
                    </StackPanel>

                    <Border Background="#FFE8E8" BorderBrush="#FFC1C1" BorderThickness="1" Padding="15" Margin="0,0,0,20" CornerRadius="5">
                        <StackPanel>
                            <TextBlock Text="ความหมายของสีหัวตาราง (Parameter Colors)" FontWeight="Bold" FontSize="16" Foreground="#1F4E79" Margin="0,0,0,10"/>
                            <StackPanel Margin="10,0,0,0">
                                <TextBlock FontSize="13" Margin="0,2"><Run Foreground="#1F497D" FontWeight="Bold">🟦 สีน้ำเงิน (Dark Blue):</Run><Run> BuiltIn / System Parameter</Run></TextBlock>
                                <TextBlock FontSize="13" Margin="0,2"><Run Foreground="#00B050" FontWeight="Bold">🟩 สีเขียว (Dark Green):</Run><Run> Family Parameter</Run></TextBlock>
                                <TextBlock FontSize="13" Margin="0,2"><Run Foreground="#E36C09" FontWeight="Bold">🟧 สีส้ม (Dark Orange):</Run><Run> Shared Parameter</Run></TextBlock>
                                <TextBlock FontSize="13" Margin="0,2"><Run Foreground="#333333" FontWeight="Bold">⬛ สีเทา/สีดำ:</Run><Run> ข้อมูลทั่วไป (File Path, Family Name, Type Name)</Run></TextBlock>
                            </StackPanel>
                        </StackPanel>
                    </Border>

                    <TextBlock Text="รูปแบบการดึงข้อมูลและผลลัพธ์ที่ได้" FontWeight="Bold" FontSize="18" Foreground="#333333" Margin="0,0,0,10"/>
                    
                    <TextBlock Text="โหมด 1 &amp; 2 (Active Project)" FontWeight="Bold" FontSize="15" Foreground="#FF6B6B" Margin="0,0,0,5"/>
                    <TextBlock TextWrapping="Wrap" Margin="15,0,0,5" FontSize="13">ดึงข้อมูลจากไฟล์ที่กำลังเปิดอยู่ ระบบจะแยก "กลุ่มของ Family" ต่อกันลงมาเรื่อยๆ และดึง "ทุก Type"</TextBlock>
                    <Border Background="#FFE8E8" BorderBrush="#FFC1C1" BorderThickness="1" CornerRadius="3" Padding="10" Margin="15,0,0,15">
                        <TextBlock FontFamily="Consolas" FontSize="11" Foreground="#333333" TextWrapping="NoWrap">
| Family Name | Type Name | 3D Image | Category | Width | Height |
|-------------|-----------|----------|----------|-------|--------|
| Door_01     | 900x2000  | [รูป 3D] | Doors    | 900   | 2000   |
| Door_01     | 800x2000  | (Merge)  | Doors    | 800   | 2000   |
| (Empty Row) |           |          |          |       |        |
| Window_01   | 1200x1200 | [รูป 3D] | Windows  | 1200  | 1200   |
                        </TextBlock>
                    </Border>

                    <TextBlock Text="โหมด 3 &amp; 4 (External Files .rfa)" FontWeight="Bold" FontSize="15" Foreground="#FF6B6B" Margin="0,0,0,5"/>
                    <TextBlock TextWrapping="Wrap" Margin="15,0,0,5" FontSize="13">ดึงข้อมูลจากไฟล์ภายนอก โครงสร้างจะเป็นแบบ "ตารางเดี่ยว (Unified Table)" ดึงเฉพาะ Type ปัจจุบัน และซ่อนคอลัมน์ Type Name เซลล์ที่ไม่มีพารามิเตอร์จะถูกแรเงาสีเทา</TextBlock>
                    <Border Background="#FFE8E8" BorderBrush="#FFC1C1" BorderThickness="1" CornerRadius="3" Padding="10" Margin="15,0,0,15">
                        <TextBlock FontFamily="Consolas" FontSize="11" Foreground="#333333" TextWrapping="NoWrap">
| Family Name | 3D Image | Category | Width | Height | Fire Rating |
|-------------|----------|----------|-------|--------|-------------|
| Door_01     | [รูป 3D] | Doors    | 900   | 2000   | 1 hr        |
| Window_01   | [รูป 3D] | Windows  | 1200  | 1200   | [สีเทา]     |
| Table_01    | [รูป 3D] | Furn...  | 1500  | [สีเทา]| [สีเทา]     |
                        </TextBlock>
                    </Border>
                    
                </StackPanel>
            </ScrollViewer>
            
            <Border Grid.Row="2" Background="#FFF0F0" BorderBrush="#FFC1C1" BorderThickness="0,1,0,0" Padding="15,0">
                <Grid>
                    <TextBlock Text="© METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD" Foreground="#FF9E9E" FontSize="11" FontWeight="SemiBold" VerticalAlignment="Center" HorizontalAlignment="Left"/>
                    <Button Name="btnClose" Content="CLOSE" Width="120" Height="35" Background="#FF9E9E" Foreground="#FFFFFF" FontWeight="Bold" HorizontalAlignment="Right" VerticalAlignment="Center" Cursor="Hand"/>
                </Grid>
            </Border>
        </Grid>
    </Window>
    """

    XAML_LIST_UI = """
    <Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
            xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
            Title="{Binding WindowTitle}" Width="450" Height="550"
            Background="#FFF0F0" Topmost="True" WindowStartupLocation="CenterScreen">
        <StackPanel Margin="15">
            <Label Name="lblHeader" Content="1. เลือกรายการที่ต้องการดำเนินการ:" FontWeight="Bold" Background="#FFE8E8" BorderBrush="#FFC1C1" BorderThickness="1" Padding="5"/>
            <TextBlock Name="tbSearch" Text="พิมพ์ค้นหา:" Margin="0,8,0,2"/>
            <TextBox Name="txtSearch" Height="25" Margin="0,0,0,5" />
            <StackPanel Orientation="Horizontal" Margin="0,0,0,5">
                <Button Name="btnSelectAll" Content="Select All" Width="80" Height="22" Margin="0,0,5,0" Background="#FF9E9E" Foreground="White" BorderThickness="0" />
                <Button Name="btnClearAll"  Content="Clear All"  Width="80" Height="22" Background="#FF9E9E" Foreground="White" BorderThickness="0" />
            </StackPanel>
            <ListBox Name="lbItems" Height="300" Margin="0,0,0,10" Background="White" BorderBrush="#FFC1C1" />
            
            <Button Name="btnRun" Content="EXTRACT TO EXCEL" Height="45" Background="#FF9E9E" Foreground="#FFFFFF" FontWeight="Bold" BorderThickness="0" />
            
            <TextBlock Text="© METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD" Foreground="#FF9E9E" FontSize="10" FontWeight="SemiBold" HorizontalAlignment="Center" Margin="0,10,0,0"/>
        </StackPanel>
    </Window>
    """

    @staticmethod
    def show_message(msg, title="Information", is_error=False):
        icon = MessageBoxIcon.Error if is_error else MessageBoxIcon.Information
        MessageBox.Show(msg, title, MessageBoxButtons.OK, icon)


class MainSelectionUI(object):
    def __init__(self):
        self.selected_mode = 1
        self.extract_3d = True
        self.extract_param = True
        
        self.window = XamlReader.Load(XmlReader.Create(StringReader(UIManager.XAML_MAIN_UI)))
        
        self.rbActiveFam = self.window.FindName("rbActiveFam")
        self.rbActiveCat = self.window.FindName("rbActiveCat")
        self.rbBatchFolder = self.window.FindName("rbBatchFolder")
        self.rbSingleFile = self.window.FindName("rbSingleFile")
        
        self.chkExtract3D = self.window.FindName("chkExtract3D")
        self.chkExtractParam = self.window.FindName("chkExtractParam")
        self.chkInclude2D = self.window.FindName("chkInclude2D")
        
        self.btnContinue = self.window.FindName("btnContinue")
        self.btnGuide = self.window.FindName("btnGuide")
        
        self.btnContinue.Click += self.on_continue
        self.btnGuide.Click += self.on_guide
        
    def on_continue(self, sender, e):
        if self.rbActiveFam.IsChecked: self.selected_mode = 1
        elif self.rbActiveCat.IsChecked: self.selected_mode = 2
        elif self.rbBatchFolder.IsChecked: self.selected_mode = 3
        elif self.rbSingleFile.IsChecked: self.selected_mode = 4
            
        self.extract_3d = bool(self.chkExtract3D.IsChecked)
        self.extract_param = bool(self.chkExtractParam.IsChecked)
        self.include_2d = bool(self.chkInclude2D.IsChecked)
        
        if not self.extract_3d and not self.extract_param:
            UIManager.show_message("Please select at least one output type (3D Images or Parameters).", "Warning", is_error=True)
            return
            
        self.window.DialogResult = True
        self.window.Close()
        
    def on_guide(self, sender, e):
        guide_window = XamlReader.Load(XmlReader.Create(StringReader(UIManager.XAML_GUIDE_UI)))
        btnClose = guide_window.FindName("btnClose")
        def close_guide(s, ev): guide_window.Close()
        btnClose.Click += close_guide
        guide_window.ShowDialog()

class ListSelectionUI(object):
    def __init__(self, item_names, title="Selection", header_text="Select Items:"):
        self.checkbox_map = {}
        self.sorted_names = sorted(list(item_names))
        self.selected_items = []
        
        self.window = XamlReader.Load(XmlReader.Create(StringReader(UIManager.XAML_LIST_UI)))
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
# 3. Revit Extractor Layer
# ==========================================
class RevitExtractor:
    def __init__(self, app, current_doc):
        self.app = app
        self.current_doc = current_doc
        self.error_log = []
        
        if not os.path.exists(Config.TEMP_DIR):
            os.makedirs(Config.TEMP_DIR)
            
    def get_active_project_path(self):
        try:
            path = self.current_doc.PathName
            if path: return path
        except: pass
        try:
            title = self.current_doc.Title
            if title: return title
        except: pass
        return "Active Project"

    def get_family_category_name(self, fam_doc):
        try:
            if fam_doc.IsFamilyDocument:
                owner_fam = fam_doc.OwnerFamily
                if owner_fam and owner_fam.FamilyCategory:
                    return owner_fam.FamilyCategory.Name
        except: pass
        return "Unknown Category"

    def extract_3d_image(self, fam_doc, base_name):
        """ Extracts the 3D Image from an opened family document. Returns image path or None. """
        t = Transaction(fam_doc, "Create Clean 3D View")
        t.Start()
        
        viewFamilyTypes = FilteredElementCollector(fam_doc).OfClass(ViewFamilyType).ToElements()
        vft_id = None
        for vft in viewFamilyTypes:
            if vft.ViewFamily == ViewFamily.ThreeDimensional:
                vft_id = vft.Id
                break
                
        if not vft_id:
            t.RollBack()
            self.error_log.append("{}: No 3D ViewFamilyType found".format(base_name))
            return None
            
        try:
            view3d = View3D.CreateIsometric(fam_doc, vft_id)
            view3d.Name = "Clean_Export_" + str(time.time()).replace(".", "")
            fam_doc.Regenerate()
        except Exception as e:
            t.RollBack()
            err_str = str(e)
            if "3D view creation is not allowed" not in err_str:
                self.error_log.append("{}: Failed to create new 3D view - {}".format(base_name, err_str))
            return None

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
        
        cat_names = ["OST_Lines", "OST_ReferenceLines", "OST_ReferencePlanes", "OST_CLines", "OST_Levels", "OST_ConnectorElem", "OST_ModelText", "OST_GenericAnnotation", "OST_TextNotes", "OST_Dimensions"]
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
            self.error_log.append("{}: Transaction commit failed - {}".format(base_name, str(e)))
            return None
            
        if not view3d or not view3d.IsValidObject: return None
        
        unique_id = str(time.time()).replace(".", "")
        prefix_search = "img_" + unique_id
        img_prefix = os.path.join(Config.TEMP_DIR, prefix_search)
        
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
        for file in os.listdir(Config.TEMP_DIR):
            if file.startswith(prefix_search):
                actual_img_path = os.path.join(Config.TEMP_DIR, file)
                break
                
        if not actual_img_path:
            self.error_log.append("{}: ExportImage produced no file".format(base_name))
            
        return actual_img_path

    def get_param_value(self, fam_type, param):
        val = ""
        if fam_type is not None and fam_type.HasValue(param):
            storage_type = param.StorageType
            try: val_string = fam_type.AsValueString(param)
            except: val_string = None
            
            if val_string: val = val_string
            else:
                if storage_type == StorageType.Double: val = fam_type.AsDouble(param)
                elif storage_type == StorageType.Integer: val = fam_type.AsInteger(param)
                elif storage_type == StorageType.String: val = fam_type.AsString(param)
                elif storage_type == StorageType.ElementId: val = fam_type.AsElementId(param).IntegerValue
        return val

    def extract_data_from_family(self, fam_doc, fam_name, cat_name, file_dir, extract_3d, extract_param, all_types=True):
        """ Extracts 3D image and/or parameters from a single family document. """
        result = {"Family Name": fam_name, "Category": cat_name, "Source Path": file_dir, "Image Path": None, "Types": [], "Param Names": []}
        
        if extract_3d:
            result["Image Path"] = self.extract_3d_image(fam_doc, fam_name)
            
        if extract_param:
            fam_manager = fam_doc.FamilyManager
            types_to_process = fam_manager.Types if all_types else [fam_manager.CurrentType]
            
            all_param_names = []
            for fam_type in types_to_process:
                type_name = fam_type.Name if fam_type else "Default"
                type_data = {"Type Name": type_name}
                
                for param in fam_manager.Parameters:
                    base_param_name = param.Definition.Name
                    if param.IsShared: p_type = "Shared"
                    elif param.Id.IntegerValue < 0: p_type = "BuiltIn"
                    else: p_type = "Family"
                    param_name_formatted = "{} [{}]".format(base_param_name, p_type)
                    
                    type_data[param_name_formatted] = str(self.get_param_value(fam_type, param))
                    if param_name_formatted not in all_param_names:
                        all_param_names.append(param_name_formatted)
                result["Types"].append(type_data)
            result["Param Names"] = all_param_names
        else:
            # If we only extract 3D, just add a dummy type to ensure it creates a row
            result["Types"].append({"Type Name": "Default"})
            
        return result


# ==========================================
# 4. Excel Report Builder Layer
# ==========================================
class ExcelReportBuilder:
    def __init__(self):
        self.excel = System.Activator.CreateInstance(System.Type.GetTypeFromProgID("Excel.Application"))
        self.excel.Visible = True 
        self.excel.ScreenUpdating = False
        self.workbook = self.excel.Workbooks.Add()
        
    def _style_header_cell(self, cell, text):
        cell.Value2 = text
        cell.Font.Bold = True
        cell.Font.Color = Config.COLOR_TEXT
        if "[BuiltIn]" in text: cell.Interior.Color = Config.COLOR_BUILTIN
        elif "[Family]" in text: cell.Interior.Color = Config.COLOR_FAMILY
        elif "[Shared]" in text: cell.Interior.Color = Config.COLOR_SHARED
        else: cell.Interior.Color = Config.COLOR_DEFAULT
        cell.HorizontalAlignment = Excel.XlHAlign.xlHAlignCenter

    def build_3d_only(self, all_data):
        worksheet = self.workbook.Worksheets[1]
        worksheet.Name = "3D Exports"
        
        headers = ["Family Name", "3D Image", "Category", "Source Path"]
        for i, h in enumerate(headers): self._style_header_cell(worksheet.Cells[1, i+1], h)
            
        worksheet.Columns[1].ColumnWidth = 35
        worksheet.Columns[2].ColumnWidth = 40
        worksheet.Columns[3].ColumnWidth = 25
        worksheet.Columns[4].ColumnWidth = 50
        
        row = 2
        for data in all_data:
            worksheet.Cells[row, 1].Value = data["Family Name"]
            worksheet.Cells[row, 3].Value = data["Category"]
            worksheet.Cells[row, 4].Value = data["Source Path"]
            worksheet.Rows[row].RowHeight = 155
            
            img_path = data["Image Path"]
            if img_path and os.path.exists(img_path):
                worksheet.Shapes.AddPicture(img_path, False, True, worksheet.Cells[row, 2].Left + 5, worksheet.Cells[row, 2].Top + 2, 150, 150)
                try: os.remove(img_path)
                except: pass
            else:
                worksheet.Cells[row, 2].Value = "No Image"
            row += 1
            
        self.excel.ScreenUpdating = True
        return len(all_data)

    def build_param_only(self, all_data, mode=1):
        if mode in [3, 4]:
            worksheet = self.workbook.Worksheets[1]
            worksheet.Name = "Parameter Exports"
            
            all_param_names = []
            for d in all_data:
                for p in d["Param Names"]:
                    if p not in all_param_names: all_param_names.append(p)
            all_param_names.sort(key=lambda x: (x.split(' [')[-1], x))
            
            worksheet.Columns[1].ColumnWidth = 25 # Family Name
            worksheet.Columns[2].ColumnWidth = 20 # Category
            worksheet.Columns[3].ColumnWidth = 50 # Source Path
            
            headers = ["Family Name", "Category", "Source Path"] + all_param_names
            for i, h in enumerate(headers): self._style_header_cell(worksheet.Cells[1, i+1], h)
            
            row = 2
            for data in all_data:
                for type_data in data["Types"]:
                    worksheet.Cells[row, 1].Value = data["Family Name"]
                    worksheet.Cells[row, 2].Value = data["Category"]
                    worksheet.Cells[row, 3].Value = data["Source Path"]
                    for i, p in enumerate(all_param_names):
                        cell = worksheet.Cells[row, i+4]
                        if p in type_data: 
                            cell.Value = str(type_data[p])
                        else:
                            cell.Interior.Color = Config.COLOR_MISSING
                    row += 1
            worksheet.Columns.AutoFit()
            worksheet.UsedRange.Borders.LineStyle = Excel.XlLineStyle.xlContinuous
            self.excel.ScreenUpdating = True
            return len(all_data)

        data_by_group = {}
        for d in all_data:
            grp = d["Category"] if d["Category"] != "Unknown Category" else "Unknown"
            if grp not in data_by_group: data_by_group[grp] = []
            data_by_group[grp].append(d)
            
        first_sheet = True
        for grp_name, fams in data_by_group.items():
            if first_sheet:
                worksheet = self.workbook.Worksheets[1]
                first_sheet = False
            else:
                worksheet = self.workbook.Worksheets.Add(After=self.workbook.Worksheets[self.workbook.Worksheets.Count])
                
            safe_name = re.sub(r'[\\\\/*?:\\[\\]]', '', grp_name)[:28]
            worksheet.Name = safe_name if safe_name else "Group"
            
            worksheet.Columns[1].ColumnWidth = 25 # Family Name
            worksheet.Columns[2].ColumnWidth = 25 # Type Name
            worksheet.Columns[3].ColumnWidth = 20 # Category
            worksheet.Columns[4].ColumnWidth = 50 # Source Path
            
            row = 1
            for data in fams:
                param_names = sorted(data["Param Names"], key=lambda x: (x.split(' [')[-1], x))
                headers = ["Family Name", "Type Name", "Category", "Source Path"] + param_names
                for i, h in enumerate(headers): self._style_header_cell(worksheet.Cells[row, i+1], h)
                row += 1
                
                start_data_row = row
                for type_data in data["Types"]:
                    worksheet.Cells[row, 1].Value = data["Family Name"]
                    worksheet.Cells[row, 2].Value = type_data["Type Name"]
                    worksheet.Cells[row, 3].Value = data["Category"]
                    worksheet.Cells[row, 4].Value = data["Source Path"]
                    
                    for i, p in enumerate(param_names):
                        cell = worksheet.Cells[row, i+5]
                        if p in type_data: 
                            cell.Value = str(type_data[p])
                        else:
                            cell.Interior.Color = Config.COLOR_MISSING # Gray out missing parameter
                    row += 1
                    
                end_data_row = row - 1
                block_range = worksheet.Range[worksheet.Cells[start_data_row-1, 1], worksheet.Cells[end_data_row, len(headers)]]
                block_range.Borders.LineStyle = Excel.XlLineStyle.xlContinuous
                block_range.Borders.Weight = Excel.XlBorderWeight.xlThin
                
                row += 1 # Empty row separator
                
            worksheet.Columns.AutoFit()
            
        self.excel.ScreenUpdating = True
        return len(all_data)

    def build_combined_block(self, all_data, mode=1):
        if mode in [3, 4]:
            worksheet = self.workbook.Worksheets[1]
            worksheet.Name = "Combined Extractor"
            
            all_param_names = []
            for d in all_data:
                for p in d["Param Names"]:
                    if p not in all_param_names: all_param_names.append(p)
            all_param_names.sort(key=lambda x: (x.split(' [')[-1], x))
            
            worksheet.Columns[1].ColumnWidth = 25 # Family Name
            worksheet.Columns[2].ColumnWidth = 35 # 3D Image
            worksheet.Columns[3].ColumnWidth = 20 # Category
            
            headers = ["Family Name", "3D Image", "Category", "Source Path"] + all_param_names
            for i, h in enumerate(headers): self._style_header_cell(worksheet.Cells[1, i+1], h)
            
            row = 2
            for data in all_data:
                start_data_row = row
                types = data["Types"]
                num_types = len(types)
                min_total_height = 160
                row_height = max(20, min_total_height / num_types)
                
                for type_data in types:
                    worksheet.Rows[row].RowHeight = row_height
                    worksheet.Cells[row, 1].Value = data["Family Name"]
                    worksheet.Cells[row, 3].Value = data["Category"]
                    worksheet.Cells[row, 4].Value = data["Source Path"]
                    for i, p in enumerate(all_param_names):
                        cell = worksheet.Cells[row, i+5]
                        if p in type_data: 
                            cell.Value = str(type_data[p])
                        else:
                            cell.Interior.Color = Config.COLOR_MISSING
                    row += 1
                end_data_row = row - 1
                
                img_path = data["Image Path"]
                if img_path and os.path.exists(img_path):
                    img_left = worksheet.Cells[start_data_row, 2].Left + 5
                    img_top = worksheet.Cells[start_data_row, 2].Top + 5
                    total_h = sum([worksheet.Rows[r].RowHeight for r in range(start_data_row, end_data_row + 1)])
                    box_size = min(150, total_h - 10)
                    worksheet.Shapes.AddPicture(img_path, False, True, img_left, img_top, box_size, box_size)
                    try: os.remove(img_path)
                    except: pass
                else:
                    worksheet.Cells[start_data_row, 2].Value = "No Image"
                    
                if start_data_row < end_data_row:
                    merge_range = worksheet.Range[worksheet.Cells[start_data_row, 2], worksheet.Cells[end_data_row, 2]]
                    merge_range.Merge()
                    
            worksheet.Columns.AutoFit()
            worksheet.Columns[2].ColumnWidth = 35 # Reset image column width
            worksheet.UsedRange.Borders.LineStyle = Excel.XlLineStyle.xlContinuous
            self.excel.ScreenUpdating = True
            return len(all_data)

        worksheet = self.workbook.Worksheets[1]
        worksheet.Name = "Combined Extractor"
        worksheet.Columns[1].ColumnWidth = 25 # Family Name
        worksheet.Columns[2].ColumnWidth = 25 # Type Name
        worksheet.Columns[3].ColumnWidth = 35 # 3D Image
        worksheet.Columns[4].ColumnWidth = 20 # Category
        
        row = 1
        for data in all_data:
            param_names = sorted(data["Param Names"], key=lambda x: (x.split(' [')[-1], x))
            headers = ["Family Name", "Type Name", "3D Image", "Category", "Source Path"] + param_names
            for i, h in enumerate(headers): self._style_header_cell(worksheet.Cells[row, i+1], h)
            row += 1
            
            start_data_row = row
            types = data["Types"]
            
            num_types = len(types)
            min_total_height = 160
            row_height = max(20, min_total_height / num_types)
            
            for type_data in types:
                worksheet.Rows[row].RowHeight = row_height
                worksheet.Cells[row, 1].Value = data["Family Name"]
                worksheet.Cells[row, 2].Value = type_data["Type Name"]
                worksheet.Cells[row, 4].Value = data["Category"]
                worksheet.Cells[row, 5].Value = data["Source Path"]
                
                for i, p in enumerate(param_names):
                    cell = worksheet.Cells[row, i+6]
                    if p in type_data: 
                        cell.Value = str(type_data[p])
                    else:
                        cell.Interior.Color = Config.COLOR_MISSING
                row += 1
                
            end_data_row = row - 1
            
            img_path = data["Image Path"]
            if img_path and os.path.exists(img_path):
                img_left = worksheet.Cells[start_data_row, 3].Left + 5
                img_top = worksheet.Cells[start_data_row, 3].Top + 5
                total_h = sum([worksheet.Rows[r].RowHeight for r in range(start_data_row, end_data_row + 1)])
                box_size = min(150, total_h - 10)
                worksheet.Shapes.AddPicture(img_path, False, True, img_left, img_top, box_size, box_size)
                try: os.remove(img_path)
                except: pass
            else:
                worksheet.Cells[start_data_row, 3].Value = "No Image"
                
            if start_data_row < end_data_row:
                merge_range = worksheet.Range[worksheet.Cells[start_data_row, 3], worksheet.Cells[end_data_row, 3]]
                merge_range.Merge()
                
            block_range = worksheet.Range[worksheet.Cells[start_data_row-1, 1], worksheet.Cells[end_data_row, len(headers)]]
            block_range.Borders.LineStyle = Excel.XlLineStyle.xlContinuous
            block_range.Borders.Weight = Excel.XlBorderWeight.xlThin
            
            row += 1 # Empty row separator
            
        worksheet.Columns.AutoFit()
        worksheet.Columns[3].ColumnWidth = 35 # Reset image column width after autofit
        
        self.excel.ScreenUpdating = True
        return len(all_data)


# ==========================================
# 5. Main Coordinator
# ==========================================
class AppCoordinator:
    def __init__(self):
        self.app = DocumentManager.Instance.CurrentUIApplication.Application
        self.current_doc = DocumentManager.Instance.CurrentDBDocument
        self.extractor = RevitExtractor(self.app, self.current_doc)
        
    def run(self):
        app_ui = MainSelectionUI()
        if not app_ui.window.ShowDialog():
            return "Cancelled by User"
            
        mode = app_ui.selected_mode
        ext_3d = app_ui.extract_3d
        ext_param = app_ui.extract_param
        include_2d = app_ui.include_2d
        
        all_data = []
        if mode == 1: all_data = self.mode1_active_project_families(ext_3d, ext_param)
        elif mode == 2: all_data = self.mode2_active_project_categories(ext_3d, ext_param)
        elif mode == 3: all_data = self.mode3_external_folder(ext_3d, ext_param, include_2d)
        elif mode == 4: all_data = self.mode4_external_files(ext_3d, ext_param, include_2d)
        
        if all_data:
            # Global Sort Data
            def natural_sort_key(s):
                return [int(text) if text.isdigit() else text.lower() for text in re.split(r'(\d+)', str(s))]
                
            all_data.sort(key=lambda x: natural_sort_key(x["Family Name"]))
            for d in all_data:
                d["Types"].sort(key=lambda t: natural_sort_key(t["Type Name"]))
                
            processed_count = 0
            try:
                excel_builder = ExcelReportBuilder()
                
                if ext_3d and not ext_param: 
                    processed_count = excel_builder.build_3d_only(all_data)
                elif ext_param and not ext_3d: 
                    processed_count = excel_builder.build_param_only(all_data, mode)
                else: 
                    processed_count = excel_builder.build_combined_block(all_data, mode)
                
                msg = "Exported {} families successfully.".format(processed_count)
                if self.extractor.error_log: 
                    msg += "\\n\\nErrors encountered ({}):\\n".format(len(self.extractor.error_log)) + "\\n".join(self.extractor.error_log[:10])
                UIManager.show_message(msg, "Completed")
            except Exception as e:
                UIManager.show_message("Excel Error: " + str(e), "Error", is_error=True)
        else:
            UIManager.show_message("No data extracted.", "Info")
            
        return "Done"

    def is_2d_category(self, cat_name):
        if not cat_name: return False
        lower_name = cat_name.lower()
        return any(x in lower_name for x in ["profile", "detail", "annotation", "title block", "tag", "symbol"])

    def mode1_active_project_families(self, extract_3d, extract_param):
        families = FilteredElementCollector(self.current_doc).OfClass(Family).ToElements()
        
        editable_families = {}
        for fam in families:
            if fam.IsEditable:
                cat = fam.FamilyCategory
                cat_name = cat.Name if cat else "Unknown Category"
                if self.is_2d_category(cat_name): continue
                
                display_name = "[{}] {}".format(cat_name, fam.Name)
                editable_families[display_name] = (fam, fam.Name)
                
        if not editable_families:
            UIManager.show_message("No valid 3D families found.", "Warning")
            return []
            
        ui = ListSelectionUI(editable_families.keys(), "Select Family", "1. เลือก Family ที่ต้องการ:")
        if not ui.window.ShowDialog(): return []
        
        all_data = []
        active_path = self.extractor.get_active_project_path()
        for display_name in ui.selected_items:
            fam, fam_name = editable_families[display_name]
            try:
                fam_doc = self.current_doc.EditFamily(fam)
                if fam_doc and fam_doc.IsFamilyDocument:
                    cat_name = self.extractor.get_family_category_name(fam_doc)
                    data = self.extractor.extract_data_from_family(fam_doc, fam_name, cat_name, active_path, extract_3d, extract_param, all_types=True)
                    if data: all_data.append(data)
                    fam_doc.Close(False)
            except Exception as e:
                self.extractor.error_log.append("{}: {}".format(fam_name, str(e).split('\\n')[0][:80]))
        return all_data

    def mode2_active_project_categories(self, extract_3d, extract_param):
        families = FilteredElementCollector(self.current_doc).OfClass(Family).ToElements()
        category_family_map = {}
        for fam in families:
            if fam.IsEditable:
                cat = fam.FamilyCategory
                if cat is not None:
                    cat_name = cat.Name
                    if self.is_2d_category(cat_name): continue
                    
                    if cat_name not in category_family_map: category_family_map[cat_name] = []
                    category_family_map[cat_name].append(fam)
                    
        if not category_family_map:
            UIManager.show_message("No editable families found.", "Warning")
            return []
            
        ui = ListSelectionUI(category_family_map.keys(), "Select Category", "1. เลือก Category ที่ต้องการ:")
        if not ui.window.ShowDialog(): return []
        
        all_data = []
        active_path = self.extractor.get_active_project_path()
        for cat_name in ui.selected_items:
            fams_in_cat = category_family_map[cat_name]
            fams_in_cat.sort(key=lambda x: x.Name)
            for fam in fams_in_cat:
                fam_name = fam.Name
                try:
                    fam_doc = self.current_doc.EditFamily(fam)
                    if fam_doc and fam_doc.IsFamilyDocument:
                        data = self.extractor.extract_data_from_family(fam_doc, fam_name, cat_name, active_path, extract_3d, extract_param, all_types=True)
                        if data: all_data.append(data)
                        fam_doc.Close(False)
                except Exception as e:
                    self.extractor.error_log.append("{}: {}".format(fam_name, str(e).split('\\n')[0][:80]))
        return all_data

    def process_external_files(self, rfa_files, extract_3d, extract_param, include_2d):
        if not rfa_files: return []
        all_data = []
        for rfa in rfa_files:
            doc = None
            base_name = os.path.basename(rfa).replace('.rfa', '')
            try:
                doc = self.app.OpenDocumentFile(rfa)
                if doc:
                    cat_name = self.extractor.get_family_category_name(doc)
                    if not include_2d and self.is_2d_category(cat_name):
                        try: doc.Close(False)
                        except: pass
                        continue
                        
                    file_dir = os.path.dirname(rfa)
                    data = self.extractor.extract_data_from_family(doc, base_name, cat_name, file_dir, extract_3d, extract_param, all_types=False)
                    if data: all_data.append(data)
                    try: doc.Close(False)
                    except: pass
            except Exception as e:
                self.extractor.error_log.append("{}: {}".format(base_name, str(e).split('\\n')[0][:80]))
                if doc:
                    try: doc.Close(False)
                    except: pass
        return all_data

    def mode3_external_folder(self, extract_3d, extract_param, include_2d):
        dialog = FolderBrowserDialog()
        dialog.Description = "Select a folder containing Revit Family (.rfa) files"
        if dialog.ShowDialog() == DialogResult.OK:
            root_folder_path = dialog.SelectedPath
            folders_with_rfa = {}
            for root, dirs, files in os.walk(root_folder_path):
                rfa_list = [f for f in files if f.lower().endswith('.rfa')]
                if rfa_list: folders_with_rfa[root] = [os.path.join(root, f) for f in rfa_list]
                    
            if not folders_with_rfa:
                UIManager.show_message("No .rfa files found.", "Warning")
                return []
                
            ui = ListSelectionUI(list(folders_with_rfa.keys()), "Select Folders", "เลือกโฟลเดอร์ย่อยที่ต้องการ:")
            if ui.window.ShowDialog():
                selected_rfa_files = []
                for folder in ui.selected_items:
                    selected_rfa_files.extend(folders_with_rfa[folder])
                return self.process_external_files(selected_rfa_files, extract_3d, extract_param, include_2d)
        return []

    def mode4_external_files(self, extract_3d, extract_param, include_2d):
        dialog = OpenFileDialog()
        dialog.Title = "Select Multiple .rfa files"
        dialog.Filter = "Revit Family Files (*.rfa)|*.rfa"
        dialog.Multiselect = True
        if dialog.ShowDialog() == DialogResult.OK:
            return self.process_external_files(dialog.FileNames, extract_3d, extract_param, include_2d)
        return []

# ==========================================
# 6. Entry Point
# ==========================================
run_it = IN[0] if 'IN' in globals() else True

if run_it:
    try:
        coordinator = AppCoordinator()
        OUT = coordinator.run()
    except Exception as e:
        UIManager.show_message("Startup Error: " + str(e), "Error", is_error=True)
        OUT = str(e)
else:
    OUT = "Set IN[0] to True to run"
