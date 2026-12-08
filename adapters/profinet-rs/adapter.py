"""profinet-interop adapter for profinet-rs (an IO-Controller and DCP tool).

profinet-rs is a command-line program; this adapter runs it as a separate
process and turns what it prints into the documents of
docs/CONTAINER_CONTRACT.md. Acyclic records and the cyclic AR go through
its `serve` command (NDJSON on stdin and stdout, protocol PROTO), DCP
through its `--json` answers, ReadImplicit through `read --implicit`.

  profinet-interop controller --station NAME [--iface eth0] [--timeout S] [--discover S]
                  [--write SLOT:SUBSLOT:INDEX:HEX]... [--read SLOT:SUBSLOT:INDEX[:LEN]]...
                  [--implicit SLOT:SUBSLOT:INDEX]... [--hold S] [--device-access-reject-dcp-set]
                  [--gsdml FILE [--cycle-ms N] [--duration S] [--watchdog-factor N]
                   [--initial-level BYTE] [--prm-write SLOT:SUBSLOT:INDEX:HEX]...
                   [--reject-dcp-set] [--exclude-zero-io-submodules] [--dap-ident IDENT]
                   [--tolerate-missing-io-records]] [--capture-tick-ms N]
  profinet-interop dcp identify|set-name|set-ip|signal|reset
                  [--iface eth0] [--mac MAC] [--permanent] [--mode MODE]
                  [--capture-tick-ms N] [VALUE...]
  profinet-interop print-capabilities
  profinet-interop version
"""

import argparse
import json
import os
import queue
import subprocess
import sys
import threading
import time

PROFINET = "/usr/local/bin/profinet"
# The serve protocol this adapter was written for. profinet-rs's hello line
# carries its own; a different one fails the step instead of being misread.
PROTO = 11
UPSTREAM = open("/usr/local/lib/profinet-interop/upstream").read().split()
VERSION, REVISION = UPSTREAM[0], UPSTREAM[1]
LOG = "/run/profinet-interop/profinet-rs.log"


# The quiet-network tick: what tick() did, reported in every controller and
# dcp document as "captureTick" so a result says whether it was active.
TICK = {"active": False, "intervalMs": 0, "frames": 0, "error": None}


def tick(iface, interval_ms):
    """Send a PROFINET frame to this container's own MAC every interval_ms.

    A compatibility measure of this adapter, not part of profinet-rs.
    profinet-rs reads frames with libpcap (immediate mode, 1 ms timeout)
    and waits for its deadline between reads. On the harness's quiet veth
    network (Docker Desktop's linuxkit kernel 7.0, libpcap 1.10.3 and
    1.10.5) a read returns only when a later frame arrives: a DCP Identify
    answered once is never handed over and the command waits for ever.
    A real network has other traffic; here the adapter supplies it. The
    frame (EtherType 0x8892, FrameID 0xFFFF, which matches no request of
    profinet-rs) is addressed to the sender itself, so the bridge does not
    forward it (a capture at the peer shows none): it reaches profinet-rs's
    capture as an outgoing frame. It still wakes profinet-rs's reads, so
    timing seen on a quiet network (startup latency, read deadlines) is
    measured with it; --capture-tick-ms 0 turns it off. TICK records the
    interval and the frames sent.
    """
    import socket

    TICK["intervalMs"] = interval_ms
    if interval_ms <= 0:
        return
    try:
        s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW)
        s.bind((iface, 0))
        mac = bytes.fromhex(open(f"/sys/class/net/{iface}/address").read().strip().replace(":", ""))
    except OSError as e:
        TICK["error"] = str(e)
        log(f"tick: {e}\n")
        return
    frame = mac + mac + b"\x88\x92\xff\xff" + bytes(44)
    TICK["active"] = True

    def loop():
        while True:
            try:
                s.send(frame)
            except OSError as e:
                TICK["error"] = str(e)
                TICK["active"] = False
                return
            TICK["frames"] += 1
            time.sleep(interval_ms / 1000)

    threading.Thread(target=loop, daemon=True).start()


def emit(doc):
    if "steps" in doc:
        doc["captureTick"] = dict(TICK)
    json.dump(doc, sys.stdout, default=str)
    sys.stdout.write("\n")
    sys.stdout.flush()


def log(text):
    try:
        with open(LOG, "a") as f:
            f.write(text)
    except OSError:
        pass


def add(report, name, ok, value=None, error=None):
    entry = {"step": name, "ok": ok}
    if value is not None:
        entry["value"] = value
    if error:
        entry["error"] = error
    report["steps"].append(entry)
    return entry


