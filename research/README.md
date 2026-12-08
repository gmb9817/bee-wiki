# 벌심 위키 콘텐츠 자료

수집 기준일은 **2026-12-07**이다. 웹 시안에 연결할 수 있도록 게임 내 명칭, 조건, 수치, 보상, 출처를 데이터로 정리했다. 한국어 이름이 없는 항목은 영문 원명을 유지했다.

| 사이트 메뉴 | 모아 둔 자료 |
| --- | --- |
| 퀘스트 | [상시 퀘스트](quests.json)에는 NPC 12명의 일반 198개, 반복 유형 114개, 드라이브 4개가 있다. NPC 위치와 해금 조건, 퀘스트 순서, 목표, 보상, 반복 보상표를 포함한다. [시즌·과거 기록](quest-archive.json)에는 비즈마스와 Gummy Invasion 등을 비롯한 272개 항목이 있다. |
| 벌 도감 | [벌 46종](bees.json)의 희귀도, 색, 기본 수치, 영재 보너스, 능력, 선호 밭. |
| 벌과 능력 토큰 상세 | [게임 내 설명·일반/영재 이미지·능력 토큰 57종](bee-details.json). 벌 설명은 게임 내 영문 문구의 한국어 번역이며, 각 벌 문서에서 영문 설명으로 이동할 수 있다. 같은 그림을 쓰는 변형 토큰과 공용 이미지의 구역도 기록했다. |
| 장비와 재료 | [장비·재료 166개, 비큅 41종, 블렌더 레시피 20개, 뱃지 등급 125개](gear-items.json). 비큅 장착 조건과 범위는 출처에서 제공되는 항목에 기록했다. |
| 장비의 한국어 표기 | [장비·재료·비큅·화분 221개](item-names.json)의 표시명과 검색 별칭. 통용 한국어 이름을 우선하고, 확인되지 않은 항목은 번역·음역을 붙였다. 영문 원명은 각 도감 데이터에 있다. |
| 밭과 보스 | [밭 23곳, 몹 42개 항목, 주요 보스 8종 상세](fields-bosses.json). 밭별 꽃 구성, Bloom 꽃잎, 대벌레 점수표, 스프라우트와 코만도 칙 보상도 포함한다. 몹 목록은 이벤트·특수 변종을 별도 행으로 센다. |
| 밭·몹 상세 보강 | [밭과 몹의 이미지·수치](encounters.json)에 이미지 출처와 입장·출현 조건, 채집 토큰, 전투 점수, 체력, 드롭을 담았다. 전투 점수는 확인된 0점, 비전투로 해당 없음, 자료 미확인을 구별한다. |
| 화분과 넥타르 | [화분 14종, 넥타르 5종, 확정 드롭 조합 19개](planters-nectar.json). 가격·성장 시간, 밭별 넥타르, 넥타르 배율, 재배치와 쿨타임 조건을 포함한다. |
| 공략과 활동 | [주제별 공략](guides.json), [검색 동의어](검색%20동의어.md), [메모리 매치와 바람 신사 수치](activities.json). |
| 입문 질문과 실전 용어 | [주제별 질문·용어 자료](beginner-reference.json). 각 문서의 검색 별칭과 관련 도감 경로를 함께 둔다. 게임 규칙은 관련 도감과 시스템 문서를, 거래 표현은 BSSMeta 용어집과 BSSMValues를 대조했다. |
| 도감과 활동의 활용법 | [문서별 플레이 팁](play-notes.json). 키는 사이트 내부 경로이며 관련 문서 경로와 확인한 자료를 함께 둔다. |
| 게임 시스템 | [채집·성장·전투·제작·화분·퀘스트의 공통 규칙](systems.json). |
| 도구와 매크로 | [레벨별 유대감·간식 계산 근거](bee-levels.json)와 [버전별 출처를 붙인 Natro 문서](macro.json). |

## 사이트에 연결할 때

