using System;
using System.Diagnostics;
using System.IO;
using System.Net;

class Program
{
    static void Main(string[] args)
    {
        string logPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "kurulum_log.txt");

        try
        {
            File.WriteAllText(logPath, "TRKPTVPLAYER Kurulum Baslatildi...\r\n");

            string installDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "TRKPTVPLAYER");
            if (!Directory.Exists(installDir)) Directory.CreateDirectory(installDir);

            string baseDir = AppDomain.CurrentDomain.BaseDirectory;
            string exeSrc = Path.Combine(baseDir, "TRKPTVPLAYER.exe");
            string htmlSrc = Path.Combine(baseDir, "index.html");
            string iconSrc = Path.Combine(baseDir, "icon.ico");

            if (File.Exists(exeSrc)) File.Copy(exeSrc, Path.Combine(installDir, "TRKPTVPLAYER.exe"), true);
            if (File.Exists(htmlSrc)) File.Copy(htmlSrc, Path.Combine(installDir, "index.html"), true);
            if (File.Exists(iconSrc)) File.Copy(iconSrc, Path.Combine(installDir, "icon.ico"), true);

            string copySource = Directory.Exists(Path.Combine(baseDir, "TurkIPTV_Desktop_Tasinabilir", "_internal"))
                ? Path.Combine(baseDir, "TurkIPTV_Desktop_Tasinabilir", "_internal")
                : baseDir;

            foreach (string folder in new string[] { "assets", "vendor", "webview" })
            {
                string srcFolder = Path.Combine(copySource, folder);
                if (Directory.Exists(srcFolder))
                {
                    CopyDirectory(srcFolder, Path.Combine(installDir, folder));
                }
            }

            string desktopPath = Environment.GetFolderPath(Environment.SpecialFolder.Desktop);
            string shortcutPath = Path.Combine(desktopPath, "TRKPTVPLAYER.lnk");
            CreateShortcut(shortcutPath, Path.Combine(installDir, "TRKPTVPLAYER.exe"), installDir, Path.Combine(installDir, "icon.ico"));

            File.AppendAllText(logPath, "KURULUM BASARIYLA TAMAMLANDI!\r\n");
        }
        catch (Exception ex)
        {
            File.AppendAllText(logPath, "HATA: " + ex.Message + "\r\n");
        }
    }

    private static void CopyDirectory(string sourceDir, string destinationDir)
    {
        Directory.CreateDirectory(destinationDir);
        foreach (string file in Directory.GetFiles(sourceDir))
        {
            string targetFile = Path.Combine(destinationDir, Path.GetFileName(file));
            File.Copy(file, targetFile, true);
        }
        foreach (string subDir in Directory.GetDirectories(sourceDir))
        {
            string targetSubDir = Path.Combine(destinationDir, Path.GetFileName(subDir));
            CopyDirectory(subDir, targetSubDir);
        }
    }

    private static void CreateShortcut(string shortcutPath, string targetPath, string workingDir, string iconPath)
    {
        Type t = Type.GetTypeFromProgID("WScript.Shell");
        object shell = Activator.CreateInstance(t);
        object shortcut = t.InvokeMember("CreateShortcut", System.Reflection.BindingFlags.InvokeMethod, null, shell, new object[] { shortcutPath });
        t.InvokeMember("TargetPath", System.Reflection.BindingFlags.SetProperty, null, shortcut, new object[] { targetPath });
        t.InvokeMember("WorkingDirectory", System.Reflection.BindingFlags.SetProperty, null, shortcut, new object[] { workingDir });
        if (File.Exists(iconPath))
        {
            t.InvokeMember("IconLocation", System.Reflection.BindingFlags.SetProperty, null, shortcut, new object[] { iconPath });
        }
        t.InvokeMember("Save", System.Reflection.BindingFlags.InvokeMethod, null, shortcut, null);
    }
}
