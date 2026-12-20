"""Run real PAW (CERNLIB) on a KUMAC macro.

PAW is old Fortran software with no Python bindings, so Perdix writes a macro and runs
`pawX11 -w 1 -b <macro>` on it. PAW needs an X display even in batch mode (hatched fills
crash without a workstation), so the runner always provides a virtual X server (Xvfb).

Where PAW comes from, in this order:

1. `PERDIX_PAW=local`, or `pawX11` on PATH (e.g. Debian's `paw` package): run it directly.
   Uses $DISPLAY, or starts Xvfb.
2. Docker (or Podman) with Jefferson Lab's CERNLIB image, unmodified
   (https://hub.docker.com/r/jeffersonlab/cernlib), pinned by digest: the `2026` tag on arm64
   (Apple Silicon, runs natively) and the `2023` tag on amd64. `PERDIX_PAW_IMAGE` overrides.
   Every figure is a `docker exec` into a running container, so a figure costs well under
   a second. The X server:
   - on a Linux host with Xvfb installed (CI, cloud), Perdix starts Xvfb on the host, mounts
     its socket into the container and runs one container per process (removed at exit);
   - otherwise (macOS), Xvfb and X bitmap fonts (PostScript text fonts crash PAW without
     them) are installed inside the container with dnf (about a minute, needs network), and
     that container (perdix-paw-<hash>) is kept running for later Perdix processes. Remove
     it with `docker rm -f` when done.
   The macro's directory must be under the work root (`PERDIX_PAW_WORK`, default
   ~/.cache/perdix/paw), which is mounted into the container at the same path.

Ghostscript (EPS -> PDF/PNG) is used from the host when `gs` is on PATH, else from the
container (installed there with dnf like Xvfb).
"""

from __future__ import annotations

import atexit
import hashlib
import os
import platform
import shutil
import subprocess
import time
from pathlib import Path

IMAGES = {
    # Jefferson Lab CERNLIB images (AlmaLinux 9; PAW 2.14/04, HIGZ 1.29/04)
    "arm64": "jeffersonlab/cernlib:2026@sha256:8eba7ce8f7b40ba5bebd9dfc522750065cc05a5dbba71fe3b2771c9fae8fbf65",
    "amd64": "jeffersonlab/cernlib:2023@sha256:53324ed92644e3d001dd5d525387971c7e5c6bf55b728a5ccc853861652befff",
}
CONTAINER_DISPLAY = ":77"


class PawError(RuntimeError):
    pass


def _arch() -> str:
    return "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "amd64"


def work_root() -> Path:
    root = Path(os.environ.get("PERDIX_PAW_WORK", Path.home() / ".cache" / "perdix" / "paw"))
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def _run(cmd: list[str], timeout: float = 120, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kw)


