# -*- coding: utf-8 -*-
"""
MTC Plot Tools - Revit 2025/2026 CPython3 Compatibility Build
================================================================

Purpose
-------
This script converts the original MTC Change Object & Line Style Color
1clickplot workflow to a CPython3/Python.NET friendly structure.

Main workflow
-------------
1. Select categories/subcategories to EXCLUDE from temporary black-line conversion.
2. Select printer, print setting, and View/Sheet source.
3. Select output folder and PDF options.
4. Temporarily change object/line style colors to black.
5. Submit print.
6. Roll back all temporary Revit changes using TransactionGroup.RollBack().
7. Optionally watch PDF24 temp output and rename/move separated PDFs.

Compatibility notes
-------------------
- Designed for Dynamo CPython3 / Python.NET in Revit 2025 and Revit 2026.
- Uses WinForms sequential dialogs instead of WPF/XAML event-heavy UI.
- Avoids direct event binding such as Button.Click += handler, which can fail
  in some CPython3/Python.NET environments.

Inputs
------
IN[0] : run switch. Default True if omitted.
IN[1] : use UI switch. Default True if omitted. Reserved for future non-UI mode.

Output
------
Dictionary with status, message, paths, selected options, and errors.

Author/Owner
------------
METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD
"""

import clr
import System
import re
import os
import time
import shutil
import traceback

# -----------------------------------------------------------------------------
# 0. Safe input helpers
# -----------------------------------------------------------------------------

def get_input(index, default=None):
    try:
        inputs = globals().get('IN', None)
        if inputs is None or index < 0 or index >= len(inputs):
            return default
        return inputs[index]
    except Exception:
        return default

RUN_SCRIPT = get_input(0, True)
USE_UI = get_input(1, True)

# -----------------------------------------------------------------------------
# 1. Revit API imports
# -----------------------------------------------------------------------------

clr.AddReference('RevitServices')
from RevitServices.Persistence import DocumentManager
from RevitServices.Transactions import TransactionManager

doc = DocumentManager.Instance.CurrentDBDocument

clr.AddReference('RevitAPI')
from Autodesk.Revit.DB import (
    Color as RevitColor,
    Transaction,
    TransactionGroup,
    FilteredElementCollector,
    ViewSheetSet,
    PrintSetting,
    View,
    ViewSheet,
    ViewSet,
    PrintRange,
)

# -----------------------------------------------------------------------------
# 2. Windows / System imports
# -----------------------------------------------------------------------------

clr.AddReference('System.Windows.Forms')
clr.AddReference('System.Drawing')
clr.AddReference('System.Printing')

from System.Drawing import Point, Size, Font, FontStyle, Color as DrawingColor
from System.Drawing.Printing import PrinterSettings
from System.Printing import LocalPrintServer
from System.Windows.Forms import (
    Application,
    Form,
    Label,
    TextBox,
    ComboBox,
    CheckedListBox,
    Button,
    CheckBox,
    RadioButton,
    GroupBox,
    FolderBrowserDialog,
    DialogResult,
    FormBorderStyle,
    FormStartPosition,
    SelectionMode,
    MessageBox,
    MessageBoxButtons,
    MessageBoxIcon,
    ScrollBars
)

# -----------------------------------------------------------------------------
# 3. Configuration
# -----------------------------------------------------------------------------

# [USER CONFIG] Printer name, PDF24 temp folder and naming parameter are maintained here.
def get_pdf24_auto_save_directory():
    try:
        import clr
        clr.AddReference("mscorlib")
        import Microsoft.Win32
        key = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(r"SOFTWARE\PDFPrint\Services\PDF")
        if key is not None:
            auto_save_dir = key.GetValue("AutoSaveDir")
            key.Close()
            if auto_save_dir and str(auto_save_dir).strip():
                return str(auto_save_dir)
    except Exception:
        pass
    return r"C:\Revit_PDF_Temp"

class MTCPlotConfig(object):
    """Central configuration for MTC Plot Tools."""

    TOOL_NAME = 'MTC Plot Tools'
    VERSION = 'v02 Debugged UI CPython3 Build'
    IS_ACTIVE = IN[0] if isinstance(IN[0], bool) else True
    DEFAULT_EXCLUSIONS = ["Revision Clouds", "Revision Cloud Tags"]
    BLACK_COLOR = RevitColor(0, 0, 0)
    # [DEPENDENCY] Printer name must match Windows; PDF24 Auto-Save must match TEMP_PDF_FOLDER.
    TARGET_PRINTER = "PDF24"
    TEMP_PDF_FOLDER = get_pdf24_auto_save_directory()
    TARGET_PARAM_NAME = "Sheet Number"
    DEFAULT_OUTPUT_FOLDER = r'C:\Temp'

    MAIN_BG = DrawingColor.FromArgb(245, 245, 245)
    HEADER_BG = DrawingColor.FromArgb(224, 224, 224)
    DARK_BG = DrawingColor.FromArgb(33, 33, 33)
    MTC_PINK = DrawingColor.FromArgb(255, 158, 158)

# -----------------------------------------------------------------------------
# 4. Utility functions
# -----------------------------------------------------------------------------

def as_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    txt = str(value).strip().lower()
    if txt in ['true', '1', 'yes', 'y', 'on']:
        return True
    if txt in ['false', '0', 'no', 'n', 'off']:
        return False
    return default


def natural_sort_key(text):
    return [int(c) if c.isdigit() else c.lower() for c in re.split('([0-9]+)', str(text))]


def safe_text(value):
    try:
        if value is None:
            return ''
        return str(value)
    except Exception:
        return ''


def get_doc_element(element_id):
    try:
        return doc.GetElement(element_id)
    except Exception:
        return None


