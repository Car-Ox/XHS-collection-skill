---
domain: xiaohongshu.com
aliases: [小红书, RED, 红书]
updated: 2026-08-13
---

## 平台特征
- 搜索页 `/search_result?keyword=XXX&source=web_explore_feed`（会追加 `&type=51`），结果卡片为 `section.note-item`。
- 笔记详情数据完整内嵌于 `window.__INITIAL_STATE__.note.noteDetailMap[noteId].note`，字段：`title` / `desc` / `time`(毫秒时间戳) / `ipLocation` / `type` / `user.nickname` / `imageList[].urlDefault` / `tagList` / `noteId`。
- 活动类笔记（尤其「合集」）的具体时间/地点多在**笔记图片**里，`desc` 文案只有简介与话题标签。图片需下载后视觉读取。
- 反爬：直接访问裸 `/explore/{noteId}` 会 404（error_code 300031「笔记暂时无法浏览」）。

## 有效模式
- **必须用带 token 的链接**：搜索结果卡片内 `a[href*="search_result"]` 的完整 href 形如
  `/search_result/{noteId}?xsec_token=XXX&xsec_source=`，保留全部参数经 `/new` 或 `/navigate` 打开，会自动 302 到 `/explore/{noteId}?xsec_token=XXX&xsec_source=pc_feed`。
- 提取笔记数据（eval）：
  ```js
  const n = window.__INITIAL_STATE__.note.noteDetailMap[noteId].note;
  // title, desc, time, ipLocation, type, user.nickname, imageList[].urlDefault, tagList
  ```
- 结果卡片字段：标题 `section.note-item .title`，作者 `section.note-item .author .name`，链接 `section.note-item a[href*="search_result"]`。
- 图片 CDN：`sns-webpic-qc.xhscdn.com/.../notes_pre_post/...!nd_dft_wlteh_webp_3`，拿到 URL 后可用 curl 直接下载（无需登录态）。

## 已知陷阱
- 裸 `/explore/{noteId}`（无 xsec_token）→ 404，必须从搜索结果卡片取带 token 链接。
- 页面 DOM 里只渲染当前轮播帧 + 相关推荐笔记的封面（`!nc_n_webp_mw_1` 后缀是相关笔记，非本笔记）；本笔记全部图片以 `window.__INITIAL_STATE__` 里的 `imageList` 为准。
- `desc` 里话题标签形如 `#xxx[话题]#`，清洗时需去掉 `[话题]` 后缀。
- 密集批量 `/new` 打开笔记可能触发风控，需控制节奏、优先用搜索结果自然导航。