- 퀘스트 ID는 NPC와 영문 퀘스트 이름으로 구성했다. 일반 퀘스트 번호는 NPC마다 1부터 시작한다. 반복 퀘스트의 실제 모집 순서나 보상은 플레이어 진행도에 따라 달라진다. 갈색곰 등은 목표에 고정 숫자 대신 원자료의 스케일링 표기를 남겼다.
- 목표는 가능한 경우 동작, 수량, 대상으로 나눴다. 예외 문구는 영문 표시값에 남아 있다. 시즌 자료는 기록 보관용이며 현재 수락 가능 여부를 뜻하지 않는다.
- 각 벌·장비의 원자료 링크와 일부 이미지 참고 URL을 저장했다. 이미지 파일을 복제해 넣지는 않았다. 출처에서 가져온 표를 공개할 때는 원자료의 저작자 표시와 라이선스를 확인해 표시한다. [원자료 및 라이선스 표시 사례](https://beeswarmsimulatorwiki.com/wiki/hub-field-shop/)

## 확인이 필요한 값

| 항목 | 자료 차이 또는 확인할 점 |
| --- | --- |
| 사악한 벌 기본 공격력 | [벌 전체 표](https://beeswarmsimulatorwiki.com/wiki/bees/)는 8, [개별 도감](https://beeswarmsimulatorwiki.com/wiki/vicious-bee/)은 9로 표시한다. 데이터 파일에는 전체 표 수치인 8이 들어 있고, 게시 전 게임 수치를 대조할 항목이다. |
| 과학자곰 Biology Study 꿀 보상 | 47,806과 47,807 두 값이 보고돼 있다. [BSSMeta 비교](https://bssmeta.org/database/npcs/science-bear) |
| 캔디 화분 + 마운틴탑의 코스틱 왁스 | [화분 통합표](https://beeswarmsimulatorwiki.com/wiki/planter/)는 36일, [코스틱 왁스 페이지](https://beeswarmsimulatorwiki.com/wiki/caustic-wax/)는 한 달로 표기한다. |
| 늑대인간 전투 점수 | [상단 능력치 표](https://beeswarmsimulatorwiki.com/wiki/werewolf/)에는 25점, 그 아래 드롭 문단에는 50점으로 표기되어 두 값을 같이 보여준다. |
| 상시 NPC 이외 퀘스트 | 허브 상점의 스티커 탐색 과제와 일부 특수 이벤트는 퀘스트별로 구조화된 원자료가 없어 전체 목록에 포함하지 않았다. [허브 상점](https://beeswarmsimulatorwiki.com/wiki/hub-field-shop/) |

주요 게임 수치는 [Bee Swarm Simulator Wiki](https://beeswarmsimulatorwiki.com/)와 [Fandom 원문](https://bee-swarm-simulator.fandom.com/wiki/Bee_Swarm_Simulator_Wiki)을 바탕으로 재구성했다. 원자료의 CC BY-SA 4.0 표기와 저자·이미지 정보는 원문을 따른다. 문서별 근거의 URL은 데이터에 보관한다.

벌집 사진 분석의 `assets/hive-templates.js`에는 얼굴의 윤곽·색상 비교값이 들어 있다. 비교값은 [벌집 위키의 스크린샷](https://beeswarmsimulatorwiki.com/wiki/hive/), 개별 벌 도감의 실제 벌집 칸 예시, [벌 얼굴 참조 시트](https://github.com/CarterH1234/BSS-Hive-Builder)에서 만들었다. 참조 사진과 업로드한 사용자 사진은 사이트 파일에 저장하지 않는다.

## 주제별 교차 확인

| 분야 | 확인한 사이트와 적용 |
| --- | --- |
| 거래 | [BSSMValues](https://bssmvalues.com/)의 시세 범위, 수요, 거래 계산기, 마켓, 왁스 확률 도구를 확인했다. [BSS Index](https://bss-index.vercel.app/), [LootTiers](https://loottiers.com/bee-swarm-simulator/sources/), [eggvalues](https://eggvalues.com/methodology/)는 BSSM 자료를 일부 공유하므로, 동일 시세가 보인다고 독립적인 검증이 된 것으로 보지 않는다. [Reddit 거래 논의](https://www.reddit.com/r/BeeSwarmSimulator/comments/1toxekx/sticker_values/)에서는 시세표 사용처와 선호가 갈리는 사례를 확인했다. |
| 거래 해금과 왁스 | [게임 위키의 거래 조건](https://beeswarmsimulatorwiki.com/wiki/trading/), [비큅 생성 방식](https://beeswarmsimulatorwiki.com/wiki/beequip/generation/), [BSSMeta 비큅 도감](https://bssmeta.org/guides/beequips), [나무위키 아이템](https://m.namu.moe/w/Bee%20Swarm%20Simulator/%EC%95%84%EC%9D%B4%ED%85%9C)을 대조했다. |
| 성장과 시스템 | [BSSMeta 진행 공략](https://bssmeta.org/guides/progression), [BSS Tools](https://bss-tools.com/), [Reddit 커뮤니티 가이드](https://www.reddit.com/r/BeeSwarmSimulator/comments/1vwjfsa/guides_tips_and_frequently_asked_questions/)를 비교했다. 진행 순서는 커뮤니티 전략으로, 해금 가격과 등급은 게임 규칙으로 취급한다. |
| 도감과 퀘스트 | [나무위키 NPC](https://namu.moe/w/Bee%20Swarm%20Simulator/NPC), [OP.GG 벌 도감](https://op.gg/ko/roblox/wiki/bee-swarm-simulator/bees), [Bloxodes 몹 도감](https://bloxodes.com/wiki/bee-swarm-simulator/mobs-and-bosses), [BSSMeta 데이터베이스](https://bssmeta.org/database/)를 항목별로 참고했다. |
| 매크로 | [Natro Macro 릴리스](https://github.com/NatroTeam/NatroMacro/releases)와 해당 버전의 코드, [Revolution 데스크톱·모바일 배포 정보](revolution.json)를 기준으로 삼았다. 공개 이슈의 환경별 현상은 게임 규칙과 구분한다. |