def sanitize_filename(name):
    txt = safe_text(name).strip()
    txt = re.sub(r'[\\/*?:"<>|]', '', txt)
    if not txt:
        txt = 'Unnamed'
    return txt


def ensure_folder(folder_path):
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)


def normalize_expected_count(expected_count):
    try:
        return max(1, int(expected_count or 1))
    except Exception:
        return 1


def calculate_spooler_timeout(expected_count):
    return max(120, normalize_expected_count(expected_count) * 5)


def calculate_pdf_watch_timeout(expected_count):
    return max(120, normalize_expected_count(expected_count) * 10)


def calculate_combined_pdf_timeout(expected_count):
    return max(300, normalize_expected_count(expected_count) * 10)

# -----------------------------------------------------------------------------
# 5. Print system manager
# -----------------------------------------------------------------------------

class MTCPrintSystemManager(object):
    """Handles Windows printer list, spooler wait, and PDF24 output rename."""

    @staticmethod
    def get_installed_printers():
        printers = []
        try:
            for p in PrinterSettings.InstalledPrinters:
                printers.append(safe_text(p))
        except Exception:
            pass
        return sorted(printers, key=natural_sort_key)

    @staticmethod
    def wait_for_spooler(printer_name, timeout_limit=120):
        """Wait until the Windows spooler queue is empty, then return a status message."""
        try:
            print_server = LocalPrintServer()
            print_queue = print_server.GetPrintQueue(printer_name)
            time.sleep(1)
            start_time = time.time()

            while True:
                print_queue.Refresh()
                if print_queue.NumberOfJobs == 0:
                    return u'✅ พิมพ์เสร็จสมบูรณ์! ระบบกำลังคืนค่าสี...', None
                if (time.time() - start_time) > timeout_limit:
                    warning = u'Printer spooler timeout after {} seconds.'.format(timeout_limit)
                    return u'⚠️ Timeout {} วินาที ข้ามการรอและคืนค่าสี...'.format(timeout_limit), warning
                time.sleep(1)
        except Exception as spooler_ex:
            # Some environments deny access to the spooler. Keep the workflow moving.
            time.sleep(5)
            warning = u'Cannot access printer spooler; used 5-second fallback: {}'.format(spooler_ex)
            return u'✅ ส่งคำสั่ง Plot สำเร็จ (Fallback 5s; ไม่สามารถอ่านคิว Printer ได้)', warning

    @staticmethod
    def wait_and_move_combined_file(out_dir, min_mtime, expected_count=1):
        """Watch PDF24 temp folder for a combined PDF and move it to out_dir."""
        warnings = []
        try:
            ensure_folder(out_dir)
            search_dir = MTCPlotConfig.TEMP_PDF_FOLDER
            if not os.path.exists(search_dir):
                return u'', 0, warnings

            timeout = calculate_combined_pdf_timeout(expected_count)
            start_t = time.time()
            
            while (time.time() - start_t) < timeout:
                for filename in os.listdir(search_dir):
                    if not filename.lower().endswith('.pdf'):
                        continue
                    old_path = os.path.join(search_dir, filename)
                    try:
                        if min_mtime is not None and os.path.getmtime(old_path) < (min_mtime - 2):
                            continue
                        
                        new_path = os.path.join(out_dir, filename)
                        
                        if os.path.exists(new_path):
                            try:
                                os.remove(new_path)
                            except Exception:
                                pass
                        
                        shutil.move(old_path, new_path)
                        return u'\n✅ ย้ายไฟล์ Combined สำเร็จ', 1, warnings
                    except Exception:
                        pass
                time.sleep(1)
                
            warnings.append(u'Timeout waiting for combined PDF from PDF24')
            return u'\n⚠️ หมดเวลารอไฟล์ Combined จาก PDF24', 0, warnings
        except Exception as ex:
            warnings.append(u'Move combined error: {}'.format(ex))
            return u'\n❌ ย้ายไฟล์ Combined ผิดพลาด: {}'.format(ex), 0, warnings

    @staticmethod
    def watch_and_rename_files(rename_map, out_dir, min_mtime=None):
        """Watch PDF24 temp folder and move/rename separated PDF files."""
        warnings = []
        processed = 0
        try:
            if not rename_map:
                return u'', processed, warnings

            ensure_folder(out_dir)
            expected = len(rename_map)
            
            search_dir = MTCPlotConfig.TEMP_PDF_FOLDER
            if not os.path.exists(search_dir):
                try:
                    ensure_folder(search_dir)
                except Exception as folder_ex:
                    search_dir = out_dir
                    warnings.append(
                        u'Cannot create PDF temp folder; watching output folder instead: {}'.format(folder_ex)
                    )

            # [USER CONFIG] Maximum wait and no-new-file cutoff for separated PDF output.
            timeout = calculate_pdf_watch_timeout(expected)
            idle_timeout = 60
            start_t = time.time()
            last_activity_t = time.time()

            while (time.time() - start_t) < timeout and processed < expected:
                activity_happened = False
                if os.path.exists(search_dir):
                    for filename in os.listdir(search_dir):
                        if not filename.lower().endswith('.pdf'):
                            continue

                        old_path = os.path.join(search_dir, filename)
                        if min_mtime is not None:
                            try:
                                if os.path.getmtime(old_path) < (min_mtime - 2):
                                    continue
                            except Exception:
                                continue

                        match_sheet = re.search(r' - Sheet - (.*?) - ', filename)
                        
                        item_key = None
                        if match_sheet:
                            extracted_num = match_sheet.group(1).strip()
                            if extracted_num in rename_map:
                                item_key = extracted_num

                        if not item_key:
                            def _clean(s):
                                return re.sub(r'[^a-zA-Z0-9]', '', str(s)).lower()
                                
                            clean_filename = _clean(filename)
                            sorted_keys = sorted(rename_map.keys(), key=len, reverse=True)
                            for k in sorted_keys:
                                if _clean(k) in clean_filename:
                                    item_key = k
                                    break

                        if not item_key:
                            continue

                        desired_name = rename_map[item_key]
                        new_path = os.path.join(out_dir, desired_name)

                        if os.path.exists(new_path):
                            try:
                                os.remove(new_path)
                            except Exception:
                                pass

                        try:
                            shutil.move(old_path, new_path)
                            processed += 1
                            del rename_map[item_key]
                            activity_happened = True
                        except Exception:
                            pass

                if activity_happened:
                    last_activity_t = time.time()
                elif (time.time() - last_activity_t) > idle_timeout:
                    warnings.append(u'หยุดรอไฟล์ที่เหลือ เนื่องจากไม่มีไฟล์ใหม่ถูกสร้างขึ้นนานเกิน {} วินาที (สำเร็จ {}/{})'.format(idle_timeout, processed, expected))
                    break

                time.sleep(1)

            if processed > 0:
                return u'\n✅ เปลี่ยนชื่อและย้ายไฟล์สำเร็จ {} ไฟล์'.format(processed), processed, warnings
            return u'', processed, warnings
        except Exception as ex:
            warnings.append(u'Rename error: {}'.format(ex))
            return u'\n❌ Rename Error: {}'.format(ex), processed, warnings

