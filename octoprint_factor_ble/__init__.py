# -*- coding: utf-8 -*-
"""
OctoPrint Factor BLE Plugin

Factor 프린터와의 BLE 통신을 위한 OctoPrint 플러그인
"""

import octoprint.plugin
import octoprint.settings
import octoprint.util

from .ble_server import BLEServer


class FactorBLEPlugin(
    octoprint.plugin.StartupPlugin,
    octoprint.plugin.ShutdownPlugin,
    octoprint.plugin.SettingsPlugin,
    octoprint.plugin.AssetPlugin,
    octoprint.plugin.TemplatePlugin,
):
    """Factor BLE 플러그인 메인 클래스"""

    def __init__(self):
        super().__init__()
        self.ble_server = None

    def on_startup(self, host, port):
        """플러그인 시작 시 호출"""
        self._logger.info("Factor BLE Plugin 시작됨")
        
        # BLE 서버 초기화
        self.ble_server = BLEServer(self._logger)
        
    def on_shutdown(self):
        """플러그인 종료 시 호출"""
        self._logger.info("Factor BLE Plugin 종료됨")
        
        if self.ble_server:
            self.ble_server.stop()

    def get_settings_defaults(self):
        """기본 설정값 반환"""
        return {
            "ble_enabled": True,
            "device_name": "FactorBLE",
            "advertising_interval": 100,  # ms
            "debug_mode": False,
        }

    def get_template_configs(self):
        """템플릿 설정 반환"""
        return [
            {
                "type": "settings",
                "template": "ble_settings.jinja2",
                "custom_bindings": False,
            }
        ]

    def get_assets(self):
        """정적 자산 반환"""
        return {
            "js": ["js/ble.js"],
        }

    def on_settings_save(self, data):
        """설정 저장 시 호출"""
        octoprint.plugin.SettingsPlugin.on_settings_save(self, data)
        
        # BLE 서버 재시작
        if self.ble_server:
            self.ble_server.restart()


__plugin_name__ = "Factor BLE"
__plugin_pythoncompat__ = ">=3.7,<4"
__plugin_implementation__ = FactorBLEPlugin()
