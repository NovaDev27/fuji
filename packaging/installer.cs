// packaging/installer.cs — Fuji's two-click installer (Windows).
//
// Compiled by packaging/installer.py with the csc.exe that already comes with
// Windows (that is why the code is in C# 5). The same code makes two programs:
//   fuji-<version>-windows-x64-installer.exe   carries Fuji's zip inside
//   uninstall.exe                              without the zip; only removes
//
// It does not ask for administrator. It only touches what belongs to the user:
//   %LOCALAPPDATA%\Programs\Fuji\fuji          Fuji (the same folder as install.ps1)
//   HKCU\Environment                           Fuji's folder in the PATH
//   HKCU\Software\...\Uninstall\Fuji           the line in "Installed apps"
//   HKCU\Software\Classes\.fj                  what to do with .fj files
//   Start Menu\Fuji.lnk
//
// Options:  /quiet  /dest=FOLDER  /no-path  /uninstall  /log=FILE
// Exit code: 0 it worked, 1 there was an error.
//
// FUJI_INSTALLER_TEST=name (only for tests): instead of the real registry and
// Start Menu, uses HKCU\Software\<name> and the folder <dest>-menu.
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

namespace FujiInstaller
{
    /// <summary>An error the person can fix: the sentence goes straight to the screen.</summary>
    public class FujiError : Exception
    {
        public FujiError(string sentence) : base(sentence) { }
    }

    public class Options
    {
        public bool Quiet, NoPath, Uninstall;
        public bool StartMenu = true, FjFiles = true;
        public string Dest, Log;

        public static Options Read(string[] args)
        {
            var o = new Options();
            foreach (string a in args)
            {
                string b = a.ToLowerInvariant();
                if (b == "/quiet") o.Quiet = true;
                else if (b == "/no-path") o.NoPath = true;
                else if (b == "/uninstall") o.Uninstall = true;
                else if (b.StartsWith("/dest=")) o.Dest = a.Substring(6).Trim('"');
                else if (b.StartsWith("/log=")) o.Log = a.Substring(5).Trim('"');
                else throw new FujiError("I don't know the option " + a + ".\r\n" +
                    "Available: /quiet  /dest=FOLDER  /no-path  /uninstall  /log=FILE");
            }
            if (!Engine.HasPackage) o.Uninstall = true;
            if (string.IsNullOrEmpty(o.Dest))
                o.Dest = Engine.HasPackage
                    ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\Fuji")
                    : Path.GetDirectoryName(Application.ExecutablePath);
            try { o.Dest = Path.GetFullPath(o.Dest).TrimEnd('\\'); }
            catch (Exception) { throw new FujiError("This path is not a valid folder: " + o.Dest); }
            return o;
        }
    }

    public static class Engine
    {
        const string AppsKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Fuji";
        const string FjType = "Fuji.Program";
        // What versions before 2.1 used: installing over one of them cleans these up.
        const string OldFjType = "Fuji.Programa", OldUninstaller = "desinstalar.exe";
        static readonly string Test = Environment.GetEnvironmentVariable("FUJI_INSTALLER_TEST");

        static string Key(string normal)
        {
            return string.IsNullOrEmpty(Test) ? normal : @"Software\" + Test + @"\" + normal;
        }

        static Stream Resource(string name)
        {
            return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
        }

        public static bool HasPackage
        {
            get { using (Stream s = Resource("fuji.zip")) return s != null; }
        }

        public static string FujiFolder(Options o) { return Path.Combine(o.Dest, "fuji"); }
        public static string Launcher(Options o) { return Path.Combine(FujiFolder(o), "fuji.cmd"); }
        static string Icon(Options o) { return Path.Combine(FujiFolder(o), "fuji.ico"); }

        /// <summary>fuji.exe: up to 2.1.0.</summary>
        static bool IsFuji(string folder)
        {
            return File.Exists(Path.Combine(folder, "fuji.cmd")) || File.Exists(Path.Combine(folder, "fuji.exe"));
        }