def lines(text):
    out = []
    for ln in text.splitlines():
        ln = ln.strip()
        if ln.startswith("{"):
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def run(args, timeout):
    """Run profinet once; (exit, stdout, stderr). Exit None: timed out."""
    try:
        p = subprocess.run([PROFINET, *args], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        return None, e.stdout or "", e.stderr or ""
    log(f"$ profinet {' '.join(args)}\n{p.stdout}{p.stderr}exit {p.returncode}\n")
    return p.returncode, p.stdout, p.stderr


def tail(text, n=6):
    return " | ".join(text.strip().splitlines()[-n:])


def record_spec(spec, data):
    """SLOT:SUBSLOT:INDEX[:HEX or :LEN] -> (slot, subslot, index, extra)."""
    if "@" in spec:
        api, spec = spec.split("@", 1)
        if int(api, 0) != 0:
            raise ValueError("profinet-rs serve addresses API 0 only")
    parts = spec.split(":")
    if len(parts) not in (3, 4):
        raise ValueError(f"record address {spec!r}: want SLOT:SUBSLOT:INDEX[:{'HEX' if data else 'LEN'}]")
    extra = parts[3] if len(parts) == 4 else None
    if data and extra is None:
        raise ValueError(f"--write {spec!r} has no data")
    return int(parts[0], 0), int(parts[1], 0), int(parts[2], 0), extra


class Serve:
    """One `profinet serve` session: lines in, lines out, in order."""

    def __init__(self, argv):
        log(f"$ profinet {' '.join(argv)}\n")
        self.p = subprocess.Popen([PROFINET, *argv], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, bufsize=1)
        self.q = queue.Queue()
        self.err = []
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=self._stderr, daemon=True).start()

    def _read(self):
        for ln in self.p.stdout:
            log(ln)
            ln = ln.strip()
            if ln.startswith("{"):
                try:
                    self.q.put(json.loads(ln))
                except ValueError:
                    pass
        self.q.put(None)

    def _stderr(self):
        for ln in self.p.stderr:
            log("stderr: " + ln)
            self.err.append(ln.rstrip())

    def next(self, timeout):
        try:
            return self.q.get(timeout=timeout)
        except queue.Empty:
            return {"type": "timeout"}

    def send(self, obj):
        try:
            self.p.stdin.write(json.dumps(obj) + "\n")
            self.p.stdin.flush()
            return True
        except (BrokenPipeError, OSError):
            return False

    def close(self, timeout):
        try:
            self.p.stdin.close()
        except OSError:
            pass
        try:
            return self.p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.p.terminate()
            try:
                return self.p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.p.kill()
                return None


def wait_hello(s, report, name, timeout):
    """The hello line, or a failed step with what profinet said instead."""
    seen = []
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        m = s.next(deadline - time.monotonic())
        if m is None or m.get("type") == "timeout":
            break
        seen.append(m)
        if m.get("type") == "hello":
            if m.get("proto") != PROTO:
                add(report, name, False, m, f"serve protocol {m.get('proto')}, the adapter speaks {PROTO}")
                return None, seen
            add(report, name, True, m)
            return m, seen
        if m.get("type") in ("error", "refused"):
            break
    code = s.close(10)
    add(report, name, False, {"lines": seen, "exit": code}, tail("\n".join(s.err)) or "no hello line")
    return None, seen


def acyclic(args, report):
    """Records over a Device-Access AR (serve without --cyclic), in order."""
    argv = ["-i", args.iface, "serve", args.station, "--gap-ms", "0"]
    if args.device_access_reject_dcp_set:
        argv.append("--device-access-reject-dcp-set")
    s = Serve(argv)
    hello, _ = wait_hello(s, report, "device-access", args.timeout + 20)
    if hello is None:
        return
    rid = 0
    for op, spec in args.records:
        rid += 1
        name = f"{op} {spec}"
        try:
            slot, sub, idx, extra = record_spec(spec, op == "write")
        except ValueError as e:
            add(report, name, False, error=str(e))
            continue
        cmd = {"id": rid, "cmd": op, "slot": slot, "subslot": sub, "index": idx}
        if op == "write":
            cmd["hex"] = extra
        else:
            cmd["len"] = int(extra, 0) if extra else 4096
        if not s.send(cmd):
            add(report, name, False, error="serve ended: " + tail("\n".join(s.err)))
            break
        deadline = time.monotonic() + 30
        while True:
            m = s.next(max(0.1, deadline - time.monotonic()))
            if m is None:
                add(report, name, False, error="serve ended: " + tail("\n".join(s.err)))
                break
            if m.get("type") == "timeout" and time.monotonic() >= deadline:
                add(report, name, False, error="no answer within 30 s")
                break
            if m.get("id") != rid:
                continue
            t = m.get("type")
            if t == "data":
                add(report, name, True, m.get("hex", ""))
            elif t == "ok":
                add(report, name, True)
            elif t == "read_error":
                add(report, name, False, {"pnio": m.get("pnio")}, f"PNIO {m.get('pnio')}: {m.get('msg')}")
            else:
                add(report, name, False, m, m.get("msg") or t)
            break
    if args.hold:
        time.sleep(args.hold)
    rid += 1
    s.send({"id": rid, "cmd": "quit"})
    code = s.close(15)
    add(report, "device-access-release", code == 0, {"exit": code}, None if code == 0 else tail("\n".join(s.err)))


