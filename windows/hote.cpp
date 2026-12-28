// Panneau PC.exe : fenetre, icone pres de l'horloge et serveur Python, dans un seul programme.
//   (rien)          ouvre la fenetre
//   --silencieux    demarre pres de l'horloge, sans fenetre (demarrage avec Windows)
//   --quitter       ferme le programme deja ouvert (installateur)
//   --serveur ...   usage interne : execute app\panneau.py avec le Python fourni
#define _WIN32_WINNT 0x0A00
#include <winsock2.h>
#include <windows.h>
#include <windowsx.h>
#include <shellapi.h>
#include <shlobj.h>
#include <dwmapi.h>
#include <string>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
typedef std::wstring W;
static const wchar_t *CLASSE = L"PanneauPCHote", *NOM = L"Panneau PC", *CLE = L"Software\\Microsoft\\Windows\\CurrentVersion\\Run";
enum { WM_ICONE = WM_APP + 1, WM_MONTRER, WM_QUITTER, T_PORT = 1, T_FILS = 2, M_OUVRIR = 100, M_AUTO, M_QUITTER };
static const wchar_t *L2(const wchar_t *fr, const wchar_t *en) { static bool f = PRIMARYLANGID(GetUserDefaultUILanguage()) == LANG_FRENCH; return f ? fr : en; }
static HINSTANCE inst; static HWND fen; static W ici, exe, donnees; static HANDLE fils, job; static int chutes; static ULONGLONG ne; static UINT barreCreee;
static bool pret, veut, webAbsent, prevenu; static wchar_t etat[200] = L"\u2026"; static NOTIFYICONDATAW ico;

// ---------------------------------------------------------------- WebView2, juste ce qu'il faut
struct Obj { void **v; };
template <class R, class... A> static R appel(void *o, int n, A... a) { return ((R(STDMETHODCALLTYPE *)(void *, A...))((Obj *)o)->v[n])(o, a...); }
static void *ctrl, *vue;
static HRESULT demande(REFIID i, IUnknown *moi, void **p) {     // seulement ces trois roles, sinon COM croit pouvoir tout nous demander
  static const IID ids[] = {{0x4e8a3389, 0xc9d8, 0x4bd2, {0xb6, 0xb5, 0x12, 0x4f, 0xee, 0x6c, 0xc1, 0x4d}}, {0x6c4819f3, 0xc9b7, 0x4260, {0x81, 0x27, 0xc9, 0xf5, 0xbd, 0xe7, 0xf6, 0x8c}}, {0xd4c185fe, 0xc81c, 0x4989, {0x97, 0xaf, 0x2d, 0x3f, 0xa7, 0xab, 0x56, 0x51}}};
  bool ok = IsEqualIID(i, IID_IUnknown); for (auto &x : ids) ok = ok || IsEqualIID(i, x);
  *p = ok ? moi : nullptr; if (ok) moi->AddRef(); return ok ? S_OK : E_NOINTERFACE;
}
struct Rappel final : IUnknown {
  LONG n = 1; HRESULT (*f)(HRESULT, void *); Rappel(HRESULT (*g)(HRESULT, void *)) : f(g) {}
  STDMETHODIMP QueryInterface(REFIID i, void **p) override { return demande(i, this, p); }
  STDMETHODIMP_(ULONG) AddRef() override { return InterlockedIncrement(&n); }
  STDMETHODIMP_(ULONG) Release() override { LONG r = InterlockedDecrement(&n); if (!r) delete this; return r; }
  virtual HRESULT STDMETHODCALLTYPE Invoke(HRESULT h, void *o) { return f(h, o); }
};
struct Lien : IUnknown {          // un lien vers Internet s'ouvre dans le navigateur, pas dans la fenetre
  STDMETHODIMP QueryInterface(REFIID i, void **p) override { return demande(i, this, p); }
  STDMETHODIMP_(ULONG) AddRef() override { return 2; }
  STDMETHODIMP_(ULONG) Release() override { return 2; }
  virtual HRESULT STDMETHODCALLTYPE Invoke(void *, void *args) {
    LPWSTR u = nullptr; appel<HRESULT>(args, 3, &u);
    if (u) { if (!wcsncmp(u, L"https://", 8)) ShellExecuteW(fen, L"open", u, 0, 0, SW_SHOWNORMAL); CoTaskMemFree(u); }
    return appel<HRESULT>(args, 6, TRUE);
  }
} lien;

