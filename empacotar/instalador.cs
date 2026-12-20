// empacotar/instalador.cs — o instalador de dois cliques da Fuji (Windows).
//
// Compilado por empacotar/instalador.py com o csc.exe que já vem no Windows
// (por isso o código fica em C# 5). O mesmo código gera dois programas:
//   fuji-<versão>-windows-x64-instalador.exe   leva dentro o zip da Fuji
//   desinstalar.exe                            sem o zip; só remove
//
// Não pede administrador. Mexe só no que é do usuário:
//   %LOCALAPPDATA%\Programs\Fuji\fuji          a Fuji (a mesma pasta do install.ps1)
//   HKCU\Environment                           a pasta da Fuji no PATH
//   HKCU\Software\...\Uninstall\Fuji           a linha em "Aplicativos instalados"
//   HKCU\Software\Classes\.fj                  o que fazer com arquivos .fj
//   Menu Iniciar\Fuji.lnk
//
// Opções:  /quieto  /destino=PASTA  /sem-path  /desinstalar  /log=ARQUIVO
// Código de saída: 0 deu certo, 1 deu erro.
//
// FUJI_INSTALADOR_TESTE=nome (só para os testes): em vez do registro e do Menu
// Iniciar de verdade, usa HKCU\Software\<nome> e a pasta <destino>-menu.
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

namespace FujiInstalador
{
    /// <summary>Erro que a pessoa pode resolver: a frase vai direto para a tela.</summary>
    public class ErroFuji : Exception
    {
        public ErroFuji(string frase) : base(frase) { }
    }

    public class Opcoes
    {
        public bool Quieto, SemPath, Desinstalar;
        public bool MenuIniciar = true, ArquivosFj = true;
        public string Destino, Log;

        public static Opcoes Ler(string[] args)
        {
            var o = new Opcoes();
            foreach (string a in args)
            {
                string b = a.ToLowerInvariant();
                if (b == "/quieto") o.Quieto = true;
                else if (b == "/sem-path") o.SemPath = true;
                else if (b == "/desinstalar") o.Desinstalar = true;
                else if (b.StartsWith("/destino=")) o.Destino = a.Substring(9).Trim('"');
                else if (b.StartsWith("/log=")) o.Log = a.Substring(5).Trim('"');
                else throw new ErroFuji("Não conheço a opção " + a + ".\r\n" +
                    "Existem: /quieto  /destino=PASTA  /sem-path  /desinstalar  /log=ARQUIVO");
            }
            if (!Motor.TemPacote) o.Desinstalar = true;
            if (string.IsNullOrEmpty(o.Destino))
                o.Destino = Motor.TemPacote
                    ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\Fuji")
                    : Path.GetDirectoryName(Application.ExecutablePath);
            try { o.Destino = Path.GetFullPath(o.Destino).TrimEnd('\\'); }
            catch (Exception) { throw new ErroFuji("Esse caminho não vale como pasta: " + o.Destino); }
            return o;
        }
    }

    public static class Motor
    {
        const string ChaveApps = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Fuji";
        const string TipoFj = "Fuji.Programa";
        static readonly string Teste = Environment.GetEnvironmentVariable("FUJI_INSTALADOR_TESTE");

        static string Chave(string normal)
        {
            return string.IsNullOrEmpty(Teste) ? normal : @"Software\" + Teste + @"\" + normal;
        }

        static Stream Recurso(string nome)
        {
            return Assembly.GetExecutingAssembly().GetManifestResourceStream(nome);
        }

        public static bool TemPacote
        {
            get { using (Stream s = Recurso("fuji.zip")) return s != null; }
        }

        public static string PastaDaFuji(Opcoes o) { return Path.Combine(o.Destino, "fuji"); }
        public static string Exe(Opcoes o) { return Path.Combine(PastaDaFuji(o), "fuji.exe"); }

        // ── Instalar ──────────────────────────────────────────────────────────

