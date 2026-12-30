// LIT Browser native WebView2 host (v0.1 spike).
// One top-level Blood (or Win32) window owns the toolbar. Blood presents via a
// DirectComposition swapchain, which composites above Win32 child windows, so the
// WebView2 slot is an owned top-level popup kept synced over the content rect.
#include <windows.h>
#include <commctrl.h>
#include <wrl.h>
#include <WebView2.h>

#include <algorithm>
#include <cstdarg>
#include <cstdio>
#include <fstream>
#include <memory>
#include <string>

#include "lit_engine.h"

using Microsoft::WRL::ComPtr;
using Microsoft::WRL::Callback;

namespace {

constexpr wchar_t kHostClass[] = L"LitWebViewHost";
constexpr UINT_PTR kSubclassId = 0x4C4954;

std::shared_ptr<struct Engine> g_engine;
std::wstring g_log_path;

std::wstring local_app_data() {
    wchar_t buf[MAX_PATH];
    DWORD n = GetEnvironmentVariableW(L"LOCALAPPDATA", buf, MAX_PATH);
    if (n == 0 || n >= MAX_PATH) return L".";
    return std::wstring(buf, n);
}

void log_line(const char* fmt, ...) {
    if (g_log_path.empty()) {
        std::wstring base = local_app_data() + L"\\LIT-Browser";
        CreateDirectoryW(base.c_str(), nullptr);
        CreateDirectoryW((base + L"\\logs").c_str(), nullptr);
        g_log_path = base + L"\\logs\\engine.log";
    }
    char line[1024];
    va_list ap;
    va_start(ap, fmt);
    _vsnprintf_s(line, sizeof(line), _TRUNCATE, fmt, ap);
    va_end(ap);
    SYSTEMTIME st;
    GetLocalTime(&st);
    std::ofstream f(g_log_path, std::ios::app);
    if (f) {
        f << st.wHour << ":" << st.wMinute << ":" << st.wSecond << "." << st.wMilliseconds
          << " " << line << "\n";
    }
}

std::wstring widen_utf8(const char* s, size_t len) {
    if (!s || len == 0) return {};
    int n = MultiByteToWideChar(CP_UTF8, 0, s, static_cast<int>(len), nullptr, 0);
    if (n <= 0) return {};
    std::wstring out(static_cast<size_t>(n), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, s, static_cast<int>(len), out.data(), n);
    return out;
}

int copy_utf8(const std::wstring& w, char* buf, int cap) {
    int need = WideCharToMultiByte(CP_UTF8, 0, w.c_str(), static_cast<int>(w.size()), nullptr, 0, nullptr, nullptr);
    if (buf && cap > 0) {
        int written = WideCharToMultiByte(CP_UTF8, 0, w.c_str(), static_cast<int>(w.size()), buf, cap - 1, nullptr, nullptr);
        buf[written > 0 ? written : 0] = '\0';
    }
    return need;
}

std::wstring take_com_string(LPWSTR p) {
    if (!p) return {};
    std::wstring s(p);
    CoTaskMemFree(p);
    return s;
}

struct Engine : std::enable_shared_from_this<Engine> {
    HWND parent = nullptr;
    HWND child = nullptr;
    ComPtr<ICoreWebView2Environment> env;
    ComPtr<ICoreWebView2Controller> controller;
    ComPtr<ICoreWebView2> webview;
    int inset_logical = 150;
    bool ready = false;
    bool closing = false;
    std::wstring pending_url;
    std::wstring current_url;
    std::wstring title;

    RECT inset_px() const {
        RECT rc{};
        if (parent) GetClientRect(parent, &rc);
        UINT dpi = parent ? GetDpiForWindow(parent) : 96;
        int inset = MulDiv(inset_logical, static_cast<int>(dpi), 96);
        return RECT{0, inset, rc.right, rc.bottom};
    }

    void layout() {
        if (!parent || !IsWindow(parent)) return;
        RECT content = inset_px();
        int w = std::max<int>(0, content.right - content.left);
        int h = std::max<int>(0, content.bottom - content.top);
        if (child && IsWindow(child)) {
            POINT origin{0, 0};
            ClientToScreen(parent, &origin);
            bool iconic = IsIconic(parent) != FALSE;
            SetWindowPos(child, HWND_TOP, origin.x + content.left, origin.y + content.top, w, h,
                         SWP_NOACTIVATE | (iconic ? SWP_HIDEWINDOW : SWP_SHOWWINDOW));
        }
        if (controller) {
            RECT b{0, 0, w, h};
            controller->put_Bounds(b);
        }
    }

