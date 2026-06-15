using System.Windows;
using System.Windows.Controls;

namespace RevitFamilyCombinedExtractor.UI
{
    public partial class SelectModeWindow : Window
    {
        public int SelectedMode { get; private set; } = 1;
        public bool Include2D { get; private set; } = false;
        public bool ExtractImage { get; private set; } = true;
        public bool ExtractParam { get; private set; } = true;

        public SelectModeWindow()
        {
            InitializeComponent();
            
            rbMode1.Checked += RadioButton_Checked;
            rbMode2.Checked += RadioButton_Checked;
            rbMode3.Checked += RadioButton_Checked;
            rbMode4.Checked += RadioButton_Checked;
        }

        private void RadioButton_Checked(object sender, RoutedEventArgs e)
        {
            if (chk2D == null) return;
            
            if (rbMode3.IsChecked == true || rbMode4.IsChecked == true)
            {
                chk2D.IsEnabled = true;
            }
            else
            {
                chk2D.IsEnabled = false;
                chk2D.IsChecked = false;
            }
        }

        private void btnContinue_Click(object sender, RoutedEventArgs e)
        {
            if (rbMode1.IsChecked == true) SelectedMode = 1;
            else if (rbMode2.IsChecked == true) SelectedMode = 2;
            else if (rbMode3.IsChecked == true) SelectedMode = 3;
            else if (rbMode4.IsChecked == true) SelectedMode = 4;

            Include2D = chk2D.IsChecked ?? false;
            ExtractImage = chkExtractImage.IsChecked ?? false;
            ExtractParam = chkExtractParam.IsChecked ?? false;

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
