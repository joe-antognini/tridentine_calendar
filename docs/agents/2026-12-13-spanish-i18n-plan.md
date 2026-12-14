# Plan to Extend i18n Coverage to Spanish (`es`) in `tridentine_calendar`

## 1. Codebase & Architecture Summary

`tridentine_calendar` uses a **Polymorphic Language Strategy Pattern** under `tridentine_calendar/i18n/`:

- `i18n/base.py`: Defines `BaseLanguageStrategy` (abstract formatting methods, CSV/URL loaders, default template-based helpers, and `Gender` enum).
- `i18n/factory.py`: Maps language codes in `STRATEGIES` (`'en'`, `'fr'`, `'ja'`) and exposes `get_strategy()` / `register_strategy()`.
- `i18n/translator.py`: Public `Translator` facade delegating to the active strategy and exposing `Translator.TEMPLATES`.
- `i18n/strategies/`: Concrete strategy classes (`EnglishStrategy`, `FrenchStrategy`, `JapaneseStrategy`).
- `i18n/fr/` & `i18n/ja/`: UTF-8 CSV lexicons and Wikipedia URL mappings.
- `cli.py`: Exposes `--lang` with `choices=['en', 'ja', 'fr']`.

Because `FrenchStrategy` already models a Romance language with articles, contractions, grammatical gender, and plural agreement, it serves as the closest architectural template for `SpanishStrategy`.

### Translatable Data Inventory (Baseline)

| Dataset / Resource | Count | Notes |
| :--- | :---: | :--- |
| `fixed_feasts_ferias_et_al.json` | 273 dates | Fixed-date feasts, ferias, and non-liturgical events |
| `movable_feasts_ferias_et_al.json` | 59 entries | Movable feasts and Sundays |
| `seasons.json` | 13 entries | Liturgical seasons |
| Unique `name` keys across JSONs | 371 | `fr/feasts_seasons.csv` covers 478 rows (includes variants) |
| Unique saintly `titles` | 22 | e.g., `Abbot`, `Doctor of the Church`, `Virgin and Martyr` |
| Liturgical `color` values | 6 | `Black`, `Green`, `Red`, `Rose`, `Violet`, `White` |
| Liturgical `rank` classes | 3 | `1`, `2`, `3` (rank `4` is commemoration) |
| Unique URLs across JSONs | 851 | `fr/wikipedia_urls.csv` maps 346 `en.wikipedia.org` URLs |

---

## 2. Implementation Plan

### Phase 1: Spanish Lexicon & Data Files (`tridentine_calendar/i18n/es/`)

Create a new `tridentine_calendar/i18n/es/` directory with UTF-8 CSV files matching the schema of `i18n/fr/`:

1. **`__init__.py`**: Empty package marker (consistent with `i18n/fr/__init__.py`).
2. **`class_lexicon.csv`** (`field,en,es`):
   - `class,1,I clase`
   - `class,2,II clase`
   - `class,3,III clase`
3. **`color_lexicon.csv`** (`field,en,es`):
   - `Black -> Negro`, `Green -> Verde`, `Red -> Rojo`, `Rose -> Rosa`, `Violet -> Morado` (traditional liturgical Spanish), `White -> Blanco`.
4. **`titles_lexicon.csv`** (`en,es,notes`):
   - Translate all 22+ titles using masculine singular defaults (e.g., `Abbot -> abad`, `Apostle -> apóstol`, `Bishop -> obispo`, `Confessor -> confesor`, `Doctor of the Church -> doctor de la Iglesia`, `Martyr -> mártir`, `Pope -> papa`, `Virgin -> virgen`, `Virgin and Martyr -> virgen y mártir`, `Widow -> viuda`).
5. **`feasts_seasons.csv`** (`en,es`):
   - Translate all 478 rows from `i18n/fr/feasts_seasons.csv` and cross-check against all 371 unique `name` keys in the JSON files to ensure zero untranslated fallbacks.
   - Include definite articles where idiomatic in Spanish (e.g., `Advent -> el Adviento`, `Lent -> la Cuaresma`, `Epiphany -> la Epifanía`, `Ascension -> la Ascensión`, `Christmas -> la Navidad`, `Ash Wednesday -> el Miércoles de Ceniza`), while keeping article-free forms where standard (`Pentecost -> Pentecostés`, `Christ the King -> Cristo Rey`).
6. **`wikipedia_urls.csv`** (`en,es`):
   - Map the 346 `en.wikipedia.org` URLs (using `i18n/fr/wikipedia_urls.csv` as the candidate list) to their `es.wikipedia.org` equivalents.
   - Validate all mapped URLs using the existing `scripts/check_wikipedia_urls.py` tool.

---

### Phase 2: `SpanishStrategy` (`tridentine_calendar/i18n/strategies/spanish.py`)

