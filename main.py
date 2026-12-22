import asyncio
import os
import shutil
import signal
import json
import re
import time

try:
    import decky
except ImportError:  # loaders antigos
    import decky_plugin as decky

VERSION = "0.6.1"
REPO_URL = "https://github.com/trevlars/switch2-controllers-linux.git"
BASE = os.path.join(decky.DECKY_PLUGIN_RUNTIME_DIR, "bridge")
SRC = os.path.join(BASE, "src")
VENV = os.path.join(BASE, "venv")
VPY = os.path.join(VENV, "bin", "python")
LOG = os.path.join(BASE, "activity.log")
CFG = os.path.join(BASE, "config.json")
DEPS_OK = os.path.join(BASE, "deps_ok")
SYS_PY = "/usr/bin/python3"

# Estado em nivel de modulo: o Decky chama os metodos de Plugin sem uma
# instancia real, entao nada aqui depende de self.
ST = {
    "proc": None,
    "stopping": False,
    "busy": "",
    "busy_kind": "",
    "error": "",
    "error_kind": "",
    "paired": False,
    "paired_text": "",
    "autostart": False,
    "back_buttons": True,
    "selected": "",      # MAC do controle escolhido; vazio = qualquer um
    "bridge_cfg": None,  # caminho do config.json da ponte
    "test_proc": None,
    "test": {},
    "tasks": [],
}

TEST_SECONDS = 20
STATE_STALE_S = 8  # a ponte atualiza o state.json a cada 1,5 s

# Joy-Con 2 (R e L), Pro Controller 2 e GameCube do Switch 2
SWITCH2_USB_PIDS = {"2066", "2067", "2069", "2073"}

# Inicia a ponte so com o controle escolhido. Filtra apenas a leitura da lista:
# os outros controles continuam salvos no config da ponte.
RUN_ONE_SCRIPT = r"""
import sys
from ngc.config import Config

only = sys.argv[1].upper()
all_entries = Config.entries
Config.entries = lambda self: [e for e in all_entries(self) if e.mac.upper() == only]

from ngc.__main__ import main
sys.exit(main(["run"]))
"""

# Roda no Python da ponte (que tem evdev). Le o controle virtual criado pela
# ponte e imprime uma linha JSON por evento, para o painel mostrar ao vivo.
TEST_SCRIPT = r"""
import json, select, sys, time
import evdev
from evdev import ecodes as e

def out(**k):
    print(json.dumps(k), flush=True)

pads = []
for p in evdev.list_devices():
    try:
        d = evdev.InputDevice(p)
    except Exception:
        continue
    keys = d.capabilities().get(e.EV_KEY, [])
    if d.info.vendor == 0x057E and e.BTN_SOUTH in keys:
        pads.append((d, keys))
if not pads:
    out(t="nodevice")
    sys.exit(0)
for d, keys in pads:
    out(t="device", name=d.name, path=d.path,
        has_gl=0x224 in keys, has_gr=0x225 in keys)
fds = {d.fd: d for d, _ in pads}
end = time.time() + float(sys.argv[1])
while time.time() < end:
    r, _, _ = select.select(list(fds), [], [], 0.25)
    for fd in r:
        try:
            evs = list(fds[fd].read())
        except Exception:
            out(t="lost")
            sys.exit(0)
        for ev in evs:
            if ev.type == e.EV_KEY and ev.value in (0, 1):
                out(t="key", code=ev.code, v=ev.value)
out(t="done")
"""

KEY_NAMES = {
    0x130: "A", 0x131: "B", 0x132: "C", 0x133: "Y", 0x134: "X", 0x135: "Captura",
    0x136: "L", 0x137: "R", 0x138: "ZL", 0x139: "ZR", 0x13A: "−", 0x13B: "+",
    0x13C: "Home", 0x13D: "L3", 0x13E: "R3", 0x224: "GL", 0x225: "GR",
}


def new_test():
    return {
        "active": True, "phase": "start", "device": "", "has_gl": False,
        "has_gr": False, "gl": False, "gr": False, "gl_count": 0, "gr_count": 0,
        "other_count": 0, "last": "", "ends_at": 0,
    }


