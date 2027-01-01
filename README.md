# FansCut Community

[Open Community in FansCut](https://fanscut.com/community/) to see which cuts you can make from your library.
Choose a poster here to see the recipe, the editions it uses and how to build it.

<p align="center">
  <a href="https://github.com/jhd3197/took"><img src="https://raw.githubusercontent.com/jhd3197/took/main/assets/poster.jpg" width="31%" alt="Took"></a>
  <a href="https://github.com/jhd3197/leaf"><img src="https://raw.githubusercontent.com/jhd3197/leaf/main/tv/art/poster.jpg" width="31%" alt="Leaf Cut"></a>
  <a href="https://github.com/jhd3197/waltz"><img src="https://raw.githubusercontent.com/jhd3197/waltz/main/assets/poster.jpg" width="31%" alt="Waltz"></a>
</p>

## Cuts in the index

| Open in FansCut | What you can make | What the main cut needs |
| --- | --- | --- |
| [Took](https://fanscut.com/community/jhd3197/took/) | Three films in one 5 h 12 min movie | [Film 1](https://www.themoviedb.org/movie/49051), [2](https://www.themoviedb.org/movie/57158) and [3](https://www.themoviedb.org/movie/122917), all Extended |
| [Leaf Cut](https://fanscut.com/community/jhd3197/leaf/) | [88 TV films](https://github.com/jhd3197/leaf/tree/main/tv) with optional opening and ending songs | Only the episodes for the film you pick, from the [first](https://thetvdb.com/?tab=series&id=78857) or [second](https://thetvdb.com/?tab=series&id=79824) series |
| [Waltz](https://fanscut.com/community/jhd3197/waltz/) | [25 songs from 17 animated films](https://github.com/jhd3197/waltz/blob/main/film-cuts.md) in five volumes | The five animated films in [Wild Horizons](https://github.com/jhd3197/waltz/blob/main/film-cuts.md#waltz-i---wild-horizons) |

[FansCut](https://github.com/jhd3197/FansCut) reads [the index](index.json) to show one card per project.
In FansCut 0.1.24 or newer, open **Leaf Cut** and choose a film by season, title or viewing order.
FansCut checks the episodes for that film. Older versions open the archived first volume.

For the other projects, look under **More from** for extra films and songs.
Each one has its own list of films or episodes.

The three projects host their own recipes and posters. Only [joined movies](#joined-movies) have their recipe here. The recipes contain timings and fingerprints so
FansCut can match the scenes in your own copies. No films, episodes, soundtracks or subtitles are included.

## Joined movies

These play whole films or episodes one after the other, as one movie. Each is one
small file in [`joined/`](joined), and FansCut offers it when the viewer has the films.

| Movie | What plays |
|---|---|
| Hike | Three films straight on, without the logos and credits in between |
| Stag | Eight films with an intermission before each one |
| Thaw | All 61 episodes of a show, without the openings, recaps and credits in between |

To add one, press **Save as a cut file** on its page in FansCut, and put the file in `joined/` under
its own name. Take the `title` and `note` out of each entry in `sources`, so no real names are
in it. Then add it to `joined` in `index.json` and to this table. FansCut 0.1.19 and newer read them.

## How FansCut uses it

- FansCut fetches
  `https://raw.githubusercontent.com/jhd3197/fanscut-community/main/index.json`
  (setting `community.index_url`) and keeps it for 10 minutes. If the fetch
  fails, it keeps showing the last list it had.
- Listing is read-only. A cut is installed only when someone presses
  **Install**: FansCut then reads `fanscut.json` from the cut's repo at its
  latest commit, and offers updates when that repo moves on.
- `community.index_url` can point at another index, such as a fork or a local
  `index.json`, to try out entries before they're published.

## Adding a cut

Did an AI agent make the cut with you? Ask it to share it. With the
[prompt FansCut gives you](https://fanscut.com/make-a-cut-with-ai/), it knows these
steps, and shows you what goes online first.

1. Put the cut in its own **public** GitHub repo, with these at the root:
   - `fanscut.json`: the recipe. Make it in FansCut (New cut from template, the
     editor, then Export). Run `fanscut recipe validate --file fanscut.json`.
   - `README.md`: what the cut is, which editions it was timed against, credits.
   - `outline.md` (optional): the scene list, in plain words.
2. Open a pull request here that adds one entry to `cuts` in `index.json` and a
   row to the table above.
3. CI runs `scripts/validate.py --online`. It checks the entry and that the
   repo is public with a `fanscut.json`. A private repo can't be listed:
   FansCut installs cuts without a GitHub token.

### An entry

```json
{
  "name": "Short name shown on the tile",
  "repo": "https://github.com/<owner>/<repo>",
  "kind": "merge",
  "category": "Fantasy",
  "tagline": "One line, up to 80 characters",
  "sources": [
    {"tmdb": 49051, "title": "Film 1", "edition": "Extended"},
    {"tmdb": 120, "title": "Film 2", "edition": "Extended", "optional": true}
  ],
  "variants": ["Book cut"]
}
```

- `kind`: `merge`, `supercut`, `order`, `canon`, `character`, `chronological` or `cut`.
- `sources`: what a viewer must own. Films use `tmdb`, shows use `tvdb`
  (plus `episodes` for how many it uses). The id finds the film, so `title` can
  stay "Film 1". Mark a source `optional` when only some variants need it.
- `category`: the Community category the cut goes on.
- `poster` (optional): an https image.
- `season` (optional): `christmas` or `halloween`, for Discover's seasonal shelf.
- `tag_rules` (optional): for a themed supercut, which tags pick the scenes.
  See below.

The full rules are in [`schema/index.schema.json`](schema/index.schema.json).

### Themed supercuts

`kind` may be `supercut`. For a tag-rule cut (a winter edition, a character
montage), add optional `tag_rules` so Discover can show what the cut contains
before anyone installs it. A documented example is
[`examples/winter-supercut.json`](examples/winter-supercut.json):

```json
{
  "name": "Snow Day",
  "repo": "https://github.com/example/snow-day",
  "kind": "supercut",
  "category": "Supercuts",
  "tagline": "Christmas or snow, in source order",
  "season": "christmas",
  "sources": [
    {"tmdb": 671, "title": "Film 1"}
  ],
  "tag_rules": {
    "tags_any": ["christmas", "snow"],
    "status": "accepted",
    "min_segment": 2.0
  }
}
```

- `tags_any` / `tags_all`: scene tags the cut keeps (any = union, all = intersection).
- `status`: which moments to use; default `accepted`.
- `found_by`, `min_segment`, `max_segment`: optional filters, same meaning as
  in FansCut's themed timeline builder.
- `season`: `christmas` or `halloween`, for Discover's seasonal shelf.

The `fanscut.json` in the cut repo is still the recipe FansCut installs.
`tag_rules` on the index is only a hint for the Discover gallery.

```bash
python scripts/validate.py            # the shape
python scripts/validate.py --online   # plus: every repo is public with a recipe
```

## Stars are votes

A star on a cut's own repo is a vote for it. `scripts/stars.py` counts them once a
day, and again when this list changes. FansCut shows them on each cut and puts the most
starred first. The counts are in
[`stars.json`](https://raw.githubusercontent.com/jhd3197/fanscut-community/stars/stars.json)
on the `stars` branch, which holds nothing else and is written over each time.

## Rules

- One franchise per cut. A cut stays inside one series or film collection.
- No media, ever: no video, audio, subtitles, thumbnails, logos or fonts, in
  this repo or in a cut's repo.
- Credit the fan editors whose work a cut follows, in the cut's README.

## License

The index and scripts are MIT. Each cut's repo carries its own license.