Create `SpanishStrategy(BaseLanguageStrategy)` with `lang_code = 'es'`.

#### 2.1 Templates, Ordinals, Weekdays, and Core Overrides

- **`TEMPLATES`**:
  - `feast_full_name`: `'la fiesta de {name}'`
  - `commemoration_full_name`: `'la conmemoración de {name}'`
  - `basilica_full_name`: `'la fiesta de {name}'`
  - `basilica_commemoration_full_name`: `'la conmemoración de {name}'`
  - `vigil_full_name`: `'la vigilia de la fiesta de {name}'`
  - `vigil_generic_full_name`: `'{name}'`
  - `ordinal_sunday_full_name`: `'{ordinal} domingo de {season}'`
  - `ordinal_sunday_after_full_name`: `'{ordinal} domingo después de {event}'`
  - `last_sunday_full_name`: `'Último domingo después de {event}'`
  - `feria_in_lent`: `'{weekday} de la {ordinal} semana de Cuaresma'`
  - `feria_after_ash_wednesday`: `'{weekday} después del Miércoles de Ceniza'`
  - `feria_in_passion_week`: `'{weekday} de la semana de Pasión'`
  - `class_feria`: `'{name} es una {type} de {rank}.'`
  - `liturgical_color`: `'El color litúrgico es el {color}.'`
  - `outranking`: `'{feast} es omitida.'`
  - `outranking_this_year`: `'Este año, {feast} es omitida.'`
  - `holy_day`: `'{name} es día de precepto.'`
  - `no_special_liturgy`: `'{name} no tiene liturgia especial.'`
  - `today_is_commemoration`: `'Hoy es una conmemoración.'`
  - `lent_commemoration`: `'Como {feast} cae durante la Cuaresma, ordinariamente se celebrará solo como conmemoración durante la misa de {feria}.'`
  - `more_info`: `'Más información sobre {name}:'`
  - `types`: `{'feast': 'fiesta', 'feria': 'feria'}`
  - `today`: `'Hoy'`, `this_feast`: `'Esta fiesta'`, `this_feria`: `'Esta feria'`
  - `calendar_name`: `'Calendario Tridentino'`
  - `calendar_desc`: `'Calendario litúrgico según las rúbricas católicas romanas de 1962.'`
- **`ORDINALS` (1–27)**:
  - Default masculine forms with apocopation for 1 and 3 before `domingo` (`1: 'primer'`, `2: 'segundo'`, `3: 'tercer'`, ..., `27: 'vigésimo séptimo'`).
  - Override `get_ordinal(n, gender=Gender.FEMININE)` for `1 -> 'primera'` and `3 -> 'tercera'` (used by `format_feria_in_lent` for `primera semana de Cuaresma`).
- **`WEEKDAYS`**:
  - `Monday -> Lunes`, `Tuesday -> Martes`, `Wednesday -> Miércoles`, `Thursday -> Jueves`, `Friday -> Viernes`, `Saturday -> Sábado`, `Sunday -> Domingo`.
- **`CORE_OVERRIDES`**:
  - `Epiphany -> la Epifanía`, `Pentecost -> Pentecostés`, `Easter -> Pascua`, `Advent -> el Adviento`, `Lent -> la Cuaresma`, `Ascension -> la Ascensión`.

#### 2.2 Spanish-Specific Morphosyntactic Rules

1. **Contractions (`_contract`)**:
   - Spanish does not use apostrophe elision, so `_contract()` is much simpler than French.
   - Deduplicate adjacent articles (`el el -> el`, `la la -> la`, `el la -> la`, `la el -> el`).
   - Apply mandatory prepositional contractions: `de el -> del` and `a el -> al` (case-sensitive on lowercase `el` so proper nouns like `El Salvador` remain intact, while handling `de El` only where appropriate).
2. **Gender & Plurality Detection (`_is_feminine`, `_is_plural`)**:
   - `_is_plural`: detect prefixes `('Los ', 'los ', 'Las ', 'las ', 'Santos ', 'Santas ', 'SS. ')` after stripping `'» '` and `'› '`.
   - `_is_feminine`: detect prefixes `('Santa ', 'Santas ', 'Sta. ', 'Stas. ', 'Nuestra Señora', 'la ')` and distinguish masculine Sundays (`'domingo' in name.lower()` or `name.lower().startswith('el ')`).
3. **Title Inflection (`format_titles`)**:
   - **Feminine singular**: handle irregular/gendered forms (`abad -> abadesa`, `emperador -> emperatriz`, `rey -> reina`; `mártir`, `virgen`, and `penitente` are invariable in the singular).
   - **Pluralization (`_pluralize_es_title`)**: split on `' y '` and `' de '` (mirroring `FrenchStrategy._pluralize_fr_title`), pluralizing the head noun:
     - Vowel-ending: add `-s` (`obispo -> obispos`, `papa -> papas`, `viuda -> viudas`).
     - Consonant-ending: add `-es` (`abad -> abades`, `apóstol -> apóstoles`, `confesor -> confesores`, `doctor -> doctores`, `mártir -> mártires`).
     - Accent/orthographic shifts: `virgen -> vírgenes`.