        public static string Instalar(Opcoes o, Action<string> dizer)
        {
            string pasta = PastaDaFuji(o);
            if (Directory.Exists(pasta) && !File.Exists(Path.Combine(pasta, "fuji.exe")) &&
                Directory.GetFileSystemEntries(pasta).Length > 0)
                throw new ErroFuji("Nesse lugar já existe uma pasta \"fuji\" que não é da Fuji.\r\n" +
                                   "Não mexi nela. Escolha outra pasta.");

            string marca = Guid.NewGuid().ToString("N").Substring(0, 8);
            string nova = Path.Combine(o.Destino, "fuji-nova-" + marca);
            string antiga = Path.Combine(o.Destino, "fuji-antiga-" + marca);
            string versao;
            try
            {
                dizer("Copiando os arquivos...");
                try
                {
                    Directory.CreateDirectory(nova);
                    using (Stream s = Recurso("fuji.zip"))
                    using (var zip = new ZipArchive(s, ZipArchiveMode.Read))
                        zip.ExtractToDirectory(nova);
                }
                catch (UnauthorizedAccessException)
                {
                    throw new ErroFuji("O Windows não deixa gravar nessa pasta.\r\n" +
                                       "Escolha uma pasta sua, como a que já vem escrita.");
                }
                catch (IOException e)
                {
                    throw new ErroFuji("Não deu para copiar os arquivos: " + e.Message);
                }

                // A nova tem que responder ANTES de a antiga sair do lugar.
                dizer("Testando a Fuji...");
                versao = LerVersao(Path.Combine(nova, @"fuji\fuji.exe"));

                dizer("Pondo no lugar...");
                bool havia = Directory.Exists(pasta);
                if (havia)
                {
                    try { Tentar(delegate { VerSeEstaFechada(pasta); Directory.Move(pasta, antiga); }); }
                    catch (Exception)
                    {
                        throw new ErroFuji("A Fuji que já está instalada está aberta.\r\n" +
                                           "Feche os terminais que usam a Fuji e tente de novo. Nada mudou.");
                    }
                }
                try { Tentar(delegate { Directory.Move(Path.Combine(nova, "fuji"), pasta); }); }
                catch (Exception e)
                {
                    if (havia) Tentar(delegate { Directory.Move(antiga, pasta); });
                    throw new ErroFuji("Não deu para pôr a Fuji no lugar: " + e.Message +
                                       (havia ? "\r\nA versão que você tinha continua funcionando." : ""));
                }
            }
            finally
            {
                Apagar(nova);
                // Se a volta falhou, a antiga é a única que sobrou: não apaga.
                if (Directory.Exists(pasta)) Apagar(antiga);
            }

            dizer("Registrando no Windows...");
            string desinstalar = Path.Combine(o.Destino, "desinstalar.exe");
            using (Stream s = Recurso("desinstalar.exe"))
            using (FileStream f = File.Create(desinstalar))
                s.CopyTo(f);
            if (!o.SemPath) PorNoPath(pasta);
            if (o.ArquivosFj) LigarArquivosFj(Exe(o));
            if (o.MenuIniciar) CriarAtalho(o);
            RegistrarEmAplicativos(o, versao, desinstalar);
            Avisar();
            return versao;
        }

        static string LerVersao(string exe)
        {
            var i = new ProcessStartInfo(exe, "--version");
            i.UseShellExecute = false;
            i.CreateNoWindow = true;
            i.RedirectStandardOutput = true;
            i.StandardOutputEncoding = Encoding.UTF8;
            i.WorkingDirectory = Path.GetTempPath();
            try
            {
                using (Process p = Process.Start(i))
                {
                    string texto = p.StandardOutput.ReadToEnd().Trim();
                    p.WaitForExit();
                    if (p.ExitCode == 0 && texto.StartsWith("Fuji ")) return texto.Substring(5);
                    throw new ErroFuji("A Fuji foi copiada, mas não respondeu ao teste (código " + p.ExitCode + ").\r\n" +
                        "Nada mudou no computador. Avise em https://github.com/NovaDev27/fuji/issues");
                }
            }
            catch (Win32Exception e)
            {
                // 4551: Controle de Aplicativo. 225 e 226: antivírus. 1260: regra da empresa ou escola.
                if (e.NativeErrorCode == 4551 || e.NativeErrorCode == 1260)
                    throw new ErroFuji("O Windows bloqueou a Fuji, porque ela ainda não tem assinatura digital " +
                        "(Controle de Aplicativo).\r\nNada mudou no computador. Às vezes o Windows libera sozinho " +
                        "mais tarde: tente de novo depois.\r\nNão desligue essa proteção só por causa da Fuji.");
                if (e.NativeErrorCode == 225 || e.NativeErrorCode == 226)
                    throw new ErroFuji("O antivírus bloqueou a Fuji. Nada mudou no computador.\r\n" +
                        "Avise em https://github.com/NovaDev27/fuji/issues");
                throw new ErroFuji("O Windows não abriu a Fuji: " + e.Message + "\r\nNada mudou no computador.");
            }
        }

