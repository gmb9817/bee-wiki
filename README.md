# 벌심 위키

로블록스 벌떼 시뮬레이터 비공식 한국어 팬 위키. 퀘스트, 벌, 장비, 밭, 보스, 화분, 넥타르를 찾아볼 수 있다.

[사이트 열기](https://gmb9817.github.io/bee-wiki/)

## 자료 수정

원본 자료는 [research](research/README.md)에 있다. 내용을 수정한 뒤 저장소 루트에서 Python으로 HTML과 검색 색인을 다시 생성한다.

```sh
python build.py
```

GitHub Pages는 `main` 브랜치 루트의 정적 HTML을 제공한다. 생성된 파일은 로컬에서도 `index.html`을 열어 확인할 수 있다.

## 벌심 AI

답변은 Cloudflare Workers AI에서 생성한다. 위키 내용을 갱신한 뒤에는 저장소 루트에서 `python build.py`를 실행하고, `worker` 폴더에서 `npx wrangler@4 deploy`로 답변용 색인과 자료도 함께 갱신한다. Cloudflare 계정은 Workers Free 플랜을 사용한다.

최초 배포 시 Wrangler가 출력한 `https://…workers.dev` 주소 끝에 `/ask`를 붙여 `worker/endpoint.txt`에 넣고, 루트에서 `python build.py`를 다시 실행한다. 엔드포인트 주소만 Git에 저장하며 API 키는 필요하지 않다.

남은 무료량은 벌심 AI가 기록한 당일 뉴런 사용량만 반영한다. 날짜는 UTC 기준으로 바뀌므로 한국 시간 오전 9시에 초기화된다. 계정 전체 사용량은 Cloudflare의 Workers AI 대시보드에서 확인한다.

스티커 프린터의 알별 보상과 확률은 위키 데이터에서 직접 조회한다. 위키에서 확인하기 어려운 게임 질문은 Bee Swarm Simulator Fandom 검색 API나 별도 Bee Swarm Simulator Wiki의 공개 문서 목록을 이용한다. 외부 검색은 계정 전체 하루 최대 30건으로 제한하며, 확인한 검색 결과는 7일 동안 재사용한다. 별도 검색 API 키는 필요하지 않다.

## 출처

게임과 게임 아트는 Onett의 [Bee Swarm Simulator](https://www.roblox.com/games/1537690962/Bee-Swarm-Simulator)를 참조한다. 문서 제작에 사용한 자료와 라이선스 기록은 [자료 관리 문서](research/README.md) 및 데이터 파일에 있다.
