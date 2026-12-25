"""クラウドの試しの一時の道具: 写しを作ってゲームを起動し、続けて命令を流す。
使い方は report.md。Game(...) を with で使うと、終わりに自分のゲームだけ閉じて写しを消す。"""
import importlib.util, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, threading, time

GAME = pathlib.Path(os.environ.get("CLOUD_GAME_DIR", pathlib.Path.home() / ".cache/simutrans-addon-dev/cloud-game"))


def client():
    spec = importlib.util.spec_from_file_location("mcp_client", GAME / "mcp_client.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Game:
    def __init__(self, log, save=None, pakset=None, addon_dir=None, extra_paks=(), port=47600, screen="1280x800", night=0, conf=(), args=()):
        """pakset: 入れる pakset のフォルダ（None なら用意済みの pak128）。addon_dir: addons/<pakset>/ に写すフォルダ"""
        self.m = client()
        self.port, self.log, self.peak, self.id = port, pathlib.Path(log), 0, 0
        t = time.monotonic()
        self.run = pathlib.Path(tempfile.mkdtemp(prefix="cloudgame-"))
        shutil.copytree(GAME, self.run, dirs_exist_ok=True, ignore=shutil.ignore_patterns("pak128") if pakset else None)
        (self.run / "settings.xml").unlink(missing_ok=True)
        name = pathlib.Path(pakset).name if pakset else "pak128"
        if pakset:
            shutil.copytree(pakset, self.run / name)
        tab = self.run / "config/simuconf.tab"
        tab.write_bytes(b"daynight_level = %d\n" % night + tab.read_bytes() + b"\nday_night_shift = 0\n")
        if conf:  # 写しの直下の simuconf.tab（個人用の設定）。fontname は config/ の方に書いても本体が元に戻す（simmain.cc）
            (self.run / "simuconf.tab").write_text("".join(c + "\n" for c in conf))
        (self.run / "save").mkdir(exist_ok=True)
        add = self.run / "addons" / name
        add.mkdir(parents=True, exist_ok=True)
        if addon_dir:
            shutil.copytree(addon_dir, add, dirs_exist_ok=True)
        for p in extra_paks:
            shutil.copy(p, add)
        cmd = ["xvfb-run", "-a", "-s", f"-screen 0 {screen}x24", str(self.run / "sim"), "-use_workdir", "-singleuser", "-objects", name + "/",
               "-addons", "-nosound", "-nomidi", "-lang", "en", "-screensize", screen, "-mcp-port", str(port), "-debug", "3", *args]
        if save:
            shutil.copy(save, self.run / "save")
            cmd += ["-load", pathlib.Path(save).stem]
        self.copy_s = time.monotonic() - t
        self.t0 = time.monotonic()
        self.f = open(self.log, "wb")
        self.p = subprocess.Popen(cmd, cwd=self.run, stdout=self.f, stderr=subprocess.STDOUT, start_new_session=True)
        threading.Thread(target=self._mem, daemon=True).start()

    def _sim_pid(self):
        r = subprocess.run(["pgrep", "-f", f"^{self.run}/sim "], capture_output=True, text=True).stdout.split()
        return int(r[0]) if r else None

    def _mem(self):
        while self.p.poll() is None:
            pid = self._sim_pid()
            if pid:
                try:
                    self.peak = max(self.peak, int(re.search(r"VmHWM:\s+(\d+)", open(f"/proc/{pid}/status").read())[1]) // 1024)
                except (OSError, TypeError):
                    pass
            time.sleep(0.5)

    def wait(self, limit=600):
        end = time.monotonic() + limit
        while time.monotonic() < end:
            if self.p.poll() is not None:
                raise RuntimeError(f"ゲームが終わった rc={self.p.returncode}")
            try:
                self.sock = self.m.connect(["127.0.0.1", "::1"], self.port, 3.0)
                self.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "trial", "version": "1"}}, 10)
                if self.nut("return world.get_time().ticks;", 10):
                    return time.monotonic() - self.t0
            except (OSError, SystemExit, RuntimeError):
                time.sleep(0.5)
        raise RuntimeError("起動の時間切れ")

    def call(self, method, params, timeout=60.0):
        self.id += 1
        self.m.send(self.sock, {"jsonrpc": "2.0", "id": self.id, "method": method, "params": params})
        r = self.m.read_responses(self.sock, {self.id}, timeout)
        if self.id not in r:
            raise RuntimeError("応答が無い: " + method)
        return r[self.id]

    def nut(self, code, timeout=60.0):
        return self.m.content_text(self.call("tools/call", {"name": "run_squirrel", "arguments": {"code": code, "player_nr": 0}}, timeout))

    def shot(self, path):
        self.m.save_capture(self.call("tools/call", {"name": "capture_screen", "arguments": {}}), pathlib.Path(path))

    def jump(self, x, y, zoom=1):
        return self.nut(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x}, {y}, square_x({x}, {y}).get_ground_tile().z)); return 1;")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pid = self._sim_pid()
        if pid:
            os.kill(pid, signal.SIGTERM)
        try:
            self.p.wait(15)
        except subprocess.TimeoutExpired:
            os.killpg(self.p.pid, signal.SIGKILL)
            self.p.wait()
        self.f.close()
        shutil.rmtree(self.run, ignore_errors=True)
        text = self.log.read_text(errors="replace")
        self.sent = "sent query:" in text or "statistics log is not send." not in text
        print(f"peak_rss={self.peak}MB copy={self.copy_s:.1f}s 使用状況の送信={'要確認' if self.sent else 'なし'}")
