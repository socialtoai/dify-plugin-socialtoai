# SocialToAI for Dify

Give your Dify agents and workflows public posts, comments and accounts from 19 platforms through one API key: Xiaohongshu (RedNote), Douyin, Weibo, Bilibili, Zhihu, Kuaishou, WeChat Articles, WeChat Channels and Baidu Tieba sit next to TikTok, Instagram, X, Reddit, YouTube, Facebook, LinkedIn, Threads, Telegram and Pinterest. A workflow that watches a topic on Reddit can read the same topic on Xiaohongshu in the next node, with the same tool and the same output shape.

Reading needs no platform account or cookie from you. You bring one SocialToAI API key; the same key also works with the SocialToAI MCP server and REST API, so a script, an AI client and this plugin share one balance.

- Source code: https://github.com/socialtoai/dify-plugin-socialtoai
- API docs: https://socialtoai.com/docs/
- Contact: listings@socialtoai.com

## Tools

| Tool | What it does |
| --- | --- |
| Search posts | Keyword search on one platform: posts or videos with link, text, author, numbers and time. |
| Post details | One post or video by its link or id, optionally with its transcript. |
| Read comments | The comments under one post or video; commenters are anonymised. |
| Account posts | What one account has published. |
| Account profile | One account's name, bio, verification and follower counts. |
| Brand buzz | What people say about a brand on up to 5 platforms: attitude shares, top themes, most-engaged posts with links. Priced before it runs. |

Every tool returns the same fields, so a downstream node does not care which platform it came from:

- `items`: the results (posts, comments or accounts), each with its link where the platform has one
- `count`: how many results came back
- `cost_credits`: the credits this call cost
- `has_more` and `next_cursor`: pass `next_cursor` back as `cursor` for the next page

The full answer is also in the tool's `json` output.

## Setup

1. Get an API key. New accounts get 100 free credits with no card: [sign up at SocialToAI](https://socialtoai.com/sign-in/?utm_source=dify-marketplace&utm_medium=plugin), then create a key in the console under API keys.
2. In Dify, install **SocialToAI** from the Marketplace.
3. Open the plugin, choose **Authorize**, and paste the key. The key is checked on save with a free call (`GET /v1/account`); checking it costs no credits. A wrong key is refused with the API's own message.

## Usage

**In an Agent.** Add the tools you need. The model picks the platform from the dropdown list and fills in the keyword, link or account. Example prompts:

- "Search Reddit and Xiaohongshu for posts about standing desks from the last week and list the complaints."
- "Read the comments under this TikTok video and group them by question."
- "What has this X account posted lately?"
- "Quote Brand buzz for Notion on TikTok and Reddit, tell me the price, then run it if I agree."

**In a workflow.** Add a tool node, choose the platform, and map `items` into an LLM, code or iteration node. To read more pages, loop while `has_more` is true and pass `next_cursor` as `cursor`.

**Brand buzz** answers its price first by default (`mode` = `quote`, free). Set `mode` to `run` to run it; it costs at most the quoted price. A large run may answer `status: running` with a `handle`: call Brand buzz again with only `handle` to read the result, free, for 24 hours.

**Accounts.** Give a profile link, a username or an id. `account_type` = `auto` works out which one it is; set it to `username`, `id` or `url` when a platform needs it said.

## Credentials and pricing

- One credential: your SocialToAI API key, sent as `Authorization: Bearer <key>`.
- Prepaid credits, priced in US dollars, paid per call. Most calls cost 2 credits; some platforms cost more, as listed at https://socialtoai.com/platforms/. Brand buzz starts at 16 credits a platform.
- Failed calls are free. Each tool has a `max_cost_credits` setting: a call that would cost more is refused for free and the answer says the price.
- Errors come back with SocialToAI's own error code and message (for example `invalid_params`, `insufficient_balance`, `not_found`), what it cost and the request id.

## Connection requirements

The plugin makes HTTPS requests to one host only, `api.socialtoai.com` (declared in `network.domains`). It needs outbound internet access from your Dify instance; no proxy, base URL or other endpoint is involved. A request can take up to about 40 seconds on the API side; longer runs are polled for up to about 95 seconds.

## Privacy

The plugin stores nothing. Your inputs go to `api.socialtoai.com` only to answer your call. See [PRIVACY.md](PRIVACY.md).

## License

MIT
