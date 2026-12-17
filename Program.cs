using System;
using System.IO;
using System.Windows.Forms;
using System.Drawing;

namespace TRKPTVPLAYER
{
    static class Program
    {
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            Form form = new Form();
            form.Text = "TRKPTVPLAYER - IPTV Oynatıcı";
            form.Width = 1152;
            form.Height = 648;
            form.StartPosition = FormStartPosition.CenterScreen;

            WebBrowser browser = new WebBrowser();
            browser.Dock = DockStyle.Fill;
            browser.ScriptErrorsSuppressed = true; // Suppress all JavaScript script error dialogs

            string htmlPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "index.html");
            if (File.Exists(htmlPath))
            {
                browser.Url = new Uri(htmlPath);
            }
            else
            {
                browser.DocumentText = "<html><body style='background:#0f0f15;color:#fff;font-family:sans-serif;text-align:center;padding-top:50px;'><h2>TRKPTVPLAYER - index.html yüklenemedi</h2></body></html>";
            }

            form.Controls.Add(browser);
            Application.Run(form);
        }
    }
}
