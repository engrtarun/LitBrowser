@echo off
setlocal
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
set "WV2=C:\Users\pocot\LIT-Browser\tools\deps\webview2\pkg\build\native"
cl /nologo /std:c++17 /EHsc /LD /O2 /DUNICODE /D_UNICODE /I"%WV2%\include" lit_engine.cpp /Fe:lit_engine.dll /link /LIBPATH:"%WV2%\x64" WebView2LoaderStatic.lib ole32.lib oleaut32.lib user32.lib gdi32.lib shell32.lib comctl32.lib advapi32.lib
