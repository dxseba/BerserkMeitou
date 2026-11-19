import ctypes as C, sys, time
item = int(sys.argv[1])
api = C.CDLL(r"C:\Program Files (x86)\Steam\steamapps\common\Kenshi\steam_api64.dll")
U64, VP, B = C.c_uint64, C.c_void_p, C.c_bool
def f(name, res, *args):
    fn = getattr(api, name); fn.restype = res; fn.argtypes = list(args); return fn
if not f("SteamAPI_Init", B)(): sys.exit("SteamAPI_Init failed")
client = f("SteamClient", VP)()
user, pipe = f("SteamAPI_GetHSteamUser", C.c_int)(), f("SteamAPI_GetHSteamPipe", C.c_int)()
ugc = f("SteamAPI_ISteamClient_GetISteamUGC", VP, VP, C.c_int, C.c_int, C.c_char_p)(client, user, pipe, b"STEAMUGC_INTERFACE_VERSION008")
utils = f("SteamAPI_ISteamClient_GetISteamUtils", VP, VP, C.c_int, C.c_char_p)(client, pipe, b"SteamUtils008")
run = f("SteamAPI_RunCallbacks", None)
done = f("SteamAPI_ISteamUtils_IsAPICallCompleted", B, VP, U64, C.POINTER(B))
result = f("SteamAPI_ISteamUtils_GetAPICallResult", B, VP, U64, VP, C.c_int, C.c_int, C.POINTER(B))
ids = (U64 * 1)(item)
q = f("SteamAPI_ISteamUGC_CreateQueryUGCDetailsRequest", U64, VP, C.POINTER(U64), C.c_uint32)(ugc, ids, 1)
call = f("SteamAPI_ISteamUGC_SendQueryUGCRequest", U64, VP, U64)(ugc, q)
failed = B(False)
for _ in range(600):
    run()
    if done(utils, call, C.byref(failed)): break
    time.sleep(0.1)
buf = C.create_string_buffer(64)
print("query ok", result(utils, call, buf, 64, 3401, C.byref(failed)), "failed", failed.value)
# SteamUGCDetails_t: read raw and print key fields by known offsets (id u64 @0, result i32 @8, file type @12, creator app @16, consumer app @20, title char[129] @24, desc char[8000] @153 ...)
det = C.create_string_buffer(10000)
ok = f("SteamAPI_ISteamUGC_GetQueryUGCResult", B, VP, U64, C.c_uint32, VP)(ugc, q, 0, det)
raw = det.raw
print("details ok", ok, "id", int.from_bytes(raw[0:8], "little"), "result", int.from_bytes(raw[8:12], "little"), "consumer app", int.from_bytes(raw[20:24], "little"))
print("title", raw[24:153].split(b"\0")[0].decode(errors="replace"))
# after description (8000 bytes at 153 -> 8153), aligned: owner u64 @8160, time created u32 @8168, updated @8172, added @8176, visibility i32 @8180
print("visibility", int.from_bytes(raw[8180:8184], "little"), "banned", raw[8184])
f("SteamAPI_Shutdown", None)()
