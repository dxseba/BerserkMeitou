import ctypes as C, sys, time, os
item = int(sys.argv[1])
api = C.CDLL(os.environ["STEAM_API_DLL"])
U64, VP, B = C.c_uint64, C.c_void_p, C.c_bool
def f(name, res, *args):
    fn = getattr(api, name); fn.restype = res; fn.argtypes = list(args); return fn
if not f("SteamAPI_Init", B)(): sys.exit("SteamAPI_Init failed")
ugc, utils = f("SteamAPI_SteamUGC_v014", VP)(), f("SteamAPI_SteamUtils_v009", VP)()
run = f("SteamAPI_RunCallbacks", None)
done = f("SteamAPI_ISteamUtils_IsAPICallCompleted", B, VP, U64, C.POINTER(B))
ids = (U64 * 1)(item)
q = f("SteamAPI_ISteamUGC_CreateQueryUGCDetailsRequest", U64, VP, C.POINTER(U64), C.c_uint32)(ugc, ids, 1)
f("SteamAPI_ISteamUGC_SetReturnChildren", B, VP, U64, B)(ugc, q, True)
call = f("SteamAPI_ISteamUGC_SendQueryUGCRequest", U64, VP, U64)(ugc, q)
failed = B(False)
for _ in range(600):
    run()
    if done(utils, call, C.byref(failed)): break
    time.sleep(0.1)
children = (U64 * 16)()
ok = f("SteamAPI_ISteamUGC_GetQueryUGCChildren", B, VP, U64, C.c_uint32, C.POINTER(U64), C.c_uint32)(ugc, q, 0, children, 16)
print("children ok", ok, [c for c in children if c])
f("SteamAPI_Shutdown", None)()
