# Container contract

Version: **1.8** (`contract_version` in [versions.yaml](../versions.yaml))

Version 1.8 makes profinet-rs's quiet-network tick an option
(`--capture-tick-ms N` of its `controller` and `dcp`, default 20, 0 turns
it off) and reports it in each of their documents as `captureTick`.

Version 1.7 adds the adapter `profinet-rs` (IO-Controller and DCP tool:
its `controller` and `dcp` below), the capability `upstream.derivedFrom`
(the stack an image's stack is derived from, when it is not independent of
it) and the feature `rejectDCPSet`.

Version 1.6 extends the `otfabric` controller: `--read`, `--write` and
`--implicit` take a record of any API (`API@` before the address; the
report names it as `api`), and each input in the report counts the
distinct input data seen while the AR ran (`values`).

Version 1.5 adds the profinet-py controller's `--write` and `--read`:
records of any API, slot, subslot and index, written and read in the
order given.

Version 1.4 adds the tshark command `fields`: the values tshark decodes
for named fields, so that a consumer can check what a frame means, not
only that it is well formed.

Version 1.3 adds the `upstream` object of the capability document: the
stack behind the adapter and whether its protocol engine is independent
(`upstream.independentEngine`), and the adapter `otfabric` (OT Fabric's own
stack, `own/go-profinet/`).