async def run_test():
    t = ST["test"]
    try:
        proc = await asyncio.create_subprocess_exec(
            VPY, "-c", TEST_SCRIPT, str(TEST_SECONDS), cwd=BASE, env=clean_env(),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        ST["test_proc"] = proc
        t["ends_at"] = asyncio.get_event_loop().time() + TEST_SECONDS
        while True:
            line = await proc.stdout.readline()
            if not line:
                break
            try:
                m = json.loads(line)
            except Exception:
                continue
            k = m.get("t")
            if k == "nodevice":
                t["phase"] = "nodevice"
            elif k == "device":
                t["phase"] = "listening"
                t["device"] = m.get("name", "")
                t["has_gl"] = t["has_gl"] or bool(m.get("has_gl"))
                t["has_gr"] = t["has_gr"] or bool(m.get("has_gr"))
            elif k == "key":
                code, v = m.get("code"), m.get("v")
                if code == 0x224:
                    t["gl"] = bool(v)
                    t["gl_count"] += 1 if v else 0
                elif code == 0x225:
                    t["gr"] = bool(v)
                    t["gr_count"] += 1 if v else 0
                elif v:
                    t["other_count"] += 1
                if v:
                    t["last"] = KEY_NAMES.get(code, hex(code))
            elif k == "lost":
                t["phase"] = "lost"
        await proc.wait()
        if proc.returncode not in (0, None) and t["phase"] == "start":
            err = (await proc.stderr.read()).decode("utf-8", "replace").strip()
            log("teste de botoes falhou: " + err[-400:])
            t["phase"] = "error"
        elif t["phase"] == "listening":
            t["phase"] = "done"
    except BaseException as e:
        log("teste de botoes: %r" % (e,))
        t["phase"] = "error"
    finally:
        t["active"] = False
        t["gl"] = t["gr"] = False
        ST["test_proc"] = None
        log("teste de botoes: fase=%s GL=%s/%d GR=%s/%d outros=%d" % (
            t["phase"], t["has_gl"], t["gl_count"], t["has_gr"], t["gr_count"],
            t["other_count"]))


async def stop_test():
    p = ST["test_proc"]
    if p is not None and p.returncode is None:
        try:
            p.kill()
        except Exception:
            pass

# GL e GR (botoes traseiros do Pro Controller 2) viram BTN_GRIPL / BTN_GRIPR,
# os mesmos codigos que o kernel usa para os botoes traseiros do proprio Deck.
# O SDL (e o Steam Input) mapeia esses codigos sozinho como paddles, entao eles
# aparecem como botoes traseiros bindaveis na configuracao do controle.
BTN_GRIPL = 0x224
BTN_GRIPR = 0x225

# Mesmo layout padrao da ponte (ngc/gamepad.py PRO_BUTTON_MAP) + GL/GR.
# A ponte aceita nomes de ecodes do evdev ou numeros.
BACK_BUTTON_MAP = {
    "A": "BTN_SOUTH",
    "B": "BTN_EAST",
    "X": "BTN_WEST",
    "Y": "BTN_NORTH",
    "L": "BTN_TL",
    "R": "BTN_TR",
    "ZL": "BTN_TL2",
    "ZR": "BTN_TR2",
    "PLUS": "BTN_START",
    "MINUS": "BTN_SELECT",
    "HOME": "BTN_MODE",
    "CAPTURE": "BTN_Z",
    "C": "BTN_C",
    "L_STK": "BTN_THUMBL",
    "R_STK": "BTN_THUMBR",
    "GL": BTN_GRIPL,
    "GR": BTN_GRIPR,
}


def clean_env():
    drop = ("LD_LIBRARY_PATH", "LD_PRELOAD", "PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE")
    env = {k: v for k, v in os.environ.items() if k not in drop}
    env["PATH"] = "/usr/local/sbin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def log(msg):
    try:
        os.makedirs(BASE, exist_ok=True)
        with open(LOG, "a") as f:
            f.write(str(msg).rstrip("\n") + "\n")
    except Exception:
        pass
    try:
        decky.logger.info(str(msg))
    except Exception:
        pass


def tail(n=2500):
    try:
        with open(LOG, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - n))
            return f.read().decode("utf-8", "replace")
    except Exception:
        return ""


def fail(kind, msg):
    ST["error"] = msg
    ST["error_kind"] = kind
    log("ERRO: " + msg)


def clear_error():
    ST["error"] = ""
    ST["error_kind"] = ""


