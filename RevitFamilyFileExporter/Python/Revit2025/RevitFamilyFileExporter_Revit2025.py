import clr
import System
import os
import re

# Import Windows Forms for UI (CPython3 Safe)
clr.AddReference("System.Windows.Forms")
clr.AddReference("System.Drawing")

from System.IO import FileStream, FileMode, FileAccess, FileShare, File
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
# UI Layer (WinForms for CPython3 Compatibility)
# ==========================================
class UIManager:
    @staticmethod
    def show_message(msg, title="Information", is_error=False):
        icon = MessageBoxIcon.Error if is_error else MessageBoxIcon.Information
        MessageBox.Show(msg, title, MessageBoxButtons.OK, icon)

class MainSelectionUI(object):
    def __init__(self):
        from System.Windows.Forms import Form, Label, RadioButton, Button, DialogResult, FormStartPosition
        from System.Drawing import Point, Size, Font, FontStyle, Color
        
        self.window = Form()
        self.window.Text = "MTC Family File Exporter"
        self.window.Size = Size(400, 250)
        self.window.StartPosition = FormStartPosition.CenterScreen
        self.window.TopMost = True
        self.window.BackColor = Color.FromArgb(255, 240, 240)
        
        lbl = Label()
        lbl.Text = "Please select export mode:"
        lbl.Font = Font(lbl.Font, FontStyle.Bold)
        lbl.Location = Point(20, 20)
        lbl.AutoSize = True
        
        self.rbActiveFam = RadioButton()
        self.rbActiveFam.Text = "1. Active Project: Select by Family"
        self.rbActiveFam.Location = Point(25, 50)
        self.rbActiveFam.AutoSize = True
        self.rbActiveFam.Checked = True
        
        self.rbActiveCat = RadioButton()
        self.rbActiveCat.Text = "2. Active Project: Select by Category"
        self.rbActiveCat.Location = Point(25, 75)
        self.rbActiveCat.AutoSize = True
        
        self.btnContinue = Button()
        self.btnContinue.Text = "CONTINUE"
        self.btnContinue.Size = Size(330, 40)
        self.btnContinue.Location = Point(20, 110)
        self.btnContinue.BackColor = Color.FromArgb(255, 158, 158)
        self.btnContinue.ForeColor = Color.White
        self.btnContinue.Font = Font(self.btnContinue.Font, FontStyle.Bold)
        self.btnContinue.DialogResult = DialogResult.OK
        
        lblFooter = Label()
        lblFooter.Text = "? METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD"
        lblFooter.ForeColor = Color.FromArgb(255, 158, 158)
        lblFooter.Font = Font(lblFooter.Font.FontFamily, 8)
        lblFooter.Location = Point(20, 170)
        lblFooter.AutoSize = True
        
        self.window.Controls.Add(lbl)
        self.window.Controls.Add(self.rbActiveFam)
        self.window.Controls.Add(self.rbActiveCat)
        self.window.Controls.Add(self.btnContinue)
        self.window.Controls.Add(lblFooter)