4. **Agreement in Sentence Templates**:
   - `format_class_feria`: if `_is_plural(name)`, replace `' es una '` with `' son '` and pluralize `type` (`fiestas` / `ferias`).
   - `format_outranking`: adjust `' es '` -> `' son '` for plurals and `'omitida.'` -> `'omitido.'` / `'omitidos.'` / `'omitidas.'` based on gender and number.
   - `format_holy_day`: if `_is_plural(name)`, replace `' es '` with `' son '` and `'día'` with `'días'`.
   - `format_no_special_liturgy`: if `_is_plural(name)`, replace `' no tiene '` with `' no tienen '`.
5. **Formatting Hooks**:
   - `format_feast_full_name`: mirror `FrenchStrategy.format_feast_full_name`, checking `'domingo'`, `'fiesta'`, `'vigilia'`, and `la Fiesta ` prefixes, applying `make_initial__the__lowercase` and `self._contract()`.
   - `format_lent_commemoration`: lowercase `feria_name`, prepend `'el '` if no leading article is present, and pass through `self._contract()` (producing `'durante la misa del miércoles de la segunda semana de Cuaresma'`).
   - `format_fifth_sunday_of_easter`: format as `'{ordinal} domingo después de {event}'` (`Quinto domingo después de Pascua`).
   - `format_ics_summary`: translate, apply `_contract()`, and capitalize the first character.
   - `localize_urls`: map `en.wikipedia.org` links via `self.wikipedia_urls` and retain `es.wikipedia.org` links, dropping unmapped English-only URLs.

---

### Phase 3: Registry, Facade, CLI, and Packaging

1. **`tridentine_calendar/i18n/strategies/__init__.py`**: Export `SpanishStrategy` in `__all__`.
2. **`tridentine_calendar/i18n/factory.py`**: Add `'es': SpanishStrategy` to `STRATEGIES`.
3. **`tridentine_calendar/i18n/translator.py`**: Add `'es': SpanishStrategy.TEMPLATES` to `Translator.TEMPLATES`.
4. **`tridentine_calendar/cli.py`**: Update `--lang` `choices=['en', 'ja', 'fr', 'es']` and help string.
5. **Packaging follow-up (`setup.py` / `MANIFEST.in`)**: Currently `setup.py` lists only `packages=['tridentine_calendar']` and `MANIFEST.in` includes only `tridentine_calendar/*.json`. Updating `setup.py` to discover subpackages (`find_packages()`) and `MANIFEST.in` to include `tridentine_calendar/i18n/**/*.csv` ensures `i18n/es/*.csv` (alongside `fr` and `ja`) are bundled in wheel/sdist builds.

---

### Phase 4: Testing & Verification

1. **New Spanish Unit Tests (`tridentine_calendar/tests/test_es_localization.py`)**:
   - Contractions (`de el -> del`, `a el -> al`, double-article cleanup, preserving `El Salvador`).
   - Title inflection (`vírgenes y mártires`, `obispos y confesores`, `doctores de la Iglesia`, `abades`).
   - Gender/number agreement in `format_outranking`, `format_class_feria`, `format_holy_day`, `format_no_special_liturgy`.
   - Ordinal apocopation (`primer domingo` vs. `primera semana de Cuaresma`).
   - Wikipedia URL localization (`es.wikipedia.org` filtering and mapping).
2. **Extend Shared Strategy Tests (`tridentine_calendar/tests/test_i18n_strategies.py`)**:
   - Add `'es'` assertions to `test_get_strategy`, `test_translator_facade_backward_compatibility`, `test_strategy_season_formatting`, `test_strategy_today_and_this_day`, `test_outranking_capitalization`, and the `to_ical()` `PRODID` / `X-WR-CALNAME` loop.
   - Note: `test_all_i18n_csvs_have_unique_en_keys` automatically discovers and validates all `i18n/es/*.csv` files.
3. **Lexicon Completeness Check**:
   - Add a test verifying that every `name`, `title`, and `color` in `fixed_feasts_ferias_et_al.json`, `movable_feasts_ferias_et_al.json`, and `seasons.json` exists in `i18n/es/`.
4. **Link & End-to-End Verification**:
   - Run `python3 scripts/check_wikipedia_urls.py tridentine_calendar/i18n/es/wikipedia_urls.csv --columns es` to confirm all Spanish Wikipedia links resolve.
   - Run `tridentine_calendar --lang es --output /tmp/es_2026.ics 2026` and inspect sample events across Advent, Lent, Eastertide, and fixed saints' feasts.
