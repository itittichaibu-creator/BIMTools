using System.Windows;

namespace RevitProjectFamilyExtractor.UI
{
    public partial class SelectModeWindow : Window
    {
        public int SelectedMode { get; private set; } = 1;

        public SelectModeWindow()
        {
            InitializeComponent();
        }

        private void btnContinue_Click(object sender, RoutedEventArgs e)
        {
            if (rbMode1.IsChecked == true) SelectedMode = 1;
            else if (rbMode2.IsChecked == true) SelectedMode = 2;

            this.DialogResult = true;
            this.Close();
        }

        private void btnGuide_Click(object sender, RoutedEventArgs e)
        {
            GuideWindow guide = new GuideWindow();
            guide.ShowDialog();
        }
    }
}