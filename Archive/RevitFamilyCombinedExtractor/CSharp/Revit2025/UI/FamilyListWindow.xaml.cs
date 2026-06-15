using System.Collections.Generic;
using System.ComponentModel;
using System.Linq;
using System.Windows;
using System.Windows.Controls;

namespace RevitFamilyCombinedExtractor.UI
{
    public partial class FamilyListWindow : Window
    {
        private List<CheckItem> _allItems;
        public List<string> SelectedItemsList { get; private set; }

        public FamilyListWindow(List<string> items, string title = "Select Items", string header = "1. เลือกรายการที่ต้องการ:")
        {
            InitializeComponent();
            this.Title = title;
            lblHeader.Text = header;

            _allItems = items.Select(i => new CheckItem { Name = i, IsSelected = false }).ToList();
            SelectedItemsList = new List<string>();
            RefreshList("");
        }

        private void RefreshList(string filter)
        {
            lbItems.ItemsSource = null;
            var filtered = string.IsNullOrEmpty(filter) 
                ? _allItems 
                : _allItems.Where(i => i.Name.ToLower().Contains(filter.ToLower())).ToList();

            lbItems.ItemsSource = filtered;
        }

        private void txtSearch_TextChanged(object sender, TextChangedEventArgs e)
        {
            RefreshList(txtSearch.Text);
        }

        private void btnSelectAll_Click(object sender, RoutedEventArgs e)
        {
            if (lbItems.ItemsSource == null) return;
            foreach (CheckItem item in lbItems.ItemsSource)
            {
                item.IsSelected = true;
            }
        }

        private void btnClearAll_Click(object sender, RoutedEventArgs e)
        {
            if (lbItems.ItemsSource == null) return;
            foreach (CheckItem item in lbItems.ItemsSource)
            {
                item.IsSelected = false;
            }
        }

        private void btnRun_Click(object sender, RoutedEventArgs e)
        {
            foreach (var item in _allItems)
            {
                if (item.IsSelected)
                {
                    SelectedItemsList.Add(item.Name);
                }
            }

            if (SelectedItemsList.Count == 0)
            {
                MessageBox.Show("Please select at least one item.", "Warning", MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            this.DialogResult = true;
            this.Close();
        }
    }

    public class CheckItem : INotifyPropertyChanged
    {
        private bool _isSelected;
        public string Name { get; set; }
        
        public bool IsSelected
        {
            get { return _isSelected; }
            set
            {
                if (_isSelected != value)
                {
                    _isSelected = value;
                    OnPropertyChanged("IsSelected");
                }
            }
        }

        public event PropertyChangedEventHandler PropertyChanged;
        protected void OnPropertyChanged(string name)
        {
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
        }
    }
}