        /// <summary>What fuji.cmd does, but straight to Python: no quoting rules of cmd.exe.</summary>
        static ProcessStartInfo Run(string folder, string arguments)
        {
            var i = new ProcessStartInfo(Path.Combine(folder, @"python\python.exe"),
                "\"" + Path.Combine(folder, @"lib\fuji_entry.py") + "\" " + arguments);
            i.UseShellExecute = false;
            i.CreateNoWindow = true;
            return i;
        }

        // ── Install ───────────────────────────────────────────────────────────

        public static string Install(Options o, Action<string> say)
        {
            string folder = FujiFolder(o);
            if (Directory.Exists(folder) && !IsFuji(folder) &&
                Directory.GetFileSystemEntries(folder).Length > 0)
                throw new FujiError("There is already a \"fuji\" folder here that is not Fuji's.\r\n" +
                                   "I did not touch it. Choose another folder.");

            string mark = Guid.NewGuid().ToString("N").Substring(0, 8);
            string fresh = Path.Combine(o.Dest, "fuji-new-" + mark);
            string old = Path.Combine(o.Dest, "fuji-old-" + mark);
            string version;
            try
            {
                say("Copying the files...");
                try
                {
                    Directory.CreateDirectory(fresh);
                    using (Stream s = Resource("fuji.zip"))
                    using (var zip = new ZipArchive(s, ZipArchiveMode.Read))
                        zip.ExtractToDirectory(fresh);
                }
                catch (UnauthorizedAccessException)
                {
                    throw new FujiError("Windows does not allow writing to this folder.\r\n" +
                                       "Choose a folder of your own, like the one already filled in.");
                }
                catch (IOException e)
                {
                    throw new FujiError("Could not copy the files: " + e.Message);
                }

                // The new one must answer BEFORE the old one leaves its place.
                say("Testing Fuji...");
                version = ReadVersion(Path.Combine(fresh, "fuji"));

                say("Putting it in place...");
                bool existed = Directory.Exists(folder);
                if (existed)
                {
                    try { Retry(delegate { CheckClosed(folder); Directory.Move(folder, old); }); }
                    catch (Exception)
                    {
                        throw new FujiError("The Fuji that is already installed is open.\r\n" +
                                           "Close the terminals that are using Fuji and try again. Nothing changed.");
                    }
                }
                try { Retry(delegate { Directory.Move(Path.Combine(fresh, "fuji"), folder); }); }
                catch (Exception e)
                {
                    if (existed) Retry(delegate { Directory.Move(old, folder); });
                    throw new FujiError("Could not put Fuji in place: " + e.Message +
                                       (existed ? "\r\nThe version you had still works." : ""));
                }
            }
            finally
            {
                Remove(fresh);
                // If putting it back failed, the old one is all that is left: do not delete it.
                if (Directory.Exists(folder)) Remove(old);
            }

            say("Registering with Windows...");
            string uninstaller = Path.Combine(o.Dest, "uninstall.exe");
            using (Stream s = Resource("uninstall.exe"))
            using (FileStream f = File.Create(uninstaller))
                s.CopyTo(f);
            MoveOutOfFolder(Path.Combine(o.Dest, OldUninstaller));
            if (!o.NoPath) AddToPath(folder);
            UnlinkFjFiles(folder, OldFjType, "rodar");
            if (o.FjFiles) LinkFjFiles(Launcher(o), Icon(o));
            if (o.StartMenu) CreateShortcut(o);
            RegisterInApps(o, version, uninstaller);
            Broadcast();
            return version;
        }

