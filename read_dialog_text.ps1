Add-Type -TypeDefinition @"
using System;
using System.Text;
using System.Runtime.InteropServices;

public class DialogReader {
    [DllImport("user32.dll", CharSet = CharSet.Auto)]
    public static extern IntPtr FindWindow(string lpClassName, string lpWindowName);

    [DllImport("user32.dll")]
    public static extern bool EnumChildWindows(IntPtr hWndParent, EnumWindowsProc lpEnumFunc, IntPtr lParam);

    [DllImport("user32.dll", CharSet = CharSet.Auto)]
    public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);

    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);

    public static string ReadWindow(string title) {
        IntPtr hWnd = FindWindow(null, title);
        if (hWnd == IntPtr.Zero) return null;

        StringBuilder sb = new StringBuilder();
        StringBuilder mainText = new StringBuilder(1024);
        GetWindowText(hWnd, mainText, 1024);
        sb.AppendLine("TITLE: " + mainText.ToString());

        EnumChildWindows(hWnd, (childHWnd, lParam) => {
            StringBuilder childText = new StringBuilder(4096);
            GetWindowText(childHWnd, childText, 4096);
            string txt = childText.ToString();
            if (!string.IsNullOrWhiteSpace(txt)) {
                sb.AppendLine("TEXT: " + txt);
            }
            return true;
        }, IntPtr.Zero);

        return sb.ToString();
    }
}
"@

[DialogReader]::ReadWindow("Komut Dizisi Hatası")