Every adapter image runs one reference implementation of PROFINET IO and
exposes it through the same entrypoint, `profinet-interop`, with the commands
of the roles it has. Consumers (the interop tests of
[go-profinet](https://github.com/otfabric/go-profinet/tree/main/interop))
depend on this document, not on an adapter's source. A change that breaks it
bumps the major version; an addition bumps the minor one. Documents carry
`schemaVersion` `"1.0"`.

## Image layout

| Item | Value |
|------|-------|
| Image | `profinet-interop-<adapter>` (local builds: `:dev`); see [versions.yaml](../versions.yaml) for which images may be published. The one published image is `ghcr.io/otfabric/profinet-interop-otfabric` (adapter `otfabric`, OT Fabric's own stack: [own/go-profinet/README.md](../own/go-profinet/README.md)) |
| Entrypoint | `/usr/local/bin/profinet-interop` |
| Capabilities | the container needs `CAP_NET_RAW` and `CAP_NET_ADMIN` (raw Ethernet sockets; DCP Set IP changes the interface address) |
| Interface | `eth0`, attached to a Docker bridge network with a static IPv4 address (MRP ring nodes: no Docker network, ring ports moved in by the consumer: see `node`) |
| Licences | `/licenses/<implementation>/` (the upstream licence and the pinned commit) |
| Runtime directory | `/run/profinet-interop/` (raw logs of the implementation, readiness file `ready`) |

Layer 2 traffic (DCP, RT, alarms on EtherType 0x8892) passes a Linux bridge
unchanged. LLDP (01:80:C2:00:00:0E) does not unless the bridge's
`group_fwd_mask` has bit 14 set; the go-profinet harness sets it from a
privileged container in the host's network namespace, and reports LLDP as
not applicable where that is impossible.

## Commands

```text
profinet-interop print-capabilities           # capability document (JSON)
profinet-interop version                      # one line: implementation and version
profinet-interop device [flags]               # IO-Device roles: run until SIGTERM
profinet-interop controller [flags]           # IO-Controller roles: one scenario, one report
profinet-interop dcp <operation> [flags]      # DCP tool roles: one operation, one report
profinet-interop decode FILE.pcap             # decoder roles (scapy)
profinet-interop check FILE.pcap              # decoder roles (tshark)
profinet-interop fields FILE.pcap FILTER FIELD... # decoder roles (tshark, 1.4): decoded field values
profinet-interop button2                      # pnet: press the sample application's button 2
profinet-interop print-gsdml                  # pnio-rs: the device's GSDML
profinet-interop node --role mrm|mrc|mra [flags]  # MRP ring node roles (umrp, mrp): run until SIGTERM
profinet-interop status                       # MRP ring node roles: the node's state (JSON)
profinet-interop kernel-mrp                   # mrp: exit 0 when the kernel has bridge MRP support
profinet-interop snmp OP --host IP [flags] OID... # SNMP manager roles (netsnmp): one operation, one report
```

An unknown command or flag exits with status 2. `make contract` checks every
image against this: `version` prints one line, `print-capabilities` a
capability document with the adapter's name that is valid against
[schemas/capabilities.schema.json](../schemas/capabilities.schema.json),
and an unknown command exits 2.

### `device`

| Flag | Default | Meaning |
|------|---------|---------|
| `--iface IF` | `eth0` | interface |
| `--station NAME` | implementation default | NameOfStation |
| `--diag SLOT:CH:ERROR` | none | pnio-rs only: a channel diagnosis the device reports |

The device writes one JSON object per line on stdout. Every object has an
`event` member; the first is

```json
{"event":"start","adapter":"pnet","iface":"eth0","mac":"…","ip":"…","station":"…"}
```

The events after it are the implementation's own, derived from its log:

| Adapter | Events |
|---------|--------|
| `pnet` | `connect`, `prmend`, `appready-confirmed`, `cyclic-started`, `write` (`index`), `read` (`index`), `alarm-confirmed`, `alarm-ack-confirmed`, `process-alarm-sent`, `diagnosis-added`, `diagnosis-removed`, `signal`, `reset`, `release`, `closed`, `abort`, `plug-submodule` |
| `pnio-rs` | `ar-state` (`state`: `Idle`, `Data`, `Idle (abort: …)`), `rt-stats`, `verdict` |

Adapter-specific commands of the device role:

| Adapter | Command | Effect |
|---------|---------|--------|
| `pnet` | `button2` | presses the sample application's button 2, which steps through a process alarm, adding, updating and removing a diagnosis, and a logbook entry |
| `pnio-rs` | `print-gsdml` | writes the device's GSDML (pnio-rs's own sample file) to stdout |

### `controller` (profinet-py)

```text
profinet-interop controller --station NAME [--iface eth0] [--gsdml FILE]
        [--rr N] [--duration S] [--timeout S] [--output SLOT:SUBSLOT:HEX]... [--read-input SLOT:SUBSLOT]...
        [--reparam SLOT:SUBSLOT:INDEX:HEX]...
        [--write [API@]SLOT:SUBSLOT:INDEX:HEX]... [--read [API@]SLOT:SUBSLOT:INDEX]...
```

Runs the scenario: DCP discovery, I&M0 to I&M4, an I&M1 write, a user record
write and read (slot 2, subslot 1, index 0x0010), ReadImplicit of I&M0, a
read of an unknown index, the ModuleDiffBlock, diagnosis, slot discovery,
the records of `--write` and `--read` (since 1.5; steps `write SPEC` and
`read SPEC`, in the order given, in API 0 when SPEC names none; a read's
value is the record data in hex) and, with `--gsdml`, a cyclic AR built from the GSDML file, setting the outputs
and reading the inputs; with `--reparam` (since 1.1), a re-parameterization
of that AR after `--duration`: steps `prm-begin`, `reparam-write …`,
`prm-end` and `reparam-application-ready` (the device's ApplicationReady,
answered). It prints one report:

```json
{"schemaVersion":"1.0","adapter":"profinet-py","version":"0.6.6","station":"…",
 "steps":[{"step":"discover","ok":true,"value":{…}},{"step":"read-im0","ok":true,"value":{…}},…],
 "alarms":[…]}
```

A step that fails has `"ok":false` and an `error`; the report itself is
always written and the exit status is 0 unless the command line is wrong.

### `controller` (profinet-rs, since 1.7)

```text
profinet-interop controller --station NAME [--iface eth0] [--discover S] [--timeout S]
        [--write SLOT:SUBSLOT:INDEX:HEX]... [--read SLOT:SUBSLOT:INDEX[:LEN]]...
        [--implicit SLOT:SUBSLOT:INDEX]... [--hold S] [--device-access-reject-dcp-set]
        [--gsdml FILE [--cycle-ms N] [--duration S] [--watchdog-factor N]
         [--initial-level BYTE] [--prm-write SLOT:SUBSLOT:INDEX:HEX]... [--reject-dcp-set]
         [--exclude-zero-io-submodules] [--dap-ident IDENT] [--tolerate-missing-io-records]]
        [--capture-tick-ms N]
```

Runs DCP discovery (`discover`, a window of `--discover` seconds, default
2), then, with `--write`, `--read` or `--hold`, a Device-Access AR whose
records are read and written in the order given (steps `device-access`,
`write SPEC`, `read SPEC` with the data in hex, `device-access-release`;
`--hold` keeps the AR open that many seconds after the records; API 0
only), each `--implicit` as a ReadImplicit (`implicit SPEC`), and, with
`--gsdml`, a cyclic AR held for `--duration` seconds (steps
`cyclic-session`, `start-cyclic` with profinet-rs's `cyclic_started`
line, `cyclic-stats` with its `stopped` line (`tx`, `rx`, `missed`) and
`stop-cyclic`, ok when profinet-rs exits 0). `--initial-level` drives
that octet into the first octet of the output submodule profinet-rs
chooses; `--prm-write` and the flags after it are profinet-rs's `serve`
options of the same name. A refused read has `"ok":false`, the PNIO status
as `value.pnio` and the error `PNIO <status>: <text>`. The report adds

| Member | Content |
|--------|---------|
| `inputs` | per `SLOT:SUBSLOT`: the last input `data` (hex), the `frames` received and the distinct `values` seen |
| `inputStatus` | profinet-rs's `input_status` lines (IOPS per submodule) |
| `alarms` | its `device_alarm` and `alarm` lines |
| `warnings`, `states` | its `warning` and `cyclic_state` lines |
| `lines` | every other line of the cyclic session (`status`, `error`, `safe_shutdown`, …) |
| `captureTick` (1.8) | the quiet-network tick: `active`, `intervalMs`, the `frames` sent so far and an `error` (or null) |

The quiet-network tick (1.8) is a compatibility measure of this adapter,
not of profinet-rs: on Docker Desktop's quiet veth network profinet-rs's
libpcap read returns only when a later frame arrives (see
[INTEROPERABILITY.md](INTEROPERABILITY.md)), so the adapter sends a
PROFINET frame (FrameID 0xFFFF) to its own MAC every `--capture-tick-ms`
milliseconds (default 20; 0 turns it off). The bridge does not forward
it, but it wakes profinet-rs's reads: timing measured with it (startup
latency, read deadlines on a quiet network) is qualified by it, and
`captureTick` in the `controller` and `dcp` documents says whether it was
active.

The exit status is 0 unless the command line is wrong.

### `dcp`

| Adapter | Operations |
|---------|------------|
| `profinet-py` | `identify`, `get --mac M`, `set-name NAME --mac M [--permanent]`, `set-ip IP MASK GW --mac M [--permanent]`, `signal --mac M`, `reset --mac M` |
| `profinet-rs` (1.7) | `identify [--timeout S]`, `set-name NAME --mac M [--permanent]`, `set-ip IP MASK GW --mac M [--permanent]`, `signal --mac M`, `reset --mac M [--mode MODE]` (a mode of profinet-rs's `reset`, default `communication`), each with `[--capture-tick-ms N]` (1.8); the document has `captureTick`; the step's `value` is the device list (`identify`) or profinet-rs's answer line (`ok`, `error`, `dcp_error`, `detail`) |
| `pnio-dcp` | `identify-all [--timeout S]`, `identify --mac M`, `get-name --mac M`, `get-ip --mac M`, `set-name --mac M NAME [--temporary]`, `set-ip --mac M IP MASK GW [--temporary]`, `blink --mac M`, `reset --mac M` |

Each prints one JSON document with `ok` (or the steps of profinet-py), the
value read and, for a Set, the DCP block error `code` and its `message`.

### `node` and `status` (MRP ring nodes: umrp, mrp)

A ring node is a container started without a Docker network: the
consumer creates a veth pair for each cable of the ring and moves its ends
into the nodes' network namespaces (it needs a privileged container in
the host's PID and network namespaces). `node` waits for both ring ports,
bridges them (`br0`), starts the MRP daemon and runs until SIGTERM.

| Flag | Default | Meaning |
|------|---------|---------|
| `--role mrm\|mrc\|mra` | (required) | ring role: manager, client or automatic manager (since 1.2) |
| `--prio N` | the daemon's: 0x8000, 0xA000 for `mra` | manager priority (since 1.2) |
| `--pport IF`, `--sport IF` | `ringA`, `ringB` | primary and secondary ring port |
| `--recv 200\|500` | `200` | recovery profile (ms) |
| `--ring-nr N` | `1` | ring instance |

Events: `start`, `ready`, `ring` (`role`: what the node acts as, `MRM` or
`MRC`, since 1.2; `state`: the daemon's MRM or MRC state,
`CHK_RC` ring closed, `CHK_RO` ring open, `PT_IDLE`, `DE_IDLE`, …), `exit`;
`error` (`error`: why; exit 1) when the ring ports or the daemon do not
come up; the mrp adapter prints the event `unsupported` and exits 3 when
the kernel has no bridge MRP support. On SIGTERM a node deletes its ring
instance and its bridge, then exits. `status` prints

```json
{"ring":"CHK_RC","role":"MRM","flushes":3,"probes":100,
 "ports":[{"name":"ringA","state":"forwarding","oper":"up","rxPackets":…,"txPackets":…,"rxDropped":…},…]}
```

`role` (since 1.2) is what the node acts as: an `mra` node is `MRM` or
`MRC`. umrp adds `fdbDynamic`, the dynamic FDB entries of its bridge.
`flushes` counts the FDB flushes of the MRP daemon (-1 where the kernel
does them and they cannot be observed), `probes` the probe frames
(EtherType 0x88B5, broadcast) the node's bridge delivered to the node: a
consumer sends a known number around the ring to find a loop (a probe
counted twice) or a hole (not counted).

### `snmp` (Net-SNMP)

```text
profinet-interop snmp get|getnext|bulkget|walk|bulkwalk --host IP [--port 161] [--community public]
        [--version 1|2c] [--timeout S] [--retries N] [--max-rep N] [--non-rep N] OID...
profinet-interop snmp set --host IP [flags] --set OID TYPE VALUE
```

Runs one Net-SNMP tool (snmpget, snmpgetnext, snmpbulkget, snmpwalk,
snmpbulkwalk, snmpset) with numeric OIDs and no MIB files, and prints

```json
{"schemaVersion":"1.0","adapter":"netsnmp","op":"get","exit":0,"ok":true,
 "varbinds":[{"oid":"1.3.6.1.2.1.1.5.0","type":"Hex-STRING","value":"64 75 74","hex":"647574"},…],
 "errorStatus":"noSuchName","failedObject":"…","timeout":true}
```

`type` is Net-SNMP's name of the type it decoded (`INTEGER`, `Hex-STRING`,
`OID`, `Timeticks` with `value` the hundredths, `Counter32`, `Counter64`,
`Gauge32`, `IpAddress`, …) or the exception it reported (`noSuchObject`,
`noSuchInstance`, `endOfMibView`); octet strings carry `hex`.
`errorStatus` and `failedObject` are those of an error response
(`noSuchName`, `notWritable`, `tooBig`, …), `timeout` that no answer came;
`ok` is true when the tool succeeded without either.

### `decode` and `check`

`decode` (scapy) reports the frames per kind (`dcp`, `rt`, `alarm`, `mrp`,
`ptcp`, `udp`, …), the DCE/RPC packets per type and operation, the frames
of a PROFINET kind that scapy could not decode into a structured layer
(`undecoded`), and (since 1.1) the frames of a kind scapy has no dissector
for, MRP and PTCP, read but not decoded (`notDissected`,
`notDissectedCount`): those are a limit of the decoder, not evidence.
`check` (tshark) reports the frames per protocol, the malformed frames and
the expert infos of severity warning or error.

`fields` (tshark, since 1.4) reports, for every frame that matches the
display filter `FILTER`, every occurrence of each field `FIELD` (a tshark
field name such as `pn_io.api`) in frame order, as tshark prints it
(`0x00004e01` for a hexadecimal field). A field that occurs several times
in a frame, the API of a read header and of the block that follows,
lists every occurrence:

```json
{"schemaVersion":"1.0","adapter":"tshark","version":"4.4.19","filter":"pn_io.index == 0xf821",
 "frames":[{"frame":17,"fields":{"pn_io.number_of_apis":["2"],"pn_io.api":["0x00000000","0x00000000","0x00004e01"]}}]}
```

A field without a value in a frame has an empty list; no matching frame
gives an empty `frames`. A filter or field tshark does not know, a field
name with a character other than letters, digits, `_`, `.` and `-`, a file
it cannot read, or fewer than three arguments exit 2. Values are separated
by commas inside tshark, so a field whose value contains one (a text
field) is split: `fields` is for numeric fields.

## `print-capabilities`

```json
{"schemaVersion":"1.0","adapter":"pnet","implementation":"p-net","version":"…","license":"GPL-3.0-only",
 "roles":["device"],"features":{"dcpIdentify":true,"lldp":true,"connect":true,…}}
```

`features` says what the implementation supports, so that a consumer can
tell a failing test from a feature the peer does not have. The feature
names follow the tables of [MATRIX.md](MATRIX.md).

[schemas/capabilities.schema.json](../schemas/capabilities.schema.json)
describes the document: the fields `schemaVersion`, `adapter`,
`implementation`, `license`, `roles` and `upstream` are required; a role is
one of `device`, `controller`, `dcp-tool`, `decoder`, `mrp-node` and
`snmp-manager`; and `features` holds only the feature names the schema
lists, each with its type. A feature is `true` or `false`; `dcpSetIP` and
`alarms` may instead be a string that says how far the support goes, and
`frameIdRange`, `requires`, `ifdriver` (strings) and `dcpIdentifyFilters`,
`recoveryProfiles`, `versions`, `operations` (lists of strings) carry a
value. `scripts/check-capabilities.py` checks a document against it. A new
feature or role goes into the schema in the same change as the adapter that
declares it.

`upstream` (1.3): `name` and `version` of the stack, optionally its
`revision`, and `independentEngine`: false for an image whose stack is not
independent of the systems tested against it (OT Fabric's own,
`profinet-interop-otfabric`). `results.json` of `scripts/interop.sh`
records it as `independent`; an image of an earlier contract counts as
independent. `derivedFrom` (1.7) names the stack an image's stack is
derived from when it is not independent of it: profinet-rs is a port of
profinet-py.

```json
"upstream":{"name":"pnio-rs","version":"v0.1.0","revision":"798500c1…","independentEngine":true}
```

### `otfabric` (OT Fabric's own stack)

go-profinet behind the contract, with the roles `device`, `controller` and
`dcp-tool`. Its commands are those of go-profinet's interop node; every one
takes `--iface IF` (default `eth0`) and prints one JSON object per line.

| Command | Flags (selection) | Prints |
|---------|-------------------|--------|
| `device` | `--station NAME` (default `otf-device`), `--model FILE` (model JSON or GSDML; default: a built-in device with slots 1–3), `--gsdml-out FILE` (writes the device's GSDML first), `--alarm-after D`, `--hello 0\|1\|2`, `--snmp COMMUNITY` | events `start` (`station`, `mac`, `ip`), `ar` (`type`, `from`, `to`), `write`, `output`, `name`, `ip`, `signal`, `reset`, `alarm-ack`, `diagnosis-sent`, `stop` |
| `controller` | `--station NAME`, `--model FILE`, `--advanced`, `--rr N`, `--duration D`, `--timeout D`, `--im0`, `--diag`, `--read`/`--implicit [API@]S:SS:INDEX`, `--write [API@]S:SS:INDEX:HEX` (`API@` since 1.6), `--param`/`--wm`/`--reparam S:SS:INDEX:HEX`, `--output S:SS:0:HEX` | events `state`, `alarm`, then one `report` (`running`, `im0`, `records`, `implicit`, `inputs`, `stats`, `error`) |
| `dcp` | `--mac M` or `--station NAME`, `--wait D`, `--permanent`; operation `identify`, `get`, `set-name NAME`, `set-ip IP/PREFIX`, `signal`, `reset` (flags before the operation) | one `dcp` object (`devices`, `identity`, `error`) |
| `lldp` | `--wait D` | one `lldp` object (`neighbors`) |

A record address without `API@` is in API 0; the API is a number in
decimal or with a `0x` prefix (`0x4E01@1:1:0x7000`). Each entry of
`records` (`op` `read` or `write`) and of `implicit` names its `slot`,
`subslot` and `index`, and `api` when it is not 0 (since 1.6); a read has
`data` (hex), a failure `error` and, in `records`, the PNIO `status`
the device answered. Each entry of `inputs`, keyed `SLOT:SUBSLOT`, has
the last `data` (hex), its `iops` and (since 1.6) `values`: how many
distinct input data the controller saw while the AR ran, sampled every
50 ms, so that a consumer can tell whether the device's inputs changed.

A failing step is reported in the document (exit 0); a malformed record
address or a command that cannot start exits 1 with an `error` event.
go-profinet's MRP ring node is not behind `node` in this image.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | the command ran; failures of steps are in the report |
| 1 | the implementation failed to start |
| 2 | usage error: unknown command, flag or operation |
| 3 | the host does not support the implementation (mrp: no bridge MRP in the kernel) |