# -----------------------------------------------------------------------------
# 6. Revit data and print manager
# -----------------------------------------------------------------------------

class MTCRevitPrintDataManager(object):
    """Reads Revit print-related data and applies temporary color/print settings."""

    def __init__(self, revit_doc):
        self.doc = revit_doc
        self.category_object_map = {}

    def get_print_settings(self):
        ps_elems = FilteredElementCollector(self.doc).OfClass(PrintSetting).ToElements()
        ps_id_map = {}
        for ps in ps_elems:
            try:
                if ps.Name:
                    ps_id_map[ps.Name] = ps.Id
            except Exception:
                pass
        return sorted(ps_id_map.keys(), key=natural_sort_key), ps_id_map

    def get_view_sheet_sets(self):
        vs_elems = FilteredElementCollector(self.doc).OfClass(ViewSheetSet).ToElements()
        vs_id_map = {}
        for vs in vs_elems:
            try:
                if vs.Name and not vs.Name.startswith('<'):
                    vs_id_map[vs.Name] = vs.Id
            except Exception:
                pass
        return sorted(vs_id_map.keys(), key=natural_sort_key), vs_id_map

    def get_printable_items(self):
        items = []

        all_sheets = FilteredElementCollector(self.doc).OfClass(ViewSheet).ToElements()
        for s in all_sheets:
            try:
                items.append({
                    'name': u'[Sheet] {}: {}'.format(s.SheetNumber, s.Name),
                    'id': s.Id,
                    'kind': 'sheet',
                })
            except Exception:
                pass

        all_views = FilteredElementCollector(self.doc).OfClass(View).ToElements()
        for v in all_views:
            try:
                if v.IsTemplate:
                    continue
                if not v.CanBePrinted:
                    continue
                if isinstance(v, ViewSheet):
                    continue
                items.append({
                    'name': u'[View] {}'.format(v.Name),
                    'id': v.Id,
                    'kind': 'view',
                })
            except Exception:
                pass

        return sorted(items, key=lambda x: natural_sort_key(x['name']))

    def get_categories(self):
        names = []
        self.category_object_map = {}

        for cat in self.doc.Settings.Categories:
            try:
                if '.dwg' in cat.Name.lower():
                    continue

                cat_name = cat.Name
                names.append(cat_name)
                self.category_object_map[cat_name] = cat

                for subcat in cat.SubCategories:
                    try:
                        if '.dwg' in subcat.Name.lower():
                            continue
                        key = '{}  >  {}'.format(cat.Name, subcat.Name)
                        names.append(key)
                        self.category_object_map[key] = subcat
                    except Exception:
                        pass
            except Exception:
                pass

        return sorted(list(set(names)), key=natural_sort_key)

    def change_colors_to_black(self, excluded_names):
        """Temporarily changes all categories/subcategories to black except excluded names."""
        excluded = set(excluded_names or [])
        changed = 0
        skipped = 0

        for name, cat in self.category_object_map.items():
            if name in excluded:
                skipped += 1
                continue
            try:
                cat.LineColor = MTCPlotConfig.BLACK_COLOR
                changed += 1
            except Exception:
                skipped += 1

        self.doc.Regenerate()
        return changed, skipped

    def _get_items_for_rename(self, ui_data, vs_id_map):
        items = []

        if ui_data['use_custom_mode']:
            for vid in ui_data.get('selected_view_ids', []):
                v = get_doc_element(vid)
                if v and getattr(v, 'CanBePrinted', True):
                    items.append(v)
        else:
            vs_name = ui_data.get('view_set')
            vs_id = vs_id_map.get(vs_name)
            if vs_id:
                vs_elem = get_doc_element(vs_id)
                if vs_elem:
                    try:
                        for v in vs_elem.Views:
                            if getattr(v, 'CanBePrinted', True):
                                items.append(v)
                    except Exception:
                        pass
        return items

    def count_printable_items(self, ui_data, vs_id_map):
        return normalize_expected_count(len(self._get_items_for_rename(ui_data, vs_id_map)))

    def _build_rename_map(self, ui_data, vs_id_map):
        rename_map = {}
        if ui_data.get('is_combine'):
            return rename_map

        for item in self._get_items_for_rename(ui_data, vs_id_map):
            try:
                is_sheet = isinstance(item, ViewSheet)
                if is_sheet:
                    item_num = item.SheetNumber
                    item_name = item.Name
                    fallback_name = u'{} - {}.pdf'.format(sanitize_filename(item_num), sanitize_filename(item_name))
                else:
                    item_num = item.Name
                    item_name = item.Name
                    fallback_name = u'{}.pdf'.format(sanitize_filename(item_name))
                
                new_filename = fallback_name

                if ui_data.get('auto_rename') and is_sheet:
                    param = item.LookupParameter(MTCPlotConfig.TARGET_PARAM_NAME)
                    if param and param.HasValue:
                        val = param.AsString()
                        if val and val.strip():
                            new_filename = u'{}.pdf'.format(sanitize_filename(val))

                rename_map[item_num] = new_filename
            except Exception:
                pass

        return rename_map

    def apply_print_settings_and_submit(self, ui_data, ps_id_map, vs_id_map, warnings):
        """Applies selected printer/settings/views and submits the print job."""
        pm = self.doc.PrintManager
        selected_printer = ui_data.get('printer')
        try:
            pm.SelectNewPrintDriver(selected_printer)
        except Exception as printer_ex:
            warnings.append(
                u'Cannot select printer "{}"; using current Revit printer if available: {}'.format(
                    selected_printer, printer_ex
                )
            )
            try:
                if not safe_text(pm.PrinterName):
                    raise Exception('No current Revit printer is available.')
            except Exception:
                raise Exception(u'ไม่สามารถเลือก Printer และไม่มี Printer สำรองที่ใช้งานได้')
        pm.PrintRange = PrintRange.Select
        pm.PrintToFile = True

        out_dir = ui_data['out_path']
        ensure_folder(out_dir)

        pm.CombinedFile = bool(ui_data['is_combine'])

        rename_map = self._build_rename_map(ui_data, vs_id_map)

        if not pm.CombinedFile:
            ensure_folder(MTCPlotConfig.TEMP_PDF_FOLDER)
            pm.PrintToFileName = os.path.join(MTCPlotConfig.TEMP_PDF_FOLDER, 'Sheet.pdf')
        else:
            ensure_folder(MTCPlotConfig.TEMP_PDF_FOLDER)
            pm.PrintToFileName = os.path.join(MTCPlotConfig.TEMP_PDF_FOLDER, 'Combined_Print.pdf')

        if os.path.exists(pm.PrintToFileName):
            try:
                os.remove(pm.PrintToFileName)
            except Exception:
                raise Exception(u'ไม่สามารถเขียนทับไฟล์ PDF ได้ โปรดตรวจสอบว่าไฟล์ {} ถูกเปิดค้างไว้ในโปรแกรมอื่น (เช่น Acrobat) หรือไม่'.format(pm.PrintToFileName))

        # Apply Print Setting.
        ps_name = ui_data.get('print_setting')
        ps_id = ps_id_map.get(ps_name)
        try:
            if not ps_id:
                raise Exception(u'Print Setting not found: {}'.format(ps_name))
            ps_elem = get_doc_element(ps_id)
            if not ps_elem:
                raise Exception(u'Cannot read Print Setting: {}'.format(ps_name))
            pm.PrintSetup.CurrentPrintSetting = ps_elem
        except Exception as setting_ex:
            warnings.append(
                u'Cannot apply Print Setting "{}"; using current setting: {}'.format(ps_name, setting_ex)
            )

        # Apply View/Sheet selection.
        if not ui_data['use_custom_mode']:
            vs_name = ui_data.get('view_set')
            try:
                vs_id = vs_id_map.get(vs_name)
                if not vs_id:
                    raise Exception(u'ไม่พบ View/Sheet Set: {}'.format(vs_name))
                vs_elem = get_doc_element(vs_id)
                if not vs_elem:
                    raise Exception(u'ไม่สามารถอ่าน View/Sheet Set ได้')
                pm.ViewSheetSetting.CurrentViewSheetSet = vs_elem
            except Exception as set_ex:
                warnings.append(u'Cannot apply View/Sheet Set "{}": {}'.format(vs_name, set_ex))
                raise
        else:
            selected_ids = ui_data.get('selected_view_ids') or []
            if not selected_ids:
                raise Exception(u'ไม่ได้เลือก Sheet/View ใดเลยในโหมด Custom')

            view_set = ViewSet()
            for vid in selected_ids:
                try:
                    v = get_doc_element(vid)
                    if not v:
                        raise Exception(u'View/Sheet element not found: {}'.format(vid))
                    view_set.Insert(v)
                except Exception as view_ex:
                    warnings.append(u'Cannot add selected View/Sheet: {}'.format(view_ex))

            if view_set.Size == 0:
                raise Exception(u'ไม่มี Sheet/View ที่ใช้งานได้ในโหมด Custom')

            vss = pm.ViewSheetSetting
            vss.CurrentViewSheetSet.Views = view_set
            try:
                vss.SaveAs('_MTC_Temp_Set')
            except Exception as save_ex:
                warnings.append(u'Temporary View/Sheet Set already exists or cannot be saved: {}'.format(save_ex))
                try:
                    existing_sets = FilteredElementCollector(self.doc).OfClass(ViewSheetSet).ToElements()
                    for existing_set in existing_sets:
                        if safe_text(existing_set.Name) == '_MTC_Temp_Set':
                            self.doc.Delete(existing_set.Id)
                            break
                    vss.CurrentViewSheetSet.Views = view_set
                    vss.SaveAs('_MTC_Temp_Set')
                except Exception as override_ex:
                    warnings.append(u'Cannot replace temporary View/Sheet Set: {}'.format(override_ex))
                    try:
                        vss.CurrentViewSheetSet.Views = view_set
                    except Exception as reuse_ex:
                        warnings.append(u'Cannot reuse in-session View/Sheet Set: {}'.format(reuse_ex))
                        raise

        pm.SubmitPrint()
        return rename_map

