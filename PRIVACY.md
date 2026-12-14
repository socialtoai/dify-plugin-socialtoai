# Privacy Policy: SocialToAI plugin for Dify

This plugin connects Dify to the SocialToAI API so your agents and workflows can read publicly visible social media content.

## What the plugin collects

- **Your SocialToAI API key.** You enter it once when you authorize the plugin. Dify stores it as an encrypted secret credential; the plugin itself does not store, log or copy it anywhere. It is sent only in the `Authorization` header of requests to `api.socialtoai.com`.
- **Your tool inputs.** The platform, keywords, links, usernames or ids and options you give a tool are sent to `api.socialtoai.com` to answer that call.

The plugin does not collect any other user data: no names, email addresses, chat history, files or Dify workspace data.

## Where data is sent

Only to one third-party service, the SocialToAI API at `https://api.socialtoai.com` (declared in `network.domains`). No other host is contacted. SocialToAI's handling of requests is described in its privacy policy at https://socialtoai.com/privacy/ and its security page at https://socialtoai.com/security/.

## Storage and logging in the plugin

The plugin keeps no database, files, cache or logs of its own. Each call is sent, answered and returned to Dify; nothing is persisted by the plugin after the call ends. Results the API returns are kept by Dify the same way as any other tool output in your app's run history.

## What the results contain

Results are content that is publicly visible on the platforms: posts, comments and public account profiles. Commenters are anonymised. Reading needs no platform account or cookie from you.

## Retention and deletion

The plugin retains nothing. To stop all access, delete the API key in the SocialToAI console or remove the plugin's authorization in Dify. For questions about data held by SocialToAI, contact support@socialtoai.com.

## Contact

listings@socialtoai.com
