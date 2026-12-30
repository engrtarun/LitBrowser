#pragma once

#include <stddef.h>

#define LIT_ENGINE_API __declspec(dllexport)

#ifdef __cplusplus
extern "C" {
#endif

// Starts a WebView2 host inside `parent_hwnd` below a top inset of
// `top_inset_logical` DIPs. Must be called on the window's UI thread.
LIT_ENGINE_API int lit_engine_start(void* parent_hwnd, int top_inset_logical);

// `utf8_url` need not be NUL terminated; `len` bytes are used.
LIT_ENGINE_API int lit_engine_navigate(const char* utf8_url, size_t len);
LIT_ENGINE_API void lit_engine_set_inset(int top_inset_logical);
LIT_ENGINE_API int lit_engine_suspend(void);
LIT_ENGINE_API int lit_engine_resume(void);

// Return the UTF-8 byte length needed (excluding NUL). Buffers are always NUL
// terminated when buf_cap > 0.
LIT_ENGINE_API int lit_engine_get_url(char* buf, int buf_cap);
LIT_ENGINE_API int lit_engine_get_title(char* buf, int buf_cap);

LIT_ENGINE_API int lit_engine_is_ready(void);
LIT_ENGINE_API void lit_engine_close(void);

#ifdef __cplusplus
}
#endif
