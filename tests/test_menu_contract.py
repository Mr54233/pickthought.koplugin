from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class MenuContractTests(unittest.TestCase):
    def test_annotation_style_is_not_duplicated_in_settings(self):
        menus = (ROOT / "pickthought.koplugin/pickthought/ui/menus.lua").read_text(encoding="utf-8")
        settings = menus.split("function M.settings_menu(", 1)[1].split(
            "--- 划线样式运行时切换(单选)", 1
        )[0]

        self.assertNotIn("划线样式", settings)
        self.assertNotIn("annotation_style_menu", settings)
        self.assertEqual(
            menus.count("items[#items + 1] = M.annotation_style_item(plugin)"),
            2,
            "文件管理器和已绑定书籍的阅读器菜单应各保留一个入口",
        )
        main = (ROOT / "pickthought.koplugin/main.lua").read_text(encoding="utf-8")
        self.assertIn(
            'self:list("划线样式及文字样式",self:annotation_style_menu())',
            main,
            "文件管理器的书籍更多操作应保留样式入口(F2:菜单名带文字样式)",
        )

    def test_bind_entry_not_duplicated_in_book_actions(self):
        # 作者 2026-08-20 第6轮意见:文件管理器操作菜单重复添加「重新绑定微信读书」入口。
        source = (ROOT / "pickthought.koplugin/main.lua").read_text(encoding="utf-8")
        book_actions = source.split("function Plugin:book_actions(", 1)[1].split(
            "function Plugin:doc_title_guess", 1
        )[0]
        self.assertEqual(
            book_actions.count('text=bound and "重新绑定微信读书" or "绑定微信读书"'),
            1,
            "文件管理器操作菜单只应有一个绑定/重新绑定入口",
        )

    def test_thought_popup_settings_replace_legacy_font_menu(self):
        menus = (ROOT / "pickthought.koplugin/pickthought/ui/menus.lua").read_text(encoding="utf-8")
        main = (ROOT / "pickthought.koplugin/main.lua").read_text(encoding="utf-8")
        self.assertIn('text = "想法弹窗设置"', menus)
        self.assertIn("function M.thought_popup_menu(plugin)", menus)
        self.assertNotIn("thought_font_menu", menus)
        self.assertNotIn("function Plugin:thought_popup_menu()", main)
        for label in ("位置：", "高度：", "宽度：", "字号：", "字体对比度：", "点击左右区域翻页"):
            self.assertIn(label, menus, f"想法弹窗设置缺少：{label}")
        self.assertNotIn('text="恢复默认尺寸"', main, "恢复默认尺寸不应占用设置菜单入口")
        self.assertIn("default_value=Menus.popup_percent(fallback)", main, "宽高调节页应提供原生默认值按钮")

        config = (ROOT / "pickthought.koplugin/pickthought/config.lua").read_text(encoding="utf-8")
        self.assertIn("width_ratio = 0.90", config)
        self.assertIn("height_ratio = 0.80", config)
        self.assertIn("min_width_ratio = 0.60", config)
        self.assertIn("min_height_ratio = 0.50", config)
        self.assertIn("ratio_step = 5", config)
        self.assertIn("value_step=PopupConfig.LIMITS.ratio_step", main)

    def test_thought_popup_entry_uses_shared_config_and_document_cleanup(self):
        source = (ROOT / "pickthought.koplugin/main.lua").read_text(encoding="utf-8")

        self.assertIn(
            'local PopupConfig=require("pickthought.thought_popup.popup_config")',
            source,
        )
        self.assertIn("local options=PopupConfig.build(self,items)", source)
        self.assertIn("ThoughtPopup.show(options)", source)
        self.assertIn('require("pickthought.thought_popup").cleanup()', source)

    def test_comment_feature_removed(self):
        # 评论功能已整体移除(需求 2026-12-14):插件不得再包含评论接口、
        # 评论模块与评论设置;防回归契约。
        plugin_dir = ROOT / "pickthought.koplugin"
        self.assertFalse((plugin_dir / "pickthought/review_comments.lua").exists())
        self.assertFalse((plugin_dir / "pickthought/ensure_online.lua").exists())
        self.assertFalse((plugin_dir / "pickthought/thought_popup/comments_view.lua").exists())
        for path in (
            plugin_dir / "main.lua",
            plugin_dir / "pickthought/api.lua",
            plugin_dir / "pickthought/ui/menus.lua",
            plugin_dir / "pickthought/store.lua",
            plugin_dir / "pickthought/thought_popup/base_widget.lua",
            plugin_dir / "pickthought/thought_popup/center_widget.lua",
            plugin_dir / "pickthought/thought_popup/widget.lua",
            plugin_dir / "pickthought/thought_popup/content_builder.lua",
        ):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("ReviewComments", text, f"{path.name} 不得引用 ReviewComments")
            self.assertNotIn("EnsureOnline", text, f"{path.name} 不得引用 EnsureOnline")
            self.assertNotIn("comment_count", text, f"{path.name} 不得含评论数逻辑")
            self.assertNotIn("/web/review/single", text, f"{path.name} 不得调用评论接口")
        # 端点与已删方法定义的断言落在定义处 api.lua,防止只在 main.lua 恢复
        # 接线也能骗过契约(CodeRabbit PR#45 一轮);方法名断言同时覆盖
        # 没有独立端点字符串的 Api:web_progress。
        api = (plugin_dir / "pickthought/api.lua").read_text(encoding="utf-8")
        for endpoint in ("/shelf/sync", "/book/getprogress", "/web/book/bestbookmarks",
                         "/web/review/list", "/web/review/single"):
            self.assertNotIn(endpoint, api, f"api.lua 不得包含无调用方端点 {endpoint}")
        for method in ("function Api:review_comments", "function Api:shelf",
                       "function Api:progress", "function Api:web_progress",
                       "function Api:web_bestbookmarks", "function Api:web_chapter_reviews"):
            self.assertNotIn(method, api, f"api.lua 不得恢复已删方法 {method}")
        source = (plugin_dir / "main.lua").read_text(encoding="utf-8")
        for endpoint in ("/shelf/sync", "/book/getprogress", "/web/book/bestbookmarks", "/web/review/list"):
            self.assertNotIn(endpoint, source, f"main.lua 不得包含无调用方端点 {endpoint}")
        store = (plugin_dir / "pickthought/store.lua").read_text(encoding="utf-8")
        # 三个孤儿键都必须出现在清除循环里(行为断言在 test_thought_popup_config)。
        for setting in ("comment_cache_seconds", "comment_tap_open", "comment_fetch_notice"):
            self.assertNotIn(setting, (plugin_dir / "pickthought/ui/menus.lua").read_text(encoding="utf-8"))
            self.assertNotIn(setting, (plugin_dir / "pickthought/thought_popup/popup_config.lua").read_text(encoding="utf-8"))
            self.assertIn(f'"{setting}"', store, f"store 归一化应清除孤儿键 {setting}")

    def test_book_actions_has_single_reset_and_restore_entries(self):
        # F6(真机反馈 2026-09-13 二轮):book_actions 里「重置本书」曾字面重复
        # 两次(if bound 内一次、if bound or .orig 又一次)。语义应为:
        # 还原原书(保留同步数据,restore_original)×1 + 重置本书(清数据+还原原版)×1。
        source = (ROOT / "pickthought.koplugin/main.lua").read_text(encoding="utf-8")
        actions = source.split("function Plugin:book_actions(", 1)[1].split(
            "local title=self:doc_title_guess(path)", 1
        )[0]
        self.assertEqual(
            actions.count('"重置本书(清数据+还原原版)"'), 1,
            "book_actions 应只有一个重置本书入口",
        )
        self.assertEqual(
            actions.count('"还原原书(保留同步数据)"'), 1,
            "book_actions 应只有一个还原原书(不清数据)入口",
        )
        self.assertIn(
            'callback=act(function() self:restore_original(path) end)', actions,
            "还原原书入口应接线 restore_original",
        )


if __name__ == "__main__":
    unittest.main()
