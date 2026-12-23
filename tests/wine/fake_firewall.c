/* A stand-in for the Windows firewall. It knows two rules, one that blocks the exe and one of another program, and with
   C:\fw_have also the program's own rule, switched off. What is changed is written to C:\fw.log. */
#define COBJMACROS
#define INITGUID
#include <windows.h>
#include <netfw.h>
#include <stdio.h>
static void say(const char *f, const char *n, const wchar_t *s, int i) { FILE *l = fopen("C:\\fw.log", "a"); if (s) fprintf(l, f, n, s); else fprintf(l, f, n, i); fclose(l); }
typedef struct { INetFwRule i; const char *n; const wchar_t *name, *app; NET_FW_ACTION act; } Rule;
static ULONG WINAPI one(void *t) { return 1; }
static HRESULT WINAPI r_qi(INetFwRule *t, REFIID g, void **o) { *o = t; return S_OK; }
static HRESULT str(BSTR *o, const wchar_t *s) { *o = SysAllocString(s); return S_OK; }
static HRESULT WINAPI r_name(INetFwRule *t, BSTR *o) { return str(o, ((Rule *)t)->name); }
static HRESULT WINAPI r_app(INetFwRule *t, BSTR *o) { return str(o, ((Rule *)t)->app); }
static HRESULT WINAPI r_dir(INetFwRule *t, NET_FW_RULE_DIRECTION *o) { *o = NET_FW_RULE_DIR_IN; return S_OK; }
static HRESULT WINAPI r_act(INetFwRule *t, NET_FW_ACTION *o) { *o = ((Rule *)t)->act; return S_OK; }
#define TEXT(f, w) static HRESULT WINAPI f(INetFwRule *t, BSTR s) { say("%s " w "=%ls\n", ((Rule *)t)->n, s, 0); return S_OK; }
#define NUM(f, w, T) static HRESULT WINAPI f(INetFwRule *t, T v) { say("%s " w "=%d\n", ((Rule *)t)->n, 0, (int)v); return S_OK; }
TEXT(s_name, "name") TEXT(s_desc, "text") TEXT(s_app, "app") TEXT(s_from, "from")
NUM(s_on, "on", VARIANT_BOOL) NUM(s_dir, "dir", NET_FW_RULE_DIRECTION) NUM(s_act, "action", NET_FW_ACTION) NUM(s_prof, "profiles", LONG)
static INetFwRuleVtbl RV = { .QueryInterface = r_qi, .AddRef = (void *)one, .Release = (void *)one, .get_Name = r_name, .get_ApplicationName = r_app, .get_Direction = r_dir, .get_Action = r_act,
  .put_Name = s_name, .put_Description = s_desc, .put_ApplicationName = s_app, .put_RemoteAddresses = s_from, .put_Enabled = s_on, .put_Direction = s_dir, .put_Action = s_act, .put_Profiles = s_prof };
static Rule L[] = { { { &RV }, "blocking", L"cookie remote", L"c:\\COOKIE remote.exe", NET_FW_ACTION_BLOCK }, { { &RV }, "other", L"Cookie Remote", L"C:\\other.exe", NET_FW_ACTION_BLOCK }, { { &RV }, "own", L"Cookie Remote", L"C:\\Cookie Remote.exe", NET_FW_ACTION_ALLOW } }, fresh = { { &RV }, "new", L"", L"", 0 };
static int at, all;
static HRESULT WINAPI e_qi(void *t, REFIID g, void **o) { *o = t; return S_OK; }
static HRESULT WINAPI e_next(IEnumVARIANT *t, ULONG n, VARIANT *v, ULONG *got) { if (at >= all) { *got = 0; return S_FALSE; } V_VT(v) = VT_DISPATCH; V_DISPATCH(v) = (IDispatch *)&L[at++]; *got = 1; return S_OK; }
static IEnumVARIANTVtbl EV = { .QueryInterface = (void *)e_qi, .AddRef = (void *)one, .Release = (void *)one, .Next = e_next };
static IEnumVARIANT E = { &EV };
static HRESULT WINAPI l_enum(INetFwRules *t, IUnknown **o) { at = 0; *o = (IUnknown *)&E; return S_OK; }
static HRESULT WINAPI l_add(INetFwRules *t, INetFwRule *r) { say("%s added=%d\n", ((Rule *)r)->n, 0, 1); return S_OK; }
static INetFwRulesVtbl LV = { .QueryInterface = (void *)e_qi, .AddRef = (void *)one, .Release = (void *)one, .Add = l_add, .get__NewEnum = l_enum };
static INetFwRules Rs = { &LV };
static HRESULT WINAPI p_rules(INetFwPolicy2 *t, INetFwRules **o) { *o = &Rs; return S_OK; }
static INetFwPolicy2Vtbl PV = { .QueryInterface = (void *)e_qi, .AddRef = (void *)one, .Release = (void *)one, .get_Rules = p_rules };
static INetFwPolicy2 P = { &PV };
static HRESULT WINAPI f_new(IClassFactory *t, IUnknown *u, REFIID g, void **o);
static IClassFactoryVtbl FV = { .QueryInterface = (void *)e_qi, .AddRef = (void *)one, .Release = (void *)one, .CreateInstance = f_new, .LockServer = (void *)one };
static IClassFactory FP = { &FV }, FR = { &FV };
static HRESULT WINAPI f_new(IClassFactory *t, IUnknown *u, REFIID g, void **o) { all = GetFileAttributesA("C:\\fw_have") == INVALID_FILE_ATTRIBUTES ? 2 : 3; *o = t == &FP ? (void *)&P : (void *)&fresh; return S_OK; }
__declspec(dllexport) HRESULT WINAPI DllGetClassObject(REFCLSID c, REFIID g, void **o) { *o = IsEqualGUID(c, &CLSID_NetFwPolicy2) ? &FP : &FR; return S_OK; }
