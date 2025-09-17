# -*- coding: utf-8 -*-
"""
라즈베리파이에서 Wi-Fi 스캔 후 리스트 반환
- 우선순위: iw → nmcli → iwlist
- root/권한 문제로 실패할 수 있음: 실패 시 빈 리스트와 로그
"""

import subprocess
import shutil
import logging

log = logging.getLogger("octoprint.plugins.factor_ble.wifi")

def _has(cmd: str) -> bool:
    return shutil.which(cmd) is not None

def _run(cmd, timeout=15):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

def scan_wifi_networks(interface: str = "wlan0", top: int | None = 15):
    nets = []

    # 1) iw dev <iface> scan (권장)
    if _has("iw"):
        try:
            r = _run(["iw", "dev", interface, "scan"], timeout=15)
            if r.returncode == 0 and r.stdout:
                nets = _parse_iw_scan(r.stdout)
                if nets:
                    nets = _post(nets, top)
                    return nets
                else:
                    log.warning("iw scan parsed 0 results (iface=%s)", interface)
            else:
                log.warning("iw scan failed rc=%s err=%s", r.returncode, (r.stderr or "").strip())
        except Exception as e:
            log.exception("iw scan exception: %s", e)

    # 2) nmcli dev wifi list (NetworkManager 환경)
    if _has("nmcli"):
        try:
            r = _run(["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY", "dev", "wifi"], timeout=12)
            if r.returncode == 0 and r.stdout:
                nets = _parse_nmcli(r.stdout)
                if nets:
                    nets = _post(nets, top)
                    return nets
                else:
                    log.warning("nmcli parsed 0 results")
            else:
                log.warning("nmcli scan failed rc=%s err=%s", r.returncode, (r.stderr or "").strip())
        except Exception as e:
            log.exception("nmcli scan exception: %s", e)

    # 3) iwlist <iface> scan (레거시)
    if _has("iwlist"):
        try:
            r = _run(["iwlist", interface, "scan"], timeout=20)
            if r.returncode == 0 and r.stdout:
                nets = _parse_iwlist(r.stdout)
                if nets:
                    nets = _post(nets, top)
                    return nets
                else:
                    log.warning("iwlist parsed 0 results (iface=%s)", interface)
            else:
                log.warning("iwlist scan failed rc=%s err=%s", r.returncode, (r.stderr or "").strip())
        except Exception as e:
            log.exception("iwlist scan exception: %s", e)

    # 모두 실패
    return []

def _post(nets, top):
    # rssi 정렬 후 상위 N개
    nets = sorted(nets, key=lambda n: n.get("rssi", -100), reverse=True)
    if top and top > 0:
        nets = nets[:top]
    return nets

def _parse_iw_scan(out: str):
    # 예시 포맷 참고:
    # BSS xx:xx:.. (on wlan0)
    #   SSID: MyAP
    #   signal: -46.00 dBm
    #   RSN: ...
    nets = []
    cur = {}
    for raw in out.splitlines():
        line = (raw or "").strip()
        if not line:
            continue
        if line.startswith("BSS "):
            if cur.get("ssid"):
                nets.append(cur)
            cur = {}
            continue
        if line.startswith("SSID:"):
            ssid = line.split("SSID:",1)[1].strip()
            cur["ssid"] = ssid
            continue
        if line.startswith("signal:"):
            # signal: -46.00 dBm
            try:
                v = line.split("signal:",1)[1].strip().split()[0]
                cur["rssi"] = int(float(v))
            except Exception:
                pass
            continue
        if line.startswith("RSN:") or "WPA" in line:
            cur["security"] = cur.get("security", "WPA/WPA2")
            continue
        if "capability:" in line and "Privacy" in line:
            cur["security"] = cur.get("security", "Protected")

    if cur.get("ssid"):
        nets.append(cur)

    # 기본값 보정
    for n in nets:
        if "security" not in n:
            n["security"] = "Open"
        if "rssi" not in n:
            n["rssi"] = -100
    return nets

def _parse_nmcli(out: str):
    # nmcli -t -f SSID,SIGNAL,SECURITY dev wifi
    # SSID:SIGNAL:SECURITY
    nets = []
    for raw in out.splitlines():
        line = (raw or "").strip()
        if not line:
            continue
        parts = line.split(":")
        if len(parts) < 2:
            continue
        ssid = parts[0]
        try:
            signal = int(parts[1])  # 0~100 percent
            # percent → 대략 dBm 추정 (대충 -30 ~ -90 맵핑), 그냥 음수 확 떨어뜨림
            rssi = -100 + int(signal * 0.7)
        except Exception:
            rssi = -100
        security = (parts[2] if len(parts) > 2 else "") or "Open"
        nets.append({"ssid": ssid, "rssi": rssi, "security": security})
    return nets

def _parse_iwlist(out: str):
    # 레거시 파서 (간단)
    nets = []
    cur = {}
    for raw in out.splitlines():
        line = (raw or "").strip()
        if not line:
            continue
        if line.startswith("Cell "):
            if cur.get("ssid"):
                nets.append(cur)
            cur = {}
            continue
        if "ESSID:" in line:
            ssid = line.split("ESSID:",1)[1].strip().strip('"')
            cur["ssid"] = ssid
            continue
        if "Signal level=" in line:
            try:
                import re
                m = re.search(r"Signal level=\s*(-?\d+)", line)
                if m:
                    cur["rssi"] = int(m.group(1))
            except Exception:
                pass
            continue
        if "Encryption key:" in line:
            enc_on = "on" in line.lower()
            if enc_on:
                cur["security"] = cur.get("security", "Protected")
            continue
        if "WPA2" in line or "RSN" in line:
            cur["security"] = "WPA2"
            continue
        if "WPA " in line and "WPA2" not in line:
            cur["security"] = "WPA"
            continue
        if "WEP" in line:
            cur["security"] = "WEP"

    if cur.get("ssid"):
        nets.append(cur)

    for n in nets:
        if "security" not in n:
            n["security"] = "Open"
        if "rssi" not in n:
            n["rssi"] = -100
    return nets