class ListSelectionUI(object):
    def __init__(self, item_names, title="Selection", header_text="Select Items:"):
        from System.Windows.Forms import Form, Label, TextBox, Button, CheckedListBox, DialogResult, FormStartPosition
        from System.Drawing import Point, Size, Font, FontStyle, Color
        
        self.sorted_names = sorted(list(item_names))
        self.selected_items = []
        
        self.window = Form()
        self.window.Text = title
        self.window.Size = Size(450, 550)
        self.window.StartPosition = FormStartPosition.CenterScreen
        self.window.TopMost = True
        self.window.BackColor = Color.FromArgb(255, 240, 240)
        
        lblHeader = Label()
        lblHeader.Text = header_text
        lblHeader.Font = Font(lblHeader.Font, FontStyle.Bold)
        lblHeader.BackColor = Color.FromArgb(255, 232, 232)
        lblHeader.Location = Point(15, 15)
        lblHeader.AutoSize = True
        
        lblSearch = Label()
        lblSearch.Text = "?????????? ?????????? Search:"
        lblSearch.Location = Point(15, 45)
        lblSearch.AutoSize = True
        
        self.txtSearch = TextBox()
        self.txtSearch.Location = Point(15, 65)
        self.txtSearch.Size = Size(310, 25)
        
        self.btnSearch = Button()
        self.btnSearch.Text = "Search"
        self.btnSearch.Size = Size(80, 25)
        self.btnSearch.Location = Point(335, 63)
        self.btnSearch.BackColor = Color.FromArgb(255, 158, 158)
        self.btnSearch.ForeColor = Color.White
        self.btnSearch.DialogResult = DialogResult.Retry
        
        self.btnSelectAll = Button()
        self.btnSelectAll.Text = "Select All"
        self.btnSelectAll.Size = Size(80, 25)
        self.btnSelectAll.Location = Point(15, 95)
        self.btnSelectAll.BackColor = Color.FromArgb(255, 158, 158)
        self.btnSelectAll.ForeColor = Color.White
        self.btnSelectAll.DialogResult = DialogResult.Yes
        
        self.btnClearAll = Button()
        self.btnClearAll.Text = "Clear All"
        self.btnClearAll.Size = Size(80, 25)
        self.btnClearAll.Location = Point(100, 95)
        self.btnClearAll.BackColor = Color.FromArgb(255, 158, 158)
        self.btnClearAll.ForeColor = Color.White
        self.btnClearAll.DialogResult = DialogResult.No
        
        self.lbItems = CheckedListBox()
        self.lbItems.Location = Point(15, 125)
        self.lbItems.Size = Size(400, 280)
        self.lbItems.CheckOnClick = True
        for name in self.sorted_names:
            self.lbItems.Items.Add(name, False)
            
        self.btnRun = Button()
        self.btnRun.Text = "SAVE TO FOLDER"
        self.btnRun.Size = Size(400, 45)
        self.btnRun.Location = Point(15, 415)
        self.btnRun.BackColor = Color.FromArgb(255, 158, 158)
        self.btnRun.ForeColor = Color.White
        self.btnRun.Font = Font(self.btnRun.Font, FontStyle.Bold)
        self.btnRun.DialogResult = DialogResult.OK
        
        lblFooter = Label()
        lblFooter.Text = "? METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD"
        lblFooter.ForeColor = Color.FromArgb(255, 158, 158)
        lblFooter.Font = Font(lblFooter.Font.FontFamily, 8)
        lblFooter.Location = Point(15, 470)
        lblFooter.AutoSize = True
        
        self.window.Controls.Add(lblHeader)
        self.window.Controls.Add(lblSearch)
        self.window.Controls.Add(self.txtSearch)
        self.window.Controls.Add(self.btnSearch)
        self.window.Controls.Add(self.btnSelectAll)
        self.window.Controls.Add(self.btnClearAll)
        self.window.Controls.Add(self.lbItems)
        self.window.Controls.Add(self.btnRun)
        self.window.Controls.Add(lblFooter)

    def show_dialog(self):
        from System.Windows.Forms import DialogResult
        while True:
            res = self.window.ShowDialog()
            if res == DialogResult.Yes:
                for i in range(self.lbItems.Items.Count):
                    self.lbItems.SetItemChecked(i, True)
            elif res == DialogResult.No:
                for i in range(self.lbItems.Items.Count):
                    self.lbItems.SetItemChecked(i, False)
            elif res == DialogResult.Retry:
                search_text = self.txtSearch.Text.lower()
                checked_items = set()
                for i, item in enumerate(self.lbItems.Items):
                    if self.lbItems.GetItemChecked(i):
                        checked_items.add(str(item))
                self.lbItems.Items.Clear()
                for name in self.sorted_names:
                    if search_text in name.lower():
                        self.lbItems.Items.Add(name, name in checked_items)
            elif res == DialogResult.OK:
                self.selected_items = []
                for i, item in enumerate(self.lbItems.Items):
                    if self.lbItems.GetItemChecked(i):
                        self.selected_items.append(str(item))
                return DialogResult.OK
            else:
                return DialogResult.Cancel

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
        if app_ui.window.ShowDialog() != DialogResult.OK:
            return "Cancelled"
            
        mode = 1 if app_ui.rbActiveFam.Checked else 2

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
        if list_ui.show_dialog() != DialogResult.OK:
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
                
        # 5. Export Loop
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
        msg = "Export Process Finished.\n\n"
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
