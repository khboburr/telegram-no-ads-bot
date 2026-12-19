import importlib.util
import os
from pathlib import Path


def load_bot(tmp_path):
    os.environ["DB_PATH"] = str(tmp_path / "test.db")
    spec = importlib.util.spec_from_file_location("bot", Path(__file__).resolve().parents[1] / "bot.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_is_ad(tmp_path):
    bot = load_bot(tmp_path)
    assert bot.is_ad("Join @mychannel now")
    assert bot.is_ad("https://T.ME/joinchat/abc")
    assert not bot.is_ad("Salom, qalaysiz?")
    assert not bot.is_ad(None)


def test_one_row_per_group(tmp_path):
    bot = load_bot(tmp_path)
    bot.init_db()
    bot.save_chat(1, "Group", None)
    bot.save_chat(1, "Group", None)
    assert bot.all_chats() == [(1, "Group", None)]
