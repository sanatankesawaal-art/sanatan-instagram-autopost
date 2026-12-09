# सनातन के सवाल: Instagram auto-post

Every day at 7:00 AM IST, GitHub Actions publishes the next carousel from `posts/` to Instagram
and records it in `posts/published.txt`.

Setup: repo must be public (Instagram fetches the images from raw.githubusercontent.com),
and the secret `IG_TOKEN` must hold an Instagram User access token with
`instagram_content_publish` (Instagram API with Unified Login, graph.facebook.com).

Test now: Actions → Daily Instagram post → Run workflow (optionally a post number).