def implicit(args, report):
    for spec in args.implicit:
        name = f"implicit {spec}"
        try:
            slot, sub, idx, _ = record_spec(spec, False)
        except ValueError as e:
            add(report, name, False, error=str(e))
            continue
        code, out, err = run(["-i", args.iface, "read", args.station, "--slot", str(slot), "--subslot", str(sub),
                              "--index", hex(idx), "--implicit"], args.timeout + 20)
        body = out.strip().splitlines()
        if code == 0 and len(body) >= 2 and body[-2].startswith("Read "):
            add(report, name, True, body[-1].strip())
        else:
            add(report, name, False, {"exit": code}, tail(err or out))


def cyclic(args, report):
    argv = ["-i", args.iface, "serve", args.station, "--cyclic", "--gsdml", args.gsdml,
            "--cycle-ms", str(args.cycle_ms), "--watchdog-factor", str(args.watchdog_factor),
            "--seconds", str(int(args.duration)), "--keepalive-ms", "0"]
    if args.initial_level or args.prm_write:
        # Driving outputs or writing parameterisation records needs both.
        argv += ["--allow-mask", hex(args.initial_level or 0xFF), "--i-am-on-the-bench"]
    if args.initial_level:
        argv += ["--initial-level", hex(args.initial_level)]
    for w in args.prm_write:
        argv += ["--prm-write", w]
    if args.reject_dcp_set:
        argv.append("--reject-dcp-set")
    if args.exclude_zero_io_submodules:
        argv.append("--exclude-zero-io-submodules")
    if args.dap_ident:
        argv += ["--dap-ident", args.dap_ident]
    if args.tolerate_missing_io_records:
        argv.append("--tolerate-missing-io-records")
    s = Serve(argv)
    hello, seen = wait_hello(s, report, "cyclic-session", args.timeout + 30)
    if hello is None:
        return
    inputs, statuses, alarms, warnings, states, other = {}, [], [], [], [], []
    started = stopped = None
    deadline = time.monotonic() + args.duration + 60
    while time.monotonic() < deadline:
        m = s.next(1)
        if m is None:
            break
        t = m.get("type")
        if t == "timeout":
            continue
        if t == "cyclic":
            k = f"{m['slot']}:{m['subslot']}"
            e = inputs.setdefault(k, {"data": "", "frames": 0, "distinct": set()})
            e["data"] = m.get("hex", "")
            e["frames"] += 1
            e["distinct"].add(e["data"])
        elif t == "cyclic_started":
            started = m
        elif t == "input_status":
            statuses.append(m)
        elif t in ("alarm", "device_alarm"):
            alarms.append(m)
        elif t == "warning":
            warnings.append(m)
        elif t == "cyclic_state":
            states.append(m)
        elif t == "stopped":
            stopped = m
        else:
            other.append(m)
    code = s.close(20)
    errors = [m for m in other if m.get("type") in ("error", "refused", "transport_error", "ar_lost")]
    err = "; ".join(str(m.get("msg") or m.get("error") or m) for m in errors) or tail("\n".join(s.err))
    add(report, "start-cyclic", started is not None, started, None if started else err)
    report["inputs"] = {k: {"data": v["data"], "frames": v["frames"], "values": len(v["distinct"])} for k, v in inputs.items()}
    report["inputStatus"] = statuses
    report["alarms"] = alarms
    report["warnings"] = warnings
    report["states"] = states
    report["lines"] = other
    if started is not None:
        add(report, "cyclic-stats", stopped is not None and "rx" in stopped, stopped)
    add(report, "stop-cyclic", code == 0, {"exit": code}, None if code == 0 else err)


def controller(args):
    report = {"schemaVersion": "1.0", "adapter": "profinet-rs", "version": VERSION, "station": args.station, "steps": []}
    # discover waits out its whole window (it enumerates every device).
    code, out, err = run(["-i", args.iface, "-t", str(args.discover), "--json", "discover"], args.discover + 20)
    found = [d for m in lines(out) if m.get("type") == "devices" for d in m.get("devices", []) if d.get("name") == args.station]
    add(report, "discover", bool(found), found[0] if found else lines(out), None if found else tail(err or out) or "station not found")
    if not found:
        emit(report)
        return 0
    if args.records or args.hold:
        acyclic(args, report)
    implicit(args, report)
    if args.gsdml:
        cyclic(args, report)
    emit(report)
    return 0


