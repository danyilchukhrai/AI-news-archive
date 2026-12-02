# AI news: private full-text archive

**Keep this repository private.** It holds complete copies of other publishers' articles for personal reading only. Don't make it public or share the zips.

Every Monday at 08:00 UTC, an hour after the public site (danyilchukhrai/AI-news) picks the week's 30 stories, this repository fetches the full text of each article and saves one zip in the `archive/` folder, for example `archive/ai-news-2026-W49-full-text.zip`.

Each text file in the zip has the title, link, source, date, topic, reading time and the full article text. Some articles can't be saved in full: sites with a paywall (such as The New York Times and Bloomberg) often show only the start of an article, and stories that came through Google News only have a redirect link. Those files say so and keep the link.

## Download a zip

Open the `archive` folder, click the zip for the week you want, then click the download button (or "Download raw file").

## Run it now

Click **Upload to Git** on your AI news site. The first time, it asks for a GitHub key: create a fine-grained key that only has access to this repository, with Actions set to "Read and write", and paste it in. The key stays in that browser only.

You can also open the Actions tab here, choose "Weekly full-text archive", and click "Run workflow" (optionally typing a week such as 2026-W49). It takes about a minute. Running it again in the same week replaces that week's zip with a fresh copy.
