import ctypes as C, sys, time, os
parent, children = int(sys.argv[1]), [int(x) for x in sys.argv[2:]]
api = C.CDLL(os.environ["STEAM_API_DLL"])
U64, VP, B = C.c_uint64, C.c_void_p, C.c_bool
def f(name, res, *args):
    fn = getattr(api, name); fn.restype = res; fn.argtypes = list(args); return fn
if not f("SteamAPI_Init", B)(): sys.exit("SteamAPI_Init failed")
client = f("SteamClient", VP)()
user, pipe = f("SteamAPI_GetHSteamUser", C.c_int)(), f("SteamAPI_GetHSteamPipe", C.c_int)()
ugc = f("SteamAPI_SteamUGC_v014", VP)()
utils = f("SteamAPI_SteamUtils_v009", VP)()
if not ugc or not utils: sys.exit("no UGC/utils interface")
run = f("SteamAPI_RunCallbacks", None)
done = f("SteamAPI_ISteamUtils_IsAPICallCompleted", B, VP, U64, C.POINTER(B))
result = f("SteamAPI_ISteamUtils_GetAPICallResult", B, VP, U64, VP, C.c_int, C.c_int, C.POINTER(B))
add = f("SteamAPI_ISteamUGC_AddDependency", U64, VP, U64, U64)
for child in children:
    call = add(ugc, parent, child); failed = B(False)
    for _ in range(600):
        run()
        if done(utils, call, C.byref(failed)): break
        time.sleep(0.1)
    buf = C.create_string_buffer(24)   # AddUGCDependencyResult_t: EResult, parent u64, child u64
    ok = result(utils, call, buf, 24, 3412, C.byref(failed))
    print(child, "ok" if ok and not failed.value else "call failed", "EResult", int.from_bytes(buf.raw[0:4], "little"))
f("SteamAPI_Shutdown", None)()
