# chat-ui

Ollama(qwen3)에 연결되는 챗봇 웹페이지입니다. DuckDuckGo 인터넷 검색을 도구로 사용하고, 답변에 출처 링크를 함께 표시합니다.

## 동작 방식

```
브라우저 -> chat-ui(Python 서버) -> Ollama /api/chat (qwen3)
                 └─ 모델이 web_search 도구를 호출하면 DuckDuckGo(ddgs)로 검색 후 결과를 모델에 전달
```

- 모델이 검색이 필요하다고 판단할 때만 검색합니다(한 질문당 최대 3회). 검색을 하면 응답이 더 오래 걸립니다.
- 답변 본문에 `[1]`, `[2]` 형태로 인용 번호가 붙고, 말풍선 아래에 출처 목록이 표시됩니다.
- 답변은 생성되는 대로 글자 단위로 스트리밍됩니다.
- 처리 중에는 진행 과정이 실시간으로 표시됩니다(질문 수신, qwen3 호출/응답, DuckDuckGo 검색/응답과 각 소요 시간). 완료 후에는 답변 아래 "진행 과정"에 접어서 남습니다.
- `/api/chat`은 진행 이벤트를 줄 단위 JSON(NDJSON)으로 스트리밍합니다: `{"type":"status","text":...}`와 `{"type":"token","text":...}`(답변 조각, 도구 호출 전 텍스트는 `{"type":"reset"}`으로 취소)가 이어진 뒤 `{"type":"done","reply":...,"sources":[...]}` 또는 `{"type":"error","error":...}`.
- 대화 기록은 브라우저 메모리에 있고 요청마다 함께 전송됩니다(새로고침하면 초기화).
- 브라우저에는 `/api/chat`만 열려 있어 Ollama의 다른 API(모델 다운로드/삭제 등)는 외부에서 쓸 수 없습니다.

## 빌드

```
docker build -t chat-ui .
```

## 실행

```
docker run -d --name chat-ui --restart unless-stopped -p 0.0.0.0:8080:80 chat-ui
```

모든 네트워크 인터페이스(0.0.0.0)에 바인딩되어 외부에서도 `http://<서버IP>:8080`으로 접속할 수 있습니다.
호스트 방화벽에서 8080 포트가 열려 있어야 합니다. 인증이 없으므로 신뢰할 수 있는 네트워크에서만 노출하세요.
(로컬에서만 쓰려면 `-p 127.0.0.1:8080:80`)

재배포(코드 수정 후):

```
docker stop chat-ui && docker rm chat-ui
docker build -t chat-ui . && docker run -d --name chat-ui --restart unless-stopped -p 0.0.0.0:8080:80 chat-ui
```

## 환경변수

| 이름 | 기본값 | 설명 |
|---|---|---|
| `OLLAMA_URL` | `http://192.168.55.52:11434` | Ollama 주소 |
| `CHAT_MODEL` | `qwen3:8b` | 사용할 모델(도구 호출을 지원해야 함) |
| `MAX_TOOL_ROUNDS` | `3` | 한 질문당 최대 검색 횟수 |
| `SEARCH_RESULTS` | `5` | 검색 1회당 결과 수 |
| `SEARCH_BACKENDS` | `auto,google,bing,brave` | 검색 백엔드 시도 순서(앞에서 결과가 없으면 다음 것 사용) |
| `PORT` | `80` | 컨테이너 내부 포트 |

예: `docker run -d -p 8080:80 -e CHAT_MODEL=qwen3:4b chat-ui`

## 요구 사항과 주의

- chat-ui 컨테이너가 Ollama 서버와 외부 인터넷(DuckDuckGo 등) 모두에 접근할 수 있어야 합니다.
- 검색은 비공식 라이브러리(`ddgs`)를 사용하므로 요청이 많으면 일시적으로 결과가 비거나 차단될 수 있습니다. 이 경우 모델은 검색 실패를 알리고 답합니다.
- 모델은 검색 결과를 잘못 요약할 수 있으니 중요한 내용은 출처 링크로 확인하세요.

## 구성

- `Dockerfile` : python:3.12-slim 기반 이미지
- `app/server.py` : 정적 파일 제공, `/api/chat`, 검색 도구 호출 루프
- `app/public/` : index.html, style.css, app.js
- `app/requirements.txt` : Python 의존성(`ddgs`)
