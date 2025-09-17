# OctoPrint Factor BLE Plugin

OctoPrint용 Factor BLE 통신 플러그인입니다.

## 기능

- BLE GATT 서버를 통한 Factor 프린터와의 통신
- 광고(Advertising) 및 GATT 특성(Characteristics) 관리
- (선택) 디버그용 설정 UI 제공

## 설치

### 1) ZIP URL로 설치 (권장)

OctoPrint 웹 → 설정(스패너) → Plugin Manager → Get More…

… from URL 선택 후 아래 URL 입력:

```
https://github.com/kangbyounggwan/octoprint-factor-ble/archive/main.zip
```

설치 후 OctoPrint 재시작

### 2) 수동 설치 (개발자용)

```bash
# (선택) 시스템 의존성
sudo apt-get update
sudo apt-get install -y bluetooth bluez network-manager

# 블루투스 서비스 활성화
sudo systemctl enable --now bluetooth

# 플러그인 소스 설치
pip install .
```

## 설정

플러그인 설치 후 설정 → FACTOR BLE 메뉴에서 다음을 구성하세요.

- **BLE Name**: 광고 시 표시되는 이름 (예: FACTOR-PI)
- (선택) **Wi-Fi 인터페이스명** (기본 wlan0)
- **시작 시 자동 광고 여부**

## 사용 방법 요약

1. 안드로이드/스캐너에서 Service UUID `0000FA00-0000-1000-8000-00805F9B34FB` 검색
2. Control(Write) 특성으로 명령(JSON) 전송 → Data(Notify) 특성으로 응답 수신

### 지원 명령 예:

- `{"op":"start_adv"}`, `{"op":"stop_adv"}`
- `{"op":"wifi_scan"}`, `{"op":"wifi_connect","ssid":"AP","psk":"PASS"}`
- `{"op":"get_fw"}` (M115 트리거 후 펌웨어 정보 캐시 반환)

## 개발

- Python 3.8+
- OctoPrint 1.4.0+
- 시스템: BlueZ(bluetoothd), bluezero, dbus-next, (Wi-Fi 제어 시) nmcli

## 라이선스

MIT License

---

# MQTT-Plugin from FACTOR

옥토프린터용 MQTT 통합 플러그인입니다. 이 플러그인을 통해 옥토프린터의 상태 정보를 MQTT 브로커로 실시간 전송할 수 있습니다.

## 주요 기능

- **실시간 상태 전송**: 프린터 상태, 인쇄 진행률, 온도 정보를 MQTT로 전송
- **G-code 이벤트 전송**: 프린터로 전달되는 일부 G-code 이벤트를 MQTT 메시지로 발행
- **유연한 설정**: 브로커 주소/포트/인증/토픽 접두사 등 자유롭게 설정
- **QoS 지원**: MQTT QoS 레벨(0/1/2)
- **Retain 지원**: 마지막 메시지 유지(선택)
- **연결 테스트**: 설정 UI에서 버튼 한 번으로 브로커 연결/발행 테스트
- **주기적 스냅샷(옵션)**: 1초 단위 등 주기로 상태 스냅샷 발행

## 설치 방법

### 1) 수동 설치

```bash
# 플러그인 디렉토리로 이동
cd ~/.octoprint/plugins/

# 플러그인 클론
git clone https://github.com/kangbyounggwan/octoprint-factor-plugin.git

# 플러그인 디렉토리로 이동
cd octoprint-factor-plugin/

# (선택) 의존성 설치
pip install -r requirements.txt

# 플러그인 설치
pip install .
```

### 2) OctoPrint 플러그인 관리자를 통한 설치

OctoPrint 웹 인터페이스 → 설정 → Plugin Manager

Get More… → … from URL

아래 URL 입력:
```
https://github.com/kangbyounggwan/octoprint-factor-plugin/archive/main.zip
```

설치 완료 후 OctoPrint 재시작

## 설정 방법

OctoPrint 웹 인터페이스 → 설정 → Plugins → MQTT-Plugin from FACTOR

### MQTT 브로커 정보 입력:

- **브로커 호스트**: (예: localhost, 192.168.1.100)
- **브로커 포트**: (기본 1883)
- **사용자명/비밀번호**: 인증 필요 시 입력
- **토픽 접두사**: 모든 토픽 앞에 붙일 접두사 (기본 octoprint)

### 발행 설정:

