import json
import re
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from unicodedata import normalize


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "worker/data"
WORD = re.compile(r"[가-힣]+|[a-z0-9]+")
BATCH_SIZE = 32


class ArticleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        if data.strip():
            self.parts.append(data.strip())

    def handle_endtag(self, tag):
        if tag in {"p", "li", "dd", "tr", "h1", "h2", "h3"}:
            self.parts.append("\n")

    def lines(self):
        return [line.strip() for line in " ".join(self.parts).splitlines() if line.strip()]


def terms(value):
    words = WORD.findall(normalize("NFKC", value).lower())
    phrases = [" ".join(pair) for pair in zip(words, words[1:])]
    fragments = [word[i:i + 2] for word in words if "가" <= word[0] <= "힣" and len(word) > 2
                 for i in range(len(word) - 1)]
    return phrases, [word for word in words if len(word) > 1], fragments


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main():
    index_file = (ROOT / "assets/search-index.js").read_text(encoding="utf-8").strip()
    entries = json.loads(index_file.removeprefix("window.BEE_SEARCH_INDEX = ").removesuffix(";"))
    npcs = json.loads((ROOT / "research/quests.json").read_text(encoding="utf-8"))["npcs"]
    quest_info = {}
    for npc in npcs.values():
        groups = Counter()
        for quest in npc["quests"]:
            group = quest.get("group_en", "")
            notes = [npc["name_ko"], group]
            if quest.get("sequence") is not None:
                groups[group] += 1
                notes.append(f'이 NPC의 전체 퀘스트 순서 {quest["sequence"]}번째')
                if group:
                    notes.append(f"해당 퀘스트 계열의 {groups[group]}번째")
            quest_info[f'quests/{quest["id"]}/index.html'] = " · ".join(filter(None, notes))

    postings = defaultdict(list)
    documents = []
    for entry in entries:
        path = entry["path"]
        html = (ROOT / path).read_text(encoding="utf-8")
        article = ArticleText()
        article.feed(html.split('<h1 class="visually-hidden">', 1)[1].split('<footer class="footer">', 1)[0])
        lines = article.lines()
        info = quest_info.get(path)
        if info:
            lines.insert(0, info)
        if entry["archive"]:
            lines.insert(0, "시즌 기록 문서. 당시 내용이며 현재 수락 가능 여부를 보장하지 않음.")
        titles = (entry["title"], entry["english"], *entry["aliases"])
        headings = Counter()
        for title in titles:
            phrases, words, fragments = terms(title)
            for keys, weight in ((phrases, 16), (words, 8), (fragments, 3)):
                for key in keys:
                    headings[key] = max(headings[key], weight * (0.8 if entry["archive"] else 1))
        phrases, words, fragments = terms(entry["keywords"][:2400])
        for key in (*phrases, *words, *fragments):
            headings[key] = max(headings[key], 1)
        for key, weight in headings.items():
            postings[key].append((len(documents), weight))
        documents.append({"title": entry["title"], "path": path, "lines": lines})

    pages = DATA / "pages"
    pages.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(documents), BATCH_SIZE):
        save(pages / f"{start // BATCH_SIZE}.json", documents[start:start + BATCH_SIZE])
    compact = {key: sorted(values, key=lambda row: -row[1])[:48] for key, values in postings.items()}
    (DATA / "postings.mjs").write_text("export default " + json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"Indexed {len(documents)} wiki pages for Workers AI.")


if __name__ == "__main__":
    main()
