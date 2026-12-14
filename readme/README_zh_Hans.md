# SocialToAI Dify 插件

让 Dify 的 Agent 和工作流用一把 API Key 读 19 个平台的公开帖子、评论和账号：小红书、抖音、微博、B 站、知乎、快手、微信公众号、微信视频号、百度贴吧，和 TikTok、Instagram、X、Reddit、YouTube、Facebook、LinkedIn、Threads、Telegram、Pinterest 放在同一个下拉框里。工作流里上一个节点在 Reddit 上看一个话题，下一个节点就能用同一个工具、同样的输出格式去小红书看同一个话题。

读取不需要你提供平台账号或 Cookie，只要一把 SocialToAI API Key。这把 Key 也能用在 SocialToAI 的 MCP 服务器和 REST API 上，脚本、AI 客户端和这个插件共用一份余额。

- 源码：https://github.com/socialtoai/dify-plugin-socialtoai
- API 文档：https://socialtoai.com/zh/docs/
- 联系：listings@socialtoai.com

## 工具

| 工具 | 做什么 |
| --- | --- |
| 搜索内容 | 在一个平台上按关键词搜帖子或视频：链接、正文、作者、互动数、时间。 |
| 内容详情 | 按链接或 ID 读一条帖子或视频，可附带字幕文本。 |
| 读评论 | 一条帖子或视频下的评论，评论者做了匿名处理。 |
| 账号发布的内容 | 一个账号发过什么。 |
| 账号资料 | 一个账号的名字、简介、认证和粉丝数。 |
| 品牌口碑 | 一个品牌在最多 5 个平台上的口碑：正负面占比、被提得最多的点、互动最高的帖子和链接。先报价再运行。 |

每个工具的输出字段一样，下游节点不用管数据来自哪个平台：

- `items`：结果（帖子、评论或账号），平台有链接的都带链接
- `count`：返回了几条
- `cost_credits`：这次调用扣了多少积分
- `has_more`、`next_cursor`：把 `next_cursor` 填回 `cursor` 读下一页

完整返回也在工具的 `json` 输出里。

## 安装和配置

1. 拿一把 API Key。新账号送 100 积分，不用绑卡：[注册 SocialToAI](https://socialtoai.com/sign-in/?utm_source=dify-marketplace&utm_medium=plugin)，然后在控制台的 API Keys 里创建 Key。
2. 在 Dify 插件市场安装 **SocialToAI**。
3. 打开插件，点 **授权**，粘贴 Key。保存时用一个免费接口（`GET /v1/account`）校验，不扣积分；Key 不对会原样显示 API 的报错。

## 怎么用

**在 Agent 里**：把要用的工具加进去，模型会从下拉框里选平台，填关键词、链接或账号。可以这样问：

- “在 Reddit 和小红书上搜最近一周关于升降桌的帖子，列出大家在抱怨什么。”
- “读这条 TikTok 视频下的评论，按问题归类。”
- “这个 X 账号最近发了什么？”
- “给 Notion 在 TikTok 和 Reddit 上的品牌口碑报个价，我同意再运行。”

**在工作流里**：加一个工具节点，选平台，把 `items` 接到 LLM、代码或迭代节点。要多读几页，就在 `has_more` 为 true 时循环，把 `next_cursor` 填进 `cursor`。

**品牌口碑** 默认只报价（`mode` = `quote`，免费）。把 `mode` 设成 `run` 才运行，最多扣报价里的积分。大一点的运行可能先返回 `status: running` 和一个 `handle`：只填 `handle` 再调一次品牌口碑就能读结果，免费，保留 24 小时。

**账号** 可以填主页链接、用户名或 ID。`account_type` 用 `auto` 会自己判断；平台分不清时指定 `username`、`id` 或 `url`。

## 凭证和计费

- 只要一个凭证：SocialToAI API Key，以 `Authorization: Bearer <key>` 发送。
- 预付积分，美元计价，按次计费。多数调用 2 积分，少数平台更贵，价目见 https://socialtoai.com/zh/platforms/ 。品牌口碑每个平台 16 积分起。
- 失败不扣。每个工具都有 `max_cost_credits`（单次最多积分）：超过就不运行、不扣费，并告诉你要多少。
- 出错时原样返回 SocialToAI 的错误码和说明（比如 `invalid_params`、`insufficient_balance`、`not_found`），以及扣了多少、请求 ID。

## 网络要求

插件只向一个地址发 HTTPS 请求：`api.socialtoai.com`（已在 `network.domains` 里声明）。Dify 实例需要能访问外网，不涉及代理、Base URL 或别的端点。API 一次请求最长约 40 秒；更久的运行插件会再轮询约 95 秒。

## 隐私

插件本身不存任何数据。你的输入只发给 `api.socialtoai.com`，用来完成这次调用。详见 [PRIVACY.md](../PRIVACY.md)。