# -----------------------------------------------------------------------------
# 7. Safe WinForms UI
# -----------------------------------------------------------------------------

class MTCWinFormsUI(object):
    """Sequential WinForms UI that avoids Python.NET event handler binding."""

    def __init__(self, data_manager, printers, print_settings, view_sets, printable_items, categories):
        self.data_manager = data_manager
        self.printers = printers
        self.print_settings = print_settings
        self.view_sets = view_sets
        self.printable_items = printable_items
        self.categories = categories

    # ------------------------- UI helper methods -----------------------------

    def _label(self, text, x, y, w, h=22, bold=False, header=False, color=None):
        lbl = Label()
        lbl.Text = text
        lbl.Location = Point(x, y)
        lbl.Size = Size(w, h)
        if bold:
            lbl.Font = Font(lbl.Font, FontStyle.Bold)
        if header:
            lbl.BackColor = MTCPlotConfig.HEADER_BG
        if color:
            lbl.ForeColor = color
        return lbl

    def _ok_cancel_buttons(self, form, ok_text='OK', cancel_text='Cancel'):
        ok = Button()
        ok.Text = ok_text
        ok.Location = Point(form.ClientSize.Width - 205, form.ClientSize.Height - 45)
        ok.Size = Size(95, 32)
        ok.DialogResult = DialogResult.OK

        cancel = Button()
        cancel.Text = cancel_text
        cancel.Location = Point(form.ClientSize.Width - 105, form.ClientSize.Height - 45)
        cancel.Size = Size(95, 32)
        cancel.DialogResult = DialogResult.Cancel

        form.Controls.Add(ok)
        form.Controls.Add(cancel)
        form.AcceptButton = ok
        form.CancelButton = cancel
        return ok, cancel

    def _base_form(self, title, width, height):
        form = Form()
        form.Text = title
        form.Size = Size(width, height)
        form.StartPosition = FormStartPosition.CenterScreen
        form.FormBorderStyle = FormBorderStyle.FixedDialog
        form.MaximizeBox = False
        form.MinimizeBox = False
        form.TopMost = True
        form.BackColor = MTCPlotConfig.MAIN_BG
        return form

    def _show_message(self, text, title=None, icon=MessageBoxIcon.Information):
        MessageBox.Show(text, title or MTCPlotConfig.TOOL_NAME, MessageBoxButtons.OK, icon)

    # ---------------------------- Dialogs ------------------------------------

    def show_main_options_dialog(self):
        """Main dialog: printer, settings, set/custom mode, output options."""
        form = self._base_form('MTC Plot Tools - Main Options', 1000, 750)

        y = 15
        form.Controls.Add(self._label('1. ตั้งค่า Printer และ Print Setting', 15, y, 510, 25, bold=True, header=True)); y += 35

        form.Controls.Add(self._label('เลือก Printer:', 25, y, 160));
        cb_printer = ComboBox(); cb_printer.Location = Point(190, y); cb_printer.Size = Size(310, 24); cb_printer.DropDownStyle = 2
        for p in self.printers:
            cb_printer.Items.Add(p)
        if MTCPlotConfig.TARGET_PRINTER in self.printers:
            cb_printer.SelectedItem = MTCPlotConfig.TARGET_PRINTER
        elif cb_printer.Items.Count > 0:
            cb_printer.SelectedIndex = 0
        form.Controls.Add(cb_printer); y += 35

        form.Controls.Add(self._label('เลือก Print Setting:', 25, y, 160));
        cb_ps = ComboBox(); cb_ps.Location = Point(190, y); cb_ps.Size = Size(310, 24); cb_ps.DropDownStyle = 2
        for ps in self.print_settings:
            cb_ps.Items.Add(ps)
        if cb_ps.Items.Count > 0:
            cb_ps.SelectedIndex = 0
        form.Controls.Add(cb_ps); y += 45

        form.Controls.Add(self._label('2. Output Options', 15, y, 510, 25, bold=True, header=True)); y += 35

        gb_out = GroupBox(); gb_out.Location = Point(15, y); gb_out.Size = Size(510, 50); gb_out.Text = ""
        rb_combine = RadioButton(); rb_combine.Text = 'Combine — รวมเป็นไฟล์เดียว'; rb_combine.Location = Point(10, 15); rb_combine.Size = Size(230, 24); rb_combine.Checked = True
        rb_separate = RadioButton(); rb_separate.Text = 'Separate — แยกแต่ละ Sheet/View'; rb_separate.Location = Point(255, 15); rb_separate.Size = Size(230, 24)
        gb_out.Controls.Add(rb_combine); gb_out.Controls.Add(rb_separate)
        form.Controls.Add(gb_out); y += 60

        chk_auto = CheckBox(); chk_auto.Text = "Auto-Rename separated PDFs จาก Parameter '{}'".format(MTCPlotConfig.TARGET_PARAM_NAME); chk_auto.Location = Point(25, y); chk_auto.Size = Size(480, 24); chk_auto.Checked = True
        form.Controls.Add(chk_auto); y += 30

        chk_print = CheckBox(); chk_print.Text = 'สั่ง Plot ทันที'; chk_print.Location = Point(25, y); chk_print.Size = Size(260, 24); chk_print.Checked = True
        form.Controls.Add(chk_print); y += 45

        form.Controls.Add(self._label('3. เลือกโหมด View/Sheet ที่จะ Plot', 15, y, 510, 25, bold=True, header=True)); y += 35

        gb_mode = GroupBox(); gb_mode.Location = Point(15, y); gb_mode.Size = Size(510, 50); gb_mode.Text = ""
        rb_set = RadioButton(); rb_set.Text = 'ใช้ View/Sheet Set (แบบเดิม)'; rb_set.Location = Point(10, 15); rb_set.Size = Size(230, 24); rb_set.Checked = True
        rb_custom = RadioButton(); rb_custom.Text = 'เลือก View/Sheet เอง (แบบใหม่)'; rb_custom.Location = Point(255, 15); rb_custom.Size = Size(230, 24)
        gb_mode.Controls.Add(rb_set); gb_mode.Controls.Add(rb_custom)
        form.Controls.Add(gb_mode); y += 60

        form.Controls.Add(self._label('View/Sheet Set:', 25, y, 160));
        cb_vs = ComboBox(); cb_vs.Location = Point(190, y); cb_vs.Size = Size(310, 24); cb_vs.DropDownStyle = 2
        for vs in self.view_sets:
            cb_vs.Items.Add(vs)
        if cb_vs.Items.Count > 0:
            cb_vs.SelectedIndex = 0
        form.Controls.Add(cb_vs); y += 35

        form.Controls.Add(self._label('รายการให้เลือก (สำหรับโหมดเลือกเอง):', 25, y, 500)); y += 25
        clb_vs = CheckedListBox()
        clb_vs.Location = Point(25, y)
        clb_vs.Size = Size(475, 230)
        clb_vs.CheckOnClick = True
        clb_vs.SelectionMode = SelectionMode.One
        for item in self.printable_items:
            clb_vs.Items.Add(item['name'])
        form.Controls.Add(clb_vs)

        def on_mode_changed(sender, args):
            if rb_set.Checked:
                cb_vs.Enabled = True
                clb_vs.Enabled = False
                clb_vs.BackColor = MTCPlotConfig.HEADER_BG
            else:
                cb_vs.Enabled = False
                clb_vs.Enabled = True
                clb_vs.BackColor = DrawingColor.White

        rb_set.CheckedChanged += on_mode_changed
        rb_custom.CheckedChanged += on_mode_changed
        on_mode_changed(None, None)

        right_x = 550
        ry = 15
        form.Controls.Add(self._label('4. รายการละเว้น (ไม่เปลี่ยนเป็นสีดำ)', right_x, ry, 410, 25, bold=True, header=True)); ry += 35
        clb_cat = CheckedListBox()
        clb_cat.Location = Point(right_x, ry)
        clb_cat.Size = Size(410, 580)
        clb_cat.CheckOnClick = True
        clb_cat.SelectionMode = SelectionMode.One

        default_exclusions = MTCPlotConfig.DEFAULT_EXCLUSIONS
        for name in self.categories:
            index = clb_cat.Items.Add(name)
            should_check = False
            for d in default_exclusions:
                if d == name or d in name.split('  >  '):
                    should_check = True
                    break
            if should_check:
                clb_cat.SetItemChecked(index, True)

        form.Controls.Add(clb_cat)

        footer = self._label('© METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD', 80, 675, 420, 20, bold=True)
        footer.ForeColor = MTCPlotConfig.MTC_PINK
        form.Controls.Add(footer)

        self._ok_cancel_buttons(form, 'CONTINUE', 'CANCEL')

        result = form.ShowDialog()
        if result != DialogResult.OK:
            return None

        excluded = []
        for i in range(clb_cat.CheckedItems.Count):
            excluded.append(safe_text(clb_cat.CheckedItems.get_Item(i)))

        selected_names = set()
        for i in range(clb_vs.CheckedItems.Count):
            selected_names.add(safe_text(clb_vs.CheckedItems.get_Item(i)))
        
        selected_ids = []
        for item in self.printable_items:
            if item['name'] in selected_names:
                selected_ids.append(item['id'])

        data = {
            'printer': safe_text(cb_printer.SelectedItem),
            'print_setting': safe_text(cb_ps.SelectedItem),
            'use_custom_mode': bool(rb_custom.Checked),
            'view_set': safe_text(cb_vs.SelectedItem),
            'is_combine': bool(rb_combine.Checked),
            'auto_rename': bool(chk_auto.Checked),
            'do_print': bool(chk_print.Checked),
            'excluded_names': excluded,
            'selected_view_ids': selected_ids
        }
        return data





    def show_output_folder_dialog(self):
        dialog = FolderBrowserDialog()
        dialog.Description = u'เลือกโฟลเดอร์สำหรับบันทึกไฟล์ PDF'
        dialog.SelectedPath = MTCPlotConfig.DEFAULT_OUTPUT_FOLDER
        if dialog.ShowDialog() == DialogResult.OK:
            return dialog.SelectedPath
        return None

    def collect_ui_data(self):
        """Runs all UI steps and returns a ui_data dictionary, or None if cancelled."""
        main = self.show_main_options_dialog()
        if main is None:
            return None

        if main.get('use_custom_mode'):
            if len(main.get('selected_view_ids', [])) == 0:
                self._show_message(u'ไม่ได้เลือก Sheet/View ใดเลย', icon=MessageBoxIcon.Warning)
                return None

        out_path = self.show_output_folder_dialog()
        if out_path is None:
            return None

        data = {}
        data.update(main)
        data['out_path'] = out_path
        return data

    def show_report_dialog(self, report):
        form = self._base_form('MTC Plot Tools - Report', 500, 420)
        
        status = report.get('status', 'Unknown')
        is_error = 'Error' in status or report.get('errors')
        
        title_color = DrawingColor.Red if is_error else DrawingColor.Green
        form.Controls.Add(self._label('Plot Status: ' + status, 20, 20, 460, 30, bold=True, header=True, color=title_color))
        
        tb = TextBox()
        tb.Multiline = True
        tb.ScrollBars = ScrollBars.Vertical
        tb.ReadOnly = True
        tb.Location = Point(20, 60)
        tb.Size = Size(445, 250)
        tb.Font = Font("Consolas", 10)
        
        lines = []
        lines.append('Status: {}'.format(status))
        lines.append('Mode: {}'.format(report.get('mode', '-')))
        lines.append('Printer: {}'.format(report.get('printer', '-')))
        lines.append('Print Setting: {}'.format(report.get('print_setting', '-')))
        lines.append('Output Mode: {}'.format(report.get('combine_separate', '-')))
        lines.append('Output Folder: {}'.format(report.get('output_folder', '-')))
        lines.append('-' * 40)
        lines.append('Selected Items: {}'.format(report.get('selected_view_or_sheet_count', 0)))
        lines.append('Printed Files: {}'.format(report.get('printed_file_count', 0)))
        lines.append('Renamed Files: {}'.format(report.get('renamed_file_count', 0)))
        
        if report.get('warnings'):
            lines.append('-' * 40)
            lines.append('WARNINGS:')
            for w in report.get('warnings'):
                lines.append('  ' + w)
                
        if report.get('errors'):
            lines.append('-' * 40)
            lines.append('ERRORS:')
            for e in report.get('errors'):
                lines.append('  ' + str(e))
                
        tb.Text = '\r\n'.join(lines)
        form.Controls.Add(tb)
        
        btn = Button()
        btn.Text = 'CLOSE'
        btn.Location = Point(190, 330)
        btn.Size = Size(100, 35)
        btn.DialogResult = DialogResult.OK
        form.Controls.Add(btn)
        form.AcceptButton = btn
        
        form.ShowDialog()

