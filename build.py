"""Generate the wiki's static HTML from the local research files."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import json
import posixpath
import re
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "research"
ASSETS = ROOT / "assets"
WIKI = "https://beeswarmsimulatorwiki.com/wiki/"
GAME = "https://www.roblox.com/games/1537690962/Bee-Swarm-Simulator"
SITE_URL = "https://bee-wiki.kro.kr"
SEARCH_TITLES = {
    "": "벌심 위키 - 벌떼 시뮬레이터 한국어 위키",
    "guides/promo-codes": "벌떼 시뮬레이터 코드와 보상",
    "tools/bee-level": "벌떼 시뮬레이터 벌 레벨업 계산기",
    "tools/hive-scan": "벌떼 시뮬레이터 벌집 사진 분석",
}
SEARCH_DESCRIPTIONS = {
    "": "로블록스 벌떼 시뮬레이터(Bee Swarm Simulator) 한국어 위키. 퀘스트 목표와 보상, 벌 도감, 장비 재료, 코드, 벌 레벨업 계산기와 벌집 사진 분석을 한곳에서 확인한다.",
    "guides/promo-codes": "벌떼 시뮬레이터 보상 코드와 코드별 티켓·아이템·부스트, 클럽 가입 조건, 게임에서 코드를 입력하는 방법.",
    "tools/bee-level": "벌 종류, 현재 레벨과 유대감, 목표 레벨을 선택해 필요한 간식 수와 꿀 비용을 계산한다.",
    "tools/hive-scan": "벌집 스크린샷을 브라우저에서 분석해 벌 종류와 마릿수를 센다. 사진에서 놓치거나 잘못 판독한 벌은 직접 수정할 수 있다.",
}
SECTION_DESCRIPTIONS = {
    "quests": "퀘스트 목표와 보상",
    "bees": "벌 능력, 선호 먹이, 영재 보너스",
    "gear": "장비와 아이템의 효과 및 획득 정보",
    "fields": "밭의 위치, 출현 몹과 채집 정보",
    "mobs": "몹의 출현 조건, 전투 점수와 보상",
    "planters": "화분과 넥타르의 효과 및 수확 정보",
}
COMMUNITY_LINKS = (
    ("벌떼 시뮬레이터 공식 디스코드", "https://discord.com/invite/bee"),
    ("벌떼 시뮬레이터 오픈채팅", "https://open.kakao.com/o/pUjfvLYi"),
)
NAV = {
    "": ("메인", "home"),
    "quests": ("퀘스트", "quest"),
    "bees": ("벌 도감", "bee"),
    "gear": ("장비와 재료", "gear"),
    "fields": ("밭", "field"),
    "mobs": ("몹과 보스", "mob"),
    "planters": ("화분과 넥타르", "planter"),
    "tools": ("도구", "calculator"),
    "macro": ("매크로", "automation"),
    "guides": ("공략", "tip"),
}
RARITY = {"Common": "일반", "Rare": "희귀", "Epic": "에픽", "Legendary": "전설", "Mythic": "신화", "Event": "이벤트"}
COLOR = {"Red": "빨강", "Blue": "파랑", "Colorless": "무색", "White": "흰색"}
GEAR = {
    "Tools": "채집 도구", "Bags": "가방", "Hats/Masks": "모자와 마스크", "Guards": "가드",
    "Belts": "벨트", "Boots": "부츠", "Amulets": "아뮬렛", "Glider Tools": "활공 도구",
    "Sprinklers": "스프링클러", "Sub-Inventory": "보관함", "Misc. Items": "기타 아이템",
    "Dice": "주사위", "Challenge Passes": "챌린지 입장권", "Bee Treats": "벌 간식",
    "Drives": "드라이브", "Nectar Vials": "넥타르 병", "Balloons": "풍선", "Waxes": "왁스",
    "Eggs/Jelly": "알과 젤리", "Non-Event": "상시 비큅", "Beesmas": "비즈마스 비큅",
}
NAMES = {
    "Honey": "꿀", "Pollen": "꽃가루", "White Pollen": "흰색 꽃가루", "Red Pollen": "빨강 꽃가루",
    "Blue Pollen": "파랑 꽃가루", "Total Pollen": "전체 꽃가루",
    "Total White Pollen": "전체 흰색 꽃가루", "Total Red Pollen": "전체 빨강 꽃가루", "Total Blue Pollen": "전체 파랑 꽃가루",
    "Bee Types": "벌 종류", "Ingredients": "제작 재료", "Ticket": "티켓", "Treat": "간식",
    "Royal Jelly": "로얄젤리", "Star Jelly": "스타 젤리", "Star Treat": "스타 트릿",
    "Gumdrops": "검드롭", "Glue": "글루", "Oil": "오일", "Enzymes": "효소",
    "Gold Egg": "황금알", "Silver Egg": "은알", "Diamond Egg": "다이아몬드 알",
    "Star Egg": "스타 에그", "Mythic Egg": "신화 알", "Basic Egg": "기본 알",
    "Gifted Silver Egg": "영재 은알", "Gifted Gold Egg": "영재 황금알", "Gifted Diamond Egg": "영재 다이아몬드 알",
    "Sticker Book": "스티커 북", "Ornaments": "비즈마스 장식", "Festive Bean": "축제 콩", "Black Balloon": "검은 풍선",
    "Strawberry": "딸기", "Blueberry": "블루베리", "Pineapple": "파인애플", "Sunflower Seed": "해바라기씨",
    "Red Extract": "빨강 추출물", "Blue Extract": "파랑 추출물",
    "Neonberry": "네온베리", "Bitterberry": "비터베리", "Glitter": "글리터",
    "Moon Charm": "문 참", "Micro-Converter": "마이크로 컨버터", "Magic Bean": "매직빈",
    "Ant Pass": "개미 입장권", "Cloud Vial": "바람병", "Field Dice": "필드 주사위",
    "Jelly Beans": "젤리빈", "Coconut": "코코넛", "Tropical Drink": "트로피컬 드링크",
    "Soft Wax": "소프트 왁스", "Hard Wax": "하드 왁스", "Caustic Wax": "코스틱 왁스", "Swirled Wax": "스월드 왁스",
    "Translator": "번역기", "Stinger": "스팅어", "Spirit Petal": "정령 꽃잎",
    "Science Enhancement": "과학 강화", "Polar Power": "북극곰 버프",
    "Honey Mask": "꿀 마스크", "Bubble Mask": "버블 마스크", "Fire Mask": "불꽃 마스크",
    "Gummy Mask": "구미 마스크", "Diamond Mask": "다이아몬드 마스크", "Demon Mask": "악마 마스크",
    "Porcelain Dipper": "도자기 채집기", "Petal Wand": "꽃잎 지팡이", "Petal Belt": "꽃잎 벨트",
    "Honeycomb Belt": "벌집 허리띠", "Coconut Canister": "코코넛 가방",
    "Paper Planter": "종이 화분", "Ticket Planter": "티켓 화분", "Festive Planter": "축제 화분",
    "Sticker Planter": "스티커 화분", "Plastic Planter": "플라스틱 화분", "Candy Planter": "캔디 화분",
    "Tacky Planter": "태키 화분", "Pesticide Planter": "농약 화분", "Red Clay Planter": "빨간 점토 화분",
    "Blue Clay Planter": "파란 점토 화분", "Heat-Treated Planter": "열처리 화분",
    "Hydroponic Planter": "수경 화분", "Petal Planter": "꽃잎 화분", "The Planter Of Plenty": "풍요의 화분",
    "King Beetle": "왕딱정벌레", "Tunnel Bear": "터널곰", "Coconut Crab": "코코넛 크랩",
    "Stump Snail": "스텀프 달팽이", "Commando Chick": "코만도 칙", "Rogue Vicious Bee": "야생 비셔스비",
    "Wild Windy Bee": "야생 바람벌", "Mondo Chick": "몬도 칙", "Stick Bug": "대벌레",
    "Ladybug": "무당벌레", "Rhino Beetle": "코뿔소딱정벌레", "Spider": "거미",
    "Mantis": "사마귀", "Scorpion": "전갈", "Werewolf": "늑대인간", "Ant": "개미",
    "Honey Tokens": "꿀 토큰", "Haste Tokens": "이동속도 토큰", "Focus Tokens": "집중 토큰",
    "Melody Tokens": "멜로디 토큰", "Rage Tokens": "분노 토큰", "Boost Tokens": "부스트 토큰",
    "Red Boost Tokens": "빨강 부스트 토큰", "Blue Boost Tokens": "파랑 부스트 토큰",
    "White Flowers": "흰 꽃", "Blue Flowers": "파란 꽃", "Red Flowers": "빨간 꽃",
    "Hotshot Badges": "Hotshot 뱃지", "Ace Badges": "Ace 뱃지",
    "Master Badges": "Master 뱃지", "Grandmaster Badges": "Grandmaster 뱃지",
    "Token Link Tokens": "토큰 연결 토큰", "Inspire Tokens": "영감 토큰",
    "Ability Tokens": "능력 토큰", "Bomb Tokens": "폭탄 토큰",
    "Ingredients with the Blender": "블렌더로 아이템",
    "Pollen with Bombs": "폭탄으로 꽃가루", "Pollen with the Spark Staff": "스파크 스태프로 꽃가루",
}
PLURALS = {
    "Jellies": "Jelly", "Berries": "Berry", "Pineapples": "Pineapple",
    "Strawberries": "Strawberry", "Blueberries": "Blueberry", "Neonberries": "Neonberry",
    "Bitterberries": "Bitterberry", "Royal Jellies": "Royal Jelly", "Star Jellies": "Star Jelly",
    "Glues": "Glue", "Oils": "Oil", "Seed Tokens": "Seed Token",
}
HEADERS = {
    "Level": "레벨", "Level Range": "레벨 범위", "Health": "체력", "Damage": "피해",
    "Battle Points": "전투 점수", "Bond": "유대감", "Honey": "꿀", "Petals": "꽃잎 수",
    "Petal Type": "꽃잎 종류", "Field": "밭", "Fields": "밭", "Min Boost": "최소 효과",
    "Max Boost": "최대 효과", "Points Possible": "해당 레벨 점수", "Total Points Possible": "누적 점수",
    "Current Field": "현재 밭", "Possible Fields to go": "다음 이동 후보", "Requirement(s)": "조건",
    "Amulet": "아뮬렛", "Item": "재료", "Favor per item": "개당 평판", "Honey per item": "개당 꿀",
    "Tickets": "티켓", "Total storage": "전체 보관 칸", "Wax": "왁스", "Wax points": "왁스 포인트",
}
TABLES = {
    "Petals": "꽃잎 색상과 출현 밭", "Petals per Level": "레벨별 꽃잎 수",
    "Points and Health per Level": "레벨별 체력과 점수", "Path": "이동 경로",
    "Amulets": "아뮬렛 조건", "Drops Table": "종류별 보상",
    "Favor": "기부 평판", "Honey": "기부 꿀 보상", "Waxes": "왁스 포인트",
    "Beequip Storage": "비큅 보관함 업그레이드",
}
NPC_EN = {"black-bear": "Black Bear", "brown-bear": "Brown Bear", "mother-bear": "Mother Bear",
          "panda-bear": "Panda Bear", "science-bear": "Science Bear", "polar-bear": "Polar Bear",
          "dapper-bear": "Dapper Bear", "spirit-bear": "Spirit Bear", "onett": "Onett",
          "gifted-riley-bee": "Gifted Riley Bee", "gifted-bucko-bee": "Gifted Bucko Bee", "honey-bee-npc": "Honey Bee NPC"}
NPC_ARCHIVE_KO = {"bee-bear": "벌곰", "gummy-bear": "구미곰", "stick-bug": "대벌레"}
NPC_LOCATIONS = {
    "black-bear": "빨간 대포와 특수 스프라우트 소환기 사이",
    "science-bear": "노란 대포 옆, 빨간 포털 아래",
    "dapper-bear": "스텀프밭 옆 댑퍼곰 상점",
    "polar-bear": "선인장밭 위쪽, 호박밭 옆 경사로를 따라 올라간 곳",
    "spirit-bear": "코코넛밭과 고추밭 사이, 익스트림 메모리 매치 앞",
    "gifted-riley-bee": "빨강 본부",
    "gifted-bucko-bee": "파랑 본부 2층",
}
REPEAT_TABLES = {
    "number of quests completed": "완료 횟수별 로얄젤리",
    "quest number": "완료 이정표별 보상",
    "quest milestone": "누적 완료별 꿀 보상",
    "item": "랜덤 보상과 확률",
    "reward": "추가 보상과 확률",
}
MOB_GROUPS = {"Regular Mobs": "일반 몹", "Mini-Bosses": "미니 보스", "Bosses": "보스", "Miscellaneous Mobs": "챌린지·특수 몹"}
EVENT_BEE_ACCESS = {
    "tabby-bee": ("티켓 텐트", "티켓 500장"),
    "photon-bee": ("티켓 텐트", "티켓 500장"),
    "puppy-bee": ("티켓 텐트", "티켓 500장"),
    "festive-bee": ("티켓 텐트", "티켓 500장"),
    "crimson-bee": ("티켓 텐트", "티켓 250장"),
    "cobalt-bee": ("티켓 텐트", "티켓 250장"),
    "vicious-bee": ("사악한 벌 알 교환대", "스팅어 250개"),
    "gummy-bee": ("구미벌 알 교환대", "검드롭 2,500개"),
    "windy-bee": ("바람 신사", "정령 꽃잎 기부 후 바람병을 기부하면 확률적으로 획득"),
    "bear-bee": ("곰벌 바우처 사용", "로벅스 상점·교환 또는 일부 콘텐츠의 희귀 드롭"),
    "digital-bee": ("로보곰 상점", "다이아몬드 코그 아뮬렛 해금, 꿀 7,777,777 및 드라이브 4종 각 5개"),
}
def load(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def h(value):
    return escape(str(value), quote=True)


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def number(value):
    return f"{value:,}" if isinstance(value, (int, float)) else str(value)


def name_key(value):
    return re.sub(r"[\W_]", "", value.casefold())


def singular(value):
    if value in NAMES:
        return value
    if value in PLURALS:
        return PLURALS[value]
    if value.lower().endswith("s") and value[:-1] in NAMES:
        return value[:-1]
    return value


def localize(value):
    if isinstance(value, list):
        return " / ".join(localize(x) for x in value)
    if isinstance(value, (int, float)):
        return number(value)
    return NAMES.get(singular(value), value)


def attr_url(url):
    return h(url) if urlsplit(url).scheme == "https" else ""


def apply_item_names(records):
    dictionary = load("item-names")["items"]
    ids = {record["id"] for record in records}
    if ids != dictionary.keys():
        raise ValueError(f"Item names missing: {sorted(ids - dictionary.keys())}; unused names: {sorted(dictionary.keys() - ids)}")
    for record in records:
        original = record["name_en"]
        english = original.removeprefix("thumbs ")
        korean, *aliases = dictionary[record["id"]]
        older_name = NAMES.get(english)
        if older_name and older_name != korean:
            aliases.append(older_name)
        record["name_en"] = english
        record["name_ko"] = korean
        record["aliases_ko"] = tuple(dict.fromkeys(alias for alias in aliases if alias != korean))
        NAMES[english] = korean


def versioned_asset(path):
    content = (ROOT / path).read_text(encoding="utf-8").encode("utf-8")
    return path + "?v=" + sha256(content).hexdigest()[:12]


def canonical_url(route):
    return f"{SITE_URL}/{route.strip('/')}/" if route else SITE_URL + "/"


@dataclass
class Page:
    route: str
    title: str
    section: str
    english: str = ""
    subtitle: str = ""
    aliases: tuple = ()
    keywords: str = ""
    archive: bool = False
    body: str = ""

    @property
    def path(self):
        return f"{self.route}/index.html" if self.route else "index.html"

    def relative(self, target):
        return posixpath.relpath(target, self.route or ".")

    @property
    def indexable(self):
        return self.section in NAV

    def search_head(self):
        if not self.indexable:
            return '<meta name="robots" content="noindex">'
        url = canonical_url(self.route)
        description = SEARCH_DESCRIPTIONS.get(self.route)
        if not description:
            name = f"{self.title} ({self.english})" if self.english and self.english != self.title else self.title
            detail = self.subtitle or SECTION_DESCRIPTIONS.get(self.section, "벌떼 시뮬레이터 공략과 게임 정보")
            description = f"{name} · {detail}"
        tags = [
            f'<link rel="canonical" href="{h(url)}">',
            f'<meta name="description" content="{h(description)}">',
            f'<meta property="og:url" content="{h(url)}">',
            f'<meta property="og:title" content="{h(self.search_title)}">',
            f'<meta property="og:description" content="{h(description)}">',
            '<meta property="og:site_name" content="벌심 위키">',
        ]
        if not self.route:
            tags.append('<meta name="google-site-verification" content="9hcZSq-0djPJw3Y8Xi_v8I-lDGyjr1BxVT3-ItEvaNE">')
            website = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": "벌심 위키",
                                  "alternateName": "벌심위키", "url": url, "inLanguage": "ko"}, ensure_ascii=False)
            tags.append(f'<script type="application/ld+json">{website}</script>')
        return "\n".join(tags)

    @property
    def search_title(self):
        title = SEARCH_TITLES.get(self.route, self.title)
        return f"{title} · 벌심 위키" if self.route else title


class Wiki:
    def __init__(self):
        self.pages = {}
        self.redirects = {}
        self.entities = {}
        self.source_routes = {}
        self.icons = (ASSETS / "icons.inc").read_text(encoding="utf-8")
        self.stylesheet_url = versioned_asset("assets/wiki.css")
        self.level_script_url = versioned_asset("assets/bee-level.js")
        self.hive_scripts = tuple(versioned_asset("assets/" + name) for name in
                                  ("hive-templates.js", "hive-scan.js", "hive-review.js"))
        self.hive_style_url = versioned_asset("assets/hive-scan.css")
        self.site_script_url = versioned_asset("assets/wiki.js")
        self.ask_script_url = versioned_asset("assets/wiki-ask.js")
        self.ask_style_url = versioned_asset("assets/wiki-ask.css")

    def add(self, route, title, section, **kwargs):
        if route in self.pages:
            raise ValueError(f"Duplicate route: {route}")
        page = Page(route, title, section, **kwargs)
        self.pages[route] = page
        return page

    def entity(self, page, source_url="", extra=()):
        for value in (page.title, page.english, *page.aliases, *extra):
            if value:
                self.entities.setdefault(name_key(value), page.route)
        if source_url:
            self.source_routes.setdefault(urlsplit(source_url).path.rstrip("/"), page.route)

    def link(self, page, route, label=None, english=False):
        target = self.pages[route]
        name = h(label or target.title)
        if english and target.english and target.english != target.title:
            name += f'<small class="entry-english" lang="en">{h(target.english)}</small>'
        return f'<a href="{h(page.relative(target.path))}">{name}</a>'

    def term(self, page, value):
        label = localize(value)
        route = self.entities.get(name_key(singular(value)))
        return self.link(page, route, label) if route and route != page.route else h(label)

    def refs(self, page, urls):
        routes = list(dict.fromkeys(self.source_routes.get(urlsplit(url).path.rstrip("/")) for url in urls))
        return pills(self.link(page, route) for route in routes if route and route != page.route)

    def row(self, page, target, side="", search="", visual="", anchor=""):
        child = self.pages[target]
        if visual:
            english = f'<small class="entry-english" lang="en">{h(child.english)}</small>' if child.english else ""
            label = (f'<a class="catalogue-row" href="{h(page.relative(child.path))}">'
                     f'{visual}<span>{h(child.title)} {english}</span></a>')
        else:
            label = self.link(page, target, english=True)
        side = f'<span class="row-note">{h(side)}</span>' if side else ""
        tokens = " ".join((search, child.english, *child.aliases))
        ident = f' id="{h(anchor)}"' if anchor else ""
        return f'<li data-entry="{h(tokens)}"{ident}>{label}{side}</li>'

    def directory(self, title, groups):
        ident = slug(title) or "directory"
        groups = [(name, rows) for name, rows in groups if rows]
        size = sum(len(rows) for _, rows in groups)
        if not size:
            return ""
        options = "".join(f'<option value="{i}">{h(name)}</option>' for i, (name, _) in enumerate(groups))
        group_filter = f'<label>분류<select data-filter-group disabled><option value="">전체</option>{options}</select></label>' if len(groups) > 1 else ""
        output = [f'<section class="section" id="{ident}" data-directory><h2>{h(title)}</h2>',
                  f'<div class="directory-tools"><label>목록에서 찾기<input type="search" placeholder="이름으로 찾기" data-filter-text disabled></label>{group_filter}</div>',
                  f'<p class="status" role="status" data-filter-status>{size:,}개 항목</p>']
        for i, (name, rows) in enumerate(groups):
            output.append('<div data-list-group class="list-group">')
            if name:
                output.append(f'<h3>{h(name)}</h3>')
            output.append('<ul class="entry-list">' + "".join(row.replace("<li ", f'<li data-group="{i}" ', 1) for row in rows) + "</ul></div>")
        return "".join(output) + "</section>"

    def render(self, page):
        nav = []
        for route, (label, icon_id) in NAV.items():
            active = ' aria-current="page"' if page.route == route else ' aria-current="location"' if route and page.section == route else ""
            href = page.relative(self.pages[route].path)
            nav.append(f'<a href="{h(href)}"{active}>{icon(icon_id)}{h(label)}</a>')
        css = page.relative(self.stylesheet_url)
        js = page.relative(self.site_script_url)
        index = page.relative(self.search_index_url)
        search_script = f'<script defer src="{index}"></script>' if page.route == "search" else ""
        tool_script = f'<script defer src="{page.relative(self.level_script_url)}"></script>' if page.route == "tools/bee-level" else ""
        if page.route == "tools/hive-scan":
            tool_script = f'<link rel="stylesheet" href="{page.relative(self.hive_style_url)}">' + "".join(
                f'<script defer src="{page.relative(url)}"></script>' for url in self.hive_scripts)
        ask_assets = (f'\n<link rel="stylesheet" href="{self.ask_style_url}">\n'
                      f'<script defer src="{self.ask_script_url}"></script>') if not page.route else ""
        search_path = page.relative(self.pages["search"].path)
        image = page.relative("bee-swarm.jpg")
        if page.route:
            heading = f'<h1 class="visually-hidden">{h(page.title)}</h1>'
        else:
            heading = ('<div class="home-heading"><h1 class="home-title">벌심 위키입니다</h1>'
                       f'<a class="play-link" href="{GAME}" aria-label="Roblox에서 벌떼 시뮬레이터 플레이">'
                       '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M7 4v16L20 12z"/></svg></a></div>')
        return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#fffdf7">
<title>{h(page.search_title)}</title>
{page.search_head()}
<link rel="stylesheet" href="{css}">
{search_script}<script defer src="{js}"></script>{tool_script}{ask_assets}
</head>
<body>
{self.icons}
<a class="skip-link" href="#content">본문 바로가기</a>
<div class="layout">
  <aside class="side" id="site-sidebar">
    <div class="side-inner">
      <figure class="cover">
        <a href="{GAME}"><img src="{image}" width="500" height="280" alt="Roblox 벌떼 시뮬레이터 공식 게임 이미지"></a>
        <figcaption>Bee Swarm Simulator</figcaption>
      </figure>
      <nav aria-label="주 메뉴">{"".join(nav)}</nav>
    </div>
  </aside>
  <main class="main" id="content" tabindex="-1">
    <button type="button" class="mobile-menu" aria-expanded="false" aria-controls="site-sidebar">{icon("menu")}<span>메뉴</span></button>
    <div class="search-area">
      <form class="search" role="search" method="get" action="{search_path}">
        {icon("search")}<input id="site-query" type="search" name="q" aria-label="벌심 위키 검색" placeholder="퀘스트, 벌, 아이템 검색" maxlength="180" required>
        <button type="submit">검색</button>
      </form>
    </div>
    {heading}
    {page.body}
    <footer class="footer">벌떼 시뮬레이터 비공식 한국어 팬 위키</footer>
  </main>
</div>
</body>
</html>
'''

    def write(self):
        index = [{"path": page.path, "title": page.title, "english": page.english,
                  "section": "시즌 기록" if page.archive else NAV[page.section][0], "aliases": page.aliases,
                  "keywords": " ".join((page.subtitle, page.keywords)), "archive": page.archive}
                 for page in self.pages.values() if page.section in NAV and page.route]
        encoded = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
        (ASSETS / "search-index.js").write_text(f"window.BEE_SEARCH_INDEX = {encoded};\n", encoding="utf-8", newline="\n")
        self.search_index_url = versioned_asset("assets/search-index.js")
        for page in self.pages.values():
            path = ROOT / page.path
            path.parent.mkdir(parents=True, exist_ok=True)
            rendered = "\n".join(line.rstrip() for line in self.render(page).splitlines()) + "\n"
            path.write_text(rendered, encoding="utf-8", newline="\n")
        for old, new in self.redirects.items():
            target = posixpath.relpath(self.pages[new].path, old)
            redirect = ROOT / old / "index.html"
            redirect.parent.mkdir(parents=True, exist_ok=True)
            redirect.write_text(
                f'<!doctype html>\n<html lang="ko"><head><meta charset="utf-8">'
                f'<meta http-equiv="refresh" content="0; url={h(target)}">'
                f'<link rel="canonical" href="{h(canonical_url(new))}"><title>주소 이동 · 벌심 위키</title>'
                f'</head><body><a href="{h(target)}">새 문서 열기</a></body></html>\n',
                encoding="utf-8", newline="\n",
            )
        self.write_crawl_files()

    def write_crawl_files(self):
        urls = (canonical_url(page.route) for page in self.pages.values() if page.indexable)
        sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        sitemap.extend(f"  <url><loc>{h(url)}</loc></url>" for url in urls)
        sitemap.append("</urlset>")
        (ROOT / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8", newline="\n")
        (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n",
                                        encoding="utf-8", newline="\n")
        (ROOT / "404.html").write_text(f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>문서를 찾을 수 없어요 · 벌심 위키</title>
<link rel="stylesheet" href="/{self.stylesheet_url}">
</head>
<body><main class="main">
<section class="section">
<h1>문서를 찾을 수 없어요</h1>
<p>주소를 확인하거나 위키에서 문서 이름을 검색해 보세요.</p>
<form class="search" role="search" action="/search/" method="get">
<input type="search" name="q" aria-label="벌심 위키 검색" required><button type="submit">검색</button>
</form>
<p><a href="/">벌심 위키 메인으로</a></p>
</section>
</main></body>
</html>
''', encoding="utf-8", newline="\n")


def icon(name):
    return f'<svg aria-hidden="true"><use href="#icon-{name}"></use></svg>'


def section(title, content, ident=""):
    return f'<section class="section"{f""" id="{h(ident)}" """ if ident else ""}><h2>{h(title)}</h2>{content}</section>' if content else ""


def pills(items):
    links = [f"<li>{item}</li>" for item in items]
    return '<ul class="related-links">' + "".join(links) + "</ul>" if links else ""


def bullets(items):
    items = list(items)
    return '<ul class="fact-list">' + "".join(f"<li>{item}</li>" for item in items) + "</ul>" if items else ""


def facts(entries):
    items = [(label, value) for label, value in entries if value is not None and value != ""]
    return '<dl class="facts">' + "".join(f"<div><dt>{h(label)}</dt><dd>{value}</dd></div>" for label, value in items) + "</dl>" if items else ""


def item_heading(page):
    return f'<p class="catalog-entry-name"><strong>{h(page.title)}</strong> <span lang="en">{h(page.english)}</span></p>'


def table(headers, rows, caption):
    rows = list(rows)
    if not rows:
        return ""
    header = "".join(f'<th scope="col">{h(label)}</th>' for label in headers)
    body = "".join("<tr>" + "".join(f"<td>{entry}</td>" for entry in row) + "</tr>" for row in rows)
    return f'<div class="table-wrap" role="region" aria-label="{h(caption)}" tabindex="0"><table><caption class="visually-hidden">{h(caption)}</caption><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>'


def value_html(value):
    return h(localize(value))


def fact_table(record):
    title = TABLES.get(record["heading_en"], record["heading_en"])
    return section(title, table([HEADERS.get(col, col) for col in record["columns_en"]],
                                ([value_html(value) for value in row] for row in record["rows"]), title))


def rewards(wiki, page, values, multiplier=False):
    def display(value):
        if "display_en" in value:
            return wiki.term(page, value["display_en"])
        item = value.get("item_en", "")
        amount = value.get("quantity")
        number_label = number(amount) if amount is not None else ""
        if multiplier and isinstance(amount, (int, float)) and 0 < amount < 4 and item not in ("Ticket", "Tickets"):
            number_label = "×" + number_label
        note = value.get("condition_en")
        return " ".join(filter(None, (wiki.term(page, item), f"<strong>{h(number_label)}</strong>" if number_label else "",
                                      f"<small>({h(note)})</small>" if note else "")))
    return bullets(display(value) for value in values)


def objectives(wiki, page, values):
    rows = []
    for obj in values:
        if "display_en" in obj:
            rows.append(f'<li lang="en">{h(obj["display_en"])}</li>')
            continue
        target = obj.get("target_en", "")
        before, sep, after = target.partition(" from ")
        if sep:
            after = re.sub(r"^the ", "", after, flags=re.I)
        target_html = wiki.term(page, before)
        place = f'<span class="objective-place">{wiki.term(page, after)}</span>' if sep else ""
        qty = obj.get("quantity")
        amount = f'<strong>{h(number(qty))}</strong>' if qty is not None else ""
        rows.append(f'<li><span class="objective-action">{h(obj["action_ko"])}</span><span>{target_html} {amount}</span>{place}</li>')
    return '<ul class="objectives">' + "".join(rows) + "</ul>" if rows else ""


def display_english_stat(value):
    if not value:
        return ""
    if value in ("N/A", "None"):
        return "해당 없음" if value == "N/A" else "없음"
    if value in ("?", "TBA"):
        return "자료 미확인"
    value = re.sub(r"\s*\([\d,.]+\s+(?:thousand|million|billion)\)", "", value, flags=re.I)
    replacements = {
        "with Gifted Vicious Bee": "영재 비셔스비 적용",
        "with a Gifted Vicious Bee": "영재 비셔스비 적용",
        "with Gifted Vicious Bee hive boost": "영재 비셔스비 적용",
        "Increases by level and if Gifted": "레벨과 영재 여부에 따라 증가",
        "Increases with level and round.": "레벨과 라운드에 따라 증가",
        "Increases by level": "레벨에 따라 증가", "Increases with level": "레벨에 따라 증가",
        "Varies with level": "레벨에 따라 달라짐", "Depends on level": "레벨에 따라 달라짐",
        "Varies": "조건에 따라 달라짐", "per bee": "벌 한 마리당",
        "(Claw)": "(집게)", "(Coconut)": "(낙하 코코넛)", "(Contact)": "(접촉)",
    }
    for original, translation in sorted(replacements.items(), key=lambda item: -len(item[0])):
        value = re.sub(re.escape(original), translation, value, flags=re.I)
    return re.sub(r"\s+(hours?|minutes?|seconds?|days?|flowers)\b",
                  lambda match: {"h":"시간","m":"분","s":"초","d":"일","f":"칸"}[match[1][0].lower()], value, flags=re.I)


def image_record(page, image, kind):
    url = attr_url(image["url"])
    label = "밭 게임 화면" if kind == "field" else "몹 모습"
    return (f'<figure class="reference-photo reference-photo--{kind}"><img src="{url}" '
            f'alt="{h(page.title)} {label}" referrerpolicy="no-referrer" decoding="async">'
            f'<figcaption><strong>{h(page.title)}</strong> <span lang="en">{h(page.english)}</span></figcaption></figure>')


def field_mobs(field, mobs):
    name, code = field["name_en"], field["id"]
    windy = {"dandelion-field", "pineapple-patch", "pumpkin-patch", "mountain-top-field", "coconut-field"}
    ants = {"regular-ant", "army-ant", "flying-ant", "fire-ant", "giant-ant"}
    retro = {"zombie", "slime", "brick-bloom"}
    gold_cog = {"clover-field", "pineapple-patch", "pumpkin-patch", "mountain-top-field"}
    for mob in mobs:
        mob_code = slug(mob["name_en"])
        if mob_code == "wild-windy-bee":
            matches = code in windy
        elif mob_code in ants:
            matches = code == "ant-field"
        elif mob_code in retro:
            matches = code.endswith("-brick-field")
        elif mob_code == "golden-cogmower":
            matches = code in gold_cog
        else:
            matches = name in mob.get("locations_en", [])
        if matches:
            yield mob


def field_section(wiki, page, data, extra, mobs, nectars, blooms, quests):
    name = data["name_en"]
    matching = list(field_mobs(data, mobs))
    nectar = next((n for n in nectars if name in n["fields"]), None) if extra["planter_available"] else None
    zone = data.get("zone_bees")
    area = "시작 구역" if zone == 0 else f"벌 {zone}마리" if zone else display_english_stat(extra.get("access_en"))
    color = {**COLOR, "Assorted": "혼합"}.get(extra.get("color_en"), extra.get("color_en") or "")
    details = facts([("위치", h(extra.get("location_ko", ""))), ("입장 구역", h(area)), ("밭 색상", h(color)),
                     ("크기", h(display_english_stat(extra.get("dimensions_en")))), ("꽃 칸 수", h(display_english_stat(extra.get("flower_count_en")))),
                     ("기본 넥타르", wiki.link(page, f'planters/nectar/{slug(nectar["type_en"])}') if nectar else ""),
                     ("화분", "사용 가능" if extra["planter_available"] else "사용 불가")])
    colors = ["white", "red", "blue", "total"]
    flowers = table(("꽃 단계", "흰색", "빨강", "파랑", "합계"), (
        [h({"Single": "한 겹", "Double": "두 겹", "Triple": "세 겹", "Total": "전체"}.get(row.get("tier_en"), row.get("tier_en", "")))]
        + [h(f'{number(row[color]["cells"])} · {row[color]["share_en"]}') for color in colors]
        for row in data.get("flower_composition", []) if all(isinstance(row.get(color), dict) for color in colors)), "꽃 구성")
    entries = []
    appearances = {"stick-bug": "대벌레 챌린지", "stick-nymph": "대벌레 챌린지",
                   "festive-nymph": "비즈마스·대벌레 챌린지", "snowbear": "비즈마스·소환",
                   "rogue-vicious-bee": "가시 접근·밤", "wild-windy-bee": "자연 출현·신사 소환",
                   "golden-cogmower": "로보곰 챌린지", "mondo-chick": "주기적 출현", "firefly": "밤"}
    for mob in matching:
        code = slug(mob["name_en"])
        mob_page = wiki.pages[f"mobs/{code}"]
        entries.append([wiki.link(page, mob_page.route), h(appearances.get(code, mob_page.subtitle)), h(mob.get("level_en", ""))])
    encounter_table = table(("몹", "출현 유형", "레벨 범위"), entries, "이 밭에 등장하는 몹")
    petals = bullets(h(row[0][0]) for row in blooms if any(name in v for v in row[1]))
    preferences = []
    for label, group in (("선호", "like"), ("비선호", "dislike")):
        preferences.append((label, pills(wiki.link(page, f"bees/{code}") for code in extra["bee_preferences"].get(group, [])
                                         if f"bees/{code}" in wiki.pages)))
    tokens = pills(wiki.term(page, term.title()) for term in extra.get("gather_tokens_en", []))
    rates = table(("재료", "자료 표기 확률"), (
        [wiki.term(page, row["item_en"]), h(row["chance"])] for row in extra.get("gather_drop_estimates", [])), "채집 드롭 확률")
    linked_quests = '<details class="disclosure"><summary>목록 펼치기</summary><ul class="fact-list">' + "".join(
        f'<li>{wiki.link(page, "quests/" + quest["id"])} <small>{h(npc)}</small></li>'
        for npc, quest in quests) + "</ul></details>" if quests else ""
    note = f'<p class="notice">{h(extra["notes_ko"])}</p>' if extra.get("notes_ko") else ""
    overview = '<div class="encounter-summary">' + image_record(page, extra["image"], "field") + details + "</div>"
    return (overview + note + section("이 밭에 등장하는 몹", encounter_table) + section("채집 중 등장하는 토큰", tokens + rates)
            + section("꽃 구성", flowers) + section("벌의 밭 선호도", facts(preferences))
            + section("나올 수 있는 꽃잎", petals) + section(f"관련 상시 퀘스트 {len(quests)}개", linked_quests))


def archive_name(npcs, key):
    return npcs.get(key, {}).get("name_ko", NPC_ARCHIVE_KO.get(key, key.replace("-", " ").title()))


def search_aliases():
    aliases = {}
    for line in (DATA / "검색 동의어.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("| "):
            terms = [value.strip() for value in line.strip().strip("|").split("|")]
            if len(terms) == 2 and terms[0] not in ("찾는 항목", "---"):
                aliases[terms[0]] = tuple(value.strip() for value in terms[1].split(","))
    return aliases


def keyword_data(quest):
    phrases = []
    for objective in quest.get("objectives", []):
        target = objective.get("target_en", objective.get("display_en", ""))
        phrases.extend((target, localize(target)))
        if " from " in target:
            subject, place = target.split(" from ", 1)
            phrases.extend((localize(subject), localize(place.removeprefix("the "))))
    for reward in quest.get("rewards", []):
        item = reward.get("item_en", reward.get("display_en", ""))
        phrases.extend((item, localize(item)))
    return " ".join(dict.fromkeys(phrases))


def directory_page(wiki, page, title, groups):
    page.body = wiki.directory(title, groups)


def add_quests(wiki, npcs, history):
    overview = wiki.pages["quests"]
    archive = wiki.add("quests/archive", "시즌과 과거 퀘스트", "quests",
                       subtitle="비즈마스 및 과거 이벤트의 퀘스트 기록", archive=True)
    by_edition = defaultdict(list)
    archive_slugs = Counter()
    for record in history:
        edition = record.get("edition_en", record["event_group_en"])
        year = re.search(r"20\d{2}", edition + " " + record["event_group_en"])
        group = year[0] if year else record["event_group_en"]
        title = record["name_en"]
        npc = archive_name(npcs, record["npc"])
        base = f'quests/archive/{record["npc"]}/{slug(group) or "event"}/{slug(title) or "quest"}'
        archive_slugs[base] += 1
        route = f"{base}-{archive_slugs[base]}" if archive_slugs[base] > 1 else base
        page = wiki.add(route, title, "quests",
                        subtitle=f"{npc} · {edition}", archive=True, keywords=keyword_data(record))
        page.body = section("목표", objectives(wiki, page, record["objectives"])) + section("보상", rewards(wiki, page, record["rewards"]))
        by_edition[group].append(wiki.row(archive, page.route, npc, f"{npc} {page.keywords}"))
    directory_page(wiki, archive, "시즌 기록", sorted(by_edition.items(), reverse=True))
    npc_rows = []
    for npc_id, data in npcs.items():
        page = wiki.pages[f"quests/{npc_id}"]
        quests = data["quests"]
        npc_rows.append(wiki.row(overview, page.route, f"{len(quests)}개"))
        grouped = defaultdict(list)
        types = {"main": "일반 퀘스트", "repeatable": "반복 퀘스트", "drive": "드라이브 퀘스트"}
        main = [quest for quest in quests if quest["type"] == "main"]
        for quest in quests:
            route = "quests/" + quest["id"]
            seq = quest.get("sequence")
            detail = wiki.add(route, quest["name_en"], "quests",
                              aliases=SEARCH_ALIASES.get(quest["name_en"], ()),
                              subtitle=f'{data["name_ko"]} · {f"{seq}번째 일반 퀘스트" if seq else types[quest["type"]]}',
                              keywords=f'{data["name_ko"]} {NPC_EN[npc_id]} {keyword_data(quest)}')
            note = bullets(h(text) for text in quest.get("notes_ko", []))
            if "min_bees" in quest and quest["min_bees"]:
                note += facts([("최소 벌 수", h(quest["min_bees"]))])
            loot = rewards(wiki, detail, quest.get("rewards", []))
            if not loot and quest["type"] == "repeatable":
                loot = "<p>보상은 NPC의 반복 퀘스트 공통 보상표를 따른다.</p>" + pills([wiki.link(detail, page.route, f'{page.title} 보상표')])
            sequence = ""
            if seq:
                adjacent = []
                if seq > 1:
                    adjacent.append(("quests/" + main[seq - 2]["id"], "이전 퀘스트"))
                if seq < len(main):
                    adjacent.append(("quests/" + main[seq]["id"], "다음 퀘스트"))
                # These links use the file path so they can be written before the next quest is registered.
                sequence = '<nav class="sequence" aria-label="퀘스트 순서">' + "".join(
                    f'<a href="{h(detail.relative(path + "/index.html"))}"><small>{label}</small>{h(main[seq - 2 if label == "이전 퀘스트" else seq]["name_en"])}</a>'
                    for path, label in adjacent) + "</nav>" if adjacent else ""
            detail.body = section("수락 조건", note) + section("목표", objectives(wiki, detail, quest["objectives"])) + section("보상", loot) + section("관련 문서", wiki.refs(detail, quest.get("related_sources", []))) + sequence
            grouped[types[quest["type"]]].append(wiki.row(page, route, f"{seq}번째" if seq else "", detail.keywords))
        location = NPC_LOCATIONS.get(npc_id, localize(data.get("location_en", [])))
        access = localize(data.get("access_en", []))
        count = re.fullmatch(r"(\d+)\+? bees?", access, re.I)
        if count:
            access = f"벌 {count[1]}마리 이상"
        details = facts([("위치", h(location)), ("입장 조건", h("없음" if access == "None" else access))])
        repeatable = []
        for key, value in data.get("repeatable_rewards", {}).items():
            label = REPEAT_TABLES.get(key, "반복 보상표")
            if isinstance(value, dict):
                reward_table = table(value["columns"], ([value_html(x) for x in row] for row in value["rows"]), label)
            elif isinstance(value, list):
                reward_table = table(["누적 완료", "보상"], ([h(number(row["completed"])), rewards(wiki, page, row["rewards"])] for row in value), label)
            else:
                continue
            repeatable.append(f'<details class="disclosure"><summary>{h(label)}</summary>{reward_table}</details>')
        onett_note = "NPC 오넷이 멘 가방의 꽃가루 수치 32318은 게임의 출시일인 2018년 3월 23일을 가리킨다." if npc_id == "onett" else ""
        page.body = (details + wiki.directory("퀘스트 목록", grouped.items()) + section("반복·누적 보상", "".join(repeatable))
                     + section("여담", f'<p>{h(onett_note)}</p>' if onett_note else ""))
    overview.body = wiki.directory("퀘스트 NPC", [("", npc_rows)]) + section("시즌 기록", pills([wiki.link(overview, archive.route, f"시즌·과거 퀘스트 {len(history)}개")]))


def token_image(token, decorative=False):
    alt = "" if decorative else token["name_ko"] + " 토큰"
    url = attr_url(token["image_url"])
    image = f'<img src="{url}" alt="{h(alt)}" loading="lazy" decoding="async">'
    if "clip" in token:
        columns, rows, x, y = token["clip"]
        style = f'--sprite-width:{columns * 100}%;--sprite-height:{rows * 100}%;--sprite-x:{-x * 100}%;--sprite-y:{-y * 100}%'
        return f'<span class="token-picture token-picture--sprite" style="{style}">{image}</span>'
    return f'<span class="token-picture">{image}</span>'


def bee_visual(profile, name, size, gifted=False, decorative=False):
    variant = "gifted_image" if gifted else "normal_image"
    alt = "" if decorative else ("영재 " if gifted else "") + name + " 모습"
    return (f'<img class="bee-render" src="{attr_url(profile[variant])}" alt="{h(alt)}" '
            f'width="{size}" height="{size}" loading="lazy" decoding="async">')


def add_bees(wiki, directory, details):
    overview = wiki.pages["bees"]
    ability_index = wiki.add("bees/abilities", "능력 토큰 도감", "bees", english="Ability Tokens",
                             aliases=("Focus", "Melody", "Baby Love", "토큰 효과", "능력 토큰"))
    tokens = details["tokens"]
    ability_groups = defaultdict(list)
    for ident, token in tokens.items():
        page = wiki.add(f"bees/abilities/{ident}", token["name_ko"], "bees", english=token["name_en"],
                        subtitle=token["group"], keywords=token["effect_ko"])
        ability_groups[token["group"]].append(wiki.row(ability_index, page.route, "", visual=token_image(token, decorative=True), anchor=ident))
    grouped = defaultdict(list)
    providers = defaultdict(list)
    for record in directory["bees"]:
        page = wiki.pages[f'bees/{record["id"]}']
        profile = details["profiles"][record["id"]]
        rarity = RARITY.get(record["rarity"], record["rarity"])
        color = COLOR.get(record["color"], record["color"])
        thumbnail = bee_visual(profile, page.title, 40, decorative=True)
        grouped[rarity].append(wiki.row(overview, page.route, color, f'{rarity} {color} {page.keywords}', visual=thumbnail))
        gallery = "".join(f'<figure>{bee_visual(profile, page.title, 150, gifted=gifted)}<figcaption>{label}</figcaption></figure>'
                          for gifted, label in [(False, "일반"), (True, "영재")])
        description = (f'<div class="bee-profile"><div class="bee-gallery">{gallery}</div><div>'
                       + item_heading(page)
                       + f'<p class="status">{h(rarity)} · {h(color)}</p>'
                       + '<div class="bee-description-heading"><h3>게임 내 설명 <small>(한국어 번역)</small></h3>'
                       + f'<a href="{attr_url(profile["source_url"])}" aria-label="{h(page.title)} 게임 내 영문 설명 보기">영문 설명 보기</a></div>'
                       + f'<p class="editorial-text">{h(profile["description_ko"])}</p></div></div>')
        stat_labels = {"energy": "에너지", "speed": "이동 속도", "attack": "기본 공격력", "gather_amount": "채집량",
                       "gather_time": "채집 간격", "convert_amount": "변환량", "convert_time": "변환 간격", "other": "기타"}
        stats = facts([(stat_labels.get(key, key), h(number(value))) for key, value in record["stats"].items() if value not in ("-", "—")])
        bonus = facts([("영재 벌집 보너스", h(localize(record.get("gifted_bonus", []))))])
        passive = "".join(f'<h3>{h(name)}</h3><p class="editorial-text">{h(details["passives"][name])}</p>'
                          for name in record.get("passives", []))
        cards = []
        for entry in profile["tokens"]:
            ident = entry["id"]
            token = tokens[ident]
            route = f"bees/abilities/{ident}"
            condition = entry.get("condition", "")
            label = f'<small class="token-condition">{h(condition)}</small>' if condition else ""
            providers[ident].append((page.route, condition))
            cards.append(f'<li class="bee-token"><a class="token-art-link" href="{h(page.relative(wiki.pages[route].path))}" aria-label="{h(token["name_ko"])} 상세">'
                         f'{token_image(token, decorative=True)}</a><div><h3>{wiki.link(page, route, english=True)}</h3>'
                         f'{label}<p>{h(token["effect_ko"])}</p></div></li>')
        ability_cards = '<ul class="bee-token-list">' + "".join(cards) + "</ul>"
        if not record.get("ability_tokens"):
            ability_cards = '<p class="status">일반 상태에서는 고유 능력 토큰을 생성하지 않는다.</p>' + ability_cards
        if record["id"] in EVENT_BEE_ACCESS:
            methods = EVENT_BEE_ACCESS[record["id"]]
        elif record["id"] == "basic-bee":
            methods = ("기본 알 또는 스타 알", "일반 로얄젤리와 스타 젤리의 결과에는 포함되지 않는다.")
        else:
            methods = ("알 부화 또는 젤리로 변환", f"{rarity} 등급이 나오는 알·젤리에서 확률적으로 등장한다.")
        treat = wiki.term(page, record["favorite_treat_en"]) if record.get("favorite_treat_en") else "없음"
        access = facts([("획득 경로", h(methods[0])), ("가격·조건", h(methods[1])), ("선호 먹이", treat)])
        fields = facts([("좋아하는 밭", h(localize(record.get("likes", [])))), ("싫어하는 밭", h(localize(record.get("dislikes", []))))])
        discrepancy = '<p class="notice">기본 공격력은 벌 전체 표에 8, 개별 문서에 9로 기재되어 있다. 아래 표는 벌 전체 표 기준이다.</p>' if record["id"] == "vicious-bee" else ""

        trivia = "고양이벌은 개발자 오넷의 고양이 Sam을 바탕으로 제작되었다. 고양이벌을 다른 벌로 교체해도 기존 Tabby Love 중첩은 유지된다." if record["id"] == "tabby-bee" else ""
        page.keywords += " " + profile["description_ko"] + " " + " ".join(tokens[entry["id"]]["name_ko"] for entry in profile["tokens"])
        page.body = (description + discrepancy + section("능력 토큰", ability_cards) + section("기본 능력치", stats + bonus)
                     + section("패시브", passive) + section("획득과 먹이", access) + section("선호 밭", fields)
                     + section("여담", f'<p>{h(trivia)}</p>' if trivia else ""))
    directory_page(wiki, overview, "벌 목록", grouped.items())
    overview.body = pills([wiki.link(overview, ability_index.route)]) + overview.body
    directory_page(wiki, ability_index, "능력 토큰 목록", ability_groups.items())
    gear_links = {"snowglobe-shake": "snowglobe", "festive-mark": "festive-wreath",
                  "reindeer-fetch": "reindeer-antlers"}
    for ident, token in tokens.items():
        page = wiki.pages[f"bees/abilities/{ident}"]
        timing = facts([("생성 상황", h(token.get("trigger_ko", ""))),
                        ("기본 사용 쿨타임", f'{number(token["use_cooldown_seconds"])}초' if token.get("use_cooldown_seconds") else ""),
                        ("토큰을 주울 수 있는 시간", f'{number(token["lifespan_seconds"])}초' if token.get("lifespan_seconds") else "")])
        picture = '<div class="token-detail-photo">' + token_image(token) + item_heading(page) + "</div>"
        note = '<p class="status">' + h(token["image_note_ko"]) + "</p>" if token.get("image_note_ko") else ""
        if ident == "inspire":
            sources = "<p>모든 영재 벌의 공통 능력이다.</p>"
        else:
            sources = pills(wiki.link(page, route, wiki.pages[route].title + (f" · {condition}" if condition else ""))
                            for route, condition in providers[ident])
        if ident in gear_links:
            sources += pills([wiki.link(page, "gear/beequips/" + gear_links[ident])])
        page.body = (picture + note + section("효과", f'<p class="editorial-text">{h(token["effect_ko"])}</p>')
                     + section("생성 및 소멸", timing) + section("사용하는 벌과 비큅", sources)
                     + pills([wiki.link(page, ability_index.route, "능력 토큰 목록")]))


def add_gear(wiki, items, bees, recipes, badges, equip_tables, npcs):
    overview = wiki.pages["gear"]
    catalog = wiki.pages["gear/beequips"]
    recipe_page = wiki.pages["gear/blender"]
    badge_page = wiki.pages["gear/badges"]
    tool_page = wiki.add("gear/tool-comparison", "채집 도구 비교표", "gear", aliases=("도구 비교", "초당 꽃가루", "장비 순서"))
    tool_data = load("tool-collection")
    tool_rows = []
    recipes_by_name = {r["item_en"]: r for r in recipes}
    reward_quests = defaultdict(list)
    for npc in npcs.values():
        for quest in npc["quests"]:
            for reward in quest.get("rewards", []):
                if reward.get("item_en"):
                    reward_quests[name_key(singular(reward["item_en"]))].append((npc["name_ko"], quest["id"], reward))
    item_notes = {
        "sticker-book": ("스티커를 보관하는 인터페이스다. 스티커를 벌집에 붙이거나 스택에 등록하고 거래하는 데 사용한다.", WIKI+"sticker/"),
        "ornaments": ("비즈마스 기간에 선물 전달 또는 이벤트 퀘스트로 얻는 장식이다. 보너스는 장식 종류에 따라 다르다.", WIKI+"bee-swarm-simulator-wiki/"),
        "festive-bean": ("밭에서 사용하면 축제 스프라우트가 생성된다.", "https://bee-swarm-simulator.fandom.com/wiki/Festive_Bean"),
        "neonberry": ("벌에게 먹이면 유대감이 500 증가하고 11분 동안 방사능 상태에 들어간다.", "https://bee-swarm-simulator.fandom.com/wiki/Neonberry"),
        "black-balloon": ("밭에서 꽃가루를 저장하여 벌집 풍선으로 보내는 소모품이다. 밭에 머무르는 시간은 5분이다.", "https://bee-swarm-simulator.fandom.com/wiki/Black_Balloon"),
        "gifted-silver-egg": ("영재 희귀·에픽·전설·신화 벌 중 한 마리가 부화한다.", WIKI+"items/"),
        "gifted-gold-egg": ("영재 에픽·전설·신화 벌 중 한 마리가 부화한다.", WIKI+"items/"),
        "star-egg": ("현재 벌집에 없는 비이벤트 영재 벌이 부화한다. 모든 비이벤트 영재 벌이 벌집에 있으면 해당 종류 중 무작위로 부화한다.", WIKI+"gifted-bee/"),
    }
    groups = defaultdict(list)
    for record in items:
        page = wiki.pages[f'gear/items/{record["id"]}']
        category = GEAR.get(record["category_en"], record["category_en"])
        groups[category].append(wiki.row(overview, page.route, "", page.keywords))
        stats = bullets(h(x) for x in record.get("stats", []))
        if record["category_en"] == "Tools":
            collection = tool_data["collection"].get(record["id"])
            mechanic = tool_data["mechanics"].get(record["id"], "")
            stats = facts([("초당 꽃가루", h(collection) if collection else ""), ("고유 동작", h(mechanic))]) + stats
            tool_rows.append([wiki.link(tool_page, page.route, english=True), h(collection or "조건에 따라 달라짐"),
                              rewards(wiki, tool_page, record.get("cost", [])), h(localize(record.get("shop_en", [])))])
        cost = rewards(wiki, page, record.get("cost", []))
        shops = [shop for shop in record.get("shop_en", []) if shop and shop != "None"]
        if shops:
            cost += facts([("획득처", h(localize(shops)))])
        recipe = recipes_by_name.get(record["name_en"])
        recipe_html = rewards(wiki, page, recipe["ingredients"]) if recipe else ""
        note, _ = item_notes.get(record["id"], ("", ""))
        sources = reward_quests.get(name_key(record["name_en"]), [])
        reward_links = '<details class="disclosure"><summary>목록 펼치기</summary>' + bullets(
            f'{wiki.link(page, "quests/" + quest)} <small>{h(npc)} · {h(number(reward["quantity"])) if "quantity" in reward else "수량 미확인"}</small>'
            for npc, quest, reward in sources) + "</details>" if sources else ""
        page.body = (item_heading(page) + section("사용법", f'<p>{h(note)}</p>' if note else "") + section("효과", stats)
                     + section("가격과 획득처", cost) + section("블렌더 재료", recipe_html)
                     + section(f"상시 퀘스트 보상 {len(sources)}건", reward_links))
    overview.body = pills(wiki.link(overview, route) for route in (tool_page.route, catalog.route, recipe_page.route, badge_page.route)) + wiki.directory("장비와 재료 목록", groups.items())
    tool_page.body = section("채집 도구별 성능과 비용",
        '<p class="editorial-text">초당 수치는 자료의 기준 채집 조건이다. 꽃의 색, 강화 동작, 꽃 상태, 플레이어 버프에 따라 실전 수치는 달라진다.</p>'
        + table(("도구", "초당 꽃가루", "구매 비용", "판매처"), tool_rows, "채집 도구 비교표"))
    equip_groups = defaultdict(list)
    for record in bees:
        page = wiki.pages[f'gear/beequips/{record["id"]}']
        group = GEAR.get(record["category_en"], record["category_en"])
        equip_groups[group].append(wiki.row(catalog, page.route, f'Lv. {record["min_bee_level"]}' if record.get("min_bee_level") else ""))
        raw_limit = record.get("equip_limit", "")
        restrictions = facts([("최소 벌 레벨", h(record["min_bee_level"]) if "min_bee_level" in record else ""),
                              ("장착 제한", h({"one": "1개", "two": "2개", "three": "3개", "four": "4개"}.get(raw_limit, raw_limit))),
                              ("색 조건", h(COLOR.get(record.get("color_requirement", "").title(), record.get("color_requirement","")))),
                              ("장착 가능 대상", h(record.get("equip_requirement_en", "")))])
        stats_table = table(("범위", "옵션", "가능한 수치"),
                            ([h({"Bee stats": "장착한 벌", "Hive Bonus": "벌집 전체", "Ability": "능력"}.get(stat["scope_en"], stat["scope_en"])),
                              h(stat["stat_en"]), h(stat["range_en"])] for stat in record.get("possible_stats", [])), "비큅 옵션")
        page.body = item_heading(page) + section("장착 조건", restrictions + wiki.refs(page, record.get("allowed_bee_links", []))) + section("옵션 범위", stats_table)
    catalog.body = wiki.directory("비큅 목록", equip_groups.items()) + "".join(fact_table(record) for record in equip_tables)
    recipe_page.body = table(("결과물", "재료"),
        ([wiki.term(recipe_page, r["item_en"]), rewards(wiki, recipe_page, r["ingredients"])] for r in recipes), "블렌더 레시피")
    groups = defaultdict(list)
    for data in badges:
        title = data["badge_en"]
        page = wiki.add(f'gear/badges/{slug(title)}', f"{localize(title)} 뱃지", "gear", english=f"{title} Badges",
                        keywords=" ".join(localize(r["requirements"]) for r in data["tiers"]))
        levels = table(("등급", "조건", "보상"),
            ([h(t["rank_en"]), h(localize(t["requirements"])), rewards(wiki, page, t["rewards"], multiplier=True)] for t in data["tiers"]), "등급별 조건과 보상")
        page.body = levels
        groups[""].append(wiki.row(badge_page, page.route))
    directory_page(wiki, badge_page, "종류별 뱃지", groups.items())


def related_quests(npcs, predicate):
    return [(npc["name_ko"], quest) for npc in npcs.values() for quest in npc["quests"]
            if any(predicate(obj) for obj in quest["objectives"])]


def add_fields(wiki, data, catalog_data, nectars, npcs):
    overview = wiki.pages["fields"]
    blooms = next((r["rows"] for r in data["bloom_tables"] if r["heading_en"] == "Petals"), [])
    groups = defaultdict(list)
    for record in data["fields"]:
        page = wiki.pages[f'fields/{record["id"]}']
        extra = catalog_data["fields"][record["id"]]
        zone = record.get("zone_bees")
        area = "시작 구역" if zone == 0 else f"벌 {zone}마리 구역" if zone and record["id"] != "ant-field" else "챌린지·허브"
        color = {**COLOR, "Assorted":"혼합"}.get(extra.get("color_en"), "")
        groups[area].append(wiki.row(overview, page.route, color))
        pattern = re.compile(rf'\b{re.escape(record["name_en"])}\b', re.I)
        quests = related_quests(npcs, lambda obj: pattern.search(obj.get("target_en", obj.get("display_en", ""))))
        page.body = field_section(wiki, page, record, extra, data["mobs"], nectars, blooms, quests)
    overview.body = pills(wiki.link(overview, path) for path in
        ("fields/bloom", "fields/sprouts", "planters/nectar")) + wiki.directory("밭 목록", groups.items())
    bloom = wiki.pages["fields/bloom"]
    bloom.body = "".join(fact_table(record) for record in reversed(data["bloom_tables"]))
    sprouts = wiki.pages["fields/sprouts"]
    sprouts.body = "".join(fact_table(record) for record in data["challenge_and_sprout_tables"] if record["heading_en"] == "Drops Table")


def formatted_points(points):
    if points["kind"] == "fixed":
        return f'{number(points["value"])}점'
    if points["kind"] == "none":
        return "0점"
    if points["kind"] == "not_applicable":
        return "해당 없음"
    if "label_ko" in points:
        return points["label_ko"]
    return "자료 미확인"


def add_mobs(wiki, data, catalog_data, npcs):
    catalog = wiki.pages["mobs"]
    boss_data = {slug(record["name_en"]): record for record in data["bosses"]}
    groups = defaultdict(list)
    comparison = []
    table_keys = {"Battle Points":"전투 점수", "Spawn":"출현 수", "Quantity":"출현 수", "Kills":"처치 횟수", "Levels":"레벨"}
    headings = {"Locations":"장소별 출현", "Levels":"레벨과 처치 횟수", "Health per Level":"레벨별 체력", "Health by Level":"레벨별 체력"}
    loot_headers = {
        "Guaranteed Drops List":"확정 드롭", "Guaranteed":"확정 드롭",
        "Possible Drops List":"확률 드롭", "Possible":"확률 드롭", "First Defeat":"첫 처치",
        "Guaranteed (First Defeat)":"첫 처치 확정 보상", "Guaranteed (Subsequent)":"이후 처치 확정 보상",
    }
    for record in data["mobs"]:
        code = slug(record["name_en"])
        extra = catalog_data["mobs"][code]
        page = wiki.pages[f"mobs/{code}"]
        points = formatted_points(extra["battle_points"])
        row_note = points if extra["battle_points"]["kind"] == "fixed" else ""
        groups[page.subtitle].append(wiki.row(catalog, page.route, row_note))
        if extra["battle_points"]["kind"] in ("fixed","conflicting","conditional"):
            value = extra["battle_points"].get("value", 0)
            comparison.append((value, [wiki.link(catalog, page.route), h(points), h(display_english_stat(extra.get("respawn_en")))]))
        locations = wiki.refs(page, extra["location_refs"])
        if not locations:
            locations = " · ".join(wiki.term(page, x) for x in record.get("locations_en", []))
        if code == "stick-bug":
            locations = wiki.link(page, "mobs/stick-bug-challenge", "대벌레 챌린지")
        combat = extra["stats"]
        respawn = display_english_stat(extra.get("respawn_en"))
        time_heading = "무료 시작 주기" if code == "stick-bug" else "출현·재등장"
        details = facts([("분류", h(page.subtitle)), ("전투 점수", f"<strong>{h(points)}</strong>"),
                         ("레벨", h(display_english_stat(combat.get("Level") or record.get("level_en", "")))),
                         ("체력", h(display_english_stat(combat.get("Health")))), ("공격 피해", h(display_english_stat(combat.get("Damage")))),
                         ("기본 꿀 표기", h(display_english_stat(combat.get("Honey")))), ("유대감", h(display_english_stat(combat.get("Bond")))),
                         (time_heading, h(respawn)), ("출현 위치", locations)])
        overview = '<div class="encounter-summary">' + image_record(page, extra["image"], "mob") + details + "</div>"
        boss = boss_data.get(code, {})
        drops = ""
        if boss.get("drops"):
            drops = "".join(f'<h3>{h(loot_headers.get(row["condition_en"].title(), row["condition_en"]))}</h3>{rewards(wiki, page, row["items"])}' for row in boss["drops"])
        elif extra["drops"]:
            drops = "".join(f'<h3>{h(loot_headers.get(row["group_en"].title(), row["group_en"]))}</h3>{bullets(wiki.term(page, x) for x in row["items_en"] if "battle point" not in x.lower())}' for row in extra["drops"])
        seen = set()
        progression = []
        for entry in extra["tables"] + boss.get("progression", []):
            label = entry["heading_en"]
            if label in seen:
                continue
            seen.add(label)
            title = headings.get(label, label)
            progression.append(section(title, table([table_keys.get(col, HEADERS.get(col, col)) for col in entry["columns_en"]],
                                                     ([value_html(value) for value in row] for row in entry["rows"]), title)))
        milestones = table(("누적 처치", "확정 보상"), ([h(number(m["captures"])), rewards(wiki, page, m["rewards"])] for m in boss.get("milestones", [])), "코만도 칙 처치 보상")
        pattern = re.compile(rf'\b{re.escape(record["name_en"])}(?:s|es)?\b', re.I)
        quests = related_quests(npcs, lambda obj: obj.get("action") == "defeat" and pattern.search(obj.get("target_en", "")))
        quest_links = '<details class="disclosure"><summary>목록 펼치기</summary>' + bullets(
            f'{wiki.link(page, "quests/" + quest["id"])} <small>{h(npc)}</small>' for npc, quest in quests) + "</details>" if quests else ""
        note = f'<p class="notice">{h(extra["notes_ko"])}</p>' if extra.get("notes_ko") else ""
        page.body = (overview + note + section("출현 조건", f'<p>{h(extra["spawn_ko"])}</p>' if extra["spawn_ko"] else "")
                     + section("드롭과 보상", drops) + section("처치 횟수별 보상", milestones) + "".join(progression)
                     + section(f"관련 상시 퀘스트 {len(quests)}개", quest_links))
        wiki.redirects[f"fields/mobs/{code}"] = page.route
    catalog.body = (pills([wiki.link(catalog, "mobs/stick-bug-challenge"), wiki.link(catalog, "gear/badges/battle")])
                    + wiki.directory("몹과 보스 목록", groups.items())
                    + section("전투 점수 비교", table(("몹","처치당 전투 점수","출현·재등장"),
                              (row for _, row in sorted(comparison, key=lambda entry: -entry[0])), "전투 점수 비교")))
    challenges = wiki.pages["mobs/stick-bug-challenge"]
    wiki.redirects["fields/mobs"] = "mobs"
    wiki.redirects["fields/stick-bug"] = challenges.route
    challenges.body = "".join(fact_table(record) for record in sorted(
        (row for row in data["challenge_and_sprout_tables"] if "stick-bug-challenge" in row["source_url"]),
        key=lambda row: row["heading_en"] != "Amulets"))


def add_planters(wiki, data):
    overview = wiki.pages["planters"]
    nectars_page = wiki.pages["planters/nectar"]
    drops_page = wiki.pages["planters/drops"]
    drops = data["documented_guaranteed_drops"]

    def drop_row(page, drop):
        notes = []
        if drop.get("consecutive_harvests"):
            notes.append(f'{drop["consecutive_harvests"]}회 연속 수확')
        if drop.get("full_growth_stated"):
            notes.append("완전히 자란 뒤 수확")
        return [wiki.link(page, f'planters/{drop["planter"]}'), wiki.link(page, f'fields/{drop["field"]}'),
                wiki.term(page, drop["item_en"]) + " " + h(drop["minimum_quantity"]) + "개",
                h(" · ".join(notes)), h(drop.get("cooldown_ko", "자료 없음"))]

    def render_drops(page, entries):
        return table(("화분", "밭", "최소 보상", "수확 조건", "쿨타임"),
                     (drop_row(page, entry) for entry in entries), "확정 드롭")

    planter_rows = []
    for data_item in data["planters"]:
        page = wiki.pages[f'planters/{data_item["id"]}']
        hours = data_item.get("base_growth_hours")
        planter_rows.append(wiki.row(overview, page.route, f"약 {hours}시간" if hours else ""))
        growth = facts([("기본 성장 시간", f"약 {h(hours)}시간" if hours else ""),
                        ("저장 꽃가루", f'약 {h(number(data_item["pollen_storage_approx"]))}' if data_item.get("pollen_storage_approx") else ""),
                        ("판매처", h(localize(data_item.get("shop_en", []))))])
        bonuses = []
        for nectar in data["nectar"]:
            for boost in nectar["planter_bonuses"]:
                if data_item["name_en"].casefold() in boost.casefold():
                    link = wiki.link(page, f'planters/nectar/{slug(nectar["type_en"])}')
                    bonuses.append(link + " · " + h(boost.split(" from ", 1)[0]))
        known_drops = [d for d in drops if d["planter"] == data_item["id"]]
        page.body = item_heading(page) + growth + section("구매 재료", rewards(wiki, page, data_item.get("cost", []))) + section("넥타르 보너스", bullets(bonuses)) + section("확정 드롭", render_drops(page, known_drops))
    overview.body = pills(wiki.link(overview, r) for r in (nectars_page.route, drops_page.route)) + wiki.directory("화분 목록", [("", planter_rows)])
    nectar_rows = []
    for nectar in data["nectar"]:
        page = wiki.pages[f'planters/nectar/{slug(nectar["type_en"])}']
        nectar_rows.append(wiki.row(nectars_page, page.route, f'밭 {len(nectar["fields"])}곳'))
        fields = pills(wiki.term(page, field) for field in nectar["fields"])
        planter_bonus = []
        for boost in nectar["planter_bonuses"]:
            amount, sep, planter = boost.partition(" from ")
            planter_bonus.append(h(amount) + (" · " + wiki.term(page, planter) if sep else ""))
        page.body = section("효과", bullets(h(v) for v in nectar["buffs"])) + section("얻을 수 있는 밭", fields) + section("화분 보너스", bullets(planter_bonus))
    directory_page(wiki, nectars_page, "넥타르 목록", [("", nectar_rows)])
    drops_page.body = render_drops(drops_page, drops)


def add_guides(wiki, activities):
    overview = wiki.pages["guides"]
    groups = defaultdict(list)
    articles = load("guides")["articles"]
    for article in articles:
        route = "guides/" + article["id"]
        keywords = " ".join(" ".join((part["title"], part.get("body", ""), *part.get("steps", []),
                                      *(cell for row in part.get("table", []) for cell in row))) for part in article["sections"])
        wiki.add(route, article["title"], "guides", subtitle=article["summary"],
                 aliases=tuple(article["aliases"]), keywords=keywords)
    printer = add_sticker_printer(wiki)
    for article in articles:
        page = wiki.pages["guides/" + article["id"]]
        groups[article["group"]].append(wiki.row(overview, page.route, page.subtitle))
        parts = []
        for part in article["sections"]:
            prose = f'<p class="editorial-text">{h(part["body"])}</p>' if part.get("body") else ""
            if part.get("steps"):
                prose += '<ol class="guide-steps">' + "".join(f'<li>{h(step)}</li>' for step in part["steps"]) + "</ol>"
            grid = part.get("table", [])
            if grid:
                prose += table(grid[0], ([h(cell) for cell in row] for row in grid[1:]), part["title"])
            parts.append(section(part["title"], prose))
        page.body = f'<header class="article-heading"><h2>{h(page.title)}</h2></header>' + "".join(parts)
        if article.get("actions"):
            page.body += section("관련 도구", pills(
                f'<a href="{attr_url(url)}">{h(label)}</a>' for label, url in article["actions"]))
        page.body += section("관련 문서", pills(wiki.link(page, route) for route in article["links"]))
        for number in article["legacy"]:
            wiki.redirects[f"guides/tip-{number:02}"] = page.route
    groups["전투와 수집"].append(wiki.row(overview, printer.route, printer.subtitle))
    wiki.redirects["guides/tip-22"] = "gear/beequips"
    wiki.redirects["guides/tip-28"] = "guides/memory-match"
    beequips = wiki.pages["gear/beequips"]
    beequips.body = pills([wiki.link(beequips, "guides/beequip-wax"), wiki.link(beequips, "guides/trading")]) + beequips.body
    calculator = wiki.pages["tools/bee-level"]
    calculator.body += section("관련 공략", pills([wiki.link(calculator, "guides/bee-leveling")]))
    memory = wiki.pages["guides/memory-match"]
    memory.body = table(("종류", "위치", "비용", "쿨타임", "보드"), (
        [h(row[key]) for key in ("name_en", "location", "cost", "cooldown", "size")]
        for row in activities["memory_match"]), "메모리 매치")
    wind = wiki.pages["guides/wind-shrine"]
    wind.body = "".join(fact_table(row) for row in activities["wind_shrine_tables"])
    systems = wiki.pages["guides/systems"]
    featured = [("promo-codes", "코드 목록과 입력 방법"), ("progression", "35마리와 첫 정령 꽃잎까지"),
                ("mixed-hive", "신화 벌을 모으기 전의 벌집 구성"),
                ("hive-transition", "슈프림 아뮬렛을 얻은 뒤"), ("farming-diagnostics", "꽃가루·가방·변환 중 병목 찾기"),
                ("planter-rotation", "넥타르 유지와 퍼프슈룸 사냥"), ("robo-bear", "로보곰 챌린지 준비")]
    choices = "".join(wiki.row(overview, "guides/" + route, note) for route, note in featured)
    overview.body = section("진행 단계와 목표", '<ul class="entry-list">' + choices + "</ul>")
    overview.body += wiki.directory("전체 공략", groups.items()) + section("게임 시스템과 활동", pills(
        wiki.link(overview, route) for route in (systems.route, memory.route, wind.route)))


def add_sticker_printer(wiki):
    data = load("sticker-printer")
    overview = wiki.add("guides/sticker-printer", "스티커 프린터 보상표", "guides",
                        english="Sticker Printer", aliases=("알 스티커", "스티커 확률"),
                        subtitle="일반 알과 영재 알 10종의 스티커·스킨 확률")
    rows = []
    for egg in data["eggs"]:
        item = wiki.pages[f'gear/items/{egg["id"]}']
        page = wiki.add(f'{overview.route}/{egg["id"]}', f"{item.title} 스티커 보상", "guides",
                        english=f'{egg["name_en"]} Sticker Printer',
                        aliases=tuple(f"{name} 스티커" for name in egg["aliases"]),
                        keywords=" ".join(name for row in egg["odds"] for name in row["rewards"]))
        probabilities = table(("스티커·스킨", "항목당 확률"), (
            [h(", ".join(row["rewards"])), h(row["percent"] + "%")] for row in egg["odds"]
        ), page.title)
        summary = "알 한 개를 넣으면 표의 결과물 중 하나가 나온다. 한 줄에 나온 각 항목에 표시된 확률이 따로 적용된다."
        if egg.get("note_ko"):
            summary += " " + egg["note_ko"]
        page.body = section(page.title, f'<p class="prose">{h(summary)}</p>' + probabilities)
        page.body += section("관련 문서", pills([wiki.link(page, overview.route), wiki.link(page, item.route)]))
        item.body += section("스티커 프린터", pills([wiki.link(item, page.route)]))
        rows.append(wiki.row(overview, page.route, f'{sum(len(row["rewards"]) for row in egg["odds"])}개 보상'))
    overview.body = section("알별 스티커 프린터 보상표", '<p class="prose">마운틴탑 근처에서 알 한 개를 써서 스티커나 스킨을 뽑는다. 같은 알이라도 영재 여부에 따라 보상표가 다르다.</p>')
    overview.body += wiki.directory("알별 목록", [("", rows)])
    overview.body += f'<p class="status">확률 참고 <a href="{attr_url(data["source"])}">Bee Swarm Simulator Wiki</a></p>'
    return overview


def add_play_notes(wiki):
    for route, notes in load("play-notes").items():
        try:
            page = wiki.pages[route]
        except KeyError as exc:
            raise ValueError(f"Unknown play notes page: {route}") from exc
        parts = []
        for note in notes:
            prose = f'<p class="prose">{h(note["body"])}</p>'
            links = pills(wiki.link(page, target) for target in note.get("links", []))
            parts.append(section(note["title"], prose + links))
            page.keywords += " " + note["title"] + " " + note["body"]
        page.body += "".join(parts)


def add_beginner_reference(wiki):
    collections = load("beginner-reference")["collections"]
    for collection in collections:
        route = f'guides/{collection["id"]}'
        wiki.add(route, collection["title"], "guides", subtitle=collection["summary"], aliases=tuple(collection["aliases"]))
        for group in collection["groups"]:
            for entry in group["entries"]:
                wiki.add(f'{route}/{entry["id"]}', entry["title"], "guides",
                         aliases=tuple(entry["aliases"]), keywords=" ".join(entry["body"]))

    guides = wiki.pages["guides"]
    references = []
    for collection in collections:
        overview = wiki.pages[f'guides/{collection["id"]}']
        groups = []
        for group in collection["groups"]:
            rows = []
            for entry in group["entries"]:
                page = wiki.pages[f'{overview.route}/{entry["id"]}']
                prose = "".join(f'<p class="editorial-text">{h(paragraph)}</p>' for paragraph in entry["body"])
                page.body = section(page.title, prose)
                page.body += section("관련 문서", pills(wiki.link(page, route) for route in [overview.route, *entry["links"]]))
                rows.append(wiki.row(overview, page.route))
            groups.append((group["title"], rows))
        overview.body = wiki.directory(overview.title, groups)
        references.append(wiki.row(guides, overview.route, overview.subtitle))

    guides.body = section("처음 시작할 때", '<ul class="entry-list">' + "".join(references) + "</ul>") + guides.body


def build_system_guides(wiki):
    overview = wiki.pages["guides/systems"]
    pages = []
    for record in load("systems")["topics"]:
        page = wiki.add("guides/systems/" + record["id"], record["name_ko"], "guides",
                        subtitle=record["summary_ko"], aliases=tuple(record["aliases"]),
                        keywords=" ".join(body for _, body in record["sections"]))
        page.body = "".join(section(title, f'<p class="prose">{h(body)}</p>') for title, body in record["sections"])
        page.body += section("관련 도감과 표", pills(wiki.link(page, route) for route in record["links"]))
        pages.append(page)
    directory_page(wiki, overview, "게임 시스템", [("", [wiki.row(overview, page.route, page.subtitle) for page in pages])])


def add_tools(wiki, bees):
    page = wiki.add("tools/bee-level", "벌 레벨업 계산기", "tools", english="Bee Level Calculator",
                    aliases=("유대감 계산기", "먹이 계산기", "간식 계산기", "Bond Calculator", "선호 먹이"),
                    subtitle="벌 한 마리의 먹이 조합과 도달 레벨")
    data = load("bee-levels")
    levels = data["bond_per_level_up"]
    bee_groups = defaultdict(list)
    for bee in bees:
        favorite = slug(singular(bee.get("favorite_treat_en", "")))
        bee_groups[RARITY.get(bee["rarity"], bee["rarity"])].append(
            f'<option value="{h(bee["id"])}" data-favorite="{h(favorite)}">{h(bee["name_ko"])} · {h(bee["name_en"])}</option>')
    bee_selector = "".join(f'<optgroup label="{h(rarity)}">{"".join(options)}</optgroup>' for rarity, options in bee_groups.items())
    feed_rows = []
    for treat in data["treats"]:
        key = slug(treat["name_en"])
        name = h(treat["name_ko"])
        feed_rows.append(f'''<li class="feed-row" data-feed="{h(key)}" data-name="{name}" data-unit-bond="{treat["bond"]}">
          <label for="feed-{h(key)}">{name}<small data-feed-unit></small><small class="feed-favorite" data-favorite-label hidden>선호 먹이</small></label>
          <input id="feed-{h(key)}" name="{h(key)}" type="text" inputmode="numeric" maxlength="24" placeholder="0">
          <output data-feed-gain aria-label="{name}로 얻는 유대감">0</output>
        </li>''')
    choices = []
    for selected in (9, 10):
        choices.append("".join(f'<option value="{level}"{" selected" if level == selected else ""}>{level}레벨</option>'
                               for level in range(1, len(levels) + 2)))
    bonus_max = data["maximum_treat_bond_percent"]
    selector = "".join(f'<option value="{percent}">{percent}%</option>' for percent in range(100, bonus_max + 1))
    bonds = ",".join(map(str, levels))
    cost = number(data["maximum_treat_price_honey"])
    form = f'''<form class="level-calculator" data-level-calculator data-bond="{bonds}" data-treat-bond="{data['treat_bond']}" data-shop-price="{data['maximum_treat_price_honey']}">
      <div class="calculator-inputs">
        <label class="calculator-bee">벌 종류<select name="bee">{bee_selector}</select></label>
        <label>현재 레벨<select name="current">{choices[0]}</select></label>
        <label>목표 레벨<select name="target">{choices[1]}</select></label>
        <label>간식 유대감 배율<select name="bonus">{selector}</select></label>
        <label>현재 레벨에서 쌓은 유대감<input type="text" name="progress" inputmode="numeric" value="0" maxlength="24" aria-describedby="level-progress-note"></label>
      </div>
      <p id="level-progress-note" class="status"></p>
      <p id="level-status" class="status" role="status"></p>
      <div class="feeding-layout">
        <fieldset class="feed-list">
          <legend>먹일 간식</legend>
          <div class="feed-columns"><span>간식 · 1개 유대감</span><span>수량</span><span>획득 유대감</span></div>
          <ul>{"".join(feed_rows)}</ul>
        </fieldset>
        <div id="level-result" class="calculator-result" aria-live="polite" aria-atomic="true" hidden>
          <h3>예상 결과</h3>
          <dl class="facts">
            <div><dt>간식으로 얻는 유대감</dt><dd><output data-result="gain"></output></dd></div>
            <div><dt>예상 도달 레벨</dt><dd><output data-result="level"></output></dd></div>
            <div><dt>예상 유대감 진행도</dt><dd><output data-result="progress"></output></dd></div>
            <div><dt>다음 레벨까지</dt><dd><output data-result="next"></output></dd></div>
            <div><dt>목표 레벨까지</dt><dd><output data-result="target"></output></dd></div>
            <div><dt>목표까지 추가 일반 간식</dt><dd><output data-result="treats"></output>개</dd></div>
            <div><dt>추가 간식 구매 비용</dt><dd><output data-result="honey"></output> 꿀</dd></div>
          </dl>
        </div>
      </div>
    </form>
    <noscript><p>계산 기능에는 JavaScript가 필요하다. 레벨별 기준표는 아래에 있다.</p></noscript>
    <p class="status">선호 먹이는 기본 유대감의 두 배를 지급한다. 간식 유대감 배율에는 게임의 Bond from Treats 값을 입력한다. 영재화·돌연변이 효과는 레벨 계산에 포함되지 않는다.</p>
    <p class="status">추가 구매 비용은 목표까지 남은 유대감을 일반 간식으로 채울 경우의 금액이며, 상점 최고 단가 {cost} 꿀을 기준으로 한다.</p>'''
    table_rows = ([h(f"{level} → {level + 1}"), h(number(bond)), h(number(bond // data["treat_bond"])),
                   h(number(bond // data["treat_bond"] * data["maximum_treat_price_honey"]))]
                  for level, bond in enumerate(levels, 1))
    page.body = section("벌 레벨업 계산기", form) + section(
        "레벨별 기준표", table(("레벨 구간", "구간 유대감", "간식 · 100%", "꿀 · 상점 최고 단가"), table_rows, "레벨별 필요 유대감")
    )
    overview = wiki.pages["tools"]
    scanner = add_hive_scanner(wiki, bees)
    overview.body = section("도구", '<ul class="entry-list">' +
                            wiki.row(overview, page.route, page.subtitle) +
                            wiki.row(overview, scanner.route, scanner.subtitle) + "</ul>")


def add_hive_scanner(wiki, bees):
    page = wiki.add("tools/hive-scan", "벌집 사진 분석", "tools", english="Hive Scanner",
                    aliases=("벌집 스캔", "벌 종류 세기", "벌 마릿수", "벌집 사진 인식"),
                    subtitle="벌집 스크린샷의 벌 종류와 마릿수 집계")
    options = "".join(
        f'<option value="{h(bee["id"])}">{h(bee["name_ko"])} · {h(bee["name_en"])}</option>'
        for bee in sorted(bees, key=lambda bee: bee["name_ko"])
    )
    page.body = section("벌집 사진 분석", f'''
      <div class="hive-tool" data-hive-tool>
        <p class="prose">벌집 하나를 정면에서 크게 찍은 사진을 선택한다. 사진은 브라우저 안에서만 처리된다.</p>
        <label class="hive-upload" for="hive-file">벌집 사진 선택</label>
        <input id="hive-file" type="file" accept="image/*">
        <p class="status" data-hive-status role="status" aria-live="polite"></p>
        <div data-hive-preview hidden>
          <div class="hive-preview"><canvas data-hive-canvas aria-label="번호가 표시된 벌집 사진"></canvas></div>
          <div class="hive-actions">
            <button type="button" data-hive-crop aria-pressed="false">벌집 범위 선택</button>
            <button type="button" data-hive-add aria-pressed="false">빠진 칸 추가</button>
          </div>
        </div>
        <div class="hive-output" data-hive-output hidden>
          <div>
            <h3>벌 종류별 마릿수</h3>
            <p class="status" data-hive-total></p>
            <ul class="hive-counts" data-hive-counts></ul>
          </div>
          <div>
            <h3>벌집 칸 확인</h3>
            <p class="status">틀린 번호를 선택해 벌 종류를 바꾼다. 빈 칸은 집계에서 제외할 수 있다.</p>
            <label for="hive-cell">사진 속 번호</label>
            <select id="hive-cell" data-hive-cell></select>
            <div data-hive-edit hidden>
              <label for="hive-bee">벌 종류</label>
              <select id="hive-bee" data-hive-bee>
                <option value="">판독 불가</option><option value="-">빈 칸 · 제외</option>{options}
              </select>
              <p class="status" data-hive-hint hidden></p>
              <button type="button" data-hive-save>적용</button>
            </div>
          </div>
        </div>
        <noscript><p>사진을 분석하려면 JavaScript가 필요하다.</p></noscript>
      </div>
    ''')
    return page


def add_macro(wiki):
    overview = wiki.pages["macro"]
    data = load("macro")
    revolution = load("revolution")
    for article in data["articles"]:
        route = "macro/" + article["id"]
        page = wiki.add(route, article["title"], "macro", subtitle=article["summary"], aliases=tuple(article["aliases"]),
                        keywords="Natro AutoHotkey " + " ".join(item["body"] for item in article["sections"]))
        install_links = pills([
            '<a href="https://github.com/NatroTeam/NatroMacro/releases/latest">Natro 다운로드</a>',
            '<a href="https://discord.gg/natromacro">Natro 디스코드</a>',
        ]) if article["id"] == "install" else ""
        sections = (section(item["title"], f'<p class="prose">{h(item["body"])}</p>') for item in article["sections"])
        page.body = '<p class="status">Natro ' + h(data["version"]) + ' 기준</p>' + install_links + "".join(sections)
    for article in revolution["articles"]:
        page = wiki.add("macro/" + article["id"], article["title"], "macro", subtitle=article["summary"],
                        aliases=tuple(article["aliases"]),
                        keywords=" ".join(part["body"] for part in article["sections"]))
        links = pills(f'<a href="{attr_url(url)}">{h(label)}</a>' for label, url in article["links"])
        sections = "".join(section(part["title"], f'<p class="editorial-text">{h(part["body"])}</p>') for part in article["sections"])
        page.body = (f'<header class="article-heading"><h2>{h(page.title)}</h2>'
                     f'<p class="status">{h(article["version"])} 기준 · {h(revolution["checked"])}</p></header>'
                     + links + sections)
    compatibility = [
        (wiki.link(overview, "macro/install", "Natro Macro"), h("Windows"), h(data["version"])),
        (wiki.link(overview, "macro/revolution-desktop"), h("Windows · macOS · Linux"), h(revolution["desktop_release"]["tag"])),
        (wiki.link(overview, "macro/revolution-mobile"), h("Android 11 이상 · iOS/iPadOS 미지원"), h(revolution["mobile_release"]["tag"])),
    ]
    natro_links = "".join(wiki.row(overview, "macro/" + item["id"], item["summary"]) for item in data["articles"])
    revolution_links = "".join(wiki.row(overview, "macro/" + item["id"], item["summary"]) for item in revolution["articles"])
    overview.body = section("지원 환경", table(("매크로", "지원 기기", "확인 버전"), compatibility, "매크로 지원 환경"))
    overview.body += section("Natro", '<ul class="entry-list">' + natro_links + "</ul>")
    overview.body += section("Revolution", '<ul class="entry-list">' + revolution_links + "</ul>")


def register_entities(wiki, quests, bees, gear, fields, planters, encounters):
    for npc, data in quests.items():
        english = NPC_EN[npc]
        aliases = ("과학곰",) if npc == "science-bear" else ()
        page = wiki.add(f"quests/{npc}", data["name_ko"], "quests", english=english,
                        subtitle=f'{len(data["quests"])}개의 퀘스트', aliases=aliases)
        wiki.entity(page, data["source_url"])
    for record in bees:
        name = record["name_en"]
        text = " ".join(localize(record.get(k, [])) for k in ("gifted_bonus", "ability_tokens", "passives"))
        page = wiki.add(f'bees/{record["id"]}', record.get("name_ko", name), "bees", english=name,
                        aliases=SEARCH_ALIASES.get(name, ()) + tuple(record.get("aliases_ko", [])), keywords=text,
                        subtitle=f'{RARITY.get(record["rarity"], record["rarity"])} · {COLOR.get(record["color"], record["color"])}')
        wiki.entity(page, record["source_url"])
    for record in gear["items"]:
        name = record["name_en"]
        keywords = " ".join([*record.get("stats", []), *record.get("shop_en", []),
                             *(localize(entry.get("item_en", "")) for entry in record.get("cost", []))])
        page = wiki.add(f'gear/items/{record["id"]}', record["name_ko"], "gear", english=name,
                        aliases=SEARCH_ALIASES.get(name, ()) + record["aliases_ko"], keywords=keywords,
                        subtitle=GEAR.get(record["category_en"], record["category_en"]))
        wiki.entity(page, record["source_url"] if record["source_url"] != WIKI + "items/" else "")
    for record in gear["beequips"]:
        name = record["name_en"]
        page = wiki.add(f'gear/beequips/{record["id"]}', record["name_ko"], "gear", english=name,
                        aliases=record["aliases_ko"],
                        keywords=" ".join(r["stat_en"] for r in record.get("possible_stats", [])),
                        subtitle=GEAR.get(record["category_en"], record["category_en"]))
        wiki.entity(page, record["source_url"])
    for record in fields["fields"]:
        name = record["name_en"]
        title = record["name_ko"]
        NAMES[name] = title
        page = wiki.add(f'fields/{record["id"]}', title, "fields", english=name,
                        aliases=SEARCH_ALIASES.get(name, ()))
        wiki.entity(page, record["source_url"])
    for record in fields["mobs"]:
        name = record["name_en"]
        code = slug(name)
        data = encounters["mobs"][code]
        aliases = SEARCH_ALIASES.get(name, ())
        title = data.get("name_ko") or localize(name)
        category = MOB_GROUPS.get(record["category_en"], record["category_en"])
        if data["seasonal"]:
            category = "시즌·이벤트"
        elif data["battle_points"]["kind"] == "not_applicable":
            category = "비전투·보조 생물"
        page = wiki.add(f"mobs/{code}", title, "mobs", english=name, subtitle=category,
                        aliases=aliases, keywords=f'{localize(record.get("locations_en", []))} {data["spawn_ko"]} 전투 점수 {formatted_points(data["battle_points"])}')
        wiki.entity(page, data["source_url"])
    for record in planters["planters"]:
        name = record["name_en"]
        page = wiki.add(f'planters/{record["id"]}', record["name_ko"], "planters", english=name,
                        aliases=SEARCH_ALIASES.get(name, ()) + record["aliases_ko"], keywords=" ".join(record.get("shop_en", [])))
        wiki.entity(page, record["source_url"])
    for record in planters["nectar"]:
        name = record["type_en"]
        wiki.add(f"planters/nectar/{slug(name)}", name + " 넥타르", "planters", english=name,
                 keywords=localize(record["fields"]))


def add_special(wiki):
    for route, title, section_name, subtitle, aliases in (
        ("gear/beequips", "비큅", "gear", "장착 가능한 벌, 옵션 범위, 왁스와 저장소", ("비큅 케이스", "Beequip", "비퀩")),
        ("gear/blender", "블렌더 제작표", "gear", "제작 결과물 한 개에 필요한 재료를 정리했어.", ("블렌더", "믹서기", "Blender")),
        ("gear/badges", "뱃지", "gear", "배지의 등급별 조건과 영구 효과", ("배지", "Ace", "Badge")),
        ("fields/bloom", "Bloom과 꽃잎", "fields", "꽃잎 색별 출현 지역과 효과", ("핑크 페탈", "분홍 꽃잎", "Pink Petal")),
        ("mobs/stick-bug-challenge", "대벌레 챌린지", "mobs", "다른 플레이어가 개설한 회차에도 참가할 수 있는 10분 제한 보스전", ("스틱버그", "Stick Bug Challenge")),
        ("fields/sprouts", "스프라우트", "fields", "스프라우트 종류별 보상표야.", ("새싹", "Sprout")),
        ("planters/nectar", "넥타르", "planters", "넥타르별 효과와 수확 가능한 지역", ("Nectar",)),
        ("planters/drops", "화분 확정 드롭", "planters", "화분과 밭의 조합별 확정 보상 및 재수확 시간", ("왁스", "글루", "확정 드롭")),
        ("guides/memory-match", "메모리 매치", "guides", "짝 맞추기 기계별 위치와 비용을 정리했어.", ("Memory Match", "메모리 게임")),
        ("guides/wind-shrine", "바람 신사", "guides", "기부 재료별 평판과 꿀", ("Wind Shrine", "바람병")),
        ("guides/systems", "게임 시스템", "guides", "", ("게임 가이드", "기본 시스템")),
    ):
        wiki.add(route, title, section_name, subtitle=subtitle, aliases=aliases)


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attributes):
        for key, value in attributes:
            if (key, tag) in (("href", "a"), ("href", "link"), ("src", "img"), ("src", "script"), ("action", "form")) and value:
                path = urlsplit(value)
                if not path.scheme and not path.netloc and path.path:
                    self.links.add(path.path)


def verify(wiki):
    paths = {page.path for page in wiki.pages.values()}
    for page in wiki.pages.values():
        parser = LocalLinks()
        parser.feed((ROOT / page.path).read_text(encoding="utf-8"))
        for relative in parser.links:
            resolved = posixpath.normpath(posixpath.join(page.route, relative))
            if resolved not in paths and not (ROOT / resolved).is_file():
                raise ValueError(f"Broken link from {page.path}: {relative}")
    for route, target in wiki.redirects.items():
        if route in wiki.pages or target not in wiki.pages or not (ROOT / route / "index.html").is_file():
            raise ValueError(f"Invalid redirect: {route} -> {target}")


SEARCH_ALIASES = search_aliases()


def home_ask():
    config = ROOT / "worker/endpoint.txt"
    endpoint = config.read_text(encoding="utf-8").strip() if config.exists() else ""
    if endpoint and not re.fullmatch(r"https://[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev/ask", endpoint):
        raise ValueError("Invalid Workers AI endpoint")
    return f'''<section class="section wiki-ask" aria-labelledby="wiki-ask-title">
  <h2 id="wiki-ask-title">벌심 AI</h2>
  <form class="wiki-ask-form" data-wiki-ask="{h(endpoint)}" action="search/index.html">
    <label class="visually-hidden" for="wiki-question">벌떼 시뮬레이터 질문</label>
    <input id="wiki-question" name="q" type="text" placeholder="예: 스타 트릿은 어떻게 얻어요?" minlength="2" maxlength="300" autocomplete="off" required>
    <button type="submit">질문하기</button>
  </form>
  <div class="wiki-ask-meta">
    <p class="wiki-ask-hint">벌심 위키 문서를 바탕으로 답해요.</p>
    <p class="wiki-ask-quota" title="벌심 AI에서 기록한 사용량으로 추정합니다. 매일 한국 시간 오전 9시에 초기화됩니다.">남은 무료량 <strong data-wiki-quota>확인 중</strong></p>
  </div>
  <div class="wiki-ask-result" hidden>
    <div class="wiki-ask-progress" data-wiki-progress hidden>
      <div class="wiki-ask-progress-line"><span data-wiki-stage role="status"></span><span data-wiki-percent aria-hidden="true"></span></div>
      <progress max="100" value="0" aria-label="답변 단계 진행률"></progress>
    </div>
    <p data-wiki-answer role="status" aria-live="polite"></p>
    <ul data-wiki-links aria-label="참고한 위키 문서" hidden></ul>
    <a data-wiki-search href="search/index.html" hidden>위키에서 검색하기</a>
  </div>
  <noscript><p class="wiki-ask-hint">질문하기 기능에는 JavaScript가 필요합니다. 입력한 내용은 위키 검색으로 이동합니다.</p></noscript>
</section>'''


def main():
    wiki = Wiki()
    home = wiki.add("", "벌심 위키", "")
    descriptions = {
        "quests": "NPC별 퀘스트 목표, 보상, 해금 순서",
        "bees": "희귀도, 색상, 능력과 영재 보너스",
        "gear": "장비 비용, 제작 재료와 비큅 옵션",
        "fields": "밭별 꽃 구성, 넥타르, 채집 토큰과 출현 몹",
        "mobs": "출현 위치, 전투 점수, 체력과 처치 보상",
        "planters": "화분별 성장 시간과 수확 보상, 밭별 넥타르",
        "tools": "벌 레벨업에 필요한 간식과 꿀 계산",
        "macro": "Natro 및 Revolution의 PC·Android 지원 환경과 설정",
        "guides": "성장, 자원 수급, 전투와 수집 공략",
    }
    for route, description in descriptions.items():
        wiki.add(route, NAV[route][0], route, subtitle=description)
    search = wiki.add("search", "검색 결과", "_")
    search.body = '<p class="status" role="status" data-search-status>검색 결과를 불러오는 중입니다.</p><ul class="results" data-search-results></ul><button type="button" class="load-more" data-search-more hidden>결과 더 보기</button><noscript><p>사이트 검색에는 JavaScript가 필요합니다. 문서는 왼쪽 메뉴에서 열 수 있습니다.</p></noscript>'
    wiki.redirects["sources"] = ""
    add_special(wiki)
    quests = load("quests")["npcs"]
    bee_directory = load("bees")
    bees = bee_directory["bees"]
    fields = load("fields-bosses")
    encounters = load("encounters")
    gear = load("gear-items")
    planters = load("planters-nectar")
    apply_item_names(gear["items"] + gear["beequips"] + planters["planters"])
    register_entities(wiki, quests, bees, gear, fields, planters, encounters)
    add_quests(wiki, quests, load("quest-archive")["quests"])
    add_bees(wiki, bee_directory, load("bee-details"))
    add_gear(wiki, gear["items"], gear["beequips"], gear["blender_recipes"], gear["badges"], gear["beequip_tables"], quests)
    add_fields(wiki, fields, encounters, planters["nectar"], quests)
    add_mobs(wiki, fields, encounters, quests)
    add_planters(wiki, planters)
    add_tools(wiki, bees)
    add_macro(wiki)
    build_system_guides(wiki)
    add_guides(wiki, load("activities"))
    add_beginner_reference(wiki)
    add_play_notes(wiki)
    community = "".join(f'<li><a href="{attr_url(url)}"><span>{h(label)}</span>{icon("arrow")}</a></li>'
                        for label, url in COMMUNITY_LINKS)
    introduction = (
        '<p class="editorial-text">벌떼 시뮬레이터(Bee Swarm Simulator)는 Onett이 개발한 Roblox 양봉 게임이다. '
        '알을 부화시켜 벌집을 키우고, 벌과 함께 밭에서 꽃가루를 모아 벌집에서 꿀로 바꾼다.</p>'
        '<p class="editorial-text">꿀과 재료는 채집 도구, 가방, 벌집 슬롯을 구매하는 데 쓰인다. '
        '벌이 늘어날수록 산 위쪽 구역이 열리며, 새 밭과 곰 NPC의 퀘스트, 몹과 보스에 접근할 수 있다.</p>'
    )
    home.body = (home_ask() + section("커뮤니티", f'<ul class="guide-list community-list">{community}</ul>')
                 + section("What is 벌떼 시뮬레이터?", introduction, "what-is"))
    if any(not page.body for page in wiki.pages.values()):
        raise ValueError("Empty page generated")
    wiki.write()
    verify(wiki)
    print(f"{len(wiki.pages)} content pages and {len(wiki.redirects)} address redirects. All local links verified.")


if __name__ == "__main__":
    main()
