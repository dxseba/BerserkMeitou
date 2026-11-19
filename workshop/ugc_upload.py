import ctypes as C, sys, time, os
title, desc_file, content, preview = sys.argv[1:5]
existing = int(sys.argv[5]) if len(sys.argv) > 5 else 0
api = C.CDLL(r"C:\Program Files (x86)\Steam\steamapps\common\Kenshi\steam_api64.dll")
U64, VP, B = C.c_uint64, C.c_void_p, C.c_bool
def f(name, res, *args):
    fn = getattr(api, name); fn.restype = res; fn.argtypes = list(args); return fn
if not f("SteamAPI_Init", B)(): sys.exit("SteamAPI_Init failed (is Steam running and signed in?)")
client = f("SteamClient", VP)()
user, pipe = f("SteamAPI_GetHSteamUser", C.c_int)(), f("SteamAPI_GetHSteamPipe", C.c_int)()
ugc = f("SteamAPI_ISteamClient_GetISteamUGC", VP, VP, C.c_int, C.c_int, C.c_char_p)(client, user, pipe, b"STEAMUGC_INTERFACE_VERSION008")
utils = f("SteamAPI_ISteamClient_GetISteamUtils", VP, VP, C.c_int, C.c_char_p)(client, pipe, b"SteamUtils008")
if not ugc or not utils: sys.exit("no UGC/utils interface")
run = f("SteamAPI_RunCallbacks", None)
done = f("SteamAPI_ISteamUtils_IsAPICallCompleted", B, VP, U64, C.POINTER(B))
result = f("SteamAPI_ISteamUtils_GetAPICallResult", B, VP, U64, VP, C.c_int, C.c_int, C.POINTER(B))
def wait(call, cb, size):
    failed = B(False); buf = C.create_string_buffer(size)
    for _ in range(6000):
        run()
        if done(utils, call, C.byref(failed)): break
        time.sleep(0.1)
    else: sys.exit("timed out")
    if not result(utils, call, buf, size, cb, C.byref(failed)) or failed.value: sys.exit(f"call {cb} failed")
    return buf.raw
if existing: item = existing
else:
  r = wait(f("SteamAPI_ISteamUGC_CreateItem", U64, VP, C.c_uint32, C.c_int)(ugc, 233860, 0), 3403, 24)
  eres, item, legal = int.from_bytes(r[0:4],"little"), int.from_bytes(r[8:16],"little"), r[16]
  print("CreateItem result", eres, "id", item, "needs legal agreement", bool(legal)); sys.stdout.flush()
  if eres != 1: sys.exit(1)
h = f("SteamAPI_ISteamUGC_StartItemUpdate", U64, VP, C.c_uint32, U64)(ugc, 233860, item)
s = lambda n: f("SteamAPI_ISteamUGC_" + n, B, VP, U64, C.c_char_p)
ok = [s("SetItemTitle")(ugc, h, title.encode()),
      s("SetItemDescription")(ugc, h, open(desc_file, encoding="utf-8").read().encode()),
      f("SteamAPI_ISteamUGC_SetItemVisibility", B, VP, U64, C.c_int)(ugc, h, int(os.environ.get("UGC_VISIBILITY", "3"))),
      s("SetItemContent")(ugc, h, os.path.abspath(content).encode()),
      s("SetItemPreview")(ugc, h, os.path.abspath(preview).encode())]
print("setters", ok); sys.stdout.flush()
r = wait(f("SteamAPI_ISteamUGC_SubmitItemUpdate", U64, VP, U64, C.c_char_p)(ugc, h, (os.environ.get("UGC_NOTE", "Update").encode())), 3404, 8)
print("Submit result", int.from_bytes(r[0:4],"little"), "needs legal agreement", bool(r[4]))
print(f"https://steamcommunity.com/sharedfiles/filedetails/?id={item}")
f("SteamAPI_Shutdown", None)()