class _HostXvfb:
    """An Xvfb on the host, on the first free display from :70."""

    def __init__(self) -> None:
        self.proc = None
        self.display = None

    def start(self) -> str:
        if self.display:
            return self.display
        for n in range(70, 100):
            if Path(f"/tmp/.X11-unix/X{n}").exists() or Path(f"/tmp/.X{n}-lock").exists():
                continue
            proc = subprocess.Popen(["Xvfb", f":{n}", "-screen", "0", "1280x1024x24", "-nolisten", "tcp"],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(50):
                if Path(f"/tmp/.X11-unix/X{n}").exists():
                    self.proc, self.display = proc, f":{n}"
                    atexit.register(self.stop)
                    return self.display
                if proc.poll() is not None:
                    break
                time.sleep(0.1)
            proc.kill()
        raise PawError("could not start Xvfb on the host")

    def stop(self) -> None:
        if self.proc is not None:
            self.proc.terminate()
            self.proc = None
            self.display = None


class PawRunner:
    """Runs PAW macros and Ghostscript; see the module docstring for where they come from."""

    def __init__(self) -> None:
        self.mode = None            # "local" | "container"
        self.engine = None          # docker | podman
        self.container = None
        self.image = None
        self._host_x = _HostXvfb()
        self._container_has_gs = False

    # -- setup -------------------------------------------------------------------------
    def describe(self) -> dict:
        self._ensure()
        d = {"mode": self.mode}
        if self.mode == "container":
            d["image"] = self.image
        return d

    def _ensure(self) -> None:
        if self.mode is not None:
            return
        want = os.environ.get("PERDIX_PAW", "")
        if want == "local" or (want != "container" and shutil.which("pawX11")):
            if not shutil.which("pawX11"):
                raise PawError("PERDIX_PAW=local but pawX11 is not on PATH")
            self.mode = "local"
            return
        self.engine = next((e for e in ("docker", "podman") if shutil.which(e)), None)
        if self.engine is None:
            raise PawError("the paw style needs PAW: pawX11 on PATH, or Docker/Podman to run "
                           "the jeffersonlab/cernlib image")
        self.image = os.environ.get("PERDIX_PAW_IMAGE", IMAGES[_arch()])
        self._start_container()
        self.mode = "container"

    def _start_container(self) -> None:
        root = work_root()
        host_x = platform.system() == "Linux" and shutil.which("Xvfb")
        if not host_x:
            # macOS etc.: Xvfb, fonts and gs are installed in the container (about a minute),
            # so one container is kept and shared by later Perdix processes
            name = f"perdix-paw-{hashlib.sha1(f'{self.image}|{root}'.encode()).hexdigest()[:10]}"
            if self._running(name):
                self.container = name
                self._container_setup()          # quick when done before
                return
        else:
            name = f"perdix-paw-{os.getpid()}"
        cmd = [self.engine, "run", "-d", "--rm", "--name", name,
               "-v", f"{root}:{root}", "-e", "HOME=/tmp"]
        if host_x:
            display = os.environ.get("DISPLAY") if os.environ.get("PERDIX_PAW_HOST_DISPLAY") else None
            display = display or self._host_x.start()
            cmd += ["-v", "/tmp/.X11-unix:/tmp/.X11-unix", "-e", f"DISPLAY={display}"]
        else:
            cmd += ["-e", f"DISPLAY={CONTAINER_DISPLAY}"]
        cmd += [self.image, "sleep", "infinity"]
        r = _run(cmd, timeout=1800)
        if r.returncode != 0:
            if not host_x and self._running(name):      # another process started it meanwhile
                self.container = name
                self._container_setup()
                return
            raise PawError(f"could not start the PAW container: {r.stderr.strip()}")
        self.container = name
        if host_x:
            atexit.register(self._stop_container)
        else:
            self._container_setup()

    def _running(self, name: str) -> bool:
        r = _run([self.engine, "inspect", "-f", "{{.State.Running}}", name], timeout=60)
        return r.returncode == 0 and r.stdout.strip() == "true"

    def _container_setup(self) -> None:
        """Xvfb, X bitmap fonts (PostScript text fonts crash PAW without them) and Ghostscript
        inside the container, for hosts without Xvfb (macOS). Kept for later processes."""
        checks = {"xorg-x11-server-Xvfb": "command -v Xvfb", "ghostscript": "command -v gs",
                  "xorg-x11-fonts-75dpi": "test -d /usr/share/X11/fonts/75dpi"}
        missing = [p for p, test in checks.items() if self._exec(["sh", "-c", test]).returncode != 0]
        if missing:
            r = self._exec(["dnf", "install", "-y", "-q", *missing], timeout=900)
            if r.returncode != 0:
                raise PawError(f"could not install {missing} in the PAW container: {r.stderr[-2000:]}")
        sock = f"/tmp/.X11-unix/X{CONTAINER_DISPLAY[1:]}"
        if self._exec(["test", "-e", sock]).returncode != 0:
            self._exec(["sh", "-c", f"nohup Xvfb {CONTAINER_DISPLAY} -screen 0 1280x1024x24 -nolisten tcp "
                        ">/dev/null 2>&1 &"])
            for _ in range(100):
                if self._exec(["test", "-e", sock]).returncode == 0:
                    break
                time.sleep(0.1)
        self._container_has_gs = True

    def _stop_container(self) -> None:
        if self.container:
            _run([self.engine, "rm", "-f", self.container], timeout=60)
            self.container = None

    def _exec(self, cmd: list[str], cwd: Path | None = None, timeout: float = 120,
              as_user: bool = False):
        base = [self.engine, "exec"]
        if cwd is not None:
            base += ["-w", str(cwd)]
        if as_user and hasattr(os, "getuid"):
            # files PAW and gs write in the mounted work root belong to the host user
            # (as root they could not be changed or removed by Perdix on a Linux host)
            base += ["-u", f"{os.getuid()}:{os.getgid()}"]
        return _run(base + [self.container] + cmd, timeout=timeout)

    # -- running -----------------------------------------------------------------------
    def run_macro(self, macro: Path, timeout: float = 120) -> str:
        """Run `pawX11 -w 1 -b <macro>` in the macro's directory; returns PAW's output."""
        self._ensure()
        macro = macro.resolve()
        cmd = ["pawX11", "-w", "1", "-b", macro.name]
        if self.mode == "local":
            env = dict(os.environ)
            if not env.get("DISPLAY"):
                env["DISPLAY"] = self._host_x.start()
            r = _run(cmd, cwd=macro.parent, env=env, timeout=timeout)
        else:
            if work_root() not in macro.parents:
                raise PawError(f"{macro} is not under the PAW work root {work_root()}")
            r = self._exec(cmd, cwd=macro.parent, timeout=timeout, as_user=True)
        out = r.stdout + r.stderr
        if r.returncode != 0 or "Segmentation violation" in out or "*** Break" in out:
            raise PawError(f"PAW failed on {macro.name}:\n{out[-3000:]}")
        return out

    def ghostscript(self, args: list[str], cwd: Path) -> None:
        """Run gs (host if available, else in the container) in `cwd`."""
        cwd = cwd.resolve()
        if shutil.which("gs"):
            r = _run(["gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", *args], cwd=cwd)
        else:
            self._ensure()
            if self.mode != "container":
                raise PawError("Ghostscript (gs) is needed to convert PAW's PostScript")
            if not self._container_has_gs:
                if self._exec(["sh", "-c", "command -v gs"]).returncode != 0:
                    r = self._exec(["dnf", "install", "-y", "-q", "ghostscript"], timeout=900)
                    if r.returncode != 0:
                        raise PawError(f"could not install ghostscript in the PAW container: {r.stderr[-2000:]}")
                self._container_has_gs = True
            r = self._exec(["gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", *args], cwd=cwd, as_user=True)
        if r.returncode != 0:
            raise PawError(f"ghostscript failed: {r.stdout[-1000:]}{r.stderr[-2000:]}")


_RUNNER: PawRunner | None = None


def runner() -> PawRunner:
    global _RUNNER
    if _RUNNER is None:
        _RUNNER = PawRunner()
    return _RUNNER


def available() -> bool:
    """True if PAW can run here (pawX11 on PATH, or a container engine)."""
    return bool(shutil.which("pawX11") or shutil.which("docker") or shutil.which("podman"))
