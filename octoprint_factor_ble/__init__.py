# -*- coding: utf-8 -*-
import subprocess
import octoprint.plugin
import octoprint
from .ble_server import FactorBLE
from .wifi_scan import scan_wifi_networks
import uuid as _uuid

__plugin_name__ = "Factor BLE"
__plugin_identifier__ = "factor_ble"
__plugin_version__ = "0.1.0"
__plugin_pythoncompat__ = ">=3.8,<4"

class FactorBlePlugin(
    octoprint.plugin.SettingsPlugin,
    octoprint.plugin.StartupPlugin,
    octoprint.plugin.ShutdownPlugin,
):
    """
    - UI 없음(Jinja/JS 없음)
    - OctoPrint 시작 시 BLE 광고 자동 시작
    - 설정은 config.yaml 로만(장치명, 자동 시작, 권한 시도)
    """
    def __init__(self):
        self._ble = None

    # --- Settings (config.yaml 전용) ---
    def get_settings_defaults(self):
        return dict(
            device_name="FACTOR-PI",
            autostart=True,         # 기본값: 자동 시작
            grant_privilege=True,   # 기본값: 권한 베스트에포트 시도
            verbose_log=False,      # 필요 시만 상세 로그
            equipment_uuid=""
        )

    # --- Lifecycle ---
    def on_after_startup(self):
        # 권한 베스트에포트(루트 필요 항목은 실패해도 무시하고 로그만)
        if self._settings.get_boolean(["grant_privilege"]):
            self._best_effort_privilege()

        if self._settings.get_boolean(["autostart"]):
            self._start_ble()

    def on_shutdown(self):
        self._stop_ble()

    # --- Internal BLE control ---
    def _start_ble(self):
        if self._ble is not None:
            return
        try:
            name = self._settings.get(["device_name"]) or "FACTOR-PI"
            self._ble = FactorBLE(self._logger, self._route_ble_command)
            self._ble.start(local_name=name)
            self._logger.info("[BLE] started: %s", name)
        except Exception:
            self._logger.exception("BLE start failed")
            self._ble = None

    def _stop_ble(self):
        if not self._ble:
            return
        try:
            self._ble.stop()
        except Exception:
            pass
        self._ble = None
        self._logger.info("[BLE] stopped")

    # --- UUID persistence helpers ---
    def _get_persisted_uuid(self):
        v = (self._settings.get(["equipment_uuid"]) or "").strip()
        return v or None

    def _persist_uuid(self, u: str):
        if not u:
            return
        self._settings.set(["equipment_uuid"], u)
        try:
            self._settings.save(trigger_event=True)  # config.yaml 즉시 저장
            self._logger.info("[EQ] equipment_uuid persisted: %s", u)
        except Exception as e:
            self._logger.warning("[EQ] persist uuid failed: %s", e)

    def _reconcile_equipment_uuid(self, fw_uuid: str | None):
        """
        fw_uuid: 펌웨어(M115 등)에서 얻은 UUID (없을 수 있음)
        반환: (current_uuid, is_new_equipment, prev_uuid, changed)
        """
        prev = self._get_persisted_uuid()
        cur = (fw_uuid or "").strip() or None
        is_new = False
        changed = False

        if prev:
            if cur and cur != prev:
                changed = True
                is_new = True
                self._persist_uuid(cur)
                self._logger.info("[EQ] UUID changed prev=%s -> cur=%s", prev, cur)
            else:
                cur = prev
        else:
            if cur:
                is_new = True
                self._persist_uuid(cur)
                self._logger.info("[EQ] UUID first persisted from firmware: %s", cur)
            else:
                cur = str(_uuid.uuid4())
                is_new = True
                self._persist_uuid(cur)
                self._logger.info("[EQ] Firmware UUID missing -> generated: %s", cur)

        return cur, is_new, prev, changed

    # --- Command router (폰 → 라즈베리) ---
    def _route_ble_command(self, op, msg):
        op = (op or "").lower()

        if op == "ping":
            return {"ok": True, "op": "pong"}

        if op == "get_equipment_info":
            try:
                data = self._printer.get_current_data() or {}
                state_text = (data.get("state") or {}).get("text")
            except Exception:
                state_text = None

            # 여기서는 fw_uuid를 모르는 구조(필요 시 M115 파이프라인 추가),
            # 저장/생성 로직으로 보장된 uuid만 사용
            cur_uuid, is_new, prev, changed = self._reconcile_equipment_uuid(None)

            return {
                "ok": True,
                "op": op,
                "data": {
                    "equipment_uuid": cur_uuid,
                    "registration": {
                        "is_new_equipment": bool(is_new),
                        "changed": bool(changed),
                        "previous_uuid": prev,
                    },
                    "octoprint_version": getattr(octoprint, "__version__", None),
                    "state": state_text,
                },
            }

        if op == "wifi_scan":
            try:
                nets = scan_wifi_networks(interface="wlan0", top=15)
                if not nets:
                    self._logger.warning("[BLE] Wi-Fi scan returned empty list (iface=wlan0)")
                return {"ok": True, "op": op, "data": nets}
            except Exception as e:
                self._logger.exception("[BLE] Wi-Fi scan failed (iface=wlan0)")
                return {
                    "ok": False,
                    "op": op,
                    "error": f"wifi_scan_failed: {e.__class__.__name__}: {e}"
                }

        return {"ok": False, "op": op, "error": "unknown_op"}

    # --- 권한/환경 베스트에포트 (UI 없이 자동 시도) ---
    def _best_effort_privilege(self):
        try:
            r = subprocess.run(["systemctl", "is-active", "bluetooth"],
                               capture_output=True, text=True, timeout=5)
            if r.returncode != 0 or (r.stdout or "").strip() != "active":
                self._logger.warning(
                    "BlueZ가 비활성입니다. sudo systemctl enable --now bluetooth 실행 필요"
                )
        except Exception:
            self._logger.warning("BlueZ 상태 확인 실패")

        cmds = [
            ["bluetoothctl", "--timeout", "3", "power", "on"],
            ["bluetoothctl", "--timeout", "3", "discoverable", "on"],
            ["bluetoothctl", "--timeout", "3", "pairable", "on"],
        ]
        for c in cmds:
            try:
                subprocess.run(c, check=False)
            except Exception:
                pass

def __plugin_load__():
    global __plugin_implementation__
    __plugin_implementation__ = FactorBlePlugin()

    global __plugin_hooks__
    __plugin_hooks__ = {}
