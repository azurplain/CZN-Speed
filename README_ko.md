# CZN-Speed

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README_zh-TW.md">繁體中文</a> · <a href="README_en.md">English</a> · <a href="README_ja.md">日本語</a> · <b>한국어</b>
</p>

**MuMu Player 12 / 15 (Android 12 & 15, 글로벌/중국판 MuMu 모두 지원)** 환경에서 동작하는 *카오스 제로 나이트메어 (Chaos Zero Nightmare)* **글로벌 & 중국 서버** 외부 배속 콘솔입니다.

프로세스 간 가상 메모리 접근(`process_vm_readv` / `process_vm_writev`)과 동적 오프셋 해석을 통해 Cocos 엔진의 `Scheduler::timeScale`을 외부에서 제어합니다. **Frida나 `.so` 프로세스 내 인젝션 및 `ptrace` 어태치(`TracerPid=0`)를 일절 사용하지 않으며**, 종료 시 기본 속도로 자동 복구되고 임시 세션 파일을 완전히 삭제합니다.

---

## 주요 기능

- **비주입(Zero-Injection) 외부 제어**: Frida 없음, 공유 라이브러리 주입 없음, `ptrace` 없음. `adb shell su -c`로 `0700` 임시 디렉터리에서 정적 `x86_64-linux-musl` 바이너리를 실행합니다.
- **최대 `10.0×` 추가 배속**: 전투, 대화, 이벤트, UI 연출에 적용(인게임 `2.0×`와 중첩). 전역 단축키 5단계(`Alt+1`~`Alt+5`)와 `0.5×` 단위 슬라이더(`1.0×`~`10.0×`) 제공.
- **버전 비종속 동적 오프셋 해석**: 게임 업데이트로 `libssr.so`가 변경되어도 `engine_layout.py`가 `.dynsym` 심볼과 ARM64 명령어를 자동 분석·캐싱합니다. 구조 변경으로 안전하게 찾지 못할 때만 경고 후 안전하게 중단합니다.
- **MuMu 12/15 및 양 서버 자동 감지**: 글로벌(`com.smilegate.chaoszero.stove.google`)과 중국 서버(`com.tencent.czn`), 그리고 여러 MuMu 설치 경로를 자동 탐색하며 **「MuMu 경로」** 수동 지정(`--adb` / `MUMU_ADB`)도 지원합니다.
- **안정성 및 팝업 자동 보호 (Auto-Guard)**:
  - `dumpsys activity activities` 대신 커널 `procfs`(`/proc/<pid>/oom_score_adj` + `/proc/<pid>/stat`)만 조회하여 Android 15 `system_server` 크래시를 예방합니다.
  - 백그라운드 전환, **협동 멀티플레이(`multiplay`)**, **번뜩임 / 카드 선택 / 스토리 선택지 / 미니게임** 팝업 시 자동으로 `1.0×`로 복구하여 카드 미표시·버튼 프리징을 방지합니다.
- **5개 언어 UI & Magisk 원클릭 복구 도우미**: **简体中文 / 繁體中文 / English / 日本語 / 한국어** 실시간 전환 및 `tools/Run-MagiskSetup.ps1`(ADB 및 브리지 IP 자동 감지) 내장.

---

## 빠른 시작

### 방법 A: 포터블 EXE 패키지 사용 (권장, Python 설치 불필요)
1. [Releases](https://github.com/azurplain/CZN-Speed/releases/latest)에서 `CZN-Speed-v4.1.6-win64.zip`을 다운로드해 원하는 폴더에 압축 해제합니다.
2. 게임 실행 전에도 **`CZN-Speed.exe`**를 열 수 있으며 MuMu 12 / 15의 게임을 자동으로 탐지합니다.
3. **Magisk 설치/복구 도구 내장**: 콘솔의 **「Magisk 설치/복구」**(또는 `.\tools\Run-MagiskSetup.ps1`)로 바로 실행합니다.
4. **Magisk 설치 후 필수 설정**:
   - MuMu 설정에서 **네트워크 브리지 모드 해제(NAT 복원)** 및 **내장 Root 해제** 후 재시작.
   - Magisk **슈퍼유저**에서 **`com.android.shell`** 관리자 권한 허용.
   - Magisk 설정에서 **DenyList 강제 적용** 활성화(내장 Zygisk는 끄기) 후 `com.tencent.czn` / `com.smilegate.chaoszero.stove.google` / `com.stove.mstove.google` 체크.

### 방법 B: 소스에서 실행 및 로컬 빌드
1. 요구 환경: Windows 10/11, Python 3.12+. `启动倍速控制台.bat` 또는 `Start-Speed.ps1`로 실행합니다.
2. 포터블 EXE 직접 빌드: `.\build_release.ps1`을 실행합니다.
3. 단축키: `Alt+1` (`1.0×`) / `Alt+2` (`1.5×`) / `Alt+3` (`2.0×`) / `Alt+4` (`5.0×`) / `Alt+5` (`10.0×`).

---

## 소스에서 `native-clock` 빌드

```powershell
.\native\build.ps1
# Zig 0.15.2 경로를 직접 지정할 경우:
.\native\build.ps1 -ZigPath "C:\path\to\zig.exe"
```

---

## 후원하기

<p align="center">
  <img src="assets/donate_qr.png" alt="WeChat Support QR" width="220" />
</p>

---

## 라이선스

이 프로젝트는 **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)** 라이선스를 따릅니다.
