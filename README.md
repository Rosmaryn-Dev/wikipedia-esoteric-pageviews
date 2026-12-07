# Esoteric Topics on Wikipedia: Daily Pageviews 2016-2026

Daily pageviews of 245 Wikipedia articles, from 1 January 2016 to 30 November 2026, in six language editions (German, English, Spanish, French, Italian, Portuguese). 185 series cover 33 esoteric and divination topics (astrology and the twelve signs, tarot, I Ching, numerology, alchemy, Kabbalah, Human Design, Reiki, chakras, feng shui and others). 60 series cover 10 control topics (astronomy, chemistry, mathematics, psychology, philosophy, religion, mythology, meditation, mindfulness, yoga), so that interest in esoteric subjects can be compared with interest in neighbouring scientific, scholarly and contemplative subjects. Every article is keyed to its Wikidata item, which makes the same topic comparable across languages.

Creator: Baptiste Oddos (Rosmaryn Library, https://library.rosmaryn.app). License: CC BY 4.0. Source data: Wikimedia Pageviews API (CC0).

## Files

| File | Rows | Content |
|---|---|---|
| `daily.csv.gz` | 959,389 | one row per article and day |
| `series.csv` | 245 | one row per article: creation date, first day in the file, number of days, total views |
| `collecte.py` | | script that rebuilds the dataset from the Wikimedia APIs (Python standard library only) |
| `baselines.py`, `baselines.json`, `baseline_per_series.csv` | | reference models and their scores |

## Variables (`daily.csv.gz`)

| Column | Type | Description |
|---|---|---|
| `date` | date (YYYY-MM-DD) | day, UTC |
| `wikidata` | string | Wikidata item of the topic (e.g. Q34362 for Astrology) |
| `topic` | categorical | English article title of the topic |
| `group` | categorical | `esoteric` or `control` |
| `lang` | categorical | Wikipedia language edition: de, en, es, fr, it, pt |
| `article` | string | article title in that edition |
| `desktop` | integer | views from desktop browsers |
| `mobile_app` | integer | views from the Wikipedia mobile apps |
| `mobile_web` | integer | views from mobile browsers |
| `total` | integer | sum of the three; the usual forecasting target |

Only human traffic is counted (`agent=user`); known crawlers are excluded by Wikimedia.

## Missing values and zeros

There are no missing cells. A series starts on the later of 2016-01-01 and the creation date of the article (first revision, MediaWiki API), so days before an article existed are absent rather than filled with zeros. After that date, a day without any recorded view is a true zero. Ten series start after 2016, either because the article was created later or because it was recreated under its current title; their first day is given in `series.csv`.

## Suggested tasks

- Univariate and global forecasting of daily views, with weekly and yearly seasonality.
- Hierarchical forecasting (topic within language, language within group).
- Cross-language comparison of the same topic, aligned on Wikidata items.
- Comparison of esoteric and control topics over ten years, including the 2020 shift to mobile.
- Detection of spikes linked to media events or calendar effects (for example the zodiac season of each sign).

## Reference models

Task: forecast `total` for the 91 days from 2026-09-01 to 2026-11-30, using only data up to 2026-08-31. Evaluated on the 244 series that have at least two years of training data. Lower is better.

| Model | sMAPE mean | sMAPE median | MASE mean | MASE median |
|---|---|---|---|---|
| Seasonal naive (last week repeated) | 30.64 | 25.03 | 0.789 | 0.509 |
| ETS (damped additive trend, weekly seasonality, log scale, last 3 years) | **27.18** | **23.03** | **0.665** | **0.431** |
| LightGBM, one global model, features lagged by at least 91 days | 31.33 | 25.68 | 0.775 | 0.532 |

MASE is scaled by the in-sample error of the weekly seasonal naive forecast. The untuned global gradient-boosting model does not beat simple local methods, which leaves room for better global and hierarchical approaches.

## Collection

Collected on 7 December 2026 with `collecte.py`: one request per article and access type to `wikimedia.org/api/rest_v1/metrics/pageviews/per-article/…/daily`, one request per article to the MediaWiki API for the date of the first revision, about four requests per second. Control-topic titles in each language come from the Wikidata sitelinks of the English article. Article titles are those in use in December 2026; views recorded under former titles before a page move are not included.

## Limitations

- Pageviews measure attention, not belief or practice.
- Article quality, length and visibility differ between language editions.
- Redirects are not aggregated: only views of the article title itself are counted.
- Wikimedia's bot filtering is imperfect; isolated spikes may come from automated traffic.

## Related dataset

An earlier, separate dataset by the same author gives monthly pageviews for the 33 esoteric topics only (185 series, January 2016 to October 2026): *Wikipedia pageviews of esoteric topics in six languages, 2016-2026*, Figshare, https://doi.org/10.6084/m9.figshare.35106571. The present dataset is distinct: daily resolution, access types, 60 control series, article creation dates and reference models.

## Citation

Oddos, B. (2026). Esoteric Topics on Wikipedia: Daily Pageviews 2016-2026. Rosmaryn Library. Licensed under CC BY 4.0.
