"""Cross-lingual repair (Experiment 004): hygiene + zh<->en expansion."""
import unittest

from skillseco import crosslingual
from skillseco.registry import Skill
from skillseco.selector import TfidfEmbedder, select


def skill(name, desc, body, role="analyze"):
    return Skill(name=name, path=f"/{name}", description=desc,
                 trigger_description=desc, triggers=desc.split(),
                 role=role, chars=len(body), body=body)


# The diagnosed case in miniature: Chinese writing skills vs an
# English scraping skill whose description contains "write".
POP = [
    skill("luxun-writing", "鲁迅体：写杂文、短评、社会现象批评，笔锋犀利。",
          "# 鲁迅体\n写杂文时先抓住社会现象，用讽刺和批评的笔法展开议论。",
          role="write"),
    skill("gongwen-writing", "机关公文写作：通知、报告、请示、会议纪要。",
          "# 公文\n通知和报告要格式规范，语气得体，会议安排写清楚。",
          role="write"),
    skill("scrapling-official",
          "Scrape web pages with HTTP requests and stealth browsers. "
          "Use when asked to scrape, crawl, or extract data from "
          "websites; write Python code to scrape or write spiders.",
          "# Scrapling\nScrape websites with spiders. Write Python "
          "code for crawling pages and extracting data with requests."),
    skill("pdf-tools", "Extract text and tables from PDF files, "
          "merge and split PDF documents.",
          "# PDF\nRead PDF files, extract tables, merge documents."),
]


class Hygiene(unittest.TestCase):
    def test_stem_unifies_write_family(self):
        self.assertEqual(crosslingual.stem("writing"),
                         crosslingual.stem("write"))
        self.assertEqual(crosslingual.stem("writes"),
                         crosslingual.stem("write"))
        self.assertEqual(crosslingual.stem("debugging"), "debug")
        self.assertEqual(crosslingual.stem("testing"), "test")

    def test_stopwords_and_name_splitting(self):
        feats = crosslingual.features("acheng-writing with the user")
        self.assertIn("acheng", feats)
        self.assertIn(crosslingual.stem("writing"), feats)
        self.assertNotIn("with", feats)
        self.assertNotIn("the", feats)

    def test_expansion_both_directions(self):
        zh = crosslingual.expand_query("帮我写一篇杂文")
        self.assertIn(crosslingual.stem("write"), zh)
        self.assertIn(crosslingual.stem("essay"), zh)
        en = crosslingual.expand_query("Write a sharp essay")
        self.assertIn("写作", en)
        self.assertIn("杂文", en)


class Selection(unittest.TestCase):
    def test_english_writing_task_no_longer_picks_scraper(self):
        r = select("Write a sharp essay criticizing a social phenomenon",
                   POP, embedder=TfidfEmbedder(), exploration_rate=0)
        self.assertTrue(r["cross_lingual"])
        self.assertEqual(r["composition"][0]["skill"], "luxun-writing")

    def test_chinese_task_finds_english_skill(self):
        r = select("从 PDF 文件里提取文字和表格，合并成一份文档",
                   POP, embedder=TfidfEmbedder(), exploration_rate=0)
        self.assertEqual(r["composition"][0]["skill"], "pdf-tools")

    def test_no_cross_lingual_restores_baseline_failure(self):
        task = "Write a decision memo recommending between two options"
        r = select(task, POP, embedder=TfidfEmbedder(),
                   exploration_rate=0, cross_lingual=False)
        self.assertFalse(r["cross_lingual"])
        picked = [c["skill"] for c in r["composition"]]
        self.assertNotIn("luxun-writing", picked)
        self.assertNotIn("gongwen-writing", picked)


if __name__ == "__main__":
    unittest.main()
