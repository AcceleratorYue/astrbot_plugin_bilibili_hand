import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
PLUGINS_DIR = ROOT.parent
if str(PLUGINS_DIR) not in sys.path:
    sys.path.insert(0, str(PLUGINS_DIR))

from astrbot.core.star.plugin_service import PluginServiceRegistry
from astrbot.core.star.star import StarMetadata
from astrbot.core.utils.plugin_scope import plugin_scope

import astrbot_plugin_bilibili_eyes.main as eyes_mod  # type: ignore
import astrbot_plugin_bilibili_hand.main as hand_mod  # type: ignore


class BilibiliServiceBridgeTests(unittest.IsolatedAsyncioTestCase):
    async def test_eyes_and_hand_service_collaboration(self) -> None:
        reg = PluginServiceRegistry()
        eye_meta = StarMetadata(author="AcceleratorYue", name="astrbot_plugin_bilibili_eyes", version="1.3.1")
        hand_meta = StarMetadata(author="AcceleratorYue", name="astrbot_plugin_bilibili_hand", version="0.4.1")

        class FakeCtx:
            service = reg
            def get_registered_star(self, name): return None
            def get_config(self, umo=None): return {}
            def unregister_llm_tool(self, name): pass

        ctx = FakeCtx()
        eye = eyes_mod.BilibiliEyesPlugin(ctx, {})
        hand = hand_mod.BilibiliHandPlugin(ctx, {"enabled": True})
        try:
            with plugin_scope(eye_meta.plugin_id), reg._lifecycle(eye_meta):
                await eye.initialize()
            with plugin_scope(hand_meta.plugin_id), reg._lifecycle(hand_meta):
                await hand.initialize()
            import asyncio
            await asyncio.sleep(0.02)

            self.assertTrue(await hand._eye_available_async())
            self.assertIsNone(await hand.get_last_video_async("test:GroupMessage:1"))
            eye._session_materials["test:GroupMessage:1"] = {
                "kind": "video",
                "bvid": "BV1xx411c7mD",
                "aid": 123,
                "cid": 456,
                "title": "测试视频",
                "created": 9999999999.0,
            }
            got = await hand.get_last_video_async("test:GroupMessage:1")
            self.assertIsNotNone(got)
            self.assertEqual(got["bvid"], "BV1xx411c7mD")
        finally:
            await hand.terminate()
            await eye.terminate()


if __name__ == "__main__":
    unittest.main()
