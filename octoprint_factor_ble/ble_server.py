# -*- coding: utf-8 -*-
import json
from bluezero import peripheral

# 간단한 FACTOR 서비스/특성 UUID (고정 예시)
FACTOR_SVC = '0000FA00-0000-1000-8000-00805F9B34FB'
CHAR_CTRL  = '0000FA01-0000-1000-8000-00805F9B34FB'  # Write (명령 입력)
CHAR_DATA  = '0000FA02-0000-1000-8000-00805F9B34FB'  # Notify (응답 출력)
CHAR_INFO  = '0000FA03-0000-1000-8000-00805F9B34FB'  # Read (정적 정보)

class FactorBLE:
    """
    BlueZ D-Bus 기반 GATT Peripheral(광고 포함).
    on_command_cb(op:str, payload:dict) -> dict  형태의 콜백으로 명령 처리.
    """
    def __init__(self, logger, on_command_cb):
        self.log = logger
        self.on_command_cb = on_command_cb
        self.app = None
        self._data_char = None

    # ---- GATT 콜백들 ----
    def _ctrl_write(self, value: bytes, options):
        # 안드 → 서버 명령(JSON)
        try:
            msg = json.loads(value.decode('utf-8'))
        except Exception as e:
            self._notify({"ok": False, "error": f"bad json: {e}"})
            return

        try:
            op = msg.get("op")
            res = self.on_command_cb(op, msg)  # 플러그인 본체 쪽으로 위임
            if res is None:
                res = {"ok": True, "op": op}
        except Exception as e:
            res = {"ok": False, "op": msg.get("op"), "error": str(e)}
        self._notify(res)

    def _info_read(self):
        # 정적 정보 리드(간단)
        info = {"name": "FACTOR BLE", "ver": "0.1.0", "svc": FACTOR_SVC}
        return json.dumps(info).encode("utf-8")

    def _notify(self, obj: dict):
        try:
            if self._data_char:
                # bluezero: notify 구독중이면 set_value가 통지 전송됨
                self._data_char.set_value(json.dumps(obj).encode("utf-8"))
        except Exception as e:
            self.log.warning(f"[BLE] notify failed: {e}")

    # ---- 시작/종료 ----
    def start(self, local_name="FACTOR-PI"):
        svc = peripheral.Service(FACTOR_SVC)

        ctrl = peripheral.Characteristic(
            CHAR_CTRL,
            props=['write', 'write-without-response'],
            write_callback=self._ctrl_write
        )
        data = peripheral.Characteristic(
            CHAR_DATA,
            props=['notify']
        )
        info = peripheral.Characteristic(
            CHAR_INFO,
            props=['read'],
            read_callback=lambda: self._info_read()
        )

        svc.add_characteristic(ctrl)
        svc.add_characteristic(data)
        svc.add_characteristic(info)

        self._data_char = data
        self.app = peripheral.Peripheral(
            adapter_addr=None,   # 기본 어댑터 자동 선택 (hci0)
            local_name=local_name,
            services=[svc]
        )
        self.app.publish()  # 광고 시작 + GATT 등록
        self.log.info("[BLE] advertising started (%s)", local_name)

    def stop(self):
        if self.app:
            try:
                self.app.unpublish()
            except Exception:
                pass
            self.app = None
            self._data_char = None
