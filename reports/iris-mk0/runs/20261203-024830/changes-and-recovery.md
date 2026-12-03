# 변경과 복구 기록

- 시작: 2026-12-03 02:48:30 KST. 종료 상한: 같은 날 10:48:30 KST.
- 기존 `configs/model.json`, proposal, B-1 결과는 역사적 기록으로 보존했다. 사용자의 이번 지시로 준비된 합성 데이터 실험이 승인됐다.
- IRIS/음성 런타임은 프로세스 조사에서 실행 중인 것으로 발견되지 않았다. 다른 Python/MCP, 브라우저, 편집기, OBS, Docker, 게임 프로세스를 종료하지 않았다.
- 11434/11436 Ollama는 빈 상태였다. 11437의 연결 중인 요청이 없는 `gpt-oss:20b`만 `/api/generate`의 `keep_alive:0`으로 내렸다. 모델 파일과 서버는 보존했다. 사후 `/api/ps`에서 재로드가 없음을 확인했다. 자동으로 다시 올려 RAM을 소비하게 하지 않았다; 다음 명시적 요청 때 서버가 다시 로드할 수 있다.
- Ubuntu와 docker-desktop은 최초 조회에서 stopped였다. Ubuntu만 통상적인 명령으로 시작했다. WSL shutdown/terminate, 호스트 재부팅, `.wslconfig` 생성/수정, 페이지 파일/드라이버/보안 설정 변경을 하지 않았다.
- `sudo -n true`: 암호 필요. root 로그인 또는 `wsl -u root` 등으로 우회하지 않았다. 대신 Ubuntu 서명 패키지 인덱스가 가리키는 GCC/G++ 개발 패키지를 다운로드하고 **사용자 소유** `~/.iris-light/training/build-tools`에 `dpkg-deb -x`로 압축 해제했다. dpkg 시스템 설치 상태는 변경하지 않았다.
- 기존 apt 인덱스의 libc6-dev/linux-libc-dev 업데이트 URL이 404였다. 배포판 기본 저장소의 명시적 버전 `libc6-dev=2.39-0ubuntu8`, `linux-libc-dev=6.8.0-31.31`을 사용자 영역 헤더로 사용했다. 시스템 libc/커널은 교체하지 않았다.
- 첫 사용자 컴파일러 링크에서 `libgcc_s.so.1`, 이어 sysroot libc 경로, `libc_nonshared.a` 경로 오류가 있었다. 시스템 링커/런타임 라이브러리를 사용하고 사용자 복사본의 libc 링커 스크립트 경로만 보정해 해결했다. 실패 kernel log는 `kernel-probe.log`, 통과는 `kernel-probe-final.log`에 있다. 일부 초기 셸 진단/링크 실패는 채팅 tool 기록에만 있으며 이 문서에 원인을 기록한다.
- `CC`/`CXX`, HF cache, Unsloth/compile 환경변수는 실행기 자식 프로세스에만 적용했다. 셸 프로필 또는 전역 환경변수는 변경하지 않았다. GCC/G++ 13.3 도구는 재실행에 필요하므로 보존한다.
- Python 의존성은 업그레이드/다운그레이드하지 않았다. `packages-before.txt`와 `packages-after.txt`는 동일하다. `uv pip check`에서 112개 패키지의 의존성이 통과했다. xformers 경고는 해결됐다고 주장하지 않는다; 실제 GPT-OSS forward는 Unsloth Flex Attention 호출로 연결되는 패치된 함수다. 최고 길이의 실제 backward로 확인했다.
- 첫 데이터 전용 검사에서 provenance.kind를 synthetic 문자열로 가정해 거부했다. 기존 스키마의 kind는 원천 유형이며 실제 값에 `test`가 있을 수 있다. 이는 Test split을 뜻하지 않는다. `real_user_data=false`, 고정 synthetic generation 설명, 각 row의 split, 기존 `check_sample`/`encode`를 확인하도록 바로잡았다. Train/Validation/Smoke 파일 외의 데이터 본문은 열지 않았다.
- Smoke attention 메타데이터는 얕은 wrapper만 검사해 `flex_in_source=false`로 기록됐다. maximum 및 본학습에서는 wrapper closure의 실제 forward 함수까지 추적하여 Flex 호출을 확인했다. 이는 설정 변경이 아닌 측정 보완이다.
- 저장 직전 사용하지 않는 PyTorch cache를 비워 최대 길이/본학습의 저장 여유를 확보했다. 모델·어댑터 수치에는 영향을 주지 않는다.
- 자원 모니터에 WSL 및 지속 paging/OOM 감시를 추가하면서 파일을 나눴다. 첫 모니터 교체 명령은 자동 승인 검토에서 일반 `blocked by policy`로 거부됐다(세부 사유 없음). 파일 종료 신호와 소유한 실행 세션으로 정상 교체했다. 사용자 확인이나 인증 우회는 없었다.

## 재실행과 재개

준비된 이 PC에서 전체 실험 재실행:

```powershell
pwsh -NoProfile -File C:\Users\kwakm\Desktop\Cusor-Project\IRIS-Model\reports\iris-mk0\runs\20261203-024830\replay.ps1
```

이 스크립트는 새 날짜 디렉터리, 새 8시간 제한, 모니터, 고정 다운로드 검증, Smoke, 최대 길이 gate, 본학습 순서를 실행한다. 이미 다른 모델이 VRAM을 사용하면 조용히 강제 종료하지 않고 거부한다. 학습 데이터/모델 경로는 이 PC의 준비 상태를 재사용한다. replay 전체를 중복 실행한 것은 아니며 실제 사용한 개별 단계와 같은 명령을 조합한 편의 스크립트다.

중단 시 `COMPLETE.json`이 있는 본학습 체크포인트의 `training-state.pt`에 optimizer, 다음 샘플 위치, RNG가 저장된다. 새 RUN에 검증 결과·deadline·동작 중인 모니터·현재 자원 gate를 준비하고 다음 형태로 실행한다:

```powershell
wsl -d Ubuntu -- /home/kwakmw12/.iris-light/training/iris-mk0-b1-venv/bin/python -u -m src.training.run --run NEW_RUN --phase train --resume ABSOLUTE_WSL_CHECKPOINT_PATH
```

`NEW_RUN`과 checkpoint는 실제 경로로 지정한다. 체크포인트 파일은 직접 생성한 신뢰 가능한 것만 사용한다. 손상/미완성 체크포인트는 재개하지 않는다. base 모델 병합, GGUF 변환, 외부 업로드·제품 배포는 실행하지 않는다.
