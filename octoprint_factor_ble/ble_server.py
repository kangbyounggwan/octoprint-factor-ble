# -*- coding: utf-8 -*-
"""
BLE GATT 서버 구현

Factor 프린터와의 BLE 통신을 위한 GATT 서버
광고 및 특성 관리를 담당합니다.
"""

import asyncio
import logging
from typing import Optional, Dict, Any

try:
    from bleak import BleakGATTCharacteristic, BleakGATTServer
    from bleak.backends.characteristic import BleakGATTCharacteristic
    from bleak.backends.service import BleakGATTService
except ImportError:
    BleakGATTServer = None
    BleakGATTCharacteristic = None
    BleakGATTService = None


class BLEServer:
    """BLE GATT 서버 클래스"""

    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        self.server: Optional[BleakGATTServer] = None
        self.is_running = False
        self.services = {}
        self.characteristics = {}
        
        # Factor BLE 서비스 UUID
        self.FACTOR_SERVICE_UUID = "12345678-1234-1234-1234-123456789abc"
        
        # Factor BLE 특성 UUID들
        self.COMMAND_CHAR_UUID = "12345678-1234-1234-1234-123456789abd"
        self.STATUS_CHAR_UUID = "12345678-1234-1234-1234-123456789abe"
        self.DATA_CHAR_UUID = "12345678-1234-1234-1234-123456789abf"

    async def start(self, device_name: str = "FactorBLE", advertising_interval: int = 100):
        """BLE 서버 시작"""
        if BleakGATTServer is None:
            self.logger.error("bleak 라이브러리가 설치되지 않았습니다.")
            return False

        try:
            self.logger.info(f"BLE 서버 시작: {device_name}")
            
            # GATT 서버 생성
            self.server = BleakGATTServer()
            
            # 서비스 및 특성 추가
            await self._setup_services()
            
            # 광고 시작
            await self.server.start_advertising(
                device_name=device_name,
                service_uuids=[self.FACTOR_SERVICE_UUID],
                advertising_interval=advertising_interval
            )
            
            self.is_running = True
            self.logger.info("BLE 서버가 성공적으로 시작되었습니다.")
            return True
            
        except Exception as e:
            self.logger.error(f"BLE 서버 시작 실패: {e}")
            return False

    async def stop(self):
        """BLE 서버 중지"""
        if self.server and self.is_running:
            try:
                self.logger.info("BLE 서버 중지 중...")
                await self.server.stop_advertising()
                await self.server.stop()
                self.is_running = False
                self.logger.info("BLE 서버가 중지되었습니다.")
            except Exception as e:
                self.logger.error(f"BLE 서버 중지 실패: {e}")

    async def restart(self):
        """BLE 서버 재시작"""
        await self.stop()
        await asyncio.sleep(1)  # 잠시 대기
        await self.start()

    async def _setup_services(self):
        """GATT 서비스 및 특성 설정"""
        if not self.server:
            return

        try:
            # Factor 서비스 추가
            service = await self.server.add_service(self.FACTOR_SERVICE_UUID)
            self.services[self.FACTOR_SERVICE_UUID] = service
            
            # 명령 특성 (쓰기 가능)
            command_char = await service.add_characteristic(
                self.COMMAND_CHAR_UUID,
                properties=["write", "write-without-response"],
                value=b""
            )
            self.characteristics[self.COMMAND_CHAR_UUID] = command_char
            
            # 상태 특성 (읽기 가능)
            status_char = await service.add_characteristic(
                self.STATUS_CHAR_UUID,
                properties=["read", "notify"],
                value=b"ready"
            )
            self.characteristics[self.STATUS_CHAR_UUID] = status_char
            
            # 데이터 특성 (읽기/쓰기 가능)
            data_char = await service.add_characteristic(
                self.DATA_CHAR_UUID,
                properties=["read", "write", "notify"],
                value=b""
            )
            self.characteristics[self.DATA_CHAR_UUID] = data_char
            
            self.logger.info("GATT 서비스 및 특성이 설정되었습니다.")
            
        except Exception as e:
            self.logger.error(f"GATT 서비스 설정 실패: {e}")

    async def send_notification(self, characteristic_uuid: str, data: bytes):
        """특성 알림 전송"""
        if not self.is_running or characteristic_uuid not in self.characteristics:
            return False
            
        try:
            char = self.characteristics[characteristic_uuid]
            await char.notify(data)
            return True
        except Exception as e:
            self.logger.error(f"알림 전송 실패: {e}")
            return False

    async def update_characteristic_value(self, characteristic_uuid: str, value: bytes):
        """특성 값 업데이트"""
        if not self.is_running or characteristic_uuid not in self.characteristics:
            return False
            
        try:
            char = self.characteristics[characteristic_uuid]
            char.value = value
            return True
        except Exception as e:
            self.logger.error(f"특성 값 업데이트 실패: {e}")
            return False

    def get_status(self) -> Dict[str, Any]:
        """서버 상태 반환"""
        return {
            "is_running": self.is_running,
            "services_count": len(self.services),
            "characteristics_count": len(self.characteristics),
            "device_name": "FactorBLE"
        }