static int port() {
  FILE *f = _wfopen((donnees + L"\\reglages.json").c_str(), L"rb"); if (!f) return 8765;
  static char b[20000]; size_t n = fread(b, 1, sizeof b - 1, f); fclose(f); b[n] = 0;
  char *p = strstr(b, "\"port\""); p = p ? strchr(p, ':') : 0; int v = p ? atoi(p + 1) : 0; return v > 0 && v < 65536 ? v : 8765;
}
static W adresse() { return L"http://localhost:" + std::to_wstring(port()) + L"/pc"; }
static void taille() { if (ctrl) { RECT r; GetClientRect(fen, &r); appel<HRESULT>(ctrl, 6, r); } }
static void aller() { if (vue && pret) appel<HRESULT>(vue, 5, adresse().c_str()); }
static void visible(bool v) { if (ctrl) appel<HRESULT>(ctrl, 4, (BOOL)v); }
static void sansWeb() { webAbsent = true; if (pret && veut) ShellExecuteW(fen, L"open", adresse().c_str(), 0, 0, SW_SHOWNORMAL), ShowWindow(fen, SW_HIDE); }
static HRESULT surCtrl(HRESULT h, void *o) {
  if (FAILED(h) || !o) { sansWeb(); return S_OK; }
  ctrl = o; appel<ULONG>(ctrl, 1); appel<HRESULT>(ctrl, 25, &vue);
  long long jeton; appel<HRESULT>(vue, 44, (void *)&lien, &jeton);
  taille(); visible(IsWindowVisible(fen)); aller(); return S_OK;
}
static HRESULT surEnv(HRESULT h, void *o) {
  if (FAILED(h) || !o) { sansWeb(); return S_OK; }
  Rappel *r = new Rappel(surCtrl); appel<HRESULT>(o, 3, fen, (void *)r); r->Release(); return S_OK;
}
static void creerVue() {
  static bool fait; if (fait) return; fait = true;
  HMODULE m = LoadLibraryW((ici + L"\\WebView2Loader.dll").c_str());
  auto f = m ? (HRESULT(STDMETHODCALLTYPE *)(LPCWSTR, LPCWSTR, void *, void *))(void *)GetProcAddress(m, "CreateCoreWebView2EnvironmentWithOptions") : nullptr;
  if (!f) { sansWeb(); return; }
  Rappel *r = new Rappel(surEnv); HRESULT h = f(nullptr, (donnees + L"\\fenetre").c_str(), nullptr, r); r->Release(); if (FAILED(h)) sansWeb();
}

