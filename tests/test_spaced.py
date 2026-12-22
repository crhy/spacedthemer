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


class DetectFaceTests(unittest.TestCase):
    def test_compiz_cube_grid(self):
        # 4x1 grid of 1920x1080 faces, viewport on the third face
        face, count = mod.detect_face((7680, 1080), [(3840, 0)], 0, 1920, 1080)
        self.assertEqual((face, count), (2, 4))

    def test_compiz_cube_2x2(self):
        # 2x2 grid of 1920x1080 faces, viewport on the second row
        face, count = mod.detect_face((3840, 2160), [(0, 1080)], 0, 1920, 1080)
        self.assertEqual((face, count), (2, 4))

    def test_real_desktops(self):
        # Marco-style: one viewport per desktop, current desktop index
        face, count = mod.detect_face((1920, 1080), [(0, 0), (1920, 0)], 1, 1920, 1080)
        self.assertEqual((face, count), (1, 2))

    def test_single_desktop(self):
        face, count = mod.detect_face(None, [], 0, 1920, 1080)
        self.assertEqual((face, count), (0, 1))


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_load_config(self):
        path = self.tmp / "config.ini"
        path.write_text(
            "[general]\n"
            "startup_delay = 0\n"
            "debounce = 0.1\n"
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
        cfg = mod.load_config(path)
        self.assertEqual(cfg["general"], {"startup_delay": 0, "debounce": 0.1})
        self.assertEqual(cfg["all"], ["/tmp/a.conkyrc", "/tmp/b.conkyrc"])
        self.assertEqual(cfg["default"]["wallpaper"], "/tmp/wall.jpg")
        self.assertEqual(sorted(cfg["workspaces"]), [2])
        ws = cfg["workspaces"][2]
        self.assertEqual(ws["wallpaper"], "/tmp/w2.jpg")
        self.assertEqual(ws["wallpaper_options"], "zoom")
        self.assertEqual(ws["on_enter"], "echo hi")
        self.assertEqual(ws["conky"], [])

    def test_missing_config_gives_defaults(self):
        cfg = mod.load_config(self.tmp / "nope.ini")
        self.assertEqual(cfg["general"]["startup_delay"], 3)
        self.assertEqual(cfg["all"], [])
        self.assertEqual(cfg["workspaces"], {})

    def test_pick_wallpaper_file(self):
        f = self.tmp / "w.jpg"
        f.write_text("x")
        path, options = mod.pick_wallpaper({"wallpaper": str(f)}, {})
        self.assertEqual(path, str(f))
        self.assertEqual(options, "")

    def test_pick_wallpaper_folder_picks_image(self):
        folder = self.tmp / "pics"
        folder.mkdir()
        (folder / "a.jpg").write_text("a")
        (folder / "b.png").write_text("b")
        (folder / "notes.txt").write_text("n")
        for _ in range(20):
            path, _ = mod.pick_wallpaper({"wallpaper": str(folder)},
                                         {"wallpaper_options": "zoom"})
            self.assertIn(path, {str(folder / "a.jpg"), str(folder / "b.png")})

    def test_pick_wallpaper_empty(self):
        self.assertEqual(mod.pick_wallpaper({}, {}), (None, ""))

    def test_is_sticky(self):
        p = self.tmp / "c.conkyrc"
        p.write_text("own_window_hints = 'undecorated,below,sticky'\n")
        self.assertTrue(mod.is_sticky(str(p)))
        p.write_text("own_window_hints = 'undecorated,below'\n")
        self.assertFalse(mod.is_sticky(str(p)))
        self.assertFalse(mod.is_sticky(str(self.tmp / "missing")))


class FakeProc:
    def __init__(self, cmd):
        self.cmd = cmd
        self.alive = True

    def poll(self):
        return None if self.alive else 0

    def terminate(self):
        self.alive = False


class ConkyManagerTests(unittest.TestCase):
    def setUp(self):
        self.procs = []

        def popen(cmd, **kw):
            p = FakeProc(cmd)
            self.procs.append(p)
            return p

        self.mgr = mod.ConkyManager(popen=popen)

    def test_start_once_per_path(self):
        self.mgr.start("/x/a.conkyrc")
        self.mgr.start("/x/a.conkyrc")
        self.assertEqual(len(self.procs), 1)
        self.assertEqual(self.procs[0].cmd, ["conky", "-c", "/x/a.conkyrc"])

    def test_stop_face_only_stops_listed(self):
        self.mgr.start("/x/a.conkyrc")
        self.mgr.start("/x/b.conkyrc")
        self.mgr.stop_face(["/x/a.conkyrc"])
        self.assertTrue(self.procs[0].alive is False)
        self.assertTrue(self.procs[1].alive)

    def test_stop_all(self):
        self.mgr.start("/x/a.conkyrc")
        self.mgr.start("/x/b.conkyrc")
        self.mgr.stop_all()
        self.assertTrue(all(not p.alive for p in self.procs))
        self.assertEqual(self.mgr.status(), {})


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
        d = mod.XDisplay(self.xh.display_name)
        try:
            self.assertEqual(d.geometry(), (7680, 1080))
            self.assertEqual(d.viewports(), [(3840, 0)])
            self.assertEqual(d.current_desktop(), 0)
            face, count = mod.detect_face(d.geometry(), d.viewports(),
                                          d.current_desktop(), d.width, d.height)
            self.assertEqual((face, count), (1, 2))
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
            "debounce = 0.1\n"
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
        cls.env = dict(os.environ,
                       DISPLAY=cls.xh.display_name,
                       XDG_CONFIG_HOME=str(conf),
                       XDG_CACHE_HOME=str(cls.cache),
                       PATH=str(bin_) + ":" + os.environ["PATH"],
                       CONKY_PIDFILE=str(cls.tmp / "conky.pid"),
                       GSET_REC=str(rec))
        cls.rec = rec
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
            pid = int((self.cache / "spaced-workspaces" / "run.pid").read_text())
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
            self.assertFalse((self.cache / "spaced-workspaces" / "run.pid").exists())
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