# Проверка (без Telegram). Запуск: python -m unittest discover tests
import os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    import dotenv
except ImportError:
    import types
    m = types.ModuleType("dotenv"); m.load_dotenv = lambda *a, **k: None
    sys.modules["dotenv"] = m

import config, db, seed

class DbTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False); self.tmp.close()
        config.DB_PATH = self.tmp.name
        db.init_db()

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_seed(self):
        self.assertEqual(seed.seed_if_empty(), 40)
        self.assertEqual(seed.seed_if_empty(), 0)
        for c in db.get_categories():
            self.assertEqual(c["q_count"], 10)
            for q in db.get_questions(c["id"]):
                a = db.get_answers(q["id"])
                self.assertEqual(len(a), 4)
                self.assertEqual(sum(x["is_correct"] for x in a), 1)

    def test_category_unique(self):
        self.assertIsNotNone(db.add_category("A"))
        self.assertIsNone(db.add_category("A"))

    def test_delete_question_cascades(self):
        cid = db.add_category("A")
        qid = db.add_question(cid, "q?", ["1", "2", "3", "4"], 2)
        self.assertEqual(len(db.get_answers(qid)), 4)
        db.delete_question(qid)
        self.assertEqual(db.get_answers(qid), [])

    def test_update_question(self):
        cid = db.add_category("A")
        qid = db.add_question(cid, "old", ["1", "2", "3", "4"], 0)
        db.update_question_text(qid, "new")
        self.assertEqual(db.get_question(qid)["text"], "new")

    def test_random_questions_limit(self):
        seed.seed_if_empty()
        cid = db.get_categories()[0]["id"]
        self.assertEqual(len(set(db.pick_random_questions(cid))), 10)
        self.assertEqual(len(db.pick_random_questions(cid, 3)), 3)

    def test_leaderboard_and_place(self):
        a = db.upsert_user(1, "a", "Анна"); b = db.upsert_user(2, "b", "Борис"); db.upsert_user(3, "c", "Вера")
        db.save_result(a, 7, 10); db.save_result(a, 2, 10); db.save_result(b, 5, 10)
        top = db.get_leaderboard()
        self.assertEqual([(r["first_name"], r["total_score"]) for r in top], [("Анна", 9), ("Борис", 5)])
        self.assertEqual(db.get_user_place(2), (2, 5))
        self.assertIsNone(db.get_user_place(3))

    def test_admin_flag(self):
        db.upsert_user(1, "a", "A", is_admin=True)
        db.upsert_user(2, "b", "B")
        self.assertTrue(db.is_admin(1)); self.assertFalse(db.is_admin(2))

    def test_admin_rights_removed_by_sync(self):
        db.upsert_user(1, "a", "A", is_admin=True)
        db.upsert_user(2, "b", "B", is_admin=True)
        db.sync_admins({1})
        self.assertTrue(db.is_admin(1)); self.assertFalse(db.is_admin(2))
        db.upsert_user(1, "a", "A")
        self.assertTrue(db.is_admin(1))
        db.upsert_user(1, "a", "A", is_admin=False)
        self.assertFalse(db.is_admin(1))
        db.sync_admins(set())
        self.assertFalse(db.is_admin(2))

    def test_category_rename_delete(self):
        a = db.add_category("A"); db.add_category("B")
        self.assertFalse(db.rename_category(a, "B"))
        self.assertTrue(db.rename_category(a, "C"))
        qid = db.add_question(a, "q", ["1", "2", "3", "4"], 0)
        self.assertFalse(db.delete_category(a))
        db.delete_question(qid)
        self.assertTrue(db.delete_category(a))
        self.assertIsNone(db.get_category(a))

    def test_edit_answers(self):
        cid = db.add_category("A")
        qid = db.add_question(cid, "q", ["1", "2", "3", "4"], 0)
        ans = db.get_answers(qid)
        db.update_answer_text(ans[1]["id"], "новый")
        db.set_correct_answer(qid, ans[2]["id"])
        res = db.get_answers(qid)
        self.assertEqual(res[1]["text"], "новый")
        self.assertEqual([a["is_correct"] for a in res], [0, 0, 1, 0])

    def test_seed_matches_report_example(self):
        seed.seed_if_empty()
        hist = next(c for c in db.get_categories() if c["name"] == "История")
        self.assertEqual(hist["id"], 1)
        q = db.get_questions(1)[0]
        self.assertEqual(q["id"], 1)
        self.assertEqual(q["text"], "В каком году основан Санкт-Петербург?")
        self.assertEqual([a["text"] for a in db.get_answers(1)], ["1703", "1721", "1612", "1801"])

if __name__ == "__main__":
    unittest.main()