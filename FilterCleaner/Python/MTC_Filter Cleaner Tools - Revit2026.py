import clr
import sys
import re 

# --- Load WPF & XAML Libraries ---
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("WindowsBase")
clr.AddReference("System.Xml")

from System.Windows.Markup import XamlReader
from System.IO import StringReader
from System.Xml import XmlReader
from System.Windows import RoutedEventHandler
from System.Windows.Controls import CheckBox, TextChangedEventHandler

# [USER CONFIG] Dynamo contract: IN[0] is the selectable list and IN[1] is the run switch.
# --- 1. รับค่าจาก Inputs ---
input_data = IN[0] if isinstance(IN[0], list) else [IN[0]]
is_active = IN[1]

# --- 2. ฟังก์ชันช่วยเรียงลำดับแบบธรรมชาติ ---
def natural_sort_key(text):
    return [int(c) if c.isdigit() else c.lower() for c in re.split('([0-9]+)', text)]

# [USER CONFIG] Edit visible text, size or colors inside XAML only after testing the UI.
# --- 3. XAML Layout (ปั้น UI ด้วย String) ---
# วิธีนี้ปลอดภัยสำหรับ CPython 3 ที่สุด เพราะไม่ต้อง Subclass Window โดยตรง
XAML = """
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="Element Delete Selector" Width="450" Height="750"
        Background="#F5F5F5" Topmost="True" WindowStartupLocation="CenterScreen">
    <StackPanel Margin="20">
        <Label Content="เลือกรายการที่ต้องการลบ (เรียงลำดับใหม่)" FontSize="16" FontWeight="Bold"/>
        
        <TextBox Name="txtSearch" Height="25" Margin="0,10,0,10"/>
        
        <StackPanel Orientation="Horizontal" Margin="0,0,0,10">
            <Button Name="btnSelectAll" Content="Select All" Width="100"/>
            <Button Name="btnSelectNone" Content="Select None" Width="100" Margin="10,0,0,0"/>
        </StackPanel>
        
        <ListBox Name="lbItems" Height="350" SelectionMode="Extended" Background="#FFFFFF"/>
        
        <Button Name="btnSubmit" Content="CONFIRM DELETE (OUT TO LIST)" Height="50" 
                Background="#EC407A" Foreground="#FFFFFF" Margin="0,15,0,0" FontWeight="Bold"/>
    </StackPanel>
</Window>
"""

# --- 4. UI Controller Class ---
class ProElementSelector(object):
    def __init__(self, items):
        # จัดการชื่อและข้อมูล
        self.item_map = {}
        for item in items:
            try:
                name = item.Name if hasattr(item, "Name") else str(item)
                
                if hasattr(item, "Id"):
                    name = f"{name} [{item.Id}]"
                
                original_name = name
                counter = 1
                while name in self.item_map:
                    name = f"{original_name} ({counter})"
                    counter += 1

                self.item_map[name] = item
            except:
                continue
        
        self.sorted_names = sorted(self.item_map.keys(), key=natural_sort_key)
        self.checkbox_map = {} 
        self.final_output_list = []

        # โหลดหน้าต่างจาก XAML
        self.window = XamlReader.Load(XmlReader.Create(StringReader(XAML)))

        # จับคู่ UI Elements จากชื่อ (Name)
        self.txtSearch = self.window.FindName("txtSearch")
        self.btnSelectAll = self.window.FindName("btnSelectAll")
        self.btnSelectNone = self.window.FindName("btnSelectNone")
        self.lbItems = self.window.FindName("lbItems")
        self.btnSubmit = self.window.FindName("btnSubmit")

        # ผูก Event (ใช้ Delegate ครอบเพื่อป้องกัน Error ใน CPython 3)
        self.txtSearch.TextChanged += TextChangedEventHandler(self.on_search_changed)
        self.btnSelectAll.Click += RoutedEventHandler(self.mass_all)
        self.btnSelectNone.Click += RoutedEventHandler(self.mass_none)
        self.btnSubmit.Click += RoutedEventHandler(self.on_submit)

        # สร้าง List เริ่มต้น
        self.refresh_list("")

    def refresh_list(self, txt):
        self.lbItems.Items.Clear()
        search = txt.lower()
        for name in self.sorted_names:
            if search in name.lower():
                if name not in self.checkbox_map:
                    cb = CheckBox()
                    cb.Content = name
                    cb.Click += RoutedEventHandler(self.sync_checks)
                    self.checkbox_map[name] = cb
                self.lbItems.Items.Add(self.checkbox_map[name])

    def sync_checks(self, sender, e):
        state = sender.IsChecked
        if sender in self.lbItems.SelectedItems:
            for item in self.lbItems.SelectedItems:
                if isinstance(item, CheckBox):
                    item.IsChecked = state

    def on_search_changed(self, sender, e):
        self.refresh_list(self.txtSearch.Text)

    def mass_all(self, sender, e):
        for name, cb in self.checkbox_map.items():
            cb.IsChecked = True

    def mass_none(self, sender, e):
        for name, cb in self.checkbox_map.items():
            cb.IsChecked = False

    def on_submit(self, sender, e):
        for name, cb in self.checkbox_map.items():
            if cb.IsChecked:
                self.final_output_list.append(self.item_map[name])
        
        self.window.DialogResult = True
        self.window.Close()

# --- 5. การรัน (Main Logic) ---
output_to_dynamo = []

if is_active:
    try:
        form = ProElementSelector(input_data)
        # เปิดหน้าต่าง
        if form.window.ShowDialog():
            output_to_dynamo = form.final_output_list
    except Exception as e:
        # หากต้องการเช็ค Error ในอนาคต ให้เปลี่ยนบรรทัดล่างเป็น output_to_dynamo = [str(e)]
        output_to_dynamo = [] 
else:
    output_to_dynamo = []

OUT = output_to_dynamo