    void create_child() {
        WNDCLASSW wc{};
        wc.lpfnWndProc = &Engine::child_proc;
        wc.hInstance = GetModuleHandleW(nullptr);
        wc.lpszClassName = kHostClass;
        wc.hCursor = LoadCursorW(nullptr, IDC_ARROW);
        wc.hbrBackground = reinterpret_cast<HBRUSH>(COLOR_WINDOW + 1);
        RegisterClassW(&wc);  // ok if already registered

        RECT content = inset_px();
        int w = std::max<int>(1, content.right);
        int h = std::max<int>(1, content.bottom - content.top);
        POINT origin{0, 0};
        ClientToScreen(parent, &origin);
        // hwndParent on a WS_POPUP window sets its owner: stays above Blood and
        // hides/destroys with it, while remaining a separate composition target.
        child = CreateWindowExW(WS_EX_TOOLWINDOW, kHostClass, L"",
                                WS_POPUP | WS_VISIBLE | WS_CLIPCHILDREN | WS_CLIPSIBLINGS,
                                origin.x + content.left, origin.y + content.top, w, h,
                                parent, nullptr, GetModuleHandleW(nullptr), this);
        if (!child) {
            log_line("CreateWindowEx host failed err=%lu", GetLastError());
            return;
        }
        SetWindowSubclass(parent, &Engine::parent_proc, kSubclassId,
                          reinterpret_cast<DWORD_PTR>(this));
        layout();
    }

    void ensure_environment() {
        std::wstring folder = local_app_data() + L"\\LIT-Browser\\WebView2";
        CreateDirectoryW((local_app_data() + L"\\LIT-Browser").c_str(), nullptr);
        CreateDirectoryW(folder.c_str(), nullptr);

        std::weak_ptr<Engine> weak = shared_from_this();
        HRESULT hr = CreateCoreWebView2EnvironmentWithOptions(
            nullptr, folder.c_str(), nullptr,
            Callback<ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler>(
                [weak](HRESULT result, ICoreWebView2Environment* created) -> HRESULT {
                    if (auto self = weak.lock()) self->on_environment(result, created);
                    return S_OK;
                })
                .Get());
        if (FAILED(hr)) {
            log_line("CreateCoreWebView2EnvironmentWithOptions failed hr=0x%08lx", hr);
        }
    }

    void on_environment(HRESULT result, ICoreWebView2Environment* created) {
        if (closing) return;
        if (FAILED(result) || !created) {
            log_line("environment failed hr=0x%08lx", result);
            return;
        }
        env = created;
        if (!child || !IsWindow(child)) {
            log_line("environment ready but child hwnd missing");
            return;
        }
        std::weak_ptr<Engine> weak = shared_from_this();
        HRESULT hr = env->CreateCoreWebView2Controller(
            child,
            Callback<ICoreWebView2CreateCoreWebView2ControllerCompletedHandler>(
                [weak](HRESULT r, ICoreWebView2Controller* c) -> HRESULT {
                    if (auto self = weak.lock()) self->on_controller(r, c);
                    return S_OK;
                })
                .Get());
        if (FAILED(hr)) log_line("CreateCoreWebView2Controller call failed hr=0x%08lx", hr);
    }