- **QoS 레벨**: 0/1/2
- **메시지 유지(Retain)**: ON/OFF
- **발행할 이벤트**: 상태/진행률/온도/G-code/스냅샷 등 선택

연결 테스트 버튼으로 브로커 연결 및 발행 확인

저장 후 사용

## MQTT 토픽 구조

플러그인은 다음과 같은 토픽으로 메시지를 전송합니다(기본 접두사 octoprint):

- `{topic_prefix}/status`       # 프린터 상태 변경/주기 스냅샷
- `{topic_prefix}/progress`     # 인쇄 진행률
- `{topic_prefix}/temperature`  # 온도 정보
- `{topic_prefix}/gcode`        # (옵션) G-code 이벤트

### 예시 토픽
```
octoprint/status
octoprint/progress
octoprint/temperature
octoprint/gcode
```

## 메시지 형식 (JSON)

### 상태 / 스냅샷 예시
```json
{
  "ts": 1758130000.123,
  "state": {
    "text": "Operational",
    "flags": {
      "operational": true,
      "printing": false,
      "paused": false,
      "error": false,
      "ready": true
    }
  },
  "progress": {
    "completion": 45.2,
    "filepos": 1234567,
    "file_size": 3456789,
    "file_pct": 35.71,
    "print_time": 1800,
    "time_left": 2200,
    "time_left_origin": "estimate"
  },
  "job": {
    "file": { "name": "benchy.gcode", "origin": "local", "date": 1758120000 },
    "estimated_time": 4000,
    "last_time": 4100,
    "filament": { "tool0": { "length": 1234.5, "volume": 3.21 } }
  },
  "axes": { "currentZ": 12.34 },
  "temperatures": {
    "tool0": { "actual": 210.5, "target": 220.0, "offset": 0 },
    "bed":   { "actual": 60.0,  "target": 60.0,  "offset": 0 }
  },
  "connection": { "port": "/dev/ttyUSB0", "baudrate": 115200, "state": "Operational" },
  "sd": { "ready": false }
}
```

### 진행률 예시
```json
{
  "completion": 45.2,
  "filepos": 1234567,
  "printTime": 1800,
  "printTimeLeft": 2200
}
```

### 온도 예시
```json
{
  "tool0": { "actual": 210.5, "target": 220.0, "offset": 0 },
  "bed":   { "actual": 60.0,  "target": 60.0,  "offset": 0 }
}
```

## 요구사항

- OctoPrint 1.4.0 이상
- Python 3.8 이상
- paho-mqtt 1.6+ / 2.0+ (플러그인에서 v2 콜백 시그니처 대응)
- (브로커) Eclipse Mosquitto 등 MQTT 브로커

## 문제 해결

### 연결 문제

- 브로커 주소/IP 확인 (OctoPrint 호스트에서 브로커 IP/포트 접근 가능해야 함)
- 방화벽/포트 포워딩 확인 (기본 1883)
- 인증 정보(사용자/비밀번호) 재확인
- 브로커 실행 상태 확인 (Windows 서비스/리눅스 systemd)

### 발행/수신 문제

- QoS를 0→1로 바꿔 PUBACK 확인 (네트워크 환경에 따라 다름)
- 토픽 접두사에 공백/특수문자 없는지 확인
- OctoPrint 로그 확인: `~/.octoprint/logs/octoprint.log`
- Mosquitto 로그(Windows): `C:\mosquitto\log\mosquitto.log`

## 개발자 정보

- **개발자**: FACTOR
- **GitHub (MQTT)**: https://github.com/kangbyounggwan/octoprint-factor-plugin
- **GitHub (BLE)**: https://github.com/kangbyounggwan/octoprint-factor-ble
- **이메일**: factor@example.com

## 라이선스

- **BLE 플러그인**: MIT License
- **MQTT 플러그인**: AGPLv3

## 기여하기

1. 이 저장소를 포크합니다
2. 기능 브랜치를 생성합니다: `git checkout -b feature/amazing-feature`
3. 커밋: `git commit -m 'Add some amazing feature'`
4. 푸시: `git push origin feature/amazing-feature`
5. Pull Request 생성

## 변경 로그

### MQTT v1.0.3
- 초기 릴리스
- 기본 MQTT 통합 기능
- 프린터 상태/진행률/온도/G-code 전송
- 설정 UI 및 연결 테스트 기능

### BLE v0.1.0
- BLE 광고/GATT 서버
- Wi-Fi 스캔/접속 명령
- 펌웨어 정보 요청(get_fw) 및 응답(Notify)
