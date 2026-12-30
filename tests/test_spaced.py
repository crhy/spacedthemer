"""Tests for spaced-workspaces: face detection, config, conky handling, X reads,
and an end-to-end daemon run against a throwaway Xvfb with fake conky/gsettings."""
import importlib.machinery
import importlib.util
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from xharness import X

spec = importlib.util.spec_from_file_location(
    "spaced_workspaces", ROOT / "spaced-workspaces",
    loader=importlib.machinery.SourceFileLoader("spaced_workspaces", str(ROOT / "spaced-workspaces")))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def wait_for(pred, timeout=10.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if pred():
            return True
        time.sleep(0.1)
    return False


class FakeX:
    """The bits of X11 that workspace_info() reads."""

    def __init__(self, screen, ndesk, cur, geom, vp):
        self.screen = screen
        self.props = {"_NET_NUMBER_OF_DESKTOPS": ndesk,
                      "_NET_CURRENT_DESKTOP": cur,
                      "_NET_DESKTOP_GEOMETRY": geom,
                      "_NET_DESKTOP_VIEWPORT": vp}

    def screen_size(self):
        return self.screen

    def get_cardinals(self, name):
        return self.props.get(name)


class WorkspaceInfoTests(unittest.TestCase):
    def test_compiz_cube_grid(self):
        # 4x1 grid of 1920x1080 faces, viewport on the third face
        info = mod.workspace_info(FakeX((1920, 1080), [1], [0], (7680, 1080), (3840, 0)))
        self.assertEqual((info["workspace"], info["total"]), (3, 4))

    def test_compiz_cube_2x2(self):
        # 2x2 grid of 1920x1080 faces, viewport on the second row
        info = mod.workspace_info(FakeX((1920, 1080), [1], [0], (3840, 2160), (0, 1080)))
        self.assertEqual((info["workspace"], info["total"]), (3, 4))

    def test_real_desktops(self):
        # Marco-style: one viewport per desktop, current desktop index
        info = mod.workspace_info(FakeX((1920, 1080), [2], [1], (1920, 1080), [0, 0, 1920, 0]))
        self.assertEqual((info["workspace"], info["total"]), (2, 2))

    def test_single_desktop(self):
        info = mod.workspace_info(FakeX((1920, 1080), None, None, None, None))
        self.assertEqual((info["workspace"], info["total"]), (1, 1))


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_load_config(self):
        path = self.tmp / "config.ini"
        path.write_text(
            "[general]\n"
            "startup_delay = 0\n"
            "debounce_ms = 100\n"
            "[all]\n"
            "conky = /tmp/a.conkyrc\n"
            "    /tmp/b.conkyrc\n"
            "[default]\n"
            "wallpaper = /tmp/wall.jpg\n"
            "[workspace 2]\n"
            "wallpaper = /tmp/w2.jpg\n"
            "wallpaper_options = zoom\n"
            "on_enter = echo hi\n"
        )
        cfg = mod.Config(path)
        self.assertEqual(cfg.general("startup_delay", 3.0), 0)
        self.assertEqual(cfg.general("debounce_ms", 250), 100)
        self.assertEqual(cfg.always_conkys(), ["/tmp/a.conkyrc", "/tmp/b.conkyrc"])
        self.assertEqual(cfg.wallpaper(1), "/tmp/wall.jpg")   # falls back to [default]
        self.assertEqual(cfg.wallpaper(2), "/tmp/w2.jpg")
        self.assertEqual(cfg.wallpaper_options(2), "zoom")
        self.assertEqual(cfg.on_enter(2), "echo hi")
        self.assertEqual(cfg.conkys(2), [])

    def test_missing_config_gives_defaults(self):
        cfg = mod.Config(self.tmp / "nope.ini")
        self.assertEqual(cfg.general("startup_delay", 3.0), 3.0)
        self.assertEqual(cfg.always_conkys(), [])
        self.assertEqual(cfg.conkys(2), [])


class WallpaperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_pick_wallpaper_file(self):
        f = self.tmp / "w.jpg"
        f.write_text("x")
        self.assertEqual(mod.resolve_wallpaper(str(f)), str(f))

    def test_pick_wallpaper_folder_picks_image(self):
        folder = self.tmp / "pics"
        folder.mkdir()
        (folder / "a.jpg").write_text("a")
        (folder / "b.png").write_text("b")
        (folder / "notes.txt").write_text("n")
        for _ in range(20):
            self.assertIn(mod.resolve_wallpaper(str(folder)),
                          {str(folder / "a.jpg"), str(folder / "b.png")})

    def test_pick_wallpaper_empty(self):
        self.assertIsNone(mod.resolve_wallpaper(""))


class FakeProc:
    pid = 424242

    def __init__(self, cmd):
        self.cmd = cmd
        self.alive = True

    def poll(self):
        return None if self.alive else 0

    def wait(self, timeout=None):
        self.alive = False
        return 0


class ConkyManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        conky = self.tmp / "bin" / "conky"
        conky.parent.mkdir()
        conky.write_text("#!/bin/sh\nexec sleep 300\n")
        conky.chmod(0o755)
        c1, c2 = self.tmp / "a.conkyrc", self.tmp / "b.conkyrc"
        c1.write_text("c1\n")
        c2.write_text("c2\n")
        conf = self.tmp / "config.ini"
        conf.write_text("[general]\nconky_command = %s\n" % conky)
        self.conky, self.c1, self.c2 = str(conky), str(c1), str(c2)
        self.mgr = mod.ConkyManager(mod.Config(conf))
        self.procs = []

        def popen(cmd, **kw):
            p = FakeProc(cmd)
            self.procs.append(p)
            return p

        self._saved = (mod.subprocess.Popen, mod.shutil.which, mod.os.killpg,
                       mod.CONKY_LOG, mod.CACHE_DIR)
        mod.subprocess.Popen = popen
        mod.shutil.which = lambda cmd: cmd
        mod.os.killpg = lambda pid, sig: None
        mod.CONKY_LOG = str(self.tmp / "conky.log")
        mod.CACHE_DIR = str(self.tmp / "cache")

    def tearDown(self):
        (mod.subprocess.Popen, mod.shutil.which, mod.os.killpg,
         mod.CONKY_LOG, mod.CACHE_DIR) = self._saved

    def test_start_once_per_path(self):
        self.mgr.apply([self.c1])
        self.mgr.apply([self.c1])
        self.assertEqual(len(self.procs), 1)
        self.assertEqual(self.procs[0].cmd, [self.conky, "-c", self.c1])

    def test_apply_stops_what_the_workspace_does_not_want(self):
        self.mgr.apply([self.c1, self.c2])
        self.mgr.apply([self.c1])
        self.assertFalse(self.procs[1].alive)
        self.assertTrue(self.procs[0].alive)
        self.assertEqual(list(self.mgr.procs), [self.c1])

    def test_stop_all(self):
        self.mgr.apply([self.c1, self.c2])
        self.mgr.stop_all()
        self.assertTrue(all(not p.alive for p in self.procs))
        self.assertEqual(self.mgr.procs, {})


class XDisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xh = X()

    @classmethod
    def tearDownClass(cls):
        cls.xh.close()

    def test_card32_reads_and_face(self):
        self.xh.set_card32("_NET_DESKTOP_GEOMETRY", [7680, 1080])
        self.xh.set_card32("_NET_DESKTOP_VIEWPORT", [3840, 0])
        self.xh.set_card32("_NET_CURRENT_DESKTOP", [0])
        d = mod.X11(self.xh.display_name)
        try:
            self.assertEqual(d.get_cardinals("_NET_DESKTOP_GEOMETRY"), [7680, 1080])
            self.assertEqual(d.get_cardinals("_NET_DESKTOP_VIEWPORT"), [3840, 0])
            self.assertEqual(d.get_cardinals("_NET_CURRENT_DESKTOP"), [0])
            info = mod.workspace_info(d)
            self.assertEqual((info["workspace"], info["total"]), (2, 2))
        finally:
            d.close()


class RunE2ETests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xh = X()
        cls.tmp = Path(tempfile.mkdtemp())
        bin_ = cls.tmp / "bin"
        bin_.mkdir()
        conky = bin_ / "conky"
        conky.write_text(
            "#!/bin/sh\n"
            "printf '%s\\n' \"$$\" > \"$CONKY_PIDFILE\"\n"
            "exec sleep 300\n"
        )
        conky.chmod(0o755)
        gsettings = bin_ / "gsettings"
        rec = cls.tmp / "gsettings.log"
        gsettings.write_text(
            "#!/bin/sh\n"
            "printf '%s\\n' \"$*\" >> \"$GSET_REC\"\n"
        )
        gsettings.chmod(0o755)
        conf = cls.tmp / "config"
        confdir = conf / "spaced-workspaces"
        confdir.mkdir(parents=True)
        (confdir / "config.ini").write_text(
            "[general]\n"
            "startup_delay = 0\n"
            "debounce_ms = 100\n"
            "[default]\n"
            "wallpaper = " + str(cls.tmp / "w1.jpg") + "\n"
            "[workspace 2]\n"
            "wallpaper = " + str(cls.tmp / "w2.jpg") + "\n"
            "conky = " + str(cls.tmp / "c.conkyrc") + "\n"
        )
        (cls.tmp / "w1.jpg").write_text("1")
        (cls.tmp / "w2.jpg").write_text("2")
        (cls.tmp / "c.conkyrc").write_text("own_window_hints = 'undecorated,below'\n")
        cls.cache = cls.tmp / "cache"
        cls.runtime = cls.tmp / "runtime"
        cls.runtime.mkdir()
        cls.env = dict(os.environ,
                       DISPLAY=cls.xh.display_name,
                       XDG_CONFIG_HOME=str(conf),
                       XDG_CACHE_HOME=str(cls.cache),
                       XDG_DATA_HOME=str(cls.tmp / "data"),
                       XDG_RUNTIME_DIR=str(cls.runtime),
                       PATH=str(bin_) + ":" + os.environ["PATH"],
                       CONKY_PIDFILE=str(cls.tmp / "conky.pid"),
                       GSET_REC=str(rec))
        cls.rec = rec
        cls.lock = cls.runtime / ("%s%s.pid" % (mod.APP, cls.xh.display_name))
        # A WM must be up before the daemon starts applying anything.
        cls.xh.set_card32("_NET_SUPPORTING_WM_CHECK", [0])
        cls.xh.set_card32("_NET_NUMBER_OF_DESKTOPS", [1])
        # Compiz-style: 7680x1080 desktop on a 3840x1024 screen, viewport on face 2
        cls.xh.set_card32("_NET_DESKTOP_GEOMETRY", [7680, 1080])
        cls.xh.set_card32("_NET_DESKTOP_VIEWPORT", [3840, 0])
        cls.xh.set_card32("_NET_CURRENT_DESKTOP", [0])

    @classmethod
    def tearDownClass(cls):
        cls.xh.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_cmd(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "spaced-workspaces"), *args],
                              env=self.env, capture_output=True, text=True, timeout=15)

    def test_daemon_applies_face_reloads_and_stops_cleanly(self):
        proc = subprocess.Popen(
            [sys.executable, str(ROOT / "spaced-workspaces"), "run", "--no-delay"],
            env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            self.assertTrue(wait_for(lambda: self.rec.exists()),
                            "daemon never set a wallpaper")
            self.assertIn(str(self.tmp / "w2.jpg"), self.rec.read_text())
            out = self.run_cmd("status")
            self.assertIn("running", out.stdout)
            pid = int(self.lock.read_text())
            # reload: change the config, nudge the daemon, expect the new wallpaper
            conf = Path(self.env["XDG_CONFIG_HOME"]) / "spaced-workspaces" / "config.ini"
            conf.write_text(conf.read_text().replace(str(self.tmp / "w2.jpg"),
                                                    str(self.tmp / "w1.jpg")))
            os.kill(pid, signal.SIGHUP)
            self.assertTrue(wait_for(lambda: str(self.tmp / "w1.jpg") in self.rec.read_text()),
                            "SIGHUP did not reload the config")
        finally:
            proc.send_signal(signal.SIGTERM)
            _, err = proc.communicate(timeout=15)
            self.assertEqual(proc.returncode, 0, err.decode())
            self.assertFalse(self.lock.exists())
            # the conky the daemon launched must be gone
            conky_pid = int((self.tmp / "conky.pid").read_text())

            def conky_gone():
                try:
                    state = Path(f"/proc/{conky_pid}/stat").read_text().split(") ", 1)[1][0]
                except OSError:
                    return True
                return state == "Z"

            self.assertTrue(wait_for(conky_gone, 5), f"conky {conky_pid} still running")
        out = self.run_cmd("status")
        self.assertIn("not running", out.stdout)

    def test_init_writes_config_once(self):
        conf = self.tmp / "init-conf"
        env = dict(self.env, XDG_CONFIG_HOME=str(conf))
        out = subprocess.run([sys.executable, str(ROOT / "spaced-workspaces"), "init"],
                             env=env, capture_output=True, text=True, timeout=15)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("[general]", (conf / "spaced-workspaces" / "config.ini").read_text())
        out = subprocess.run([sys.executable, str(ROOT / "spaced-workspaces"), "init"],
                             env=env, capture_output=True, text=True, timeout=15)
        self.assertIn("exists", out.stdout)


if __name__ == "__main__":
    unittest.main()