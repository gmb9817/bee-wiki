# 벌심 위키

로블록스 벌떼 시뮬레이터 비공식 한국어 팬 위키. 퀘스트, 벌, 장비, 밭, 보스, 화분, 넥타르를 찾아볼 수 있다.

[사이트 열기](https://gmb9817.github.io/bee-wiki/)

## 자료 수정

원본 자료는 [research](research/README.md)에 있다. 내용을 수정한 뒤 저장소 루트에서 Python으로 HTML과 검색 색인을 다시 생성한다.

```sh
python build.py
```

GitHub Pages는 `main` 브랜치 루트의 정적 HTML을 제공한다. 생성된 파일은 로컬에서도 `index.html`을 열어 확인할 수 있다.

## 출처

게임과 게임 아트는 Onett의 [Bee Swarm Simulator](https://www.roblox.com/games/1537690962/Bee-Swarm-Simulator)를 참조한다. 문서 제작에 사용한 자료와 라이선스 기록은 [자료 관리 문서](research/README.md) 및 데이터 파일에 있다.
