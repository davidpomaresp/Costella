# Song catalog

Every song used by Constela must be listed in `songs.csv` **before** it is used.
The audio files themselves live in `music/` and are **never committed** (see `.gitignore`).

| Column       | Meaning                                                      |
|--------------|--------------------------------------------------------------|
| `id`         | Short unique id, e.g. `001`                                  |
| `file_name`  | File name inside `music/`, e.g. `001_artist_title.wav`       |
| `title`      | Song title                                                   |
| `artist`     | Artist name                                                  |
| `license`    | Exact license, e.g. `CC BY 4.0`, `CC0`, `Public Domain`      |
| `source_url` | Page where the song and its license can be checked           |
| `added_on`   | Date added (YYYY-MM-DD)                                      |
| `notes`      | Anything else (attribution text required by the license...)  |

Only free licenses that allow this use (CC0, CC BY, CC BY-SA, Public Domain).
Avoid "NC"/"ND" licenses unless we have checked they are compatible with the demo.