        static string ReadVersion(string folder)
        {
            ProcessStartInfo i = Run(folder, "--version");
            i.RedirectStandardOutput = true;
            i.StandardOutputEncoding = Encoding.UTF8;
            i.WorkingDirectory = Path.GetTempPath();
            try
            {
                using (Process p = Process.Start(i))
                {
                    string text = p.StandardOutput.ReadToEnd().Trim();
                    p.WaitForExit();
                    if (p.ExitCode == 0 && text.StartsWith("Fuji ")) return text.Substring(5);
                    throw new FujiError("Fuji was copied, but it did not answer the test (code " + p.ExitCode + ").\r\n" +
                        "Nothing changed on the computer. Report it at https://github.com/NovaDev27/fuji/issues");
                }
            }
            catch (Win32Exception e)
            {
                // 4551: App Control. 225 and 226: antivirus. 1260: company or school rule.
                if (e.NativeErrorCode == 4551 || e.NativeErrorCode == 1260)
                    throw new FujiError("Windows blocked Fuji " +
                        "(App Control).\r\nNothing changed on the computer. Sometimes Windows allows it on its own " +
                        "later: try again afterwards.\r\nDo not turn that protection off just because of Fuji.");
                if (e.NativeErrorCode == 225 || e.NativeErrorCode == 226)
                    throw new FujiError("The antivirus blocked Fuji. Nothing changed on the computer.\r\n" +
                        "Report it at https://github.com/NovaDev27/fuji/issues");
                throw new FujiError("Windows did not open Fuji: " + e.Message + "\r\nNothing changed on the computer.");
            }
        }

        // ── Uninstall ─────────────────────────────────────────────────────────

        public static void Uninstall(Options o, Action<string> say)
        {
            Environment.CurrentDirectory = Path.GetTempPath();   // otherwise the folder itself stays locked
            string folder = FujiFolder(o);
            say("Removing Fuji...");
            // Only deletes the folder if it really is Fuji's, and nothing beyond it.
            if (IsFuji(folder))
            {
                string leaving = Path.Combine(o.Dest, "fuji-old-" + Guid.NewGuid().ToString("N").Substring(0, 8));
                try { Retry(delegate { CheckClosed(folder); Directory.Move(folder, leaving); }); }
                catch (Exception)
                {
                    throw new FujiError("Fuji is open.\r\nClose the terminals that are using Fuji and try again. Nothing changed.");
                }
                Remove(leaving);
            }
            RemoveFromPath(folder);
            UnlinkFjFiles(folder, FjType, "run");
            UnlinkFjFiles(folder, OldFjType, "rodar");
            bool mine;
            using (RegistryKey k = Registry.CurrentUser.OpenSubKey(Key(AppsKey)))
                mine = k != null && SameFolder(Convert.ToString(k.GetValue("InstallLocation")), o.Dest);
            if (mine)
            {
                Registry.CurrentUser.DeleteSubKeyTree(Key(AppsKey), false);
                if (File.Exists(ShortcutPath(o))) File.Delete(ShortcutPath(o));
            }
            MoveOutOfFolder(Path.Combine(o.Dest, "uninstall.exe"));
            MoveOutOfFolder(Path.Combine(o.Dest, OldUninstaller));
            try
            {
                if (Directory.Exists(o.Dest) && Directory.GetFileSystemEntries(o.Dest).Length == 0)
                    Directory.Delete(o.Dest);
            }
            catch (IOException) { }   // folder open in Explorer: it stays empty, no problem
            Broadcast();
        }

        /// <summary>A running program cannot be deleted, but it can be moved: it goes to Temp.</summary>
        static void MoveOutOfFolder(string exe)
        {
            if (!File.Exists(exe)) return;
            try { File.Delete(exe); return; }
            catch (UnauthorizedAccessException) { }
            catch (IOException) { }
            try { File.Move(exe, Path.Combine(Path.GetTempPath(), "fuji-uninstall-" + Guid.NewGuid().ToString("N") + ".exe")); }
            catch (Exception) { }     // Temp is on another disk: only this file is left
        }

        // ── PATH ──────────────────────────────────────────────────────────────

        public static bool SameFolder(string a, string b)
        {
            return string.Equals(Environment.ExpandEnvironmentVariables(a ?? "").Trim().Trim('"').TrimEnd('\\'),
                                 Environment.ExpandEnvironmentVariables(b ?? "").Trim().Trim('"').TrimEnd('\\'),
                                 StringComparison.OrdinalIgnoreCase);
        }

