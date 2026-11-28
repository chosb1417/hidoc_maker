"""이 PC의 Claude Code(구독) 찾기·설치·로그인·상태 확인 - 여러 화면이 함께 씀

- 설정 탭 환경 점검(environment.py), 설정 탭의 설치·로그인 버튼
- 구매 품의서의 견적서 읽기(purchase_request/quote_reader.py)
"""

import glob
import json
import os
import shutil
import subprocess
from pathlib import Path

DEFAULT_TIMEOUT = 300  # 초
# PATH 에 claude 가 없을 때 찾아볼 곳: 공식 설치 위치(방금 설치해 PATH 가 아직 안 바뀐 경우), VS Code 확장
NATIVE_EXE = Path.home() / ".local" / "bin" / "claude.exe"
# npm 설치(claude.cmd)일 때 그 옆에서 찾을 실제 실행 파일
NPM_EXE = Path("node_modules") / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
VSCODE_GLOB = str(Path.home() / ".vscode" / "extensions" / "anthropic.claude-code-*" / "resources"
                  / "native-binary" / "claude.exe")
# Anthropic 공식 설치 명령 (code.claude.com/docs/en/setup). 관리자 권한 불필요
INSTALL_COMMAND = "irm https://claude.ai/install.ps1 | iex"


def _subscription_env():
    """API 키 환경변수가 있으면 구독 대신 API 요금으로 결제되므로 뺀 환경"""
    return {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}


def find():
    """claude 실행 파일 경로. PATH 에 없으면 VS Code 확장 안에서 가장 최근 것. 없으면 None"""
    found = shutil.which("claude")
    if found and Path(found).suffix.lower() in (".cmd", ".bat"):
        # npm 설치의 claude.cmd 는 cmd.exe 를 거쳐 실행돼 줄바꿈이 든 인자(프롬프트)에서 뒤 옵션이 잘림
        # (--output-format json 등이 빠져 일반 글로 답함) -> 안에 있는 claude.exe 를 직접 씀
        npm_exe = Path(found).parent / NPM_EXE
        found = str(npm_exe) if npm_exe.is_file() else None
    if found:
        return found
    if NATIVE_EXE.is_file():
        return str(NATIVE_EXE)
    candidates = glob.glob(VSCODE_GLOB)
    return max(candidates, key=os.path.getmtime) if candidates else None


def run(args, cwd=None, timeout=DEFAULT_TIMEOUT):
    """claude 를 구독 로그인으로(API 키 환경변수 빼고) 검은 창 없이 실행"""
    return subprocess.run(args, cwd=cwd, env=_subscription_env(), stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=timeout,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def start_install():
    """공식 설치 명령을 새 PowerShell 창에서 실행. 창이 닫히면 끝나는 Popen 을 돌려줌"""
    script = ("Write-Host 'Claude Code를 설치합니다. 1~2분 걸리고, 그동안 화면에 진행 표시가 없습니다...'; "
              f"{INSTALL_COMMAND}; "
              "Write-Host ''; Read-Host '끝났습니다. Enter 키를 누르면 창이 닫히고 다음 단계로 넘어갑니다'")
    return subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                            creationflags=subprocess.CREATE_NEW_CONSOLE)


def start_login():
    """Claude 구독 로그인 창(콘솔 + 브라우저)을 띄움. 창이 닫히면 끝나는 Popen 을 돌려줌"""
    exe = find()
    if not exe:
        raise FileNotFoundError("Claude Code를 찾을 수 없습니다.")
    # 로그인 결과를 볼 수 있도록 끝난 뒤 키를 누를 때까지 창을 남겨 둠
    # /s: 바깥 따옴표만 벗겨서 경로에 공백이 있어도 그대로 전달
    return subprocess.Popen(f'cmd /s /c ""{exe}" auth login --claudeai & pause"', env=_subscription_env(),
                            creationflags=subprocess.CREATE_NEW_CONSOLE)


def status():
    """Claude Code 설치·로그인 상태. {"exe": 경로 또는 None, "loggedIn", "authMethod", "subscriptionType", "email", ...}
    견적서 읽기 전과 설정 탭(환경 점검)에서 함께 씀. 1초 안팎 걸림"""
    exe = find()
    if not exe:
        return {"exe": None, "loggedIn": False}
    try:
        result = json.loads(run([exe, "auth", "status"], timeout=30).stdout or "{}")
    except (ValueError, OSError, subprocess.TimeoutExpired):
        result = {}
    return {"loggedIn": False, **result, "exe": exe}
