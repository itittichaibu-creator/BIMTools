# -*- coding: utf-8 -*-
"""
MTC Family Extractor for Revit 2025 / Dynamo CPython3
Version: v14.0 REFACTORED OFFICIAL RELEASE
Company label: METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD

Purpose
-------
Extract Revit Family data from the active project or external .rfa files and export
an Excel/CSV report. This version is converted for Revit 2025 Dynamo CPython3 and
keeps the original tool identity/name as "MTC Family Extractor".

Supported workflows
-------------------
Mode 1: Active Project  - Select by Family
Mode 2: Active Project  - Select by Category
Mode 3: External Files  - Batch process folder containing .rfa files
Mode 4: External Files  - Select multiple .rfa files

User interface workflow
-----------------------
1. Main UI: select extraction mode, output type, image option, include 2D option, and safe limit.
2. Selection UI: select Family / Category, or browse folder/files for external .rfa modes.
3. Save dialog: choose where to save the Excel/CSV report.
4. Extract and export.

Dynamo inputs
-------------
IN[0] = run switch, optional. Default = True.
IN[1] = use UI switch, optional. Default = True.

The release is UI-first. All extraction options are selected in the UI.
IN[0] and IN[1] exist only as run/disable switches. You may keep them connected
to Boolean True nodes, or leave them unset if your Dynamo setup allows that.

Important CPython3 design decision
----------------------------------
This UI intentionally avoids Python event handlers such as Button.Click += ...
because Dynamo CPython3 / Python.NET can throw RuntimeTypeBuilder errors when
creating .NET delegates. The UI therefore uses DialogResult-based sequential forms.

Safe limit behavior
-------------------
Blank / 0 / None in the UI limit box means 30 families/files for safe testing.
Type "all" or "*" to intentionally process every matching family/file.

Output
------
OUT = {
    "status": "Done" / "Skipped" / "Cancelled by User" / "Startup Error",
    "count": int,
    "xlsx_path": string or None,
    "csv_path": string or None,
    "data": list[dict],
    "errors": list[str],
    "notes": list[str]
}

Version history summary
-----------------------
v10   Final core without UI.
v12.1 Safe no-event UI passed all mode tests.
v13.2 Sequential save workflow and fixed form size.
v14.0 Official refactor: clearer naming, sections, comments, and cleaned release notes.
"""

import clr
import os
import re
import time
import traceback
import csv

import System
from System.Collections.Generic import List

clr.AddReference("RevitAPI")
from Autodesk.Revit.DB import *

clr.AddReference("RevitServices")
from RevitServices.Persistence import DocumentManager




# ============================================================================
# 1. Configuration
# ============================================================================
# [USER CONFIG] Temporary export behavior is maintained in this class.
class MTCFamilyExtractorConfig(object):
    """Global constants for file output and temporary image export."""
    # [PATH] Uses Windows TEMP by default; change only when machine policy requires it.
    TEMP_DIR = os.path.join(os.environ.get("TEMP", r"C:\Temp"), "RevitFamilyCombinedExports_CPython3")




