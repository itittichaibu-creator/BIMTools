import clr
import System
import os
import re

# Import WPF/Windows API for UI
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("System.Xml")
clr.AddReference("System.Windows.Forms")

from System.Windows.Markup import XamlReader
from System.IO import StringReader, FileStream, FileMode, FileAccess, FileShare, File
from System.Xml import XmlReader
from System.Windows.Controls import CheckBox
from System.Windows.Forms import DialogResult, FolderBrowserDialog, MessageBox, MessageBoxButtons, MessageBoxIcon

# Import Revit API
clr.AddReference('RevitAPI')
clr.AddReference('RevitAPIUI')
from Autodesk.Revit.DB import *
from Autodesk.Revit.UI import TaskDialog, TaskDialogResult, TaskDialogCommandLinkId

# Import Revit Services
clr.AddReference('RevitServices')
import RevitServices
from RevitServices.Persistence import DocumentManager

# ==========================================
# UI Layer
# ==========================================
class UIManager:
    XAML_MAIN_UI = """
    <Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
            xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
            Title="MTC Project Family Extractor" Width="400" Height="250"
            Background="#FFF0F0" Topmost="True" WindowStartupLocation="CenterScreen">
        <StackPanel Margin="20">
            <Label Content="Please select extraction mode:" FontWeight="Bold" FontSize="14" Margin="0,0,0,10"/>
            <RadioButton Name="rbActiveFam" Content="1. Active Project: Select by Family" IsChecked="True" Margin="5"/>
            <RadioButton Name="rbActiveCat" Content="2. Active Project: Select by Category" Margin="5,5,5,20"/>
            
            <StackPanel Orientation="Horizontal" HorizontalAlignment="Stretch" Margin="0,5,0,0">
                <Button Name="btnContinue" Content="CONTINUE" Height="40" Width="330" Background="#FF9E9E" Foreground="#FFFFFF" FontWeight="Bold"/>
            </StackPanel>
            
            <TextBlock Text="© METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD" Foreground="#FF9E9E" FontSize="10" FontWeight="SemiBold" HorizontalAlignment="Center" Margin="0,20,0,0"/>
        </StackPanel>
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
            
            <Button Name="btnRun" Content="SAVE TO FOLDER" Height="45" Background="#FF9E9E" Foreground="#FFFFFF" FontWeight="Bold" BorderThickness="0" />
            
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
        self.window = XamlReader.Load(XmlReader.Create(StringReader(UIManager.XAML_MAIN_UI)))
        self.rbActiveFam = self.window.FindName("rbActiveFam")
        self.rbActiveCat = self.window.FindName("rbActiveCat")
        self.btnContinue = self.window.FindName("btnContinue")
        self.btnContinue.Click += self.on_continue
        
    def on_continue(self, sender, e):
        if self.rbActiveFam.IsChecked: self.selected_mode = 1
        elif self.rbActiveCat.IsChecked: self.selected_mode = 2
        self.window.DialogResult = True
        self.window.Close()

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
# Main Coordinator
# ==========================================
class AppCoordinator:
    def __init__(self):
        self.current_doc = DocumentManager.Instance.CurrentDBDocument
        self.error_log = []
        self.skipped_log = []
        self.success_log = []
        self.overwritten_count = 0
        
    def sanitize_filename(self, name):
        if name is None or not str(name).strip():
            name = "Family"
        name = str(name)
        invalid_chars = '<>:"/\\|?*'
        for c in invalid_chars:
            name = name.replace(c, "_")
        name = name.rstrip(". ")
        if not name:
            name = "Family"

        reserved_names = set([
            "CON", "PRN", "AUX", "NUL",
            "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
            "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"
        ])
        if name.upper() in reserved_names:
            name += "_"
        return name

    def run(self):
        if not self.current_doc:
            UIManager.show_message("Please open a project first.", "Error", True)
            return

        # 1. Select Folder
        selected_folder = ""
        fbd = FolderBrowserDialog()
        fbd.Description = "Select destination folder to save Family files"
        if fbd.ShowDialog() == DialogResult.OK:
            selected_folder = fbd.SelectedPath
        else:
            return "Cancelled"
            
        if not selected_folder or not os.path.exists(selected_folder):
            UIManager.show_message("Invalid destination folder.", "Error", True)
            return "Cancelled"
            
        try:
            active_proj_path = self.current_doc.PathName
            if active_proj_path:
                active_dir = os.path.dirname(active_proj_path)
                if os.path.abspath(active_dir).lower() == os.path.abspath(selected_folder).lower():
                    UIManager.show_message("Cannot save into the active project path directly. Please choose a different folder.", "Error", True)
                    return "Cancelled"
        except: pass
        
        test_file = os.path.join(
            selected_folder,
            System.Guid.NewGuid().ToString("N") + ".tmp"
        )
        test_stream = None
        try:
            test_stream = FileStream(
                test_file,
                FileMode.CreateNew,
                FileAccess.Write,
                getattr(FileShare, "None")
            )
            test_stream.WriteByte(0)
        except Exception as ex:
            UIManager.show_message(
                "No write access to the selected destination folder.\n\n{}".format(str(ex)),
                "Error",
                True
            )
            return "Cancelled"
        finally:
            if test_stream is not None:
                try:
                    test_stream.Close()
                except:
                    pass
            try:
                if File.Exists(test_file):
                    File.Delete(test_file)
            except:
                pass

        # 2. Select Mode
        app_ui = MainSelectionUI()
        if not app_ui.window.ShowDialog():
            return "Cancelled"
            
        mode = app_ui.selected_mode

        # 3. Collect Families
        display_items = []
        active_families = []
        
        collector = FilteredElementCollector(self.current_doc).OfClass(Family)
        for fam in collector:
            if fam.IsEditable and not fam.IsInPlace:
                active_families.append(fam)
                cat_name = "Unknown"
                if fam.FamilyCategory: cat_name = fam.FamilyCategory.Name
                
                if mode == 1:
                    d_name = "[{}] {}".format(cat_name, fam.Name)
                    if d_name not in display_items: display_items.append(d_name)
                else:
                    if cat_name not in display_items: display_items.append(cat_name)
                    
        display_items.sort()
        
        if not display_items:
            UIManager.show_message("No valid editable families found in project.", "Error", True)
            return "Failed"
            
        # 4. Select Families/Categories
        title = "Select Family" if mode == 1 else "Select Category"
        header = "1. เลือก Family ที่ต้องการ:" if mode == 1 else "1. เลือก Category ที่ต้องการ:"
        list_ui = ListSelectionUI(display_items, title, header)
        if not list_ui.window.ShowDialog():
            return "Cancelled"
            
        selected_targets = list_ui.selected_items
        if not selected_targets: return "Cancelled"
        
        families_to_process = []
        for fam in active_families:
            cat_name = "Unknown"
            if fam.FamilyCategory: cat_name = fam.FamilyCategory.Name
            d_name = "[{}] {}".format(cat_name, fam.Name)
            is_target = (d_name in selected_targets) if mode == 1 else (cat_name in selected_targets)
            if is_target:
                families_to_process.append(fam)
                
        # Collision Pre-check
        overwrite_all = False
        skip_existing = False
        colliding_families = []
        family_to_path = {}
        target_paths = set()
        
        for fam in families_to_process:
            safe_name = self.sanitize_filename(fam.Name)
            base_out_path = os.path.join(selected_folder, safe_name)
            out_path = base_out_path + ".rfa"
            counter = 1
            while out_path.lower() in target_paths:
                out_path = "{}_{}.rfa".format(base_out_path, counter)
                counter += 1
            family_to_path[fam.Id] = out_path

            target_paths.add(out_path.lower())
            if os.path.exists(out_path):
                if fam not in colliding_families:
                    colliding_families.append(fam)
            
        if colliding_families:
            td = TaskDialog("File Collision Detected")
            td.MainInstruction = "{} files already exist in destination or share same filename.".format(len(colliding_families))
            td.MainContent = "Choose collision policy:"
            td.AddCommandLink(TaskDialogCommandLinkId.CommandLink1, "Overwrite All")
            td.AddCommandLink(TaskDialogCommandLinkId.CommandLink2, "Skip Existing")
            td.AddCommandLink(TaskDialogCommandLinkId.CommandLink3, "Cancel")
            
            td_res = td.Show()
            if td_res == TaskDialogResult.CommandLink1:
                overwrite_all = True
            elif td_res == TaskDialogResult.CommandLink2:
                skip_existing = True
            else:
                return "Cancelled"
                
        # 5. Extraction Loop
        for fam in families_to_process:
            out_path = family_to_path[fam.Id]
            exists_before = os.path.exists(out_path)
            
            if exists_before and skip_existing:
                self.skipped_log.append(fam.Name)
                continue
                
            fam_doc = None
            try:
                if not fam.IsEditable or fam.IsInPlace:
                    self.skipped_log.append("{} (Not editable/In-place)".format(fam.Name))
                    continue
                    
                fam_doc = self.current_doc.EditFamily(fam)
                
                save_opts = SaveAsOptions()
                save_opts.OverwriteExistingFile = overwrite_all
                
                fam_doc.SaveAs(out_path, save_opts)
                self.success_log.append(fam.Name)
                
                if exists_before and overwrite_all:
                    self.overwritten_count += 1
            except Exception as e:
                self.error_log.append("Failed to process {}: {}".format(fam.Name, str(e)))
            finally:
                if fam_doc:
                    try: fam_doc.Close(False)
                    except: pass
                    
        # 6. Summary
        msg = "Extraction Process Finished.\n\n"
        msg += "Destination: {}\n\n".format(selected_folder)
        msg += "Selected: {}\n".format(len(families_to_process))
        msg += "Saved: {}\n".format(len(self.success_log))
        msg += "Overwritten: {}\n".format(self.overwritten_count)
        msg += "Skipped: {}\n".format(len(self.skipped_log))
        msg += "Failed: {}\n".format(len(self.error_log))
        
        if self.skipped_log:
            msg += "\nSkipped Items:\n" + "\n".join(self.skipped_log[:5])
            if len(self.skipped_log) > 5: msg += "\n..."
            
        if self.error_log:
            msg += "\n\nErrors:\n" + "\n".join(self.error_log[:5])
            if len(self.error_log) > 5: msg += "\n..."
            
        TaskDialog.Show("Result Summary", msg)
        return "Done"

# Start
AppCoordinator().run()