// ---------------------------------------------------------------- serveur
static void lancerFils() {
  W c = L"\"" + exe + L"\" --serveur --silencieux"; STARTUPINFOW s = {sizeof s}; PROCESS_INFORMATION p;
  if (fils) CloseHandle(fils), fils = 0;
  if (CreateProcessW(exe.c_str(), &c[0], 0, 0, FALSE, CREATE_SUSPENDED, 0, ici.c_str(), &s, &p)) {
    AssignProcessToJobObject(job, p.hProcess); ResumeThread(p.hThread); CloseHandle(p.hThread); fils = p.hProcess; ne = GetTickCount64();
  }
}
static bool repond() {
  SOCKET s = socket(AF_INET, SOCK_STREAM, 0); u_long nb = 1; ioctlsocket(s, FIONBIO, &nb);
  sockaddr_in a = {}; a.sin_family = AF_INET; a.sin_port = htons((u_short)port()); a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  connect(s, (sockaddr *)&a, sizeof a); fd_set w; FD_ZERO(&w); FD_SET(s, &w); timeval t = {0, 150000};
  bool ok = select(0, 0, &w, 0, &t) > 0; closesocket(s); return ok;
}
static int serveur() {
  int n; LPWSTR *a = CommandLineToArgvW(GetCommandLineW(), &n);
  W py = ici + L"\\python", s = ici + L"\\app\\panneau.py";
  SetDllDirectoryW(py.c_str());
  HMODULE m = LoadLibraryExW((py + L"\\python312.dll").c_str(), 0, LOAD_WITH_ALTERED_SEARCH_PATH); if (!m) return 90;
  SetDllDirectoryW(nullptr);                         // les applis lancees depuis le telephone ne doivent pas heriter de ce dossier
  AddDllDirectory(py.c_str());
  ((void (*)(const wchar_t *))(void *)GetProcAddress(m, "Py_SetPythonHome"))(_wcsdup(py.c_str()));
  static wchar_t *v[32] = {_wcsdup(exe.c_str()), _wcsdup(L"-E"), _wcsdup(L"-s"), _wcsdup(s.c_str())}; int k = 4;
  for (int i = 2; i < n && k < 31; i++) v[k++] = a[i];
  return ((int (*)(int, wchar_t **))(void *)GetProcAddress(m, "Py_Main"))(k, v);
}

// ---------------------------------------------------------------- demarrage avec Windows
static W valeurAuto() { return L"\"" + exe + L"\" --silencieux"; }
static bool autoOn() { wchar_t b[1000]; DWORD t = sizeof b; return !RegGetValueW(HKEY_CURRENT_USER, CLE, NOM, RRF_RT_REG_SZ, 0, b, &t); }
static void autoRegler(bool o) {
  if (o) { W v = valeurAuto(); RegSetKeyValueW(HKEY_CURRENT_USER, CLE, NOM, REG_SZ, v.c_str(), (DWORD)(v.size() + 1) * 2); } else RegDeleteKeyValueW(HKEY_CURRENT_USER, CLE, NOM);
}

