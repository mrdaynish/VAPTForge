// VAPTForge desktop host. Run only the bundled Python runtime.
#define WIN32_LEAN_AND_MEAN
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0A00
#endif
#include <windows.h>
#include <wchar.h>
#include <stdio.h>

typedef int (__cdecl *PythonMain)(int, wchar_t **);
static int failure(void) {
    fwprintf(stderr,L"VAPTForge cannot load the bundled runtime (Windows error %lu).\nExtract the entire archive or reinstall the application.\n",GetLastError());
    return 1;
}

int wmain(int argc, wchar_t **argv) {
    static wchar_t path[32768];
    DWORD n=GetModuleFileNameW(NULL,path,32768);
    if(!n || n>=32720 || !wcsrchr(path,L'\\')) return failure();
    *wcsrchr(path,L'\\')=0;
    if(!SetCurrentDirectoryW(path) || !SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32|LOAD_LIBRARY_SEARCH_USER_DIRS)) return failure();
    wcscat(path,L"\\runtime");
    if(!AddDllDirectory(path)) return failure();
    wcscat(path,L"\\python313.dll");
    HMODULE dll=LoadLibraryExW(path,NULL,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_SYSTEM32);
    if(!dll) return failure();
    PythonMain run=(PythonMain)GetProcAddress(dll,"Py_Main");
    if(!run) return failure();
    SetConsoleTitleW(L"VAPTForge 4.0 | Local workspace");
    wchar_t *args[]={argv[0],L"-I",L"-B",L"-m",L"vaptforge.desktop",L"--no-browser",NULL};
    int quiet=argc==2 && !wcscmp(argv[1],L"--no-browser");
    int result=run(quiet?6:5,args);
    if(result && !quiet) {
        fputs("\nStartup failed. See the message above. Press Enter to exit.\n",stderr);
        getchar();
    }
    return result;
}