    void on_controller(HRESULT result, ICoreWebView2Controller* created) {
        if (closing) {
            if (created) created->Close();
            return;
        }
        if (FAILED(result) || !created) {
            log_line("controller failed hr=0x%08lx", result);
            return;
        }
        controller = created;
        controller->get_CoreWebView2(&webview);
        if (!webview) {
            log_line("controller has no CoreWebView2");
            return;
        }
        controller->put_IsVisible(TRUE);
        layout();

        ComPtr<ICoreWebView2Settings> settings;
        if (SUCCEEDED(webview->get_Settings(&settings)) && settings) {
            settings->put_IsStatusBarEnabled(FALSE);
            settings->put_AreDefaultContextMenusEnabled(TRUE);
            settings->put_IsZoomControlEnabled(TRUE);
        }

        std::weak_ptr<Engine> weak = shared_from_this();
        webview->add_SourceChanged(
            Callback<ICoreWebView2SourceChangedEventHandler>(
                [weak](ICoreWebView2*, ICoreWebView2SourceChangedEventArgs*) -> HRESULT {
                    if (auto self = weak.lock()) {
                        LPWSTR url = nullptr;
                        if (self->webview && SUCCEEDED(self->webview->get_Source(&url))) {
                            self->current_url = take_com_string(url);
                        }
                    }
                    return S_OK;
                })
                .Get(),
            nullptr);
        webview->add_DocumentTitleChanged(
            Callback<ICoreWebView2DocumentTitleChangedEventHandler>(
                [weak](ICoreWebView2*, IUnknown*) -> HRESULT {
                    if (auto self = weak.lock()) {
                        LPWSTR t = nullptr;
                        if (self->webview && SUCCEEDED(self->webview->get_DocumentTitle(&t))) {
                            self->title = take_com_string(t);
                        }
                    }
                    return S_OK;
                })
                .Get(),
            nullptr);
        webview->add_NavigationCompleted(
            Callback<ICoreWebView2NavigationCompletedEventHandler>(
                [weak](ICoreWebView2*, ICoreWebView2NavigationCompletedEventArgs* args) -> HRESULT {
                    if (auto self = weak.lock()) {
                        BOOL ok = FALSE;
                        COREWEBVIEW2_WEB_ERROR_STATUS status = COREWEBVIEW2_WEB_ERROR_STATUS_UNKNOWN;
                        if (args) {
                            args->get_IsSuccess(&ok);
                            args->get_WebErrorStatus(&status);
                        }
                        log_line("navigation completed ok=%d status=%d", ok, static_cast<int>(status));
                    }
                    return S_OK;
                })
                .Get(),
            nullptr);
        webview->add_NewWindowRequested(
            Callback<ICoreWebView2NewWindowRequestedEventHandler>(
                [weak](ICoreWebView2*, ICoreWebView2NewWindowRequestedEventArgs* args) -> HRESULT {
                    auto self = weak.lock();
                    if (!self || !args) return S_OK;
                    LPWSTR uri = nullptr;
                    args->get_Uri(&uri);
                    std::wstring target = take_com_string(uri);
                    args->put_Handled(TRUE);
                    if (!target.empty()) {
                        self->pending_url = target;
                        if (self->webview) self->webview->Navigate(target.c_str());
                    }
                    log_line("NewWindowRequested handled in same tab");
                    return S_OK;
                })
                .Get(),
            nullptr);
        webview->add_ProcessFailed(
            Callback<ICoreWebView2ProcessFailedEventHandler>(
                [](ICoreWebView2*, ICoreWebView2ProcessFailedEventArgs* args) -> HRESULT {
                    COREWEBVIEW2_PROCESS_FAILED_KIND kind = COREWEBVIEW2_PROCESS_FAILED_KIND_BROWSER_PROCESS_EXITED;
                    if (args) args->get_ProcessFailedKind(&kind);
                    log_line("process failed kind=%d", static_cast<int>(kind));
                    return S_OK;
                })
                .Get(),
            nullptr);

        ready = true;
        if (!pending_url.empty()) {
            webview->Navigate(pending_url.c_str());
        }
        log_line("controller ready");
    }

    void close_controller() {
        if (controller) {
            controller->Close();
            controller.Reset();
        }
        webview.Reset();
        env.Reset();
        ready = false;
    }

    void shutdown(bool parent_destroyed) {
        closing = true;
        if (!parent_destroyed && parent && IsWindow(parent)) {
            RemoveWindowSubclass(parent, &Engine::parent_proc, kSubclassId);
        }
        close_controller();
        if (!parent_destroyed && child && IsWindow(child)) {
            DestroyWindow(child);
        }
        child = nullptr;
        parent = nullptr;
    }

    // Parent window subclass tracks resize/DPI and parent destruction.
    static LRESULT CALLBACK parent_proc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp,
                                        UINT_PTR id, DWORD_PTR ref) {
        auto* self = reinterpret_cast<Engine*>(ref);
        switch (msg) {
            case WM_SIZE:
            case WM_MOVE:
            case WM_SHOWWINDOW:
            case WM_WINDOWPOSCHANGED:
            case WM_DPICHANGED:
                if (self && self->child) self->layout();
                break;
            case WM_NCDESTROY: {
                RemoveWindowSubclass(hwnd, &Engine::parent_proc, id);
                if (self) {
                    self->closing = true;
                    if (self->controller) {
                        self->controller->Close();
                        self->controller.Reset();
                    }
                    self->webview.Reset();
                    self->env.Reset();
                    self->ready = false;
                    self->child = nullptr;  // destroyed by the parent window
                    self->parent = nullptr;
                }
                return DefSubclassProc(hwnd, msg, wp, lp);
            }
            default:
                break;
        }
        return DefSubclassProc(hwnd, msg, wp, lp);
    }

