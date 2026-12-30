"""Start a throwaway Xvfb, hand out a libX11 connection, and tear it down."""
import ctypes
import subprocess
import time

DISPLAYS = [":97", ":98", ":99"]
SCREEN = "3840x1024x24"


class X:
    def __init__(self):
        for name in DISPLAYS:
            srv = subprocess.Popen(
                ["Xvfb", name, "-screen", "0", SCREEN],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(50):
                try:
                    self.dpy = self._open(name)
                    self.display_name = name
                    self.srv = srv
                    return
                except OSError:
                    time.sleep(0.1)
            srv.terminate()
            srv.wait(timeout=10)
        raise RuntimeError("no free Xvfb display")

    def _open(self, name):
        lib = ctypes.CDLL("libX11.so.6")
        lib.XOpenDisplay.restype = ctypes.c_void_p
        lib.XOpenDisplay.argtypes = [ctypes.c_char_p]
        d = lib.XOpenDisplay(name.encode())
        if not d:
            raise OSError("no display")
        lib.XDefaultRootWindow.restype = ctypes.c_ulong
        lib.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        lib.XInternAtom.restype = ctypes.c_ulong
        lib.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        lib.XGetWindowProperty.restype = ctypes.c_int
        lib.XGetWindowProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong,
                                           ctypes.c_long, ctypes.c_long, ctypes.c_int,
                                           ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong),
                                           ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_ulong),
                                           ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_void_p)]
        lib.XChangeProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong,
                                        ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_long]
        lib.XSelectInput.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong]
        lib.XNextEvent.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        lib.XConnectionNumber.restype = ctypes.c_int
        lib.XConnectionNumber.argtypes = [ctypes.c_void_p]
        lib.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.lib = lib
        self.root = lib.XDefaultRootWindow(d)
        return d

    def atom(self, name):
        return self.lib.XInternAtom(self.dpy, name.encode(), 0)

    def set_card32(self, name, values):
        # This Xvfb reads format-32 writes as 8-byte slots, so write u64s.
        buf = (ctypes.c_uint64 * len(values))(*values)
        self.lib.XChangeProperty(self.dpy, self.root, self.atom(name), self.atom("CARD32"),
                                 32, 0, buf, len(values))
        self.lib.XSync(self.dpy, 0)

    def get_card32(self, name):
        t = ctypes.c_ulong(); f = ctypes.c_int(); n = ctypes.c_ulong()
        ba = ctypes.c_ulong(); d = ctypes.c_void_p()
        rc = self.lib.XGetWindowProperty(self.dpy, self.root, self.atom(name), 0, 64, 0, 0,
                                         ctypes.byref(t), ctypes.byref(f), ctypes.byref(n),
                                         ctypes.byref(ba), ctypes.byref(d))
        if rc or not d.value:
            return None
        vals = list(ctypes.cast(d, ctypes.POINTER(ctypes.c_uint32))[:n.value])
        self.lib.XFree(d)
        return vals

    def fd(self):
        return self.lib.XConnectionNumber(self.dpy)

    def close(self):
        try:
            self.lib.XCloseDisplay(self.dpy)
        except Exception:
            pass
        self.srv.terminate()
        self.srv.wait(timeout=10)