# -----------------------------------------------------------------------------
# 8. Main workflow controller
# -----------------------------------------------------------------------------

class MTCPlotToolsApplication(object):
    """Main application coordinator."""

    def __init__(self, revit_doc):
        self.doc = revit_doc
        self.errors = []
        self.warnings = []
        self.notes = []
        self.output = {
            'status': 'Not Started',
            'mode': None,
            'printer': None,
            'print_setting': None,
            'combine_separate': None,
            'auto_rename': False,
            'do_print': False,
            'output_folder': None,
            'selected_view_or_sheet_count': 0,
            'excluded_category_count': 0,
            'printed_file_count': 0,
            'renamed_file_count': 0,
            'warnings': self.warnings,
            'errors': self.errors,
        }

    def _prepare_data(self):
        revit_mgr = MTCRevitPrintDataManager(self.doc)
        ps_list, ps_id_map = revit_mgr.get_print_settings()
        vs_list, vs_id_map = revit_mgr.get_view_sheet_sets()
        printable_items = revit_mgr.get_printable_items()
        categories = revit_mgr.get_categories()
        printers = MTCPrintSystemManager.get_installed_printers()

        self.notes.append('Printers found: {}'.format(len(printers)))
        self.notes.append('Print settings found: {}'.format(len(ps_list)))
        self.notes.append('View/Sheet sets found: {}'.format(len(vs_list)))
        self.notes.append('Printable Sheet/View items found: {}'.format(len(printable_items)))
        self.notes.append('Categories/subcategories found: {}'.format(len(categories)))

        return revit_mgr, ps_list, ps_id_map, vs_list, vs_id_map, printable_items, categories, printers

    def _update_output_from_ui(self, ui_data, vs_id_map):
        use_custom = bool(ui_data.get('use_custom_mode'))
        self.output['mode'] = 'Custom' if use_custom else 'ViewSheetSet'
        self.output['printer'] = ui_data.get('printer')
        self.output['print_setting'] = ui_data.get('print_setting')
        self.output['combine_separate'] = 'Combine' if ui_data.get('is_combine') else 'Separate'
        self.output['auto_rename'] = bool(ui_data.get('auto_rename'))
        self.output['do_print'] = bool(ui_data.get('do_print'))
        self.output['output_folder'] = ui_data.get('out_path')
        self.output['excluded_category_count'] = len(ui_data.get('excluded_names') or [])

        if use_custom:
            self.output['selected_view_or_sheet_count'] = len(ui_data.get('selected_view_ids') or [])
            return

        try:
            set_id = vs_id_map.get(ui_data.get('view_set'))
            set_element = get_doc_element(set_id) if set_id else None
            self.output['selected_view_or_sheet_count'] = len(list(set_element.Views)) if set_element else 0
        except Exception as count_ex:
            self.warnings.append(u'Cannot count views/sheets in selected set: {}'.format(count_ex))

    def _rollback_transaction(self, transaction, label):
        if transaction is None:
            return
        try:
            if transaction.HasStarted() and not transaction.HasEnded():
                transaction.RollBack()
                self.notes.append('{} transaction rolled back.'.format(label))
        except Exception as rollback_ex:
            self.errors.append(u'{} transaction rollback failed: {}'.format(label, rollback_ex))

    def run(self):
        if not as_bool(RUN_SCRIPT, True):
            self.output['status'] = 'Skipped'
            self.warnings.append('Script disabled by IN[0].')
            return self.output

        if not as_bool(USE_UI, True):
            self.output['status'] = 'Skipped'
            self.warnings.append('Non-UI mode is not implemented in this compatibility build.')
            return self.output

        try:
            TransactionManager.Instance.ForceCloseTransaction()

            revit_mgr, ps_list, ps_id_map, vs_list, vs_id_map, printable_items, categories, printers = self._prepare_data()

            if not printers:
                raise Exception(u'ไม่พบ Printer ในระบบ')
            if not ps_list:
                raise Exception(u'ไม่พบ Print Setting ในไฟล์ Revit')
            if not vs_list and not printable_items:
                raise Exception(u'ไม่พบ View/Sheet สำหรับ Plot')

            ui = MTCWinFormsUI(revit_mgr, printers, ps_list, vs_list, printable_items, categories)
            ui_data = ui.collect_ui_data()

            if ui_data is None:
                self.output['status'] = 'Cancelled'
                self.warnings.append(u'UI ถูกยกเลิก')
                return self.output

            self._update_output_from_ui(ui_data, vs_id_map)

            out_message = u''
            rename_map = {}
            color_changed = 0
            color_skipped = 0
            print_started_at = None
            expected_print_count = revit_mgr.count_printable_items(ui_data, vs_id_map)

            tg = TransactionGroup(self.doc, 'MTC: Smart Print Process')
            tg_started = False
            t_color = None
            t_print = None

            try:
                tg.Start()
                tg_started = True

                t_color = Transaction(self.doc, 'MTC: Temporary Black Object/Line Style Color')
                t_color.Start()
                color_changed, color_skipped = revit_mgr.change_colors_to_black(ui_data.get('excluded_names', []))
                t_color.Commit()
                t_color = None
                self.notes.append('Temporary black color applied. Changed: {}, skipped/excluded: {}'.format(color_changed, color_skipped))

                if ui_data.get('do_print'):
                    print_started_at = time.time()
                    t_print = Transaction(self.doc, 'MTC: Setup and Submit Print')
                    t_print.Start()
                    rename_map = revit_mgr.apply_print_settings_and_submit(
                        ui_data, ps_id_map, vs_id_map, self.warnings
                    )
                    t_print.Commit()
                    t_print = None

                    spool_status, spool_warning = MTCPrintSystemManager.wait_for_spooler(
                        ui_data.get('printer'),
                        calculate_spooler_timeout(expected_print_count)
                    )
                    if spool_warning:
                        self.warnings.append(spool_warning)
                    out_message = spool_status
                else:
                    out_message = u'✅ เปลี่ยนสีเสร็จสิ้น (ไม่ได้สั่ง Print)'

            except Exception as inner_ex:
                self._rollback_transaction(t_print, 'Print')
                t_print = None
                self._rollback_transaction(t_color, 'Color')
                t_color = None
                self.errors.append(u'Print workflow error: {}'.format(inner_ex))
                out_message = u'❌ Print Error: {}'.format(inner_ex)

            finally:
                self._rollback_transaction(t_print, 'Print')
                self._rollback_transaction(t_color, 'Color')
                if tg_started:
                    try:
                        tg.RollBack()
                        self.notes.append('TransactionGroup rolled back. Revit colors/settings restored.')
                    except Exception as rb_ex:
                        self.errors.append('TransactionGroup rollback failed: {}'.format(rb_ex))

            if ui_data.get('do_print') and (not ui_data.get('is_combine')) and rename_map:
                out_message += u'\n⏳ กำลังรอไฟล์จาก PDF24 เพื่อเปลี่ยนชื่อและย้ายโฟลเดอร์...'
                rename_status, renamed_count, rename_warnings = MTCPrintSystemManager.watch_and_rename_files(
                    rename_map, ui_data.get('out_path'), print_started_at
                )
                out_message += rename_status
                self.output['renamed_file_count'] = renamed_count
                self.output['printed_file_count'] = renamed_count
                self.warnings.extend(rename_warnings)

            if ui_data.get('do_print') and ui_data.get('is_combine'):
                out_message += u'\n⏳ กำลังรอไฟล์จาก PDF24 เพื่อย้ายไปยังโฟลเดอร์ปลายทาง...'
                move_status, moved_count, move_warnings = MTCPrintSystemManager.wait_and_move_combined_file(
                    ui_data.get('out_path'), print_started_at, expected_print_count
                )
                out_message += move_status
                self.output['printed_file_count'] = moved_count
                self.warnings.extend(move_warnings)

            if self.errors:
                self.output['status'] = 'Done with Errors'
            elif self.warnings:
                self.output['status'] = 'Done with Warnings'
            else:
                self.output['status'] = 'Done'
            return self.output

        except Exception as ex:
            self.errors.append(str(ex))
            self.errors.append(traceback.format_exc())
            self.output['status'] = 'Startup Error'
            return self.output

# -----------------------------------------------------------------------------
# 9. Entry point
# -----------------------------------------------------------------------------

try:
    app = MTCPlotToolsApplication(doc)
    OUT = app.run()
except Exception as final_ex:
    OUT = {
        'status': 'Fatal Error',
        'mode': None,
        'printer': None,
        'print_setting': None,
        'combine_separate': None,
        'auto_rename': False,
        'do_print': False,
        'output_folder': None,
        'selected_view_or_sheet_count': 0,
        'excluded_category_count': 0,
        'printed_file_count': 0,
        'renamed_file_count': 0,
        'warnings': [],
        'errors': [traceback.format_exc()],
    }

try:
    if as_bool(RUN_SCRIPT, True):
        ui_report = MTCWinFormsUI(None, [], [], [], [], [])
        ui_report.show_report_dialog(OUT)
except Exception as ex:
    if isinstance(OUT, dict) and 'errors' in OUT:
        OUT['errors'].append("Popup Error: " + str(ex))