    static LRESULT CALLBACK child_proc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
        auto* self = reinterpret_cast<Engine*>(GetWindowLongPtrW(hwnd, GWLP_USERDATA));
        switch (msg) {
            case WM_NCCREATE: {
                auto* cs = reinterpret_cast<CREATESTRUCTW*>(lp);
                SetWindowLongPtrW(hwnd, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(cs->lpCreateParams));
                return TRUE;
            }
            case WM_SIZE:
                if (self && self->controller) {
                    RECT b{0, 0, LOWORD(lp), HIWORD(lp)};
                    self->controller->put_Bounds(b);
                }
                return 0;
            case WM_SETFOCUS:
                if (self && self->controller) {
                    self->controller->MoveFocus(COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC);
                }
                return 0;
            case WM_ERASEBKGND:
                return 1;
            default:
                break;
        }
        return DefWindowProcW(hwnd, msg, wp, lp);
    }
};

}  // namespace

extern "C" int lit_engine_start(void* parent_hwnd, int top_inset_logical) {
    HWND parent = static_cast<HWND>(parent_hwnd);
    if (!parent || !IsWindow(parent)) return 1;

    HRESULT co = CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);
    if (FAILED(co) && co != RPC_E_CHANGED_MODE) {
        log_line("CoInitializeEx failed hr=0x%08lx", co);
        return 2;
    }
    if (co == RPC_E_CHANGED_MODE) {
        log_line("warning: COM already initialized in non-STA mode; WebView2 may fail");
    }

    if (g_engine) {
        g_engine->shutdown(false);
        g_engine.reset();
    }
    auto e = std::make_shared<Engine>();
    e->parent = parent;
    e->inset_logical = top_inset_logical > 0 ? top_inset_logical : 150;
    g_engine = e;
    e->create_child();
    if (!e->child) return 3;
    e->ensure_environment();
    log_line("started parent=%p child=%p inset=%d", parent, e->child, e->inset_logical);
    return 0;
}

extern "C" int lit_engine_navigate(const char* utf8_url, size_t len) {
    if (!g_engine) return 1;
    std::wstring url = widen_utf8(utf8_url, len);
    if (url.empty()) return 2;
    g_engine->pending_url = url;
    if (g_engine->webview) {
        HRESULT hr = g_engine->webview->Navigate(url.c_str());
        return SUCCEEDED(hr) ? 0 : 3;
    }
    return 0;  // controller not ready yet; navigate on ready
}

extern "C" void lit_engine_set_inset(int top_inset_logical) {
    if (!g_engine) return;
    g_engine->inset_logical = top_inset_logical > 0 ? top_inset_logical : 0;
    g_engine->layout();
}

extern "C" int lit_engine_suspend(void) {
    if (!g_engine || !g_engine->webview || !g_engine->controller) return 1;
    g_engine->controller->put_IsVisible(FALSE);
    ComPtr<ICoreWebView2_3> wv3;
    if (FAILED(g_engine->webview.As(&wv3)) || !wv3) return 2;
    HRESULT hr = wv3->TrySuspend(
        Callback<ICoreWebView2TrySuspendCompletedHandler>(
            [](HRESULT r, BOOL success) -> HRESULT {
                log_line("TrySuspend hr=0x%08lx success=%d", r, success);
                return S_OK;
            })
            .Get());
    return SUCCEEDED(hr) ? 0 : 3;
}

extern "C" int lit_engine_resume(void) {
    if (!g_engine || !g_engine->webview || !g_engine->controller) return 1;
    ComPtr<ICoreWebView2_3> wv3;
    if (SUCCEEDED(g_engine->webview.As(&wv3)) && wv3) {
        wv3->Resume();
    }
    g_engine->controller->put_IsVisible(TRUE);
    return 0;
}

extern "C" int lit_engine_get_url(char* buf, int buf_cap) {
    if (!g_engine) return -1;
    return copy_utf8(g_engine->current_url, buf, buf_cap);
}

extern "C" int lit_engine_get_title(char* buf, int buf_cap) {
    if (!g_engine) return -1;
    return copy_utf8(g_engine->title, buf, buf_cap);
}

extern "C" int lit_engine_is_ready(void) {
    return g_engine && g_engine->ready ? 1 : 0;
}

extern "C" void lit_engine_close(void) {
    if (!g_engine) return;
    log_line("closing engine");
    g_engine->shutdown(false);
    g_engine.reset();
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(GetModuleHandleW(nullptr));
    return TRUE;
}
