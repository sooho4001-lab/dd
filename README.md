# ByteDance Seedream/Seedance CLI

이 저장소는 ByteDance의 Seedream 4.0, Seedance 1.0 Pro, Seedance 1.0 Pro Fast, Seedance 1.0 Lite I2V 모델을 사용해 이미지와 영상을 생성할 수 있는 간단한 CLI 애플리케이션을 제공합니다. API Key와 엔드포인트는 사용자가 직접 입력하도록 설계되었습니다.

## 주요 기능

- `configure`: API Key 및 각 엔드포인트를 인터랙티브하게 설정하고 로컬에 저장합니다.
- `show-config`: 현재 저장된 설정을 확인합니다(비밀 값 마스킹).
- `generate-image`: Seedream 4.0을 사용해 이미지 생성.
- `generate-video`: Seedance 1.0(Pro/Fast)을 사용한 텍스트-투-비디오 생성.
- `image-to-video`: Seedance 1.0 Lite I2V를 사용해 이미지 애니메이션 생성.

## 설치 방법

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 사용 방법

### 1. 설정

```bash
python -m app.cli configure
```

명령을 실행하면 API Key와 각 모델의 엔드포인트를 입력하라는 프롬프트가 표시됩니다. 입력된 정보는 OS별 앱 디렉터리(예: macOS의 `~/Library/Application Support/bytedance-seedance-cli/config.json`)에 저장됩니다.

설정 내용을 확인하려면 다음과 같이 실행합니다.

```bash
python -m app.cli show-config
```

설정을 초기화하려면 다음을 실행합니다.

```bash
python -m app.cli reset
```

### 2. 이미지 생성

```bash
python -m app.cli generate-image "A futuristic city skyline at sunset" --aspect-ratio 16:9 --cfg-scale 7
```

필요에 따라 `--negative-prompt`, `--steps`, `--seed` 옵션을 사용할 수 있으며, 추가 파라미터가 필요하면 `--extras '{"style": "anime"}'`처럼 JSON 문자열을 전달할 수 있습니다.

### 3. 텍스트-투-비디오 생성

```bash
python -m app.cli generate-video "A drone shot over a tropical island" --model pro --duration 5 --resolution 1080p
```

`--model` 옵션은 `pro` 또는 `fast` 중 선택할 수 있습니다. 응답에 URL이 포함된 경우 CLI가 출력해 주며, 직접 다운로드할 수 있습니다.

### 4. 이미지-투-비디오 생성

```bash
python -m app.cli image-to-video ./sample.png --prompt "Make the character wave" --duration 4
```

이미지 파일을 업로드하며, 필요한 경우 `--extras` 옵션으로 추가 파라미터를 전달할 수 있습니다.

## 응답 결과

각 생성 명령은 아래 정보를 출력합니다.

- 로컬에 저장된 파일 경로 (응답에 Base64 데이터가 포함된 경우 자동 저장)
- 직접 다운로드해야 하는 원격 URL 목록
- 전체 JSON 응답 (디버깅용)

## 주의 사항

- ByteDance API 응답 구조는 향후 변경될 수 있으므로 필요 시 `--extras` 옵션과 코드 수정을 통해 맞춰 사용하세요.
- API Key는 로컬 설정 파일에 평문으로 저장되므로, 공유 PC에서는 사용 후 `reset` 명령으로 삭제하는 것을 권장합니다.