def dcp_cmd(args):
    report = {"schemaVersion": "1.0", "adapter": "profinet-rs", "version": VERSION, "op": args.op, "steps": []}
    base = ["-i", args.iface, "--json"]
    if args.op == "identify":
        argv = base + ["-t", str(args.timeout), "discover"]
    elif args.op == "set-name":
        argv = base + ["set-param", args.mac, "name", args.value[0]] + (["--permanent"] if args.permanent else [])
    elif args.op == "set-ip":
        ip, mask, gw = args.value
        argv = base + ["set-ip", args.mac, ip, mask, gw] + (["--permanent"] if args.permanent else [])
    elif args.op == "signal":
        argv = base + ["signal", args.mac]
    elif args.op == "reset":
        argv = base + ["reset", args.mac, "--mode", args.mode]
    else:
        print(f"unknown operation {args.op}", file=sys.stderr)
        return 2
    if args.op != "identify" and not args.mac:
        print(f"{args.op} needs --mac", file=sys.stderr)
        return 2
    code, out, err = run(argv, args.timeout + 20)
    ans = lines(out)
    m = ans[-1] if ans else None
    if args.op == "identify":
        ok = m is not None and m.get("type") == "devices"
        value = m.get("devices") if ok else m
    else:
        # A Set answers ok, or error refused (with dcp_error, the DCP block
        # error) or timeout.
        ok = m is not None and m.get("type") == "result" and m.get("ok") is True
        value = m
    add(report, args.op, ok, value, None if ok else tail(err or out) or "no answer")
    emit(report)
    return 0


def capabilities():
    emit({"schemaVersion": "1.0", "adapter": "profinet-rs", "implementation": "profinet-rs", "version": VERSION,
          "license": "GPL-3.0-only", "roles": ["controller", "dcp-tool"],
          "features": {"dcpIdentify": True, "dcpGet": False, "dcpSetName": True, "dcpSetIP": True, "dcpSignal": True,
                       "dcpReset": True, "connect": True, "iosar": True, "readWrite": True, "readImplicit": True,
                       "im0to4": True, "diagnosisRecords": True, "moduleDiff": True, "rtClass1Legacy": True,
                       "alarms": True, "lldp": False, "gsdml": True, "rejectDCPSet": True},
          "upstream": {"name": "profinet-rs", "version": VERSION, "revision": REVISION,
                       "independentEngine": False, "derivedFrom": "profinet-py"}})


def main():
    p = argparse.ArgumentParser(prog="profinet-interop")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("controller")
    c.add_argument("--iface", default="eth0")
    c.add_argument("--station", required=True)
    c.add_argument("--timeout", type=float, default=10.0)
    c.add_argument("--discover", type=int, default=2, help="DCP discovery window in seconds")
    c.add_argument("--write", action="append", dest="records", default=[], type=lambda s: ("write", s))
    c.add_argument("--read", action="append", dest="records", type=lambda s: ("read", s))
    c.add_argument("--implicit", action="append", default=[])
    c.add_argument("--hold", type=float, default=0, help="seconds the Device-Access AR stays open after the records")
    c.add_argument("--device-access-reject-dcp-set", action="store_true")
    c.add_argument("--gsdml")
    c.add_argument("--cycle-ms", type=int, default=16)
    c.add_argument("--duration", type=float, default=3.0)
    c.add_argument("--watchdog-factor", type=int, default=6)
    c.add_argument("--initial-level", type=lambda s: int(s, 0), default=0)
    c.add_argument("--prm-write", action="append", default=[])
    c.add_argument("--reject-dcp-set", action="store_true")
    c.add_argument("--exclude-zero-io-submodules", action="store_true")
    c.add_argument("--tolerate-missing-io-records", action="store_true")
    c.add_argument("--dap-ident")
    c.add_argument("--capture-tick-ms", type=int, default=20, help="quiet-network tick interval; 0 turns it off")
    d = sub.add_parser("dcp")
    d.add_argument("op")
    d.add_argument("value", nargs="*")
    d.add_argument("--iface", default="eth0")
    d.add_argument("--mac")
    d.add_argument("--permanent", action="store_true")
    d.add_argument("--mode", default="communication")
    d.add_argument("--timeout", type=int, default=3)
    d.add_argument("--capture-tick-ms", type=int, default=20, help="quiet-network tick interval; 0 turns it off")
    sub.add_parser("print-capabilities")
    sub.add_parser("version")
    a = p.parse_args()
    os.makedirs("/run/profinet-interop", exist_ok=True)
    if a.cmd in ("controller", "dcp"):
        tick(a.iface, a.capture_tick_ms)
    if a.cmd == "controller":
        return controller(a)
    if a.cmd == "dcp":
        return dcp_cmd(a)
    if a.cmd == "version":
        print("profinet-rs", VERSION, REVISION[:12])
        return 0
    capabilities()
    return 0


if __name__ == "__main__":
    sys.exit(main())