// ---------------------------------------------------------------- fenetre
static void montrer() {
  veut = true; chutes = 0;
  if (webAbsent) { sansWeb(); return; }
  ShowWindow(fen, IsIconic(fen) ? SW_RESTORE : SW_SHOW); SetForegroundWindow(fen); creerVue(); visible(true); aller();
}
static void icone(DWORD quoi) { Shell_NotifyIconW(quoi, &ico); }
static void menu() {
  HMENU m = CreatePopupMenu(); AppendMenuW(m, MF_STRING, M_OUVRIR, L2(L"Ouvrir le panneau", L"Open the panel")); SetMenuDefaultItem(m, M_OUVRIR, FALSE);
  AppendMenuW(m, MF_STRING | (autoOn() ? MF_CHECKED : 0), M_AUTO, L2(L"D\u00e9marrer avec Windows", L"Start with Windows")); AppendMenuW(m, MF_SEPARATOR, 0, 0); AppendMenuW(m, MF_STRING, M_QUITTER, L2(L"Quitter", L"Quit"));
  POINT p; GetCursorPos(&p); SetForegroundWindow(fen); TrackPopupMenu(m, TPM_RIGHTBUTTON, p.x, p.y, 0, fen, 0); PostMessageW(fen, WM_NULL, 0, 0); DestroyMenu(m);
}
static LRESULT CALLBACK proc(HWND h, UINT m, WPARAM w, LPARAM l) {
  if (m == barreCreee && m) { icone(NIM_ADD); return 0; }          // l'explorateur a redemarre
  switch (m) {
  case WM_TIMER:
    if (w == T_PORT && !pret && repond()) { pret = true; KillTimer(h, T_PORT); if (webAbsent) sansWeb(); else aller(); }
    if (w == T_FILS && fils && WaitForSingleObject(fils, 0) == WAIT_OBJECT_0) {
      DWORD c = 0; GetExitCodeProcess(fils, &c); pret = false; if (GetTickCount64() - ne > 60000) chutes = 0;
      if (++chutes > 4 || c == 3) {
        CloseHandle(fils); fils = 0;
        lstrcpyW(etat, c == 3 ? L2(L"Un autre programme utilise d\u00e9j\u00e0 la place du panneau.\nRed\u00e9marre le PC, puis r\u00e9essaie.", L"Another program is already using the panel's place.\nRestart the PC, then try again.") : L2(L"Le panneau n'arrive pas \u00e0 d\u00e9marrer.\nR\u00e9installe Panneau PC.", L"The panel can't start.\nReinstall Panneau PC."));
        visible(false); InvalidateRect(h, 0, TRUE);
      } else { lancerFils(); SetTimer(h, T_PORT, 300, 0); }
    }
    return 0;
  case WM_ICONE: if (LOWORD(l) == WM_LBUTTONUP) montrer(); else if (LOWORD(l) == WM_RBUTTONUP) menu(); return 0;
  case WM_MONTRER: montrer(); return 0;
  case WM_COMMAND:
    if (LOWORD(w) == M_OUVRIR) montrer(); else if (LOWORD(w) == M_AUTO) autoRegler(!autoOn()); else if (LOWORD(w) == M_QUITTER) DestroyWindow(h);
    return 0;
  case WM_SIZE: taille(); return 0;
  case WM_GETMINMAXINFO: { int d = GetDpiForWindow(h); ((MINMAXINFO *)l)->ptMinTrackSize = {MulDiv(420, d, 96), MulDiv(520, d, 96)}; return 0; }
  case WM_DPICHANGED: { RECT *r = (RECT *)l; SetWindowPos(h, 0, r->left, r->top, r->right - r->left, r->bottom - r->top, SWP_NOZORDER); return 0; }
  case WM_ERASEBKGND: { RECT r; GetClientRect(h, &r); HBRUSH b = CreateSolidBrush(RGB(0x17, 0x1a, 0x24)); FillRect((HDC)w, &r, b); DeleteObject(b); return 1; }
  case WM_PAINT: {
    PAINTSTRUCT p; HDC d = BeginPaint(h, &p); RECT r; GetClientRect(h, &r); SetBkMode(d, TRANSPARENT); SetTextColor(d, RGB(0xa4, 0xab, 0xc0));
    HFONT f = CreateFontW(-MulDiv(17, GetDpiForWindow(h), 96), 0, 0, 0, 400, 0, 0, 0, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Segoe UI"), o = (HFONT)SelectObject(d, f);
    RECT c = r; int ht = DrawTextW(d, etat, -1, &c, DT_CENTER | DT_CALCRECT); r.top = (r.bottom - ht) / 2; DrawTextW(d, etat, -1, &r, DT_CENTER); SelectObject(d, o); DeleteObject(f); EndPaint(h, &p); return 0; }
  case WM_CLOSE:                                                  // la croix range le programme pres de l'horloge
    veut = false; visible(false); ShowWindow(h, SW_HIDE);
    if (!prevenu) { prevenu = true; NOTIFYICONDATAW i = ico; i.uFlags = NIF_INFO; lstrcpyW(i.szInfoTitle, L2(L"Panneau PC marche toujours", L"Panneau PC is still running")); lstrcpyW(i.szInfo, L2(L"Ton t\u00e9l\u00e9phone reste reli\u00e9. L'ic\u00f4ne est pr\u00e8s de l'horloge.", L"Your phone stays connected. The icon is near the clock.")); i.dwInfoFlags = NIIF_USER; Shell_NotifyIconW(NIM_MODIFY, &i); }
    return 0;
  case WM_QUITTER: DestroyWindow(h); return 0;
  case WM_ENDSESSION: if (w) icone(NIM_DELETE); return 0;
  case WM_DESTROY: icone(NIM_DELETE); if (ctrl) appel<HRESULT>(ctrl, 24); if (fils) TerminateProcess(fils, 0), WaitForSingleObject(fils, 3000); PostQuitMessage(0); return 0;
  }
  return DefWindowProcW(h, m, w, l);
}

int WINAPI wWinMain(HINSTANCE hi, HINSTANCE, LPWSTR ligne, int) {
  inst = hi; wchar_t b[2000]; GetModuleFileNameW(0, b, 2000); exe = b; ici = exe.substr(0, exe.rfind(L'\\'));
  if (!GetEnvironmentVariableW(L"PANNEAU_DONNEES", b, 2000)) { PWSTR p = 0; SHGetKnownFolderPath(FOLDERID_LocalAppData, 0, 0, &p); lstrcpyW(b, p); lstrcatW(b, L"\\Panneau PC"); CoTaskMemFree(p); SetEnvironmentVariableW(L"PANNEAU_DONNEES", b); }
  donnees = b; SHCreateDirectoryExW(0, b, 0); SetEnvironmentVariableW(L"PANNEAU_APPLI", exe.c_str());
  W c = ligne; if (!c.compare(0, 9, L"--serveur")) return serveur();
  HWND deja = FindWindowW(CLASSE, 0);
  if (c.find(L"--quitter") != W::npos) { if (deja) { PostMessageW(deja, WM_QUITTER, 0, 0); for (int i = 0; i < 50 && IsWindow(deja); i++) Sleep(100); Sleep(400); } return 0; }
  bool muet = c.find(L"--silencieux") != W::npos;
  HANDLE mu = CreateMutexW(0, TRUE, L"Local\\PanneauPC");
  if (mu && GetLastError() == ERROR_ALREADY_EXISTS) {
    for (int i = 0; i < 20 && !deja; i++) Sleep(100), deja = FindWindowW(CLASSE, 0);
    if (deja && !muet) { AllowSetForegroundWindow(ASFW_ANY); PostMessageW(deja, WM_MONTRER, 0, 0); }
    return 0;
  }
  CoInitializeEx(0, COINIT_APARTMENTTHREADED); WSADATA wd; WSAStartup(0x202, &wd);
  job = CreateJobObjectW(0, 0); JOBOBJECT_EXTENDED_LIMIT_INFORMATION j = {};   // si la fenetre plante, le serveur s'arrete ; les applis lancees, non
  j.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK; SetInformationJobObject(job, JobObjectExtendedLimitInformation, &j, sizeof j);
  WNDCLASSEXW k = {sizeof k}; k.lpfnWndProc = proc; k.hInstance = hi; k.lpszClassName = CLASSE; k.hCursor = LoadCursor(0, IDC_ARROW);
  k.hIcon = LoadIconW(hi, MAKEINTRESOURCEW(1)); k.hIconSm = (HICON)LoadImageW(hi, MAKEINTRESOURCEW(1), IMAGE_ICON, GetSystemMetrics(SM_CXSMICON), GetSystemMetrics(SM_CYSMICON), 0); RegisterClassExW(&k);
  int d = GetDpiForSystem(), l = MulDiv(960, d, 96), h = MulDiv(720, d, 96); RECT z; SystemParametersInfoW(SPI_GETWORKAREA, 0, &z, 0); h = std::min(h, (int)(z.bottom - z.top));
  fen = CreateWindowExW(0, CLASSE, NOM, WS_OVERLAPPEDWINDOW, z.left + (z.right - z.left - l) / 2, z.top + (z.bottom - z.top - h) / 2, l, h, 0, 0, hi, 0);
  BOOL sombre = TRUE; DwmSetWindowAttribute(fen, 20, &sombre, sizeof sombre);
  barreCreee = RegisterWindowMessageW(L"TaskbarCreated");
  ico.cbSize = sizeof ico; ico.hWnd = fen; ico.uID = 1; ico.uFlags = NIF_ICON | NIF_MESSAGE | NIF_TIP; ico.uCallbackMessage = WM_ICONE; ico.hIcon = k.hIconSm; lstrcpyW(ico.szTip, NOM); icone(NIM_ADD);
  lancerFils(); SetTimer(fen, T_PORT, 300, 0); SetTimer(fen, T_FILS, 2000, 0); if (!muet) montrer();
  MSG m; while (GetMessageW(&m, 0, 0, 0) > 0) { TranslateMessage(&m); DispatchMessageW(&m); }
  CloseHandle(job); return 0;
}