# ============================================================================
# 2. Core Engine: Revit API extraction and report export
# ============================================================================
class MTCFamilyExtractorEngine(object):
    """Revit API engine used by the UI.

    Responsibilities:
    - collect families from active project or external .rfa files;
    - read FamilyManager types and parameters;
    - create temporary clean 3D views and export PNG images;
    - write CSV/XLSX reports using CPython-friendly libraries.
    """
    def __init__(self, app, current_doc):
        self.app = app
        self.current_doc = current_doc
        self.errors = []
        self.notes = []

        if not os.path.exists(MTCFamilyExtractorConfig.TEMP_DIR):
            os.makedirs(MTCFamilyExtractorConfig.TEMP_DIR)

    def log_error(self, message):
        self.errors.append(str(message))

    def get_id_int(self, element_id):
        """Revit 2024+ may expose ElementId.Value; older versions use IntegerValue."""
        if element_id is None:
            return None
        try:
            return int(element_id.Value)
        except Exception:
            try:
                return int(element_id.IntegerValue)
            except Exception:
                return None

    def natural_sort_key(self, value):
        return [int(text) if text.isdigit() else text.lower() for text in re.split(r"(\d+)", str(value))]

    def is_2d_category(self, cat_name):
        if not cat_name:
            return False
        lower_name = cat_name.lower()
        return any(x in lower_name for x in [
            "profile", "detail", "annotation", "title block", "tag", "symbol"
        ])

    def get_active_project_path(self):
        try:
            path = self.current_doc.PathName
            if path:
                return path
        except Exception:
            pass
        try:
            title = self.current_doc.Title
            if title:
                return title
        except Exception:
            pass
        return "Active Project"

    def get_family_category_name(self, fam_doc):
        try:
            if fam_doc.IsFamilyDocument:
                owner_fam = fam_doc.OwnerFamily
                if owner_fam and owner_fam.FamilyCategory:
                    return owner_fam.FamilyCategory.Name
        except Exception:
            pass
        return "Unknown Category"

    def get_family_parameters(self, fam_manager):
        """Return FamilyManager parameters as a Python list."""
        try:
            return list(fam_manager.GetParameters())
        except Exception:
            try:
                return list(fam_manager.Parameters)
            except Exception:
                return []

    def get_family_types(self, fam_manager):
        """Return FamilyManager types as a Python list."""
        try:
            return list(fam_manager.Types)
        except Exception:
            return []

    def get_param_value(self, fam_type, param):
        if fam_type is None or param is None:
            return ""

        try:
            if not fam_type.HasValue(param):
                return ""
        except Exception:
            # Some parameter/value combinations may not support HasValue cleanly.
            pass

        try:
            val_string = fam_type.AsValueString(param)
            if val_string:
                return str(val_string)
        except Exception:
            pass

        try:
            storage_type = param.StorageType
            if storage_type == StorageType.Double:
                return fam_type.AsDouble(param)
            if storage_type == StorageType.Integer:
                return fam_type.AsInteger(param)
            if storage_type == StorageType.String:
                value = fam_type.AsString(param)
                return "" if value is None else str(value)
            if storage_type == StorageType.ElementId:
                return self.get_id_int(fam_type.AsElementId(param))
        except Exception as ex:
            return "<VALUE ERROR: {}>".format(str(ex))

        return ""

    def get_param_kind(self, param):
        try:
            if param.IsShared:
                return "Shared"
        except Exception:
            pass

        try:
            param_id_int = self.get_id_int(param.Id)
            if param_id_int is not None and param_id_int < 0:
                return "BuiltIn"
        except Exception:
            pass

        return "Family"

    def extract_3d_image(self, fam_doc, base_name):
        """Create a temporary 3D view and export PNG. Returns image path or None."""
        t = Transaction(fam_doc, "Create Clean 3D View for CPython3 Export")

        try:
            t.Start()

            view_family_types = list(FilteredElementCollector(fam_doc).OfClass(ViewFamilyType).ToElements())
            vft_id = None
            for vft in view_family_types:
                try:
                    if vft.ViewFamily == ViewFamily.ThreeDimensional:
                        vft_id = vft.Id
                        break
                except Exception:
                    pass

            if not vft_id:
                t.RollBack()
                self.log_error("{}: No 3D ViewFamilyType found".format(base_name))
                return None

            view3d = View3D.CreateIsometric(fam_doc, vft_id)
            view3d.Name = "Clean_Export_CPython3_" + str(time.time()).replace(".", "")
            fam_doc.Regenerate()

            try:
                view3d.DetailLevel = ViewDetailLevel.Fine
            except Exception:
                pass
            try:
                view3d.DisplayStyle = DisplayStyle.Shaded
            except Exception:
                pass
            try:
                view3d.Scale = 5
            except Exception:
                pass
            try:
                view3d.AreAnnotationCategoriesHidden = True
            except Exception:
                pass
            try:
                view3d.AreAnalyticalModelCategoriesHidden = True
            except Exception:
                pass
            try:
                view3d.AreImportCategoriesHidden = True
            except Exception:
                pass
            try:
                view3d.CropBoxActive = False
            except Exception:
                pass
            try:
                view3d.IsSectionBoxActive = False
            except Exception:
                pass

            category_names_to_hide = [
                "OST_Lines", "OST_ReferenceLines", "OST_ReferencePlanes", "OST_CLines",
                "OST_Levels", "OST_ConnectorElem", "OST_ModelText", "OST_GenericAnnotation",
                "OST_TextNotes", "OST_Dimensions"
            ]
            for cat_name in category_names_to_hide:
                b_cat = getattr(BuiltInCategory, cat_name, None)
                if b_cat is None:
                    continue
                try:
                    cat = Category.GetCategory(fam_doc, b_cat)
                    if cat:
                        view3d.SetCategoryHidden(cat.Id, True)
                except Exception:
                    pass

            try:
                eye = XYZ(1, -1, 1)
                up = XYZ(0, 0, 1)
                forward = XYZ(-1, 1, -1)
                view3d.SetOrientation(ViewOrientation3D(eye, up, forward))
            except Exception:
                pass

            fam_doc.Regenerate()
            t.Commit()

        except Exception as ex:
            try:
                if t.HasStarted() and not t.HasEnded():
                    t.RollBack()
            except Exception:
                pass
            self.log_error("{}: 3D view creation failed - {}".format(base_name, str(ex)))
            return None

        try:
            unique_id = str(time.time()).replace(".", "")
            prefix_search = "img_" + unique_id
            img_prefix = os.path.join(MTCFamilyExtractorConfig.TEMP_DIR, prefix_search)

            options = ImageExportOptions()
            options.ExportRange = ExportRange.SetOfViews

            view_list = List[ElementId]()
            view_list.Add(view3d.Id)
            options.SetViewsAndSheets(view_list)

            options.FilePath = img_prefix
            options.FitDirection = FitDirectionType.Horizontal
            options.HLRandWFViewsFileType = ImageFileType.PNG
            options.ShadowViewsFileType = ImageFileType.PNG
            options.ImageResolution = ImageResolution.DPI_150
            options.PixelSize = 512

            fam_doc.ExportImage(options)

            for filename in os.listdir(MTCFamilyExtractorConfig.TEMP_DIR):
                if filename.startswith(prefix_search):
                    return os.path.join(MTCFamilyExtractorConfig.TEMP_DIR, filename)

            self.log_error("{}: ExportImage produced no file".format(base_name))
            return None

        except Exception as ex:
            self.log_error("{}: Image export failed - {}".format(base_name, str(ex)))
            return None

    def extract_data_from_family_doc(self, fam_doc, fam_name, cat_name, source_path, extract_3d=True, all_types=True):
        result = {
            "Family Name": fam_name,
            "Category": cat_name,
            "Source Path": source_path,
            "Image Path": None,
            "Types": [],
            "Param Names": []
        }

        if extract_3d:
            result["Image Path"] = self.extract_3d_image(fam_doc, fam_name)

        fam_manager = fam_doc.FamilyManager
        family_types = self.get_family_types(fam_manager)
        params = self.get_family_parameters(fam_manager)

        if not family_types:
            try:
                current_type = fam_manager.CurrentType
                family_types = [current_type] if current_type else []
            except Exception:
                family_types = []

        if not all_types and family_types:
            try:
                current_type = fam_manager.CurrentType
                family_types = [current_type] if current_type else [family_types[0]]
            except Exception:
                family_types = [family_types[0]]

        all_param_names = []
        for fam_type in family_types:
            try:
                type_name = fam_type.Name if fam_type else "Default"
            except Exception:
                type_name = "Default"

            type_data = {"Type Name": type_name}

            for param in params:
                try:
                    base_param_name = param.Definition.Name
                    param_kind = self.get_param_kind(param)
                    formatted_name = "{} [{}]".format(base_param_name, param_kind)
                    type_data[formatted_name] = self.get_param_value(fam_type, param)

                    if formatted_name not in all_param_names:
                        all_param_names.append(formatted_name)
                except Exception as ex:
                    self.log_error("{} / {}: Parameter read error - {}".format(fam_name, type_name, str(ex)))

            result["Types"].append(type_data)

        result["Param Names"] = sorted(all_param_names, key=lambda x: (x.split(" [")[-1], x))
        return result

    def collect_editable_families(self):
        families = list(FilteredElementCollector(self.current_doc).OfClass(Family).ToElements())
        editable = []

        for fam in families:
            try:
                if not fam.IsEditable:
                    continue

                cat = fam.FamilyCategory
                cat_name = cat.Name if cat else "Unknown Category"

                if self.is_2d_category(cat_name):
                    continue

                display_name = "[{}] {}".format(cat_name, fam.Name)
                editable.append({
                    "display_name": display_name,
                    "family_name": fam.Name,
                    "category": cat_name,
                    "family": fam
                })
            except Exception as ex:
                self.log_error("Family collect error: {}".format(str(ex)))

        editable.sort(key=lambda x: self.natural_sort_key(x["display_name"]))
        return editable

    def normalize_selected_names(self, selected_family_names):
        """
        Dynamo String node often sends the visible text "None" as a real string,
        not Python None. Treat common empty markers as no selection.
        """
        if selected_family_names is None:
            return []

        if isinstance(selected_family_names, str):
            raw = selected_family_names.strip()
            if raw.lower() in ["", "none", "null", "nil", "all", "*"]:
                return []
            # Allow comma-separated names from one String node.
            if "," in raw:
                selected_family_names = [x.strip() for x in raw.split(",")]
            else:
                selected_family_names = [raw]

        try:
            normalized = []
            for x in list(selected_family_names):
                text = str(x).strip()
                if not text or text.lower() in ["none", "null", "nil", "all", "*"]:
                    continue
                normalized.append(text)
            return normalized
        except Exception:
            return []

    def normalize_selected_categories(self, selected_categories):
        """Same idea as normalize_selected_names, but for Category.Name values."""
        return self.normalize_selected_names(selected_categories)

    def resolve_mode(self, mode_input):
        """Return mode number: 1 family, 2 category, 3 external folder, 4 external files."""
        if mode_input is None:
            return 1
        try:
            if isinstance(mode_input, bool):
                return 1
            text = str(mode_input).strip().lower()
            if text in ["2", "category", "categories", "cat", "by category", "mode 2"]:
                return 2
            if text in ["3", "folder", "batch folder", "external folder", "rfa folder", "mode 3"]:
                return 3
            if text in ["4", "file", "files", "external files", "rfa files", "multiple files", "mode 4"]:
                return 4
            return 1
        except Exception:
            return 1

    def mode_label(self, mode):
        if mode == 2:
            return "Active Project: Select by Category"
        if mode == 3:
            return "External Files: Batch Folder .rfa"
        if mode == 4:
            return "External Files: Explicit .rfa Files"
        return "Active Project: Select by Family"


    def safe_filename_part(self, value):
        text = str(value) if value is not None else "RevitExport"
        text = re.sub(r'[\\/*?:\[\]<>|\"]+', '_', text)
        text = text.strip().strip('.')
        return text[:80] if text else "RevitExport"

    def normalize_output_folder(self, output_folder):
        """
        Normalize Dynamo input for output folder.
        In Dynamo a String node containing 'Temp folder' is still literal text,
        so treat common placeholder labels as default TEMP folder.
        """
        placeholders = set(["", "none", "null", "default", "temp", "temp folder", "temporary folder", "<temp>"])

        if output_folder is None:
            return MTCFamilyExtractorConfig.TEMP_DIR

        try:
            text = str(output_folder).strip().strip('"').strip("'")
        except Exception:
            return MTCFamilyExtractorConfig.TEMP_DIR

        if text.lower() in placeholders:
            return MTCFamilyExtractorConfig.TEMP_DIR

        # Expand environment variables, e.g. %USERPROFILE%\Desktop
        try:
            text = os.path.expandvars(text)
        except Exception:
            pass

        return text if text else MTCFamilyExtractorConfig.TEMP_DIR

    def export_data_to_csv(self, all_data, output_folder=None):
        """
        Export a flattened unified table to CSV.
        This avoids Excel COM first, so CPython3 compatibility is easier to verify.
        """
        if not all_data:
            return None

        raw_output = output_folder
        output_folder = self.normalize_output_folder(output_folder)
        explicit_csv_path = None
        try:
            lower_out = str(output_folder).lower()
            if lower_out.endswith(".csv"):
                explicit_csv_path = output_folder
            elif lower_out.endswith(".xlsx"):
                explicit_csv_path = os.path.splitext(output_folder)[0] + ".csv"
        except Exception:
            explicit_csv_path = None

        if explicit_csv_path:
            parent = os.path.dirname(explicit_csv_path)
            if parent and not os.path.exists(parent):
                os.makedirs(parent)
        else:
            if not os.path.exists(output_folder):
                os.makedirs(output_folder)

        all_param_names = []
        for data in all_data:
            for pname in data.get("Param Names", []):
                if pname not in all_param_names:
                    all_param_names.append(pname)

        all_param_names.sort(key=lambda x: (x.split(" [")[-1], x))

        base_title = self.get_active_project_path()
        base_title = os.path.basename(base_title) if base_title else "ActiveProject"
        base_title = os.path.splitext(base_title)[0]
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = "{}_FamilyParameters_{}.csv".format(self.safe_filename_part(base_title), timestamp)
        csv_path = explicit_csv_path if explicit_csv_path else os.path.join(output_folder, filename)

        headers = ["Family Name", "Category", "Source Path", "Type Name", "Image Path"] + all_param_names

        # utf-8-sig makes Thai/Unicode open more cleanly in Microsoft Excel.
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for data in all_data:
                types = data.get("Types", []) or []
                for type_data in types:
                    row = [
                        data.get("Family Name", ""),
                        data.get("Category", ""),
                        data.get("Source Path", ""),
                        type_data.get("Type Name", ""),
                        data.get("Image Path", "") or ""
                    ]
                    for pname in all_param_names:
                        value = type_data.get(pname, "")
                        if value is None:
                            value = ""
                        row.append(str(value))
                    writer.writerow(row)

        self.notes.append("CSV exported: {}".format(csv_path))
        self.notes.append("CSV parameter columns: {}".format(len(all_param_names)))
        return csv_path

    def export_data_to_xlsx(self, all_data, output_folder=None):
        """
        Export an original-like combined XLSX using openpyxl.

        v0.6 layout changes:
        - Active-project combined block style, closer to the original script.
        - Each family gets its own header row.
        - Columns are ordered: Family Name, Type Name, 3D Image, Category, Source Path, Parameters...
        - The 3D Image cell is merged across all type rows for that family.
        - Row height is calculated so the merged image area is about 160 pt high.
        - 3D Image column width is widened and the image is fitted to the merged area.
        - Image Path is moved to a diagnostic sheet, not shown in the main table.
        """
        if not all_data:
            return None

        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
            from openpyxl.utils import get_column_letter
            try:
                from openpyxl.drawing.image import Image as XLImage
                can_embed_images = True
                image_import_error = None
            except Exception as img_import_ex:
                XLImage = None
                can_embed_images = False
                image_import_error = img_import_ex
        except Exception as import_ex:
            raise Exception(
                "openpyxl is not available in this Dynamo CPython3 environment: {}. "
                "Use export_mode='csv' or install openpyxl into Dynamo CPython3.".format(str(import_ex))
            )

        output_folder = self.normalize_output_folder(output_folder)
        explicit_xlsx_path = None
        try:
            lower_out = str(output_folder).lower()
            if lower_out.endswith(".xlsx"):
                explicit_xlsx_path = output_folder
            elif lower_out.endswith(".csv"):
                explicit_xlsx_path = os.path.splitext(output_folder)[0] + ".xlsx"
        except Exception:
            explicit_xlsx_path = None

        if explicit_xlsx_path:
            parent = os.path.dirname(explicit_xlsx_path)
            if parent and not os.path.exists(parent):
                os.makedirs(parent)
        else:
            if not os.path.exists(output_folder):
                os.makedirs(output_folder)

        base_title = self.get_active_project_path()
        base_title = os.path.basename(base_title) if base_title else "ActiveProject"
        base_title = os.path.splitext(base_title)[0]
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = "{}_FamilyParameters_OriginalLayout_{}.xlsx".format(self.safe_filename_part(base_title), timestamp)
        xlsx_path = explicit_xlsx_path if explicit_xlsx_path else os.path.join(output_folder, filename)

        wb = Workbook()
        ws = wb.active
        ws.title = "Combined Extractor"

        # Diagnostic sheet keeps image paths without making the main report ugly.
        ws_img = wb.create_sheet("Image Paths")
        ws_img.append(["Family Name", "Category", "Image Path"])

        # Colors follow the original IronPython/Excel script intent.
        fill_builtin = PatternFill("solid", fgColor="333399")
        fill_family = PatternFill("solid", fgColor="228B22")
        fill_shared = PatternFill("solid", fgColor="FF8C00")
        fill_default = PatternFill("solid", fgColor="464646")
        fill_missing = PatternFill("solid", fgColor="969696")
        fill_separator = PatternFill("solid", fgColor="F2F2F2")
        font_header = Font(bold=True, color="FFFFFF")
        align_center = Alignment(horizontal="center", vertical="center", wrap_text=True)
        align_cell = Alignment(vertical="top", wrap_text=True)
        thin = Side(style="thin", color="808080")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)

        def style_header_cell(cell, text):
            cell.value = text
            cell.font = font_header
            cell.alignment = align_center
            cell.border = border
            if "[BuiltIn]" in text:
                cell.fill = fill_builtin
            elif "[Family]" in text:
                cell.fill = fill_family
            elif "[Shared]" in text:
                cell.fill = fill_shared
            else:
                cell.fill = fill_default

        def style_body_cell(cell, is_missing=False):
            cell.alignment = align_cell
            cell.border = border
            if is_missing:
                cell.fill = fill_missing

        row_idx = 1
        embedded_count = 0
        image_errors = []
        max_used_col = 1

        # Fixed original-like columns.
        fixed_headers = ["Family Name", "Type Name", "3D Image", "Category", "Source Path"]

        for data in all_data:
            types = data.get("Types", []) or []
            if not types:
                types = [{"Type Name": "Default"}]

            # Original script uses each family's own parameter list for each block.
            param_names = list(data.get("Param Names", []) or [])
            param_names.sort(key=lambda x: (x.split(" [")[-1], x))
            headers = fixed_headers + param_names
            max_used_col = max(max_used_col, len(headers))

            # Header row for this family block.
            for col_idx, header in enumerate(headers, start=1):
                style_header_cell(ws.cell(row=row_idx, column=col_idx), header)
            header_row = row_idx
            row_idx += 1

            family_start_row = row_idx
            family_row_count = len(types)
            family_end_row = family_start_row + family_row_count - 1
            image_path = data.get("Image Path", "") or ""
            ws_img.append([data.get("Family Name", ""), data.get("Category", ""), image_path])

            # Match original idea: one 150x150-ish image area per family.
            min_total_height = 160.0
            row_height = max(22.0, min_total_height / max(1, family_row_count))

            for type_data in types:
                ws.row_dimensions[row_idx].height = row_height
                row_values = [
                    data.get("Family Name", ""),
                    type_data.get("Type Name", ""),
                    "",  # image goes here
                    data.get("Category", ""),
                    data.get("Source Path", "")
                ]

                for pname in param_names:
                    value = type_data.get(pname, "")
                    if value is None:
                        value = ""
                    row_values.append(str(value))

                for col_idx, value in enumerate(row_values, start=1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    is_missing = False
                    if col_idx > len(fixed_headers):
                        pname = param_names[col_idx - len(fixed_headers) - 1]
                        is_missing = pname not in type_data
                    style_body_cell(cell, is_missing=is_missing)

                row_idx += 1

            # Merge only the image cell vertically, like the old Excel COM layout.
            if family_row_count > 1:
                try:
                    ws.merge_cells(start_row=family_start_row, start_column=3, end_row=family_end_row, end_column=3)
                except Exception:
                    pass
            ws.cell(row=family_start_row, column=3).alignment = align_center

            # Embed image into merged 3D Image cell.
            if image_path and os.path.exists(image_path):
                if can_embed_images and XLImage is not None:
                    try:
                        img = XLImage(image_path)
                        max_w = 150
                        max_h = 150
                        try:
                            ratio = min(float(max_w) / float(img.width), float(max_h) / float(img.height))
                            if ratio < 1.0:
                                img.width = int(img.width * ratio)
                                img.height = int(img.height * ratio)
                            else:
                                img.width = int(img.width)
                                img.height = int(img.height)
                        except Exception:
                            img.width = max_w
                            img.height = max_h
                        ws.add_image(img, "C{}".format(family_start_row))
                        embedded_count += 1
                    except Exception as img_ex:
                        image_errors.append("{}: image embed failed - {}".format(data.get("Family Name", "Unknown"), str(img_ex)))
                        ws.cell(row=family_start_row, column=3, value="Image embed failed")
                else:
                    ws.cell(row=family_start_row, column=3, value="Image support unavailable")
                    if image_import_error:
                        image_errors.append("openpyxl image import failed: {}".format(str(image_import_error)))
            else:
                ws.cell(row=family_start_row, column=3, value="No Image")

            # Border the whole block and add one blank separator row.
            for r in range(header_row, family_end_row + 1):
                for c in range(1, len(headers) + 1):
                    ws.cell(row=r, column=c).border = border

            # Optional blank separator row with light fill, closer to the old block layout.
            for c in range(1, len(headers) + 1):
                sep_cell = ws.cell(row=row_idx, column=c, value="")
                sep_cell.fill = fill_separator
            ws.row_dimensions[row_idx].height = 8
            row_idx += 1

        # Column widths close to original Excel COM output.
        fixed_widths = {
            1: 28,  # Family Name
            2: 28,  # Type Name
            3: 35,  # 3D Image
            4: 22,  # Category
            5: 50   # Source Path
        }
        for col_idx in range(1, max_used_col + 1):
            letter = get_column_letter(col_idx)
            if col_idx in fixed_widths:
                ws.column_dimensions[letter].width = fixed_widths[col_idx]
            else:
                # Wider parameter columns than v0.5, but capped to keep the file readable.
                max_len = 14
                try:
                    for r in range(1, min(row_idx, 80)):
                        v = ws.cell(row=r, column=col_idx).value
                        if v is not None:
                            max_len = max(max_len, len(str(v)))
                except Exception:
                    pass
                ws.column_dimensions[letter].width = max(14, min(34, max_len + 2))

        # Make diagnostic sheet readable.
        for col_idx, width in [(1, 35), (2, 25), (3, 120)]:
            ws_img.column_dimensions[get_column_letter(col_idx)].width = width
        for c in range(1, 4):
            style_header_cell(ws_img.cell(row=1, column=c), ws_img.cell(row=1, column=c).value)
        for row in ws_img.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = align_cell
                cell.border = border

        ws.freeze_panes = "A2"
        try:
            ws.auto_filter.ref = "A1:{}{}".format(get_column_letter(max_used_col), max(1, row_idx - 1))
        except Exception:
            pass

        wb.save(xlsx_path)
        self.notes.append("XLSX exported: {}".format(xlsx_path))
        self.notes.append("XLSX layout: original-like block layout with merged image cells")
        self.notes.append("XLSX embedded images: {}".format(embedded_count))
        if image_errors:
            for msg in image_errors[:10]:
                self.log_error(msg)
            if len(image_errors) > 10:
                self.log_error("Additional image embed errors: {}".format(len(image_errors) - 10))
        return xlsx_path

    def resolve_export_mode(self, export_mode):
        if export_mode is None:
            return "xlsx"
        if isinstance(export_mode, bool):
            return "xlsx" if export_mode else "none"
        text = str(export_mode).strip().lower()
        if text in ["", "none", "null", "false", "no", "0", "off"]:
            return "none"
        if text in ["csv"]:
            return "csv"
        if text in ["both", "all", "xlsx+csv", "csv+xlsx"]:
            return "both"
        return "xlsx"

    def extract_active_project_families(self, selected_family_names=None, extract_3d=False, max_families=10):
        selected_names = self.normalize_selected_names(selected_family_names)
        selected_name_set = set(selected_names)

        editable = self.collect_editable_families()
        self.notes.append("Editable non-2D families found before selection filter: {}".format(len(editable)))
        self.notes.append("Selected family filter: {}".format(selected_names if selected_names else "<ALL>"))

        if selected_name_set:
            before_filter_count = len(editable)
            editable = [
                item for item in editable
                if item["family_name"] in selected_name_set or item["display_name"] in selected_name_set
            ]
            self.notes.append("Families after selection filter: {} of {}".format(len(editable), before_filter_count))

        if max_families:
            try:
                max_families = int(max_families)
                if max_families > 0:
                    editable = editable[:max_families]
            except Exception:
                pass

        active_path = self.get_active_project_path()
        all_data = []

        for item in editable:
            fam = item["family"]
            fam_name = item["family_name"]
            fam_doc = None

            try:
                fam_doc = self.current_doc.EditFamily(fam)
                if fam_doc and fam_doc.IsFamilyDocument:
                    cat_name = self.get_family_category_name(fam_doc)
                    data = self.extract_data_from_family_doc(
                        fam_doc=fam_doc,
                        fam_name=fam_name,
                        cat_name=cat_name,
                        source_path=active_path,
                        extract_3d=extract_3d,
                        all_types=True
                    )
                    all_data.append(data)
            except Exception as ex:
                self.log_error("{}: {}".format(fam_name, str(ex).split("\n")[0][:250]))
            finally:
                if fam_doc:
                    try:
                        fam_doc.Close(False)
                    except Exception as close_ex:
                        self.log_error("{}: Could not close family doc - {}".format(fam_name, str(close_ex)))

        all_data.sort(key=lambda x: self.natural_sort_key(x.get("Family Name", "")))
        for d in all_data:
            try:
                d["Types"].sort(key=lambda t: self.natural_sort_key(t.get("Type Name", "")))
            except Exception:
                pass

        return all_data

    def extract_active_project_categories(self, selected_categories=None, extract_3d=False, max_families=10):
        selected_categories = self.normalize_selected_categories(selected_categories)
        selected_category_set = set(selected_categories)

        editable = self.collect_editable_families()
        self.notes.append("Editable non-2D families found before category filter: {}".format(len(editable)))
        self.notes.append("Selected category filter: {}".format(selected_categories if selected_categories else "<ALL>"))

        if selected_category_set:
            before_filter_count = len(editable)
            editable = [
                item for item in editable
                if item.get("category", "") in selected_category_set
            ]
            self.notes.append("Families after category filter: {} of {}".format(len(editable), before_filter_count))

        if max_families:
            try:
                max_families = int(max_families)
                if max_families > 0:
                    editable = editable[:max_families]
            except Exception:
                pass

        active_path = self.get_active_project_path()
        all_data = []

        for item in editable:
            fam = item["family"]
            fam_name = item["family_name"]
            fam_doc = None

            try:
                fam_doc = self.current_doc.EditFamily(fam)
                if fam_doc and fam_doc.IsFamilyDocument:
                    cat_name = self.extractor_get_category_for_item(fam_doc, item)
                    data = self.extract_data_from_family_doc(
                        fam_doc=fam_doc,
                        fam_name=fam_name,
                        cat_name=cat_name,
                        source_path=active_path,
                        extract_3d=extract_3d,
                        all_types=True
                    )
                    all_data.append(data)
            except Exception as ex:
                self.log_error("{}: {}".format(fam_name, str(ex).split("\n")[0][:250]))
            finally:
                if fam_doc:
                    try:
                        fam_doc.Close(False)
                    except Exception as close_ex:
                        self.log_error("{}: Could not close family doc - {}".format(fam_name, str(close_ex)))

        all_data.sort(key=lambda x: self.natural_sort_key(x.get("Category", "") + " / " + x.get("Family Name", "")))
        for d in all_data:
            try:
                d["Types"].sort(key=lambda t: self.natural_sort_key(t.get("Type Name", "")))
            except Exception:
                pass

        return all_data

    def normalize_external_files(self, external_files):
        """Normalize Dynamo list/string into existing .rfa file paths."""
        if external_files is None:
            return []

        raw_items = []
        if isinstance(external_files, str):
            text = external_files.strip().strip('"').strip("'")
            if text.lower() in ["", "none", "null", "all", "*"]:
                return []
            # Allow semicolon/newline/comma separated paths from one String node.
            if "\n" in text:
                raw_items = [x.strip() for x in text.splitlines()]
            elif ";" in text:
                raw_items = [x.strip() for x in text.split(";")]
            elif "," in text:
                raw_items = [x.strip() for x in text.split(",")]
            else:
                raw_items = [text]
        else:
            try:
                raw_items = list(external_files)
            except Exception:
                raw_items = [external_files]

        result = []
        for item in raw_items:
            try:
                path = str(item).strip().strip('"').strip("'")
                if not path or path.lower() in ["none", "null"]:
                    continue
                path = os.path.expandvars(path)
                if path.lower().endswith(".rfa") and os.path.exists(path):
                    result.append(path)
                elif path.lower().endswith(".rfa"):
                    self.log_error("External file does not exist: {}".format(path))
            except Exception as ex:
                self.log_error("External file input parse error: {}".format(str(ex)))

        # De-duplicate while preserving order.
        seen = set()
        deduped = []
        for p in result:
            key = p.lower()
            if key not in seen:
                seen.add(key)
                deduped.append(p)
        return deduped

    def collect_rfa_files_from_folder(self, external_folder):
        """Recursively collect .rfa files from a folder path."""
        if external_folder is None:
            self.log_error("Mode 3 requires IN[8] external_folder.")
            return []

        try:
            folder = str(external_folder).strip().strip('"').strip("'")
            folder = os.path.expandvars(folder)
        except Exception:
            self.log_error("Mode 3 external_folder input is invalid.")
            return []

        if not folder or folder.lower() in ["none", "null", "temp folder"]:
            self.log_error("Mode 3 requires a real folder path in IN[8].")
            return []

        if not os.path.isdir(folder):
            self.log_error("External folder does not exist or is not a folder: {}".format(folder))
            return []

        rfa_files = []
        for root, dirs, files in os.walk(folder):
            for filename in files:
                if filename.lower().endswith(".rfa"):
                    rfa_files.append(os.path.join(root, filename))

        rfa_files.sort(key=self.natural_sort_key)
        self.notes.append("External folder scanned: {}".format(folder))
        self.notes.append("External .rfa files found before safe limit: {}".format(len(rfa_files)))
        return rfa_files

    def extract_external_rfa_files(self, rfa_files, extract_3d=False, max_families=30, include_2d=False):
        """Open external .rfa family documents and extract current type only, like the original Mode 3/4 behavior."""
        rfa_files = list(rfa_files or [])
        if max_families:
            try:
                max_n = int(max_families)
                if max_n > 0:
                    rfa_files = rfa_files[:max_n]
            except Exception:
                pass

        self.notes.append("External .rfa files selected for processing: {}".format(len(rfa_files)))
        self.notes.append("External include 2D families: {}".format(bool(include_2d)))

        all_data = []
        for rfa_path in rfa_files:
            fam_doc = None
            base_name = os.path.splitext(os.path.basename(rfa_path))[0]
            try:
                fam_doc = self.app.OpenDocumentFile(rfa_path)
                if not fam_doc or not fam_doc.IsFamilyDocument:
                    self.log_error("{}: Not a valid family document".format(base_name))
                    continue

                cat_name = self.get_family_category_name(fam_doc)
                if (not include_2d) and self.is_2d_category(cat_name):
                    self.notes.append("Skipped 2D family: {} [{}]".format(base_name, cat_name))
                    continue

                data = self.extract_data_from_family_doc(
                    fam_doc=fam_doc,
                    fam_name=base_name,
                    cat_name=cat_name,
                    source_path=os.path.dirname(rfa_path),
                    extract_3d=extract_3d,
                    all_types=False
                )
                all_data.append(data)
            except Exception as ex:
                self.log_error("{}: {}".format(base_name, str(ex).splitlines()[0][:250]))
            finally:
                if fam_doc:
                    try:
                        fam_doc.Close(False)
                    except Exception as close_ex:
                        self.log_error("{}: Could not close external family doc - {}".format(base_name, str(close_ex)))

        all_data.sort(key=lambda x: self.natural_sort_key(x.get("Family Name", "")))
        for d in all_data:
            try:
                d["Types"].sort(key=lambda t: self.natural_sort_key(t.get("Type Name", "")))
            except Exception:
                pass
        return all_data


    def extractor_get_category_for_item(self, fam_doc, item):
        """Prefer the category seen in the project; fall back to the family document owner category."""
        try:
            cat_name = item.get("category", None)
            if cat_name:
                return cat_name
        except Exception:
            pass
        return self.get_family_category_name(fam_doc)



# ============================================================
# Safe UI layer
# Avoid Python event handlers because Dynamo CPython3/Python.NET can fail
# with System.Reflection.Emit.RuntimeTypeBuilder when events/delegates are used.
# ============================================================
class MTCMTCUserCancelledException(Exception):
    pass


def resolve_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    try:
        return str(value).strip().lower() in ["true", "1", "yes", "y", "ui", "form", "dialog", "เปิด", "ใช่"]
    except Exception:
        return default


def resolve_max_families_for_testing(value, default_limit=30):
    """Safe test behavior:
    - Missing / None / empty / 'none' / 'null' / 0 => default_limit, not all.
    - Positive integer => that number.
    - 'all' / '*' => None, meaning no limit.
    """
    try:
        if value is None:
            return int(default_limit)
        if isinstance(value, bool):
            return int(default_limit)
        text = str(value).strip().lower()
        if text in ["", "none", "null", "default", "test", "safe", "0"]:
            return int(default_limit)
        if text in ["all", "*", "full", "ทั้งหมด"]:
            return None
        n = int(float(text))
        if n <= 0:
            return int(default_limit)
        return n
    except Exception:
        return int(default_limit)




# ============================================================================
# 4. Safe sequential WinForms UI
# ============================================================================
class MTCFamilyExtractorUI(object):
    """Original-like safe sequential WinForms UI for Dynamo CPython3.

    Important design choice:
    - No Python event binding like btn.Click += ... because Python.NET in Dynamo CPython3
      can throw RuntimeTypeBuilder errors.
    - The workflow is sequential, like the original script:
        Main options -> select family/category/folder/files -> choose Excel save location.
    """
    def __init__(self, extractor):
        self.extractor = extractor
        try:
            clr.AddReference("System.Windows.Forms")
            clr.AddReference("System.Drawing")
            from System.Windows.Forms import (
                Form, Label, Button, CheckBox, RadioButton, TextBox, CheckedListBox,
                FolderBrowserDialog, OpenFileDialog, SaveFileDialog, DialogResult, FormStartPosition,
                FormBorderStyle, MessageBox, MessageBoxButtons, MessageBoxIcon, Application
            )
            from System.Drawing import Font, FontStyle, Color

            self.Form = Form
            self.Label = Label
            self.Button = Button
            self.CheckBox = CheckBox
            self.RadioButton = RadioButton
            self.TextBox = TextBox
            self.CheckedListBox = CheckedListBox
            self.FolderBrowserDialog = FolderBrowserDialog
            self.OpenFileDialog = OpenFileDialog
            self.SaveFileDialog = SaveFileDialog
            self.DialogResult = DialogResult
            self.FormStartPosition = FormStartPosition
            self.FormBorderStyle = FormBorderStyle
            self.MessageBox = MessageBox
            self.MessageBoxButtons = MessageBoxButtons
            self.MessageBoxIcon = MessageBoxIcon
            self.Font = Font
            self.FontStyle = FontStyle
            self.Color = Color
            try:
                Application.EnableVisualStyles()
            except Exception:
                pass
        except Exception as ex:
            raise Exception("Could not load Windows Forms UI assemblies: {}".format(str(ex)))

    def show_message(self, msg, title="MTC Family Extractor"):
        self.MessageBox.Show(str(msg), str(title), self.MessageBoxButtons.OK, self.MessageBoxIcon.Information)

    def empty_marker(self, value):
        if value is None:
            return True
        try:
            return str(value).strip().lower() in ["", "none", "null", "nil", "default", "temp folder"]
        except Exception:
            return True

    def apply_form_theme(self, form):
        try:
            form.BackColor = self.Color.FromArgb(255, 240, 240)
        except Exception:
            pass

    def style_button(self, btn):
        try:
            btn.BackColor = self.Color.FromArgb(255, 158, 158)
            btn.ForeColor = self.Color.White
            btn.FlatStyle = 0
            btn.Font = self.Font("Segoe UI", 9, self.FontStyle.Bold)
        except Exception:
            pass

    def main_dialog(self):
        form = self.Form()
        form.Text = "MTC Family Extractor"
        form.Width = 560
        form.Height = 535
        form.StartPosition = self.FormStartPosition.CenterScreen
        form.TopMost = True
        form.FormBorderStyle = self.FormBorderStyle.FixedDialog
        form.MaximizeBox = False
        form.MinimizeBox = False
        self.apply_form_theme(form)

        y = 18
        title = self.Label(); title.Text = "MTC Family Extractor"; title.Left = 20; title.Top = y; title.Width = 510; title.Height = 30
        title.Font = self.Font("Segoe UI", 15, self.FontStyle.Bold); title.ForeColor = self.Color.FromArgb(70,70,70); form.Controls.Add(title); y += 42

        lbl_mode = self.Label(); lbl_mode.Text = "1. Please select the extraction mode:"; lbl_mode.Left = 20; lbl_mode.Top = y; lbl_mode.Width = 500; lbl_mode.Height = 22
        lbl_mode.Font = self.Font("Segoe UI", 10, self.FontStyle.Bold); form.Controls.Add(lbl_mode); y += 25
        rb1 = self.RadioButton(); rb1.Text = "1. Active Project: Select by Family"; rb1.Left = 40; rb1.Top = y; rb1.Width = 470; rb1.Checked = True; form.Controls.Add(rb1); y += 24
        rb2 = self.RadioButton(); rb2.Text = "2. Active Project: Select by Category"; rb2.Left = 40; rb2.Top = y; rb2.Width = 470; form.Controls.Add(rb2); y += 24
        rb3 = self.RadioButton(); rb3.Text = "3. External Files: Batch process Folder (.rfa)"; rb3.Left = 40; rb3.Top = y; rb3.Width = 470; form.Controls.Add(rb3); y += 24
        rb4 = self.RadioButton(); rb4.Text = "4. External Files: Select Multiple Files (.rfa)"; rb4.Left = 40; rb4.Top = y; rb4.Width = 470; form.Controls.Add(rb4); y += 36

        lbl_opt = self.Label(); lbl_opt.Text = "2. Select output types:"; lbl_opt.Left = 20; lbl_opt.Top = y; lbl_opt.Width = 500; lbl_opt.Height = 22
        lbl_opt.Font = self.Font("Segoe UI", 10, self.FontStyle.Bold); form.Controls.Add(lbl_opt); y += 28
        chk_3d = self.CheckBox(); chk_3d.Text = "Extract 3D Images"; chk_3d.Left = 40; chk_3d.Top = y; chk_3d.Width = 165; chk_3d.Checked = True; form.Controls.Add(chk_3d)
        chk_xlsx = self.CheckBox(); chk_xlsx.Text = "Export XLSX"; chk_xlsx.Left = 215; chk_xlsx.Top = y; chk_xlsx.Width = 115; chk_xlsx.Checked = True; form.Controls.Add(chk_xlsx)
        chk_csv = self.CheckBox(); chk_csv.Text = "Export CSV"; chk_csv.Left = 340; chk_csv.Top = y; chk_csv.Width = 110; chk_csv.Checked = False; form.Controls.Add(chk_csv); y += 32
        chk_2d = self.CheckBox(); chk_2d.Text = "Include 2D Families (Mode 3 & 4)"; chk_2d.Left = 40; chk_2d.Top = y; chk_2d.Width = 350; chk_2d.Checked = False; form.Controls.Add(chk_2d); y += 36

        lbl_max = self.Label(); lbl_max.Text = "Safe limit / Max families or files:"; lbl_max.Left = 20; lbl_max.Top = y + 4; lbl_max.Width = 230; form.Controls.Add(lbl_max)
        txt_max = self.TextBox(); txt_max.Left = 260; txt_max.Top = y; txt_max.Width = 70; txt_max.Text = "30"; form.Controls.Add(txt_max)
        lbl_note = self.Label(); lbl_note.Text = "Type all or * for full run"; lbl_note.Left = 345; lbl_note.Top = y + 4; lbl_note.Width = 180; lbl_note.ForeColor = self.Color.DimGray; form.Controls.Add(lbl_note); y += 45

        note = self.Label(); note.Text = "After selection, you will be asked where to save the Excel/CSV file."; note.Left = 20; note.Top = y; note.Width = 510; note.Height = 35
        note.ForeColor = self.Color.DimGray; form.Controls.Add(note); y += 48

        btn_ok = self.Button(); btn_ok.Text = "CONTINUE"; btn_ok.Left = 270; btn_ok.Top = y; btn_ok.Width = 120; btn_ok.Height = 38; btn_ok.DialogResult = self.DialogResult.OK; self.style_button(btn_ok); form.Controls.Add(btn_ok)
        btn_cancel = self.Button(); btn_cancel.Text = "CANCEL"; btn_cancel.Left = 405; btn_cancel.Top = y; btn_cancel.Width = 100; btn_cancel.Height = 38; btn_cancel.DialogResult = self.DialogResult.Cancel; form.Controls.Add(btn_cancel)
        form.AcceptButton = btn_ok
        form.CancelButton = btn_cancel

        foot = self.Label(); foot.Text = "© METRIC CONSULTING ENGINEERS AND ARCHITECTS CO.,LTD"; foot.Left = 20; foot.Top = y + 50; foot.Width = 510; foot.Height = 22
        foot.ForeColor = self.Color.FromArgb(255, 120, 120); foot.Font = self.Font("Segoe UI", 8, self.FontStyle.Bold); form.Controls.Add(foot)

        result = form.ShowDialog()
        if result != self.DialogResult.OK:
            return None

        mode = 1
        if rb2.Checked:
            mode = 2
        elif rb3.Checked:
            mode = 3
        elif rb4.Checked:
            mode = 4

        if chk_xlsx.Checked and chk_csv.Checked:
            export_mode = "both"
        elif chk_csv.Checked:
            export_mode = "csv"
        elif chk_xlsx.Checked:
            export_mode = "xlsx"
        else:
            export_mode = "none"

        return {
            "mode": mode,
            "extract_3d": bool(chk_3d.Checked),
            "max_families_raw": str(txt_max.Text).strip(),
            "export_mode_input": export_mode,
            "include_2d": bool(chk_2d.Checked)
        }

    def selection_dialog(self, items, title, header):
        items = list(items or [])
        items.sort(key=lambda x: self.extractor.natural_sort_key(x))

        form = self.Form()
        form.Text = title
        form.Width = 500
        form.Height = 570
        form.StartPosition = self.FormStartPosition.CenterScreen
        form.TopMost = True
        form.FormBorderStyle = self.FormBorderStyle.Sizable
        form.MinimizeBox = False
        self.apply_form_theme(form)

        lbl = self.Label(); lbl.Text = header; lbl.Left = 15; lbl.Top = 12; lbl.Width = 450; lbl.Height = 24; lbl.Font = self.Font("Segoe UI", 10, self.FontStyle.Bold); form.Controls.Add(lbl)
        note = self.Label(); note.Text = "Tick items to extract. Leave nothing selected to process ALL matching items."; note.Left = 15; note.Top = 38; note.Width = 450; note.Height = 20; note.ForeColor = self.Color.DimGray; form.Controls.Add(note)
        clb = self.CheckedListBox(); clb.Left = 15; clb.Top = 70; clb.Width = 450; clb.Height = 385; clb.CheckOnClick = True; form.Controls.Add(clb)
        for item in items:
            clb.Items.Add(item)

        btn_ok = self.Button(); btn_ok.Text = "EXTRACT"; btn_ok.Left = 245; btn_ok.Top = 475; btn_ok.Width = 100; btn_ok.Height = 36; btn_ok.DialogResult = self.DialogResult.OK; self.style_button(btn_ok); form.Controls.Add(btn_ok)
        btn_cancel = self.Button(); btn_cancel.Text = "CANCEL"; btn_cancel.Left = 360; btn_cancel.Top = 475; btn_cancel.Width = 100; btn_cancel.Height = 36; btn_cancel.DialogResult = self.DialogResult.Cancel; form.Controls.Add(btn_cancel)
        form.AcceptButton = btn_ok
        form.CancelButton = btn_cancel

        result = form.ShowDialog()
        if result != self.DialogResult.OK:
            return None

        selected = []
        for i in range(clb.Items.Count):
            if clb.GetItemChecked(i):
                selected.append(str(clb.Items.get_Item(i)))
        return selected

    def ask_folder(self, description):
        dlg = self.FolderBrowserDialog()
        dlg.Description = description
        if dlg.ShowDialog() == self.DialogResult.OK:
            return str(dlg.SelectedPath)
        return None

    def ask_files(self):
        dlg = self.OpenFileDialog()
        dlg.Title = "Select Revit Family files"
        dlg.Filter = "Revit Family Files (*.rfa)|*.rfa"
        dlg.Multiselect = True
        if dlg.ShowDialog() == self.DialogResult.OK:
            return [str(x) for x in dlg.FileNames]
        return None

    def ask_save_file(self, export_mode):
        if str(export_mode).lower() == "none":
            return None
        dlg = self.SaveFileDialog()
        dlg.Title = "Save Excel Report"
        if export_mode == "csv":
            dlg.Filter = "CSV File (*.csv)|*.csv"
            dlg.DefaultExt = "csv"
            dlg.FileName = "FamilyParameters.csv"
        else:
            # For XLSX or BOTH, choose the Excel file. CSV will be saved next to it when BOTH is selected.
            dlg.Filter = "Excel Workbook (*.xlsx)|*.xlsx"
            dlg.DefaultExt = "xlsx"
            dlg.FileName = "FamilyParameters.xlsx"
        if dlg.ShowDialog() == self.DialogResult.OK:
            return str(dlg.FileName)
        return None

    def show(self):
        main = self.main_dialog()
        if main is None:
            return None

        mode = main["mode"]
        selected_family_names = None
        selected_categories = None
        external_folder = None
        external_files = None

        if mode == 1:
            editable = self.extractor.collect_editable_families()
            options = [x["display_name"] for x in editable]
            selected = self.selection_dialog(options, "Select Family", "1. Select Families to Extract")
            if selected is None:
                return None
            selected_family_names = selected
        elif mode == 2:
            editable = self.extractor.collect_editable_families()
            cats = []
            seen = set()
            for item in editable:
                cat = item.get("category", "Unknown Category")
                if cat not in seen:
                    seen.add(cat)
                    cats.append(cat)
            selected = self.selection_dialog(cats, "Select Category", "1. Select Categories to Extract")
            if selected is None:
                return None
            selected_categories = selected
        elif mode == 3:
            external_folder = self.ask_folder("Select a folder containing Revit Family (.rfa) files")
            if self.empty_marker(external_folder):
                self.show_message("Mode 3 requires a folder path containing .rfa files.")
                return None
        elif mode == 4:
            external_files = self.ask_files()
            if external_files is None or self.empty_marker(external_files):
                self.show_message("Mode 4 requires one or more .rfa file paths.")
                return None

        save_path = self.ask_save_file(main["export_mode_input"])
        if main["export_mode_input"] != "none" and self.empty_marker(save_path):
            self.show_message("Please choose where to save the Excel/CSV report.")
            return None

        return {
            "mode_input": mode,
            "selected_family_names": selected_family_names,
            "extract_3d": main["extract_3d"],
            "max_families_raw": main["max_families_raw"],
            "export_mode_input": main["export_mode_input"],
            "output_folder": save_path,
            "selected_categories": selected_categories,
            "external_folder": external_folder,
            "external_files": external_files,
            "include_2d": main["include_2d"]
        }



# ============================================================================
# 5. Dynamo entry point
# ============================================================================
def get_input(index, default=None):
    try:
        return IN[index]
    except Exception:
        return default


run_it = resolve_bool(get_input(0, True), True)
use_ui = resolve_bool(get_input(1, True), True)

if not run_it:
    OUT = {
        "status": "Skipped",
        "count": 0,
        "data": [],
        "errors": [],
        "notes": ["Set IN[0] to True to run."]
    }
else:
    try:
        app = DocumentManager.Instance.CurrentUIApplication.Application
        current_doc = DocumentManager.Instance.CurrentDBDocument
        extractor = MTCFamilyExtractorEngine(app, current_doc)

        if not use_ui:
            OUT = {
                "status": "Skipped",
                "count": 0,
                "data": [],
                "errors": [],
                "notes": ["UI mode is disabled. Set IN[1] to True to open the UI."]
            }
        else:
            ui = MTCFamilyExtractorUI(extractor)
            ui_result = ui.show()
            if ui_result is None:
                raise MTCUserCancelledException("UI cancelled")

            selected_family_names = ui_result.get("selected_family_names", None)
            extract_3d = bool(ui_result.get("extract_3d", False))
            max_families_raw = ui_result.get("max_families_raw", 30)
            max_families = resolve_max_families_for_testing(max_families_raw, 30)
            export_mode_input = ui_result.get("export_mode_input", True)
            output_folder = ui_result.get("output_folder", None)
            mode_input = ui_result.get("mode_input", 1)
            selected_categories = ui_result.get("selected_categories", None)
            external_folder = ui_result.get("external_folder", None)
            external_files = ui_result.get("external_files", None)
            include_2d = bool(ui_result.get("include_2d", False))

            extractor.notes.append("UI mode enabled: options were selected from MTCFamilyExtractorUI without Python event handlers.")
            mode = extractor.resolve_mode(mode_input)
            extractor.notes.append("Mode: {} ({})".format(mode, extractor.mode_label(mode)))
            extractor.notes.append("Safe max_families resolved from UI value {} to {}".format(repr(max_families_raw), "<ALL>" if max_families is None else max_families))

            if mode == 2:
                data = extractor.extract_active_project_categories(
                    selected_categories=selected_categories,
                    extract_3d=extract_3d,
                    max_families=max_families
                )
            elif mode == 3:
                rfa_files = extractor.collect_rfa_files_from_folder(external_folder)
                data = extractor.extract_external_rfa_files(
                    rfa_files=rfa_files,
                    extract_3d=extract_3d,
                    max_families=max_families,
                    include_2d=include_2d
                )
            elif mode == 4:
                rfa_files = extractor.normalize_external_files(external_files)
                extractor.notes.append("External explicit .rfa files found before safe limit: {}".format(len(rfa_files)))
                data = extractor.extract_external_rfa_files(
                    rfa_files=rfa_files,
                    extract_3d=extract_3d,
                    max_families=max_families,
                    include_2d=include_2d
                )
            else:
                data = extractor.extract_active_project_families(
                    selected_family_names=selected_family_names,
                    extract_3d=extract_3d,
                    max_families=max_families
                )

            export_mode = extractor.resolve_export_mode(export_mode_input)
            xlsx_path = None
            csv_path = None

            if data and export_mode in ["xlsx", "both"]:
                try:
                    xlsx_path = extractor.export_data_to_xlsx(data, output_folder)
                except Exception as xlsx_ex:
                    extractor.log_error("XLSX export failed: {}".format(str(xlsx_ex)))
                    if export_mode == "xlsx":
                        try:
                            csv_path = extractor.export_data_to_csv(data, output_folder)
                            extractor.notes.append("Fallback CSV was exported because XLSX failed.")
                        except Exception as csv_ex:
                            extractor.log_error("Fallback CSV export failed: {}".format(str(csv_ex)))

            if data and export_mode in ["csv", "both"]:
                try:
                    csv_path = extractor.export_data_to_csv(data, output_folder)
                except Exception as csv_ex:
                    extractor.log_error("CSV export failed: {}".format(str(csv_ex)))

            OUT = {
                "status": "Done",
                "count": len(data),
                "xlsx_path": xlsx_path,
                "csv_path": csv_path,
                "data": data,
                "errors": extractor.errors,
                "notes": extractor.notes + [
                    "v14.0: Refactored official release of MTC Family Extractor for Revit 2025 / Dynamo CPython3.",
                    "UI workflow: select mode/options -> select family/category/folder/files -> choose Excel/CSV save path -> extract.",
                    "Safe max_families: blank / 0 / None processes 30 families/files, not all.",
                    "To process all matching families/files intentionally, type all or * in the UI limit box.",
                    "Temp image folder: {}".format(MTCFamilyExtractorConfig.TEMP_DIR)
                ]
            }

    except MTCUserCancelledException:
        OUT = {
            "status": "Cancelled by User",
            "count": 0,
            "xlsx_path": None,
            "csv_path": None,
            "data": [],
            "errors": [],
            "notes": ["UI was cancelled by user."]
        }
    except Exception as ex:
        OUT = {
            "status": "Startup Error",
            "count": 0,
            "data": [],
            "errors": [str(ex), traceback.format_exc()],
            "notes": []
        }