        // ── Desinstalar ───────────────────────────────────────────────────────

        public static void Desinstalar(Opcoes o, Action<string> dizer)
        {
            Environment.CurrentDirectory = Path.GetTempPath();   // senão a própria pasta fica presa
            string pasta = PastaDaFuji(o);
            dizer("Removendo a Fuji...");
            // Só apaga a pasta se ela for mesmo da Fuji, e nada além dela.
            if (File.Exists(Path.Combine(pasta, "fuji.exe")))
            {
                string saindo = Path.Combine(o.Destino, "fuji-antiga-" + Guid.NewGuid().ToString("N").Substring(0, 8));
                try { Tentar(delegate { VerSeEstaFechada(pasta); Directory.Move(pasta, saindo); }); }
                catch (Exception)
                {
                    throw new ErroFuji("A Fuji está aberta.\r\nFeche os terminais que usam a Fuji e tente de novo. Nada mudou.");
                }
                Apagar(saindo);
            }
            TirarDoPath(pasta);
            DesligarArquivosFj(pasta);
            bool minha;
            using (RegistryKey k = Registry.CurrentUser.OpenSubKey(Chave(ChaveApps)))
                minha = k != null && MesmaPasta(Convert.ToString(k.GetValue("InstallLocation")), o.Destino);
            if (minha)
            {
                Registry.CurrentUser.DeleteSubKeyTree(Chave(ChaveApps), false);
                if (File.Exists(Atalho(o))) File.Delete(Atalho(o));
            }
            SairDaPasta(Path.Combine(o.Destino, "desinstalar.exe"));
            try
            {
                if (Directory.Exists(o.Destino) && Directory.GetFileSystemEntries(o.Destino).Length == 0)
                    Directory.Delete(o.Destino);
            }
            catch (IOException) { }   // pasta aberta no Explorer: fica vazia, sem problema
            Avisar();
        }

        /// <summary>Programa aberto não se apaga, mas pode mudar de pasta: vai para a Temp.</summary>
        static void SairDaPasta(string exe)
        {
            if (!File.Exists(exe)) return;
            try { File.Delete(exe); return; }
            catch (UnauthorizedAccessException) { }
            catch (IOException) { }
            try { File.Move(exe, Path.Combine(Path.GetTempPath(), "fuji-desinstalar-" + Guid.NewGuid().ToString("N") + ".exe")); }
            catch (Exception) { }     // Temp em outro disco: sobra só este arquivo
        }

        // ── PATH ──────────────────────────────────────────────────────────────

        public static bool MesmaPasta(string a, string b)
        {
            return string.Equals(Environment.ExpandEnvironmentVariables(a ?? "").Trim().Trim('"').TrimEnd('\\'),
                                 Environment.ExpandEnvironmentVariables(b ?? "").Trim().Trim('"').TrimEnd('\\'),
                                 StringComparison.OrdinalIgnoreCase);
        }

        static string LerPath(RegistryKey k)
        {
            // Sem expandir %VARIAVEIS%, para não estragar o PATH ao gravar de volta.
            return Convert.ToString(k.GetValue("Path", "", RegistryValueOptions.DoNotExpandEnvironmentNames));
        }

