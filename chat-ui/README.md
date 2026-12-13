# chat-ui

챗봇용 정적 웹페이지(HTML/CSS/JS)를 nginx 컨테이너로 서빙합니다.

## 빌드

```
docker build -t chat-ui .
```

## 실행

```
docker run -d --name chat-ui -p 0.0.0.0:8080:80 chat-ui
```

모든 네트워크 인터페이스(0.0.0.0)에 바인딩되어 외부에서도 `http://<서버IP>:8080`으로 접속할 수 있습니다.
호스트 방화벽에서 8080 포트가 열려 있어야 합니다. 인증이 없으므로 신뢰할 수 있는 네트워크에서만 노출하세요.
(로컬에서만 쓰려면 `-p 127.0.0.1:8080:80`)

## 백엔드 (Ollama / qwen3)

기본값으로 `http://192.168.55.52:11434`의 Ollama(`qwen3:8b`)에 연결됩니다.
브라우저는 같은 서버의 `/api/chat`만 호출하고, nginx가 이를 Ollama의 `/api/chat`으로만 프록시합니다(CORS 설정 불필요).
대화 기록은 브라우저 메모리에 보관되며 요청마다 함께 전송됩니다(새로고침하면 초기화).

| 환경변수 | 기본값 | 설명 |
|---|---|---|
| `OLLAMA_URL` | `http://192.168.55.52:11434` | Ollama 주소 |
| `CHAT_MODEL` | `qwen3:8b` | 사용할 모델 |

```
docker run -d -p 8080:80 -e OLLAMA_URL=http://다른주소:11434 -e CHAT_MODEL=qwen3:8b chat-ui
```

컨테이너에서 Ollama 서버로 네트워크 접근이 가능해야 합니다.

## 구성

- `public/` : index.html, style.css, app.js
- `templates/default.conf.template` : nginx 설정(`/api/` -> Ollama 프록시)
- `docker-entrypoint.d/40-chat-config.sh` : 시작 시 `CHAT_MODEL`로 `config.js` 생성
- `Dockerfile` : nginx:alpine 기반 이미지
