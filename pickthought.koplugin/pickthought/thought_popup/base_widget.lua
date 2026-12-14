--[[--
想法弹窗公共基类(需求 R3:双实现收敛,见 docs/requirement-remediation-2026-09-06.md)。

只收敛与具体布局无关的方法;几何锚定与交互差异(居中分页 vs 底部滚动、
手势分区)仍留在 center_widget.lua 与 widget.lua。本类不定义任何字段默认值,
字段仍由各实现的 extend 原型提供。

方法来源:两条实现逐字节相同或仅注释不同的方法(_findItemAtContentY 与
onClose 的注释已合并);行为必须保持与收敛前完全一致。
--]]--

local ButtonDialog = require("ui/widget/buttondialog")
local Device = require("device")
local InputContainer = require("ui/widget/container/inputcontainer")
local UIManager = require("ui/uimanager")
local WidgetContainer = require("ui/widget/container/widgetcontainer")

local Screen = Device.screen

-- 与两实现一致:撷思用户可见文本即中文,`_` 为恒等占位,便于将来接翻译。
local function _(text) return text end

local BaseThoughtPopupWidget = InputContainer:extend{}

--- 内容变化后的重建:换字体/尺寸/条目时整体重排。
function BaseThoughtPopupWidget:_applyContent()
    self._pages:setContent(self.items, self.doc_font_name, self.doc_font_size,
        self.doc_margins, self.height_ratio, nil, self.contrast)
    self:_buildLayout()
end

--- 高度可能变化的重建后的重绘(换字体/尺寸)。
--- 高度变化时请求整屏局部刷新,由渲染栈重画整屏清残影;
--- 未变化(等高)时维持原来的局部刷新。
function BaseThoughtPopupWidget:_applyContentAndRepaint()
    local height_before = self.height
    self:_applyContent()
    if self.height ~= height_before then
        -- 高度变化:旧帧可能超出新帧,只标弹窗自己脏的话,弹窗把自己画小了,
        -- 底下阅读器不会重画旧帧区域,帧缓冲里残留旧弹窗像素——整屏 refresh
        -- 推到 e-ink 的仍是残影(真机已证)。必须标记全部窗口脏:阅读器把
        -- 书页重画进帧缓冲,残影才被真正覆盖。
        UIManager:setDirty("all", "partial")
    else
        UIManager:setDirty(self, "partial", self.container.dimen)
    end
end

function BaseThoughtPopupWidget:_copyThoughtContent(item)
    local text = tostring(item and item.content or "")
    if text == "" then return end
    if Device.hasClipboard and Device:hasClipboard() then
        Device.input.setClipboardText(text)
    end
end

function BaseThoughtPopupWidget:_freeContentCaches()
    self._pages:freeContentCaches()
end

function BaseThoughtPopupWidget:_generateQRCode(item)
    local text = tostring(item and item.content or "")
    if text == "" then return end
    if Device.hasClipboard and Device:hasClipboard() then
        Device.input.setClipboardText(text)
    end
    local QRMessage = require("ui/widget/qrmessage")
    UIManager:show(QRMessage:new{
        text = text,
        width = Screen:getWidth(),
        height = Screen:getHeight(),
    })
end

--- X 键与物理 Back 共用的关闭动作。
function BaseThoughtPopupWidget:_handleCloseAction()
    UIManager:close(self)
end

--- items[1] 是否渲染 meta 行(content_builder:作者/点赞数任一非空才渲染)。
--- _findItemAtContentY 用它修正"第 k 个 meta 块对应第几条 item"的定位:
--- 首条没有 meta 行时,后续 meta 块对应 items[2]、items[3]…,
--- 直接数 meta 会整体错一位。
local function first_item_has_meta(items)
    local first = type(items) == "table" and items[1] or nil
    if type(first) ~= "table" then return false end
    if tostring(first.author or ""):gsub("%s", "") ~= "" then return true end
    return (tonumber(first.likes_count) or 0) > 0
end

--- 长按想法的动作菜单:复制/生成二维码。
function BaseThoughtPopupWidget:_showThoughtActionMenu(item)
    local popup = self
    local action_dialog
    action_dialog = ButtonDialog:new{
        buttons = {
            {
                {
                    text = _("复制"),
                    callback = function()
                        UIManager:close(action_dialog)
                        popup:_copyThoughtContent(item)
                    end,
                },
                {
                    text = _("生成二维码"),
                    callback = function()
                        UIManager:close(action_dialog)
                        popup:_generateQRCode(item)
                    end,
                },
            },
        },
    }
    UIManager:show(action_dialog)
end

function BaseThoughtPopupWidget:free(full)
    WidgetContainer.free(self, full)
end

function BaseThoughtPopupWidget:onShow()
    UIManager:setDirty(self, function()
        return "partial", self.container.dimen
    end)
end

--- 命中点取物:引用块与 meta 行的偏移映射,长按用。
function BaseThoughtPopupWidget:_findItemAtContentY(y)
    local pieces = self._pages and self._pages.layout and self._pages.layout.pieces
    if not pieces then return nil end
    local item_idx = 0
    -- 首条不渲染 meta 行时,第 k 个 meta 块对应 items[k+1]:用偏移修正定位,
    -- 否则长按会错位到前一条。
    local meta_base = first_item_has_meta(self.items) and 0 or 1
    for _, piece in ipairs(pieces) do
        if piece.variant == "meta" then
            item_idx = item_idx + 1
        end
        if piece.y and piece.piece_h and piece.y <= y and y < piece.y + piece.piece_h then
            if piece.variant == "quote" then
                return self.items and self.items[1]
            end
            local mapped = item_idx + meta_base
            if item_idx >= 1 and self.items and mapped >= 1 and mapped <= #self.items then
                return self.items[mapped]
            end
            return nil
        end
    end
    return nil
end

--- 物理 Back 键:与 X 键同一关闭动作(底部布局没有 X,Back 承担关闭)。
function BaseThoughtPopupWidget:onClose()
    self:_handleCloseAction()
    return true
end

return BaseThoughtPopupWidget
