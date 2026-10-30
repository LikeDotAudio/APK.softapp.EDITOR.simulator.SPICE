# Contract Bindings Specification — `SIMULATION:engine:SPICE`

Part of the **APK.audio** system-wide contracts enforcer framework (`APK:PODS/contracts`).

---

## 📜 Contract Binding Philosophy

All messages, heartbeats, state announcements, and control commands in `SIMULATION:engine:SPICE` MUST conform strictly to the global contract rules defined in `APK:PODS/contracts`.

### 1. Mailbox Topic Structure
- **`incoming/{leaf}`** (*Module -> Bus*): Reports item state, telemetry, discoveries, and test results.
- **`outgoing/{leaf}`** (*Bus -> Module*): Subscribes to commands, setpoints, and test executions.

```text
APK.audio/System/Protocols/SIMULATION:engine:SPICE/incoming/{state,detail,interface,telemetry,discovered,selftest_result}
APK.audio/System/Protocols/SIMULATION:engine:SPICE/outgoing/{command,enable,selftest_run}
```

### 2. Retain Policy Rules
- **Conclusions & Positions (`retain = True`)**: `state`, `detail`, `interface`, `selftest`, `selftest_result`, `enable`.
- **Samples & Gestures (`retain = False`)**: `telemetry`, `discovered`, `command`, `selftest_run`.

---

## 🔌 Language Binding Integrations

- **Rust**: Link `apkaudio-contracts` crate (`APK:PODS/contracts/rust`)
- **TypeScript / Node**: Import `@apkaudio/contracts` package (`APK:PODS/contracts`)
- **Python**: Import `apkaudio_contracts` module (`APK:PODS/contracts/python`)

---

## 🛡️ Enforced Verification
Nothing validates this module against the contracts today. The monorepo's contracts
validator (`npm run validate` in the root `contracts/`) lints every `PODS/` `config.ini`
topic, and this module has no `config.ini` and publishes nothing (see the wiki's
PRINCIPLES.md). The root `check.sh comprotocols` lane this file used to name now tests only
the AES70 crate. What does run here is the module's own suite:
```bash
python3 -m pytest -m "not needs_kicad and not needs_ngspice"
```
