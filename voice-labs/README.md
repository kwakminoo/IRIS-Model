# Voice labs — Haru + Sophon (Iris mk2 사전 체험)

GPU: RTX 5070 Ti **16 GB**. Haru(~12 GB) / Sophon-4B-Flash는 **fp8 설정**으로 16 GB에서 동작.

| 모델 | 위치 | 시작 | URL |
|---|---|---|---|
| Haru-4B | Windows | `.\start-haru.ps1` | http://localhost:8998 |
| Sophon-4B-Flash | WSL Ubuntu | `.\start-sophon.ps1` | http://localhost:8000 |

**동시에 둘 다 켜지 마세요.** VRAM이 부족합니다. 하나만 실행하세요.

## Haru

```powershell
cd C:\Users\kwakm\Desktop\Cusor-Project\IRIS-Model\voice-labs
.\start-haru.ps1
```

브라우저에서 캐릭터 선택 → **본인 권리 있는** 참조 음성 3초~3분 업로드 → 대화.  
유선 마이크/헤드폰 권장.

## Sophon

```powershell
cd C:\Users\kwakm\Desktop\Cusor-Project\IRIS-Model\voice-labs
.\start-sophon.ps1
```

- Realtime: `ws://127.0.0.1:8000/v1/realtime`
- Chat: `http://127.0.0.1:8000/v1/chat/completions`
- 중지: WSL에서 `cd ~/voice-labs/sophon-realtime/flash && bash stop.sh`

예시 (WSL):

```bash
cd ~/voice-labs/sophon-realtime/flash
source .venv/bin/activate
python client_example.py --url http://127.0.0.1:8000
```

## 경로

- Haru 코드: `voice-labs/Haru`
- Haru 가중치: `voice-labs/models/Haru-4B`
- Sophon: WSL `~/voice-labs/sophon-realtime` (+ `flash/model`)
- Sophon 시작 래퍼: WSL `~/voice-labs/start-sophon.sh` (Windows에서 `start-sophon.ps1`이 호출)