def installed():
    return (os.path.isdir(os.path.join(SRC, "ngc")) and os.path.exists(VPY)
            and os.path.exists(DEPS_OK))


def running():
    p = ST["proc"]
    return p is not None and p.returncode is None


def spawn(coro):
    t = asyncio.create_task(coro)
    ST["tasks"].append(t)
    ST["tasks"] = [x for x in ST["tasks"] if not x.done()]
    return t


async def run_logged(cmd, cwd=None, timeout=900):
    log("$ " + " ".join(cmd))
    with open(LOG, "ab") as lf:
        proc = await asyncio.create_subprocess_exec(
            *cmd, cwd=cwd, env=clean_env(),
            stdout=lf, stderr=asyncio.subprocess.STDOUT)
        try:
            await asyncio.wait_for(proc.wait(), timeout)
        except asyncio.TimeoutError:
            proc.kill()
            log("(tempo esgotado)")
            return -1
    return proc.returncode


async def refresh_paired():
    if not installed():
        ST["paired"] = False
        ST["paired_text"] = ""
        return
    await bridge_config_path()
    try:
        proc = await asyncio.create_subprocess_exec(
            VPY, "-m", "ngc", "list", cwd=SRC, env=clean_env(),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        out, _ = await asyncio.wait_for(proc.communicate(), 15)
        text = out.decode("utf-8", "replace").strip()
        ST["paired_text"] = text[-400:]
        ST["paired"] = bool(text) and "no controllers" not in text.lower() \
            and "traceback" not in text.lower()
    except Exception as e:
        ST["paired_text"] = "(nao foi possivel listar: %s)" % e
        ST["paired"] = False


async def watch(proc):
    await proc.wait()
    log("[ponte encerrada, codigo %s]" % proc.returncode)
    if ST["proc"] is proc and not ST["stopping"] and proc.returncode not in (0, None):
        fail("run", "A ponte parou de forma inesperada.")


def save_cfg():
    try:
        os.makedirs(BASE, exist_ok=True)
        with open(CFG, "w") as f:
            json.dump({"autostart": ST["autostart"],
                       "back_buttons": ST["back_buttons"],
                       "selected": ST["selected"]}, f)
    except Exception as e:
        log("erro salvando config: %s" % e)


async def bridge_config_path():
    """Pergunta a propria ponte onde fica o config dela (depende de HOME/XDG
    do processo), para usar o mesmo arquivo que ela le."""
    if ST["bridge_cfg"]:
        return ST["bridge_cfg"]
    try:
        proc = await asyncio.create_subprocess_exec(
            VPY, "-c", "from ngc.config import CONFIG_PATH; print(CONFIG_PATH)",
            cwd=SRC, env=clean_env(),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        out, _ = await asyncio.wait_for(proc.communicate(), 15)
        path = out.decode("utf-8", "replace").strip().splitlines()
        if path and proc.returncode == 0:
            ST["bridge_cfg"] = path[-1]
        return ST["bridge_cfg"]
    except Exception as e:
        log("aviso: nao achei o config da ponte: %r" % (e,))
        return None


def read_json(path):
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def old_bridges():
    """Pontes deste plugin que ficaram rodando de uma execucao anterior do
    Decky (queda, atualizacao). Uma delas segura o controle e o painel, que
    acompanha a ponte nova, mostraria o controle como desconectado."""
    mine = ST["proc"].pid if running() else None
    out = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open("/proc/%s/cmdline" % pid, "rb") as f:
                argv = f.read().decode("utf-8", "replace").split("\0")
        except OSError:
            continue
        is_run = argv[1:4] == ["-m", "ngc", "run"] or (
            argv[1:2] == ["-c"] and 'main(["run"])' in argv[2])
        if argv[0] == VPY and is_run and int(pid) != mine:
            out.append(int(pid))
    return out


async def stop_old_bridges():
    for sig, wait in ((signal.SIGTERM, 5), (signal.SIGKILL, 1)):
        pids = old_bridges()
        if not pids:
            return
        log("encerrando ponte antiga: %s" % pids)
        for pid in pids:
            try:
                os.kill(pid, sig)
            except OSError:
                pass
        end = time.time() + wait
        while old_bridges() and time.time() < end:
            await asyncio.sleep(0.1)


def on_cable():
    """True se um controle do Switch 2 esta ligado por USB. Pelo cabo ele fala
    direto com o Steam, sem passar pela ponte."""
    base = "/sys/bus/usb/devices"
    try:
        for dev in os.listdir(base):
            try:
                with open(os.path.join(base, dev, "idVendor")) as f:
                    if f.read().strip().lower() != "057e":
                        continue
                with open(os.path.join(base, dev, "idProduct")) as f:
                    if f.read().strip().lower() in SWITCH2_USB_PIDS:
                        return True
            except OSError:
                continue
    except OSError:
        pass
    return False


def list_controllers():
    """Controles pareados na ponte, com o estado ao vivo (conectado, bateria)."""
    path = ST["bridge_cfg"]
    if not path or not installed():
        return []
    live = {}
    if running():
        state = read_json(os.path.join(os.path.dirname(path), "state.json"))
        if time.time() - float(state.get("updated_at") or 0) <= STATE_STALE_S:
            live = {str(c.get("mac", "")).upper(): c
                    for c in state.get("controllers") or []}
    out = []
    for c in read_json(path).get("controllers") or []:
        mac = str(c.get("mac", "")).upper()
        if not mac:
            continue
        now = live.get(mac, {})
        out.append({
            "mac": mac,
            "name": c.get("name") or now.get("name") or "Controle do Switch 2",
            "connected": bool(now.get("connected")),
            "battery": now.get("battery_pct") if now.get("connected") else None,
        })
    return out


async def apply_back_buttons():
    """Grava (ou remove) o mapa de botoes com GL/GR no config da ponte.
    Precisa rodar com a ponte parada: ela le o config ao iniciar."""
    if not installed():
        return
    path = await bridge_config_path()
    if not path:
        return
    try:
        data = {}
        if os.path.exists(path):
            with open(path) as f:
                data = json.load(f)
        current = data.get("button_map") or {}
        if ST["back_buttons"]:
            if current == BACK_BUTTON_MAP:
                return
            if current and current.get("GL") is None:
                log("aviso: substituindo button_map personalizado da ponte")
            data["button_map"] = BACK_BUTTON_MAP
        else:
            # So remove se o mapa for o nosso; nao mexe em mapa do usuario.
            if current != BACK_BUTTON_MAP:
                return
            data["button_map"] = {}
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, path)
        try:
            shutil.copy2(path, path + ".bak")  # mesmo backup que a ponte usa
        except Exception:
            pass
        log("botoes traseiros GL/GR: %s" % ("ativados" if ST["back_buttons"] else "desativados"))
    except Exception as e:
        log("aviso: nao consegui gravar botoes traseiros: %r" % (e,))


async def start_bridge():
    if not installed():
        return {"ok": False, "error": "ponte nao instalada"}
    if running():
        return {"ok": True}
    if ST["error_kind"] == "run":
        clear_error()
    try:
        m = await asyncio.create_subprocess_exec("modprobe", "uinput", env=clean_env())
        await m.wait()
    except Exception:
        pass
    await apply_back_buttons()
    await stop_old_bridges()
    await bridge_config_path()
    cmd = [VPY, "-m", "ngc", "run"]
    if ST["selected"]:
        if any(c["mac"] == ST["selected"] for c in list_controllers()):
            cmd = [VPY, "-c", RUN_ONE_SCRIPT, ST["selected"]]
        else:
            log("aviso: o controle escolhido nao esta mais pareado; usando qualquer um")
            ST["selected"] = ""
            save_cfg()
    log("--- iniciando ponte (controle: %s) ---" % (ST["selected"] or "qualquer um"))
    lf = open(LOG, "ab")
    ST["stopping"] = False
    proc = await asyncio.create_subprocess_exec(
        *cmd, cwd=SRC, env=clean_env(),
        stdout=lf, stderr=asyncio.subprocess.STDOUT,
        start_new_session=True)
    ST["proc"] = proc
    spawn(watch(proc))
    return {"ok": True}


async def stop_bridge():
    p = ST["proc"]
    ST["stopping"] = True
    if p is not None and p.returncode is None:
        try:
            os.killpg(p.pid, signal.SIGTERM)
            await asyncio.wait_for(p.wait(), 5)
        except Exception:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except Exception:
                pass
    ST["proc"] = None
    return {"ok": True}


async def check_deps():
    rc = await run_logged([VPY, "-c", "import bleak, evdev; print('dependencias ok')"], timeout=60)
    return rc == 0


async def install_deps():
    pipbase = [VPY, "-m", "pip", "install", "--disable-pip-version-check", "--no-input"]
    await run_logged([VPY, "--version"])
    req = os.path.join(SRC, "requirements.txt")
    rest = []
    if os.path.exists(req):
        try:
            for line in open(req).read().splitlines():
                l = line.strip()
                if not l or l.startswith("#"):
                    continue
                if l.lower().startswith("evdev"):
                    continue
                rest.append(l)
        except Exception as e:
            log("aviso: nao consegui ler requirements.txt: %r" % (e,))
    if not rest:
        rest = ["bleak"]
    tmp = os.path.join(BASE, "req_sem_evdev.txt")
    with open(tmp, "w") as f:
        f.write("\n".join(rest) + "\n")
    rc = await run_logged(pipbase + ["-r", tmp])
    if rc != 0:
        log("aviso: requirements falhou; tentando bleak sozinho")
        await run_logged(pipbase + ["bleak"])
    rc = await run_logged(pipbase + ["--only-binary=:all:", "evdev"])
    if rc != 0:
        log("aviso: evdev sem pacote pronto; tentando evdev-binary")
        await run_logged(pipbase + ["evdev-binary"])
    return await check_deps()


async def do_install():
    try:
        os.makedirs(BASE, exist_ok=True)
        was_running = running()
        if was_running:
            await stop_bridge()
        if not os.path.exists(SYS_PY):
            fail("install", "Python não encontrado no sistema.")
            return
        if os.path.isdir(os.path.join(SRC, ".git")):
            await run_logged(["git", "-C", SRC, "pull", "--ff-only"])
        else:
            shutil.rmtree(SRC, ignore_errors=True)
            rc = await run_logged(["git", "clone", "--depth", "1", REPO_URL, SRC])
            if rc != 0:
                fail("install", "Não consegui baixar o projeto. Confira a internet.")
                return
        if not os.path.exists(VPY):
            rc = await run_logged([SYS_PY, "-m", "venv", VENV])
            if rc != 0:
                fail("install", "Não consegui preparar o ambiente Python.")
                return
        try:
            os.remove(DEPS_OK)
        except Exception:
            pass
        if not await install_deps():
            fail("install", "Faltou instalar uma dependência (bleak ou evdev).")
            return
        with open(DEPS_OK, "w") as f:
            f.write(VERSION)
        log("Instalacao concluida.")
        clear_error()
        await refresh_paired()
        if was_running:
            await start_bridge()
    except BaseException as e:
        fail("install", "Erro inesperado na instalação.")
        log("detalhe: %r" % (e,))
    finally:
        ST["busy"] = ""
        ST["busy_kind"] = ""


async def do_pair(was_running):
    try:
        log("--- pareamento ---")
        start = os.path.getsize(LOG)
        with open(LOG, "ab") as lf:
            proc = await asyncio.create_subprocess_exec(
                VPY, "-m", "ngc", "pair", cwd=SRC, env=clean_env(),
                stdin=asyncio.subprocess.PIPE, stdout=lf,
                stderr=asyncio.subprocess.STDOUT)
            try:
                await asyncio.sleep(1.5)
                if proc.stdin:
                    proc.stdin.write(b"\n")
                    await proc.stdin.drain()
            except Exception:
                pass
            try:
                await asyncio.wait_for(proc.wait(), 90)
            except asyncio.TimeoutError:
                proc.kill()
                log("(pareamento: tempo esgotado)")
        log("--- fim do pareamento ---")
        await refresh_paired()
        with open(LOG, "rb") as f:
            f.seek(start)
            found = re.search(r"^Discovered .+ at ([0-9A-F:]{17}) \(player",
                              f.read().decode("utf-8", "replace"), re.M | re.I)
        if found and ST["selected"]:
            # quem acabou de parear quer usar esse controle, nao o anterior
            ST["selected"] = found.group(1).upper()
            save_cfg()
        if not found or not ST["paired"]:
            fail("pair", "Não deu para parear. Segure SYNC e tente de novo.")
    except BaseException as e:
        fail("pair", "Erro inesperado no pareamento.")
        log("detalhe: %r" % (e,))
    finally:
        ST["busy"] = ""
        ST["busy_kind"] = ""
        if was_running:
            await start_bridge()


class Plugin:
    async def _main(self):
        os.makedirs(BASE, exist_ok=True)
        log("[backend] plugin carregado v" + VERSION)
        try:
            if os.path.getsize(LOG) > 200_000:
                os.remove(LOG)
        except Exception:
            pass
        try:
            with open(CFG) as f:
                c = json.load(f)
            ST["autostart"] = bool(c.get("autostart", False))
            ST["back_buttons"] = bool(c.get("back_buttons", True))
            ST["selected"] = str(c.get("selected") or "").upper()
        except Exception:
            ST["autostart"] = False
            ST["back_buttons"] = True
        if installed():
            await stop_old_bridges()
            await refresh_paired()
            if ST["autostart"]:
                await start_bridge()

    async def _unload(self):
        await stop_test()
        await stop_bridge()

    async def start_button_test(self):
        log("[ui] teste de botoes traseiros")
        if not installed():
            return {"ok": False, "error": "instale a ponte primeiro"}
        await stop_test()
        ST["test"] = new_test()
        spawn(run_test())
        return {"ok": True}

    async def stop_button_test(self):
        await stop_test()
        return {"ok": True}

    async def get_button_test(self):
        t = dict(ST["test"])
        if t.get("active") and t.get("ends_at"):
            left = t["ends_at"] - asyncio.get_event_loop().time()
            t["seconds_left"] = max(0, int(left + 0.99))
        t.pop("ends_at", None)
        return t

    async def get_status(self):
        return {
            "version": VERSION,
            "installed": installed(),
            "running": running(),
            "paired": ST["paired"],
            "busy": ST["busy"],
            "busy_kind": ST["busy_kind"],
            "error": ST["error"],
            "error_kind": ST["error_kind"],
            "autostart": ST["autostart"],
            "back_buttons": ST["back_buttons"],
            "controllers": list_controllers(),
            "selected": ST["selected"],
            "cable": on_cable(),
        }

    async def get_log(self):
        return {"log": tail()}

    async def install(self):
        log("[ui] install solicitado")
        if ST["busy"]:
            return {"ok": False, "error": "ocupado"}
        clear_error()
        ST["busy"] = "Instalando"
        ST["busy_kind"] = "install"
        spawn(do_install())
        return {"ok": True}

    async def pair(self):
        log("[ui] pair solicitado")
        if ST["busy"]:
            return {"ok": False, "error": "ocupado"}
        if not installed():
            return {"ok": False, "error": "instale a ponte primeiro"}
        clear_error()
        was_running = running()
        if was_running:
            await stop_bridge()
        ST["busy"] = "Pareando"
        ST["busy_kind"] = "pair"
        spawn(do_pair(was_running))
        return {"ok": True}

    async def start(self):
        log("[ui] start solicitado")
        return await start_bridge()

    async def stop(self):
        log("[ui] stop solicitado")
        return await stop_bridge()

    async def set_autostart(self, value=False):
        ST["autostart"] = bool(value)
        save_cfg()
        return {"ok": True}

    async def set_back_buttons(self, value=True):
        log("[ui] botoes traseiros: %s" % bool(value))
        ST["back_buttons"] = bool(value)
        save_cfg()
        if ST["busy"]:
            # instalacao/pareamento em andamento reinicia a ponte no fim
            return {"ok": True}
        if running():
            await stop_bridge()
            await start_bridge()
        else:
            await apply_back_buttons()
        return {"ok": True}

    async def set_controller(self, mac=""):
        mac = str(mac or "").upper()
        log("[ui] controle da ponte: %s" % (mac or "qualquer um"))
        if ST["busy"]:
            return {"ok": False, "error": "ocupado"}
        if mac and not any(c["mac"] == mac for c in list_controllers()):
            return {"ok": False, "error": "controle nao pareado"}
        if mac == ST["selected"]:
            return {"ok": True}
        ST["selected"] = mac
        save_cfg()
        if running():
            await stop_bridge()
            return await start_bridge()
        return {"ok": True}

    async def uninstall(self):
        await stop_bridge()
        shutil.rmtree(BASE, ignore_errors=True)
        ST["selected"] = ""
        ST["paired"] = False
        ST["paired_text"] = ""
        clear_error()
        return {"ok": True}
