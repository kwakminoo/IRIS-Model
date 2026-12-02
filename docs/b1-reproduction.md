# B-1 재현

PowerShell에서 WSL Ubuntu를 사용한다. 기존 IRIS 환경을 활성화하지 않는다.

```powershell
wsl -d Ubuntu -- bash scripts/setup-wsl.sh
wsl -d Ubuntu -- /home/kwakmw12/.iris-light/training/iris-mk0-b1-venv/bin/python scripts/prepare_tokenizer.py
wsl -d Ubuntu -- /home/kwakmw12/.iris-light/training/iris-mk0-b1-venv/bin/python -m src.dataset.validate
wsl -d Ubuntu -- /home/kwakmw12/.iris-light/training/iris-mk0-b1-venv/bin/python scripts/package_dataset.py
wsl -d Ubuntu -- /home/kwakmw12/.iris-light/training/iris-mk0-b1-venv/bin/python -m pytest -q
```

현재 checkout의 contracts 및 생성기 입력으로 데이터 재생성 시 `python -m src.dataset.build`를 validate 앞에 실행한다. Windows와 WSL의 텍스트 개행 차이로 파일 SHA는 달라질 수 있으나 package는 그 실행 환경에서 파일 해시를 일관되게 다시 생성한다. semantic digest는 JSON 정규화 기준이다. 리뷰 기록은 이전 dataset 지문과 다르면 가져오지 않는다.

새 PC에서 원본 snapshot이 없으면 `python scripts/snapshot_source.py <IRIS-repository> --destination <external-snapshot-parent>`로 고정 commit을 추출한다. contracts/source_manifest.json의 로컬 경로를 해당 snapshot으로 갱신한다. snapshot checksum 확인 뒤 extract_contracts.py로 계약을 재추출할 수 있다. 재추출 시 curated prompt/failure 문서와 MCP fixture 범위도 함께 확인한다. 원본 라이브 앱을 import하거나 실행하지 않는다.

package는 현재 300개 payload digest가 독립 리뷰와 일치할 때만 통과한다. 의미 변경 후에는 새 독립 리뷰가 필요하다. manifest가 자기 자신을 해시하지 않도록 manifest.sha256을 별도로 둔다. reports의 실행 XML과 UI 기록은 별도 근거다.

Viewer 순수 로직 검사: `node tests/check_viewer.mjs` (기존 Node 22 사용). 브라우저 시각 검사를 대체한다고 주장하지 않는다.