        static string ReadPath(RegistryKey k)
        {
            // Without expanding %VARIABLES%, so the PATH is not damaged when written back.
            return Convert.ToString(k.GetValue("Path", "", RegistryValueOptions.DoNotExpandEnvironmentNames));
        }

        static void AddToPath(string folder)
        {
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Key("Environment")))
            {
                string current = ReadPath(k);
                foreach (string p in current.Split(';'))
                    if (p.Trim() != "" && SameFolder(p, folder)) return;
                string sep = current == "" || current.EndsWith(";") ? "" : ";";
                k.SetValue("Path", current + sep + folder, RegistryValueKind.ExpandString);
            }
        }

        static void RemoveFromPath(string folder)
        {
            using (RegistryKey k = Registry.CurrentUser.OpenSubKey(Key("Environment"), true))
            {
                if (k == null) return;
                var keep = new List<string>();
                bool found = false;
                foreach (string p in ReadPath(k).Split(';'))
                    if (p.Trim() != "" && SameFolder(p, folder)) found = true;
                    else keep.Add(p);
                if (found) k.SetValue("Path", string.Join(";", keep.ToArray()), RegistryValueKind.ExpandString);
            }
        }

        // ── .fj files ─────────────────────────────────────────────────────────

        // A double click OPENS the program in Notepad; running is done from the
        // right-click menu. A .fj can touch files, so one that came by e-mail
        // must not run just because somebody clicked it.
        static void LinkFjFiles(string launcher, string icon)
        {
            string classes = Key(@"Software\Classes\");
            using (RegistryKey t = Registry.CurrentUser.CreateSubKey(classes + FjType))
            {
                t.SetValue("", "Fuji program");
                using (RegistryKey i = t.CreateSubKey("DefaultIcon")) i.SetValue("", "\"" + icon + "\"");
                using (RegistryKey s = t.CreateSubKey("shell")) s.SetValue("", "open");
                using (RegistryKey c = t.CreateSubKey(@"shell\open\command"))
                    c.SetValue("", "\"%SystemRoot%\\System32\\notepad.exe\" \"%1\"", RegistryValueKind.ExpandString);
                using (RegistryKey r = t.CreateSubKey(@"shell\run")) r.SetValue("", "Run with Fuji");
                using (RegistryKey c = t.CreateSubKey(@"shell\run\command"))
                    c.SetValue("", "\"%SystemRoot%\\System32\\cmd.exe\" /k \"\"" + launcher + "\" \"%1\"\"", RegistryValueKind.ExpandString);
            }
            using (RegistryKey e = Registry.CurrentUser.CreateSubKey(classes + ".fj"))
            {
                string owner = Convert.ToString(e.GetValue(""));
                if (owner == "" || owner == FjType) e.SetValue("", FjType);   // does not take .fj away from another program
            }
        }

        static void UnlinkFjFiles(string folder, string type, string verb)
        {
            string classes = Key(@"Software\Classes\");
            using (RegistryKey c = Registry.CurrentUser.OpenSubKey(classes + type + @"\shell\" + verb + @"\command"))
                if (c == null || Convert.ToString(c.GetValue("")).IndexOf(folder + "\\", StringComparison.OrdinalIgnoreCase) < 0)
                    return;     // it belongs to another Fuji installation
            Registry.CurrentUser.DeleteSubKeyTree(classes + type, false);
            using (RegistryKey e = Registry.CurrentUser.OpenSubKey(classes + ".fj", true))
                if (e != null && Convert.ToString(e.GetValue("")) == type) e.DeleteValue("", false);
        }

        // ── Start Menu and "Installed apps" ───────────────────────────────────

        static string ShortcutPath(Options o)
        {
            string menu = string.IsNullOrEmpty(Test)
                ? Environment.GetFolderPath(Environment.SpecialFolder.Programs)
                : o.Dest + "-menu";
            return Path.Combine(menu, "Fuji.lnk");
        }

        static void CreateShortcut(Options o)
        {
            string lnk = ShortcutPath(o);
            Directory.CreateDirectory(Path.GetDirectoryName(lnk));
            object shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            object a = shell.GetType().InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { lnk });
            Action<string, string> set = delegate(string field, string text)
            { a.GetType().InvokeMember(field, BindingFlags.SetProperty, null, a, new object[] { text }); };
            set("TargetPath", Launcher(o));
            set("IconLocation", Icon(o));
            set("WorkingDirectory", Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));
            set("Description", "Fuji, the language that understands physics");
            a.GetType().InvokeMember("Save", BindingFlags.InvokeMethod, null, a, null);
        }

        static void RegisterInApps(Options o, string version, string uninstaller)
        {
            long bytes = 0;
            foreach (string f in Directory.GetFiles(FujiFolder(o), "*", SearchOption.AllDirectories))
                bytes += new FileInfo(f).Length;
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Key(AppsKey)))
            {
                k.SetValue("DisplayName", "Fuji");
                k.SetValue("DisplayVersion", version);
                k.SetValue("Publisher", "NovaDev27");
                k.SetValue("DisplayIcon", Icon(o));
                k.SetValue("InstallLocation", o.Dest);
                k.SetValue("URLInfoAbout", "https://github.com/NovaDev27/fuji");
                k.SetValue("UninstallString", "\"" + uninstaller + "\"");
                k.SetValue("QuietUninstallString", "\"" + uninstaller + "\" /quiet");
                k.SetValue("EstimatedSize", (int)(bytes / 1024), RegistryValueKind.DWord);
                k.SetValue("NoModify", 1, RegistryValueKind.DWord);
                k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
            }
        }

        // ── Helpers ───────────────────────────────────────────────────────────

        /// <summary>The antivirus holds a brand new file for a moment: tries for up to 3 s.</summary>
        static void Retry(Action action)
        {
            for (int i = 0; ; i++)
            {
                try { action(); return; }
                catch (IOException) { if (i >= 15) throw; }
                catch (UnauthorizedAccessException) { if (i >= 15) throw; }
                Thread.Sleep(200);
            }
        }

        /// <summary>
        /// Windows lets you move the folder of a running program, and it would break
        /// while in use. But it refuses to open the .exe for writing (IOException).
        /// </summary>
        static void CheckClosed(string folder)
        {
            foreach (string name in new[] { @"python\python.exe", "fuji.exe" })
            {
                string exe = Path.Combine(folder, name);
                if (File.Exists(exe))
                    using (File.Open(exe, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) { }
            }
        }

        static void Remove(string folder)
        {
            if (!Directory.Exists(folder)) return;
            try { Retry(delegate { if (Directory.Exists(folder)) Directory.Delete(folder, true); }); }
            catch (Exception) { }     // a fuji-old-... folder is left; it does not get in the way
        }

        [DllImport("user32.dll", CharSet = CharSet.Unicode)]
        static extern IntPtr SendMessageTimeout(IntPtr h, uint msg, IntPtr w, string l, uint flags, uint ms, out IntPtr r);
        [DllImport("shell32.dll")]
        static extern void SHChangeNotify(int eventId, uint flags, IntPtr a, IntPtr b);

        /// <summary>Tells the open windows that the PATH and the icons changed.</summary>
        static void Broadcast()
        {
            if (!string.IsNullOrEmpty(Test)) return;
            IntPtr r;
            SendMessageTimeout(new IntPtr(0xffff), 0x1A, IntPtr.Zero, "Environment", 2, 3000, out r);
            SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero);
        }

        public static void OpenExamples(Options o)
        {
            string folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "fuji-examples");
            using (Process p = Process.Start(Run(FujiFolder(o), "examples \"" + folder + "\""))) p.WaitForExit();
            Process.Start("explorer.exe", "\"" + folder + "\"");
        }
    }

    public class MainWindow : Form
    {
        readonly Options o;
        readonly Label sentence = new Label(), notice = new Label();
        readonly TextBox destBox = new TextBox();
        readonly Button browseButton = new Button(), actButton = new Button(), closeButton = new Button();
        readonly CheckBox menu = new CheckBox(), fj = new CheckBox();
        readonly ProgressBar bar = new ProgressBar();
        bool busy, done;

        static readonly Color Ink = ColorTranslator.FromHtml("#26313A");
        static readonly Color Red = ColorTranslator.FromHtml("#B3261E");

        public bool IsDone { get { return done; } }
        public bool IsBusy { get { return busy; } }
        public string Notice { get { return notice.Text; } }
        public Button MainButton { get { return actButton; } }

        public MainWindow(Options options)
        {
            o = options;
            bool removing = o.Uninstall;
            SuspendLayout();
            AutoScaleDimensions = new SizeF(96F, 96F);
            AutoScaleMode = AutoScaleMode.Dpi;
            Font = new Font("Segoe UI", 9.75F);
            ForeColor = Ink;
            BackColor = Color.White;
            ClientSize = new Size(520, 330);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            Text = removing ? "Uninstall Fuji" : "Install Fuji";
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch (Exception) { }

            var title = new Label();
            title.Text = removing ? "Uninstall Fuji" : "Fuji " + BuildVersion.Number;
            title.Font = new Font("Segoe UI Semibold", 20F);
            title.SetBounds(24, 18, 470, 44);
            sentence.Text = removing
                ? "Removes Fuji and the fuji command from this computer.\r\nYour .fj programs are not deleted."
                : "The language that understands physics. No Python\r\nor administrator rights needed.";
            sentence.SetBounds(27, 66, 470, 44);

            var label = new Label();
            label.Text = "&Folder";
            label.SetBounds(27, 120, 100, 20);
            destBox.Text = o.Dest;
            destBox.ReadOnly = removing;
            destBox.SetBounds(28, 142, removing ? 468 : 372, 26);
            browseButton.Text = "&Choose...";
            browseButton.SetBounds(408, 140, 88, 29);
            browseButton.Click += delegate
            {
                using (var d = new FolderBrowserDialog())
                    if (d.ShowDialog(this) == DialogResult.OK) destBox.Text = Path.Combine(d.SelectedPath, "Fuji");
            };
            menu.Text = "Add Fuji to the Start &Menu";
            menu.Checked = true;
            menu.SetBounds(28, 180, 460, 24);
            fj.Text = "Icon and right-click \"&Run with Fuji\" for .fj files";
            fj.Checked = true;
            fj.SetBounds(28, 206, 460, 24);
            browseButton.Visible = menu.Visible = fj.Visible = !removing;

            notice.SetBounds(27, removing ? 180 : 236, 469, removing ? 84 : 40);
            bar.Style = ProgressBarStyle.Marquee;
            bar.Visible = false;
            bar.SetBounds(28, 296, 250, 12);

            actButton.Text = removing ? "&Uninstall" : "&Install";
            actButton.SetBounds(296, 284, 96, 32);
            actButton.Click += delegate { Act(); };
            closeButton.Text = "Cancel";
            closeButton.SetBounds(400, 284, 96, 32);
            closeButton.Click += delegate { Close(); };
            AcceptButton = actButton;
            CancelButton = closeButton;
            foreach (Button b in new[] { browseButton, actButton, closeButton }) b.FlatStyle = FlatStyle.System;
            Controls.AddRange(new Control[] { title, sentence, label, destBox, browseButton, menu, fj, notice, bar, actButton, closeButton });
            ActiveControl = actButton;
            FormClosing += delegate(object s, FormClosingEventArgs e) { if (busy) e.Cancel = true; };
            ResumeLayout(false);
            PerformLayout();
        }

        void Act()
        {
            if (done) { OpenExamples(); return; }
            try
            {
                string d = destBox.Text.Trim();
                if (d == "" || !Path.IsPathRooted(d)) throw new FujiError("Type the full folder, like C:\\Fuji.");
                o.Dest = Path.GetFullPath(d).TrimEnd('\\');
            }
            catch (Exception e) { ShowNotice(e is FujiError ? e.Message : "This path is not a valid folder.", true); return; }
            o.StartMenu = menu.Checked;
            o.FjFiles = fj.Checked;
            SetBusy(true);
            var t = new Thread(delegate()
            {
                string version = null, error = null;
                Action<string> say = delegate(string x) { BeginInvoke((Action)delegate { ShowNotice(x, false); }); };
                try
                {
                    if (o.Uninstall) Engine.Uninstall(o, say);
                    else version = Engine.Install(o, say);
                }
                catch (FujiError e) { error = e.Message; }
                catch (Exception e) { error = "Unexpected error: " + e.Message; }
                BeginInvoke((Action)delegate { Finish(version, error); });
            });
            t.SetApartmentState(ApartmentState.STA);    // the shortcut uses a Windows component that requires this
            t.IsBackground = true;
            t.Start();
        }

        void SetBusy(bool on)
        {
            busy = on;
            bar.Visible = on;
            foreach (Control c in new Control[] { destBox, browseButton, menu, fj, actButton, closeButton }) c.Enabled = !on;
        }

        /// <summary>A long text also uses the space of the two options.</summary>
        void ShowNotice(string text, bool big)
        {
            notice.ForeColor = big && !done ? Red : Ink;
            notice.Text = text;
            if (!big || o.Uninstall) return;
            menu.Visible = fj.Visible = false;
            notice.SetBounds(notice.Left, destBox.Bottom + 10, notice.Width, actButton.Top - destBox.Bottom - 16);
        }

        void WidenButton(string text)
        {
            int right = actButton.Right;
            actButton.Text = text;
            actButton.Width = actButton.Width * 5 / 4;
            actButton.Left = right - actButton.Width;
        }

        void Finish(string version, string error)
        {
            SetBusy(false);
            if (error != null)
            {
                Environment.ExitCode = 1;
                ShowNotice(error, true);
                if (actButton.Text != "&Try again") WidenButton("&Try again");
                return;
            }
            Environment.ExitCode = 0;
            done = true;
            closeButton.Text = "Close";
            destBox.ReadOnly = true;
            browseButton.Enabled = false;
            if (o.Uninstall)
            {
                actButton.Visible = false;
                ShowNotice("Done. Fuji was removed.", false);
                closeButton.Focus();
                return;
            }
            ShowNotice("Fuji " + version + " installed.\r\n\r\n" +
                    "Open a new terminal and type:  fuji --version", true);
            if (actButton.Text == "&Try again") actButton.Text = "&View examples";
            else WidenButton("&View examples");
        }

        void OpenExamples()
        {
            try { Engine.OpenExamples(o); }
            catch (Exception e) { ShowNotice("Could not open the examples: " + e.Message, true); }
        }
    }

    public static class Program
    {
        [STAThread]
        public static int Main(string[] args)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Options o = null;
            try
            {
                o = Options.Read(args);
                if (!o.Quiet)
                {
                    Application.Run(new MainWindow(o));
                    return Environment.ExitCode;
                }
                Action<string> say = delegate(string s) { WriteLog(o, s); };
                if (o.Uninstall) { Engine.Uninstall(o, say); say("Fuji removed."); }
                else say("Fuji " + Engine.Install(o, say) + " installed in " + Engine.FujiFolder(o));
                return 0;
            }
            catch (Exception e)
            {
                string sentence = e is FujiError ? e.Message : "Unexpected error: " + e.Message;
                bool quiet = Array.Exists(args, delegate(string a) { string b = a.ToLowerInvariant(); return b == "/quiet"; });
                if (!quiet) MessageBox.Show(sentence, "Fuji", MessageBoxButtons.OK, MessageBoxIcon.Error);
                else if (o != null) WriteLog(o, "FUJI ERROR: " + sentence);
                return 1;
            }
        }

        static void WriteLog(Options o, string line)
        {
            if (!string.IsNullOrEmpty(o.Log)) File.AppendAllText(o.Log, line + "\r\n", new UTF8Encoding(false));
        }
    }
}