        static void PorNoPath(string pasta)
        {
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Chave("Environment")))
            {
                string atual = LerPath(k);
                foreach (string p in atual.Split(';'))
                    if (p.Trim() != "" && MesmaPasta(p, pasta)) return;
                string sep = atual == "" || atual.EndsWith(";") ? "" : ";";
                k.SetValue("Path", atual + sep + pasta, RegistryValueKind.ExpandString);
            }
        }

        static void TirarDoPath(string pasta)
        {
            using (RegistryKey k = Registry.CurrentUser.OpenSubKey(Chave("Environment"), true))
            {
                if (k == null) return;
                var ficam = new List<string>();
                bool achou = false;
                foreach (string p in LerPath(k).Split(';'))
                    if (p.Trim() != "" && MesmaPasta(p, pasta)) achou = true;
                    else ficam.Add(p);
                if (achou) k.SetValue("Path", string.Join(";", ficam.ToArray()), RegistryValueKind.ExpandString);
            }
        }

        // ── Arquivos .fj ──────────────────────────────────────────────────────

        // Dois cliques ABREM o programa no Bloco de Notas; rodar é pelo botão
        // direito. Um .fj pode mexer em arquivos, então um que chegou por e-mail
        // não pode rodar só porque alguém clicou nele.
        static void LigarArquivosFj(string exe)
        {
            string classes = Chave(@"Software\Classes\");
            using (RegistryKey t = Registry.CurrentUser.CreateSubKey(classes + TipoFj))
            {
                t.SetValue("", "Programa Fuji");
                using (RegistryKey i = t.CreateSubKey("DefaultIcon")) i.SetValue("", "\"" + exe + "\",0");
                using (RegistryKey s = t.CreateSubKey("shell")) s.SetValue("", "open");
                using (RegistryKey c = t.CreateSubKey(@"shell\open\command"))
                    c.SetValue("", "\"%SystemRoot%\\System32\\notepad.exe\" \"%1\"", RegistryValueKind.ExpandString);
                using (RegistryKey r = t.CreateSubKey(@"shell\rodar")) r.SetValue("", "Rodar na Fuji");
                using (RegistryKey c = t.CreateSubKey(@"shell\rodar\command"))
                    c.SetValue("", "\"%SystemRoot%\\System32\\cmd.exe\" /k \"\"" + exe + "\" \"%1\"\"", RegistryValueKind.ExpandString);
            }
            using (RegistryKey e = Registry.CurrentUser.CreateSubKey(classes + ".fj"))
            {
                string dono = Convert.ToString(e.GetValue(""));
                if (dono == "" || dono == TipoFj) e.SetValue("", TipoFj);   // não toma o .fj de outro programa
            }
        }

        static void DesligarArquivosFj(string pasta)
        {
            string classes = Chave(@"Software\Classes\");
            using (RegistryKey c = Registry.CurrentUser.OpenSubKey(classes + TipoFj + @"\shell\rodar\command"))
                if (c == null || Convert.ToString(c.GetValue("")).IndexOf(pasta + "\\", StringComparison.OrdinalIgnoreCase) < 0)
                    return;     // é de outra instalação da Fuji
            Registry.CurrentUser.DeleteSubKeyTree(classes + TipoFj, false);
            using (RegistryKey e = Registry.CurrentUser.OpenSubKey(classes + ".fj", true))
                if (e != null && Convert.ToString(e.GetValue("")) == TipoFj) e.DeleteValue("", false);
        }

        // ── Menu Iniciar e "Aplicativos instalados" ───────────────────────────

        static string Atalho(Opcoes o)
        {
            string menu = string.IsNullOrEmpty(Teste)
                ? Environment.GetFolderPath(Environment.SpecialFolder.Programs)
                : o.Destino + "-menu";
            return Path.Combine(menu, "Fuji.lnk");
        }

        static void CriarAtalho(Opcoes o)
        {
            string lnk = Atalho(o);
            Directory.CreateDirectory(Path.GetDirectoryName(lnk));
            object shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            object a = shell.GetType().InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { lnk });
            Action<string, string> por = delegate(string campo, string valor)
            { a.GetType().InvokeMember(campo, BindingFlags.SetProperty, null, a, new object[] { valor }); };
            por("TargetPath", Exe(o));
            por("WorkingDirectory", Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));
            por("Description", "Fuji, a linguagem que entende física");
            a.GetType().InvokeMember("Save", BindingFlags.InvokeMethod, null, a, null);
        }

        static void RegistrarEmAplicativos(Opcoes o, string versao, string desinstalar)
        {
            long bytes = 0;
            foreach (string f in Directory.GetFiles(PastaDaFuji(o), "*", SearchOption.AllDirectories))
                bytes += new FileInfo(f).Length;
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(Chave(ChaveApps)))
            {
                k.SetValue("DisplayName", "Fuji");
                k.SetValue("DisplayVersion", versao);
                k.SetValue("Publisher", "NovaDev27");
                k.SetValue("DisplayIcon", Exe(o));
                k.SetValue("InstallLocation", o.Destino);
                k.SetValue("URLInfoAbout", "https://github.com/NovaDev27/fuji");
                k.SetValue("UninstallString", "\"" + desinstalar + "\"");
                k.SetValue("QuietUninstallString", "\"" + desinstalar + "\" /quieto");
                k.SetValue("EstimatedSize", (int)(bytes / 1024), RegistryValueKind.DWord);
                k.SetValue("NoModify", 1, RegistryValueKind.DWord);
                k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
            }
        }

        // ── Ajudas ────────────────────────────────────────────────────────────

        /// <summary>O antivírus segura arquivo recém-criado por um instante: tenta por até 3 s.</summary>
        static void Tentar(Action fazer)
        {
            for (int i = 0; ; i++)
            {
                try { fazer(); return; }
                catch (IOException) { if (i >= 15) throw; }
                catch (UnauthorizedAccessException) { if (i >= 15) throw; }
                Thread.Sleep(200);
            }
        }

        /// <summary>
        /// O Windows deixa mover a pasta de um programa aberto, e ele quebraria no
        /// meio do uso. Já abrir o .exe para escrita ele recusa (IOException).
        /// </summary>
        static void VerSeEstaFechada(string pasta)
        {
            string exe = Path.Combine(pasta, "fuji.exe");
            if (File.Exists(exe))
                using (File.Open(exe, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) { }
        }

        static void Apagar(string pasta)
        {
            if (!Directory.Exists(pasta)) return;
            try { Tentar(delegate { if (Directory.Exists(pasta)) Directory.Delete(pasta, true); }); }
            catch (Exception) { }     // sobra uma pasta fuji-antiga-...; não atrapalha o uso
        }

        [DllImport("user32.dll", CharSet = CharSet.Unicode)]
        static extern IntPtr SendMessageTimeout(IntPtr h, uint msg, IntPtr w, string l, uint flags, uint ms, out IntPtr r);
        [DllImport("shell32.dll")]
        static extern void SHChangeNotify(int evento, uint flags, IntPtr a, IntPtr b);

        /// <summary>Conta às janelas abertas que o PATH e os ícones mudaram.</summary>
        static void Avisar()
        {
            if (!string.IsNullOrEmpty(Teste)) return;
            IntPtr r;
            SendMessageTimeout(new IntPtr(0xffff), 0x1A, IntPtr.Zero, "Environment", 2, 3000, out r);
            SHChangeNotify(0x08000000, 0, IntPtr.Zero, IntPtr.Zero);
        }

        public static void AbrirExemplos(Opcoes o)
        {
            string pasta = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "fuji-exemplos");
            var i = new ProcessStartInfo(Exe(o), "exemplos \"" + pasta + "\"");
            i.UseShellExecute = false;
            i.CreateNoWindow = true;
            using (Process p = Process.Start(i)) p.WaitForExit();
            Process.Start("explorer.exe", "\"" + pasta + "\"");
        }
    }

    public class Janela : Form
    {
        readonly Opcoes o;
        readonly Label frase = new Label(), aviso = new Label();
        readonly TextBox destino = new TextBox();
        readonly Button procurar = new Button(), agir = new Button(), fechar = new Button();
        readonly CheckBox menu = new CheckBox(), fj = new CheckBox();
        readonly ProgressBar barra = new ProgressBar();
        bool trabalhando, pronto;

        static readonly Color Tinta = ColorTranslator.FromHtml("#26313A");
        static readonly Color Verm = ColorTranslator.FromHtml("#B3261E");

        public bool Pronto { get { return pronto; } }
        public bool Trabalhando { get { return trabalhando; } }
        public string Aviso { get { return aviso.Text; } }
        public Button BotaoPrincipal { get { return agir; } }

        public Janela(Opcoes opcoes)
        {
            o = opcoes;
            bool tirar = o.Desinstalar;
            SuspendLayout();
            AutoScaleDimensions = new SizeF(96F, 96F);
            AutoScaleMode = AutoScaleMode.Dpi;
            Font = new Font("Segoe UI", 9.75F);
            ForeColor = Tinta;
            BackColor = Color.White;
            ClientSize = new Size(520, 330);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            Text = tirar ? "Desinstalar a Fuji" : "Instalar a Fuji";
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch (Exception) { }

            var titulo = new Label();
            titulo.Text = tirar ? "Desinstalar a Fuji" : "Fuji " + Versao.Numero;
            titulo.Font = new Font("Segoe UI Semibold", 20F);
            titulo.SetBounds(24, 18, 470, 44);
            frase.Text = tirar
                ? "Remove a Fuji e o comando fuji deste computador.\r\nOs seus programas .fj não são apagados."
                : "A linguagem que entende física. Não precisa de Python\r\nnem de administrador.";
            frase.SetBounds(27, 66, 470, 44);

            var rotulo = new Label();
            rotulo.Text = "&Pasta";
            rotulo.SetBounds(27, 120, 100, 20);
            destino.Text = o.Destino;
            destino.ReadOnly = tirar;
            destino.SetBounds(28, 142, tirar ? 468 : 372, 26);
            procurar.Text = "&Escolher...";
            procurar.SetBounds(408, 140, 88, 29);
            procurar.Click += delegate
            {
                using (var d = new FolderBrowserDialog())
                    if (d.ShowDialog(this) == DialogResult.OK) destino.Text = Path.Combine(d.SelectedPath, "Fuji");
            };
            menu.Text = "Pôr a Fuji no &Menu Iniciar";
            menu.Checked = true;
            menu.SetBounds(28, 180, 460, 24);
            fj.Text = "Ícone e botão direito \"&Rodar na Fuji\" nos arquivos .fj";
            fj.Checked = true;
            fj.SetBounds(28, 206, 460, 24);
            procurar.Visible = menu.Visible = fj.Visible = !tirar;

            aviso.SetBounds(27, tirar ? 180 : 236, 469, tirar ? 84 : 40);
            barra.Style = ProgressBarStyle.Marquee;
            barra.Visible = false;
            barra.SetBounds(28, 296, 250, 12);

            agir.Text = tirar ? "&Desinstalar" : "&Instalar";
            agir.SetBounds(296, 284, 96, 32);
            agir.Click += delegate { Agir(); };
            fechar.Text = "Cancelar";
            fechar.SetBounds(400, 284, 96, 32);
            fechar.Click += delegate { Close(); };
            AcceptButton = agir;
            CancelButton = fechar;
            foreach (Button b in new[] { procurar, agir, fechar }) b.FlatStyle = FlatStyle.System;
            Controls.AddRange(new Control[] { titulo, frase, rotulo, destino, procurar, menu, fj, aviso, barra, agir, fechar });
            ActiveControl = agir;
            FormClosing += delegate(object s, FormClosingEventArgs e) { if (trabalhando) e.Cancel = true; };
            ResumeLayout(false);
            PerformLayout();
        }

        void Agir()
        {
            if (pronto) { AbrirExemplos(); return; }
            try
            {
                string d = destino.Text.Trim();
                if (d == "" || !Path.IsPathRooted(d)) throw new ErroFuji("Escreva a pasta inteira, como C:\\Fuji.");
                o.Destino = Path.GetFullPath(d).TrimEnd('\\');
            }
            catch (Exception e) { Mostrar(e is ErroFuji ? e.Message : "Esse caminho não vale como pasta.", true); return; }
            o.MenuIniciar = menu.Checked;
            o.ArquivosFj = fj.Checked;
            Trabalhar(true);
            var t = new Thread(delegate()
            {
                string versao = null, erro = null;
                Action<string> dizer = delegate(string x) { BeginInvoke((Action)delegate { Mostrar(x, false); }); };
                try
                {
                    if (o.Desinstalar) Motor.Desinstalar(o, dizer);
                    else versao = Motor.Instalar(o, dizer);
                }
                catch (ErroFuji e) { erro = e.Message; }
                catch (Exception e) { erro = "Deu um erro inesperado: " + e.Message; }
                BeginInvoke((Action)delegate { Terminar(versao, erro); });
            });
            t.SetApartmentState(ApartmentState.STA);    // o atalho usa um componente do Windows que exige isto
            t.IsBackground = true;
            t.Start();
        }

        void Trabalhar(bool sim)
        {
            trabalhando = sim;
            barra.Visible = sim;
            foreach (Control c in new Control[] { destino, procurar, menu, fj, agir, fechar }) c.Enabled = !sim;
        }

        /// <summary>Texto longo usa também o lugar das duas opções.</summary>
        void Mostrar(string texto, bool grande)
        {
            aviso.ForeColor = grande && !pronto ? Verm : Tinta;
            aviso.Text = texto;
            if (!grande || o.Desinstalar) return;
            menu.Visible = fj.Visible = false;
            aviso.SetBounds(aviso.Left, destino.Bottom + 10, aviso.Width, agir.Top - destino.Bottom - 16);
        }

        void BotaoLargo(string texto)
        {
            int direita = agir.Right;
            agir.Text = texto;
            agir.Width = agir.Width * 5 / 4;
            agir.Left = direita - agir.Width;
        }

        void Terminar(string versao, string erro)
        {
            Trabalhar(false);
            if (erro != null)
            {
                Environment.ExitCode = 1;
                Mostrar(erro, true);
                if (agir.Text != "&Tentar de novo") BotaoLargo("&Tentar de novo");
                return;
            }
            Environment.ExitCode = 0;
            pronto = true;
            fechar.Text = "Fechar";
            destino.ReadOnly = true;
            procurar.Enabled = false;
            if (o.Desinstalar)
            {
                agir.Visible = false;
                Mostrar("Pronto. A Fuji foi removida.", false);
                fechar.Focus();
                return;
            }
            Mostrar("Fuji " + versao + " instalada.\r\n\r\n" +
                    "Abra um terminal novo e escreva:  fuji --version", true);
            if (agir.Text == "&Tentar de novo") agir.Text = "&Ver exemplos";
            else BotaoLargo("&Ver exemplos");
        }

        void AbrirExemplos()
        {
            try { Motor.AbrirExemplos(o); }
            catch (Exception e) { Mostrar("Não deu para abrir os exemplos: " + e.Message, true); }
        }
    }

    public static class Programa
    {
        [STAThread]
        public static int Main(string[] args)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Opcoes o = null;
            try
            {
                o = Opcoes.Ler(args);
                if (!o.Quieto)
                {
                    Application.Run(new Janela(o));
                    return Environment.ExitCode;
                }
                Action<string> dizer = delegate(string s) { Anotar(o, s); };
                if (o.Desinstalar) { Motor.Desinstalar(o, dizer); dizer("Fuji removida."); }
                else dizer("Fuji " + Motor.Instalar(o, dizer) + " instalada em " + Motor.PastaDaFuji(o));
                return 0;
            }
            catch (Exception e)
            {
                string frase = e is ErroFuji ? e.Message : "Deu um erro inesperado: " + e.Message;
                bool quieto = Array.Exists(args, delegate(string a) { return a.ToLowerInvariant() == "/quieto"; });
                if (!quieto) MessageBox.Show(frase, "Fuji", MessageBoxButtons.OK, MessageBoxIcon.Error);
                else if (o != null) Anotar(o, "ERRO FUJI: " + frase);
                return 1;
            }
        }

        static void Anotar(Opcoes o, string linha)
        {
            if (!string.IsNullOrEmpty(o.Log)) File.AppendAllText(o.Log, linha + "\r\n", new UTF8Encoding(false));
        }
    }
}
