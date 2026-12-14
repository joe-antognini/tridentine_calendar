import datetime as dt
from tridentine_calendar.i18n import Translator
from tridentine_calendar.tridentine_calendar import LiturgicalCalendar


def test_ja_translator_basic():
    translator = Translator(lang='ja')
    assert translator.translate('Monday') == '月曜日'
    assert translator.translate('Advent') == '待降節'
    assert translator.translate('White') == '白'
    assert translator.get_ordinal(1) == '第一'
    assert translator.get_ordinal(2) == '第二'


def test_ja_feast_full_name():
    translator = Translator(lang='ja')
    # Normal feast (Class III)
    assert translator.format_feast_full_name(
        'St. Hilary', 3) == '聖ヒラリオの祝日'
    # Feast with titles uses full-width parentheses without preceding space
    assert translator.format_feast_full_name(
        'St. Bibiana', 3, titles=['Virgin', 'Martyr']
    ) == '聖ビビアナ（童貞、殉教者）の祝日'
    # Redundant titles already present in the translated name are omitted
    assert translator.format_feast_full_name(
        'Pope Damasus I', 3, titles=['Pope', 'Confessor']
    ) == '聖ダマゾ一世教皇（証聖者）の祝日'
    assert translator.format_feast_full_name(
        'St. Mark', 2, titles=['Evangelist', 'Martyr']
    ) == '福音史家聖マルコ（殉教者）の祝日'
    assert translator.format_feast_full_name(
        'St. Anne', 2, titles=['Mother of the Blessed Virgin Mary']
    ) == '童貞聖マリアの御母、聖アンナの祝日'
    # St. Cecilia has matching full-width parentheses
    assert translator.translate('St. Cecilia') == '聖チェチリア（聖セシリア）'
    # Commemoration (Class IV)
    assert translator.format_feast_full_name(
        'St. Hilary', 4) == '聖ヒラリオの記念'
    # Feast that already starts with 'Feast' or '祝日'
    assert '祝日' in translator.format_feast_full_name('The Circumcision', 1)


def test_ja_titles():
    translator = Translator(lang='ja')
    titles = ['Bishop', 'Confessor', 'Doctor of the Church']
    assert translator.format_titles(titles) == '司教、証聖者、教会博士'


def test_ja_class_feria():
    translator = Translator(lang='ja')
    assert translator.format_class_feria(
        '今日', 1, True) == '今日は一級の祝日です。'
    assert translator.format_class_feria(
        'この平休日', 3, False) == 'この平休日は三級の平休日です。'


def test_ja_liturgical_calendar_output():
    cal = LiturgicalCalendar(2024, lang='ja')
    # Jan 1st 2024 is The Circumcision
    date = dt.date(2024, 1, 1)
    events = cal[date]
    assert len(events) > 0
    assert events[0].name == 'The Circumcision'
    desc = events[0].generate_description()
    assert '典礼色は白です。' in desc


def test_ja_local_feasts():
    # Feb 5 has Twenty-six Martyrs of Japan
    cal = LiturgicalCalendar(2024, lang='ja')
    date = dt.date(2024, 2, 5)
    events = cal[date]
    event_names = [e.name for e in events]
    assert 'Twenty-six Martyrs of Japan' in event_names
    twenty_six = next(e for e in events if e.name == 'Twenty-six Martyrs of Japan')
    assert '日本二十六聖人殉教者' in twenty_six.full_name()

    # Leap year (2024) movable local feast is on Feb 26
    feb26_events = [e.name for e in cal[dt.date(2024, 2, 26)]]
    assert 'Bls. Diogo de Carvalho & Companions' in feb26_events

    # Non-leap year (2023) movable local feast is on Feb 25
    cal_2023 = LiturgicalCalendar(2023, lang='ja')
    feb25_events = [e.name for e in cal_2023[dt.date(2023, 2, 25)]]
    assert 'Bls. Diogo de Carvalho & Companions' in feb25_events


def test_ja_st_mark_april_25_is_evangelist_not_pope():
    """April 25 St. Mark must be 福音史家聖マルコ, not overwritten by Oct 7 Pope Mark."""
    cal = LiturgicalCalendar(2026, lang='ja')
    apr25 = next(e for e in cal[dt.date(2026, 4, 25)] if e.name == 'St. Mark')
    assert '福音史家聖マルコ' in apr25.full_name()
    assert '教皇' not in apr25.full_name()

    oct7 = next(e for e in cal[dt.date(2026, 10, 7)] if e.name == 'Pope Mark')
    assert '聖マルコ教皇' in oct7.full_name()


def test_ja_newly_added_feasts_are_translated():
    """All requested feasts/observances have Japanese translations."""
    translator = Translator(lang='ja')
    names = [
        'Twelfth Night',
        "St. Peter's Chair",
        'Chair of Unity Octave',
        'St. Raymond of Peñafort',
        'Fat Thursday',
        'Shrove Monday',
        'Mardi Gras',
        'Vigil of the Ascension',
        'The Supplica (Our Lady of Pompeii)',
        'St. Dymphna',
        'St. Isidore the Farmer',
        'St. Columba',
        'St. Germaine Cousin',
        'St. Thomas More',
        'St. Veronica',
        'Fourteen Holy Helpers',
        'St. Rosalia',
        'St. Mary of Egypt',
        'St. Hildegard of Bingen',
        'St. Pio of Pietrelcina',
        'Our Lady of Walsingham',
        'Canadian Martyrs',
        'St. Francis Borgia',
        'St. Peter of Alcántara',
        'Halloween',
        'St. Cabrini',
    ]
    for name in names:
        assert translator.translate(name) != name, f'Missing translation for {name}'


def test_ja_separate_templates_for_ferias_vigils_sundays_observances():
    """Ferias, vigils, Sundays, and non-liturgical observances must not get の祝日."""
    translator = Translator(lang='ja')

    # Ferias (is_feast=False)
    ash_wed = translator.format_feast_full_name('Ash Wednesday', 1, is_feast=False)
    assert ash_wed == '灰の水曜日'
    assert translator.format_class_feria(ash_wed, 1, False) == (
        '灰の水曜日は一級の平休日です。'
    )

    ember = translator.format_feast_full_name('Advent Embertide', 2, is_feast=False)
    assert ember == '待降節の四季の斎日'
    assert translator.format_class_feria(ember, 2, False) == (
        '待降節の四季の斎日は二級の平休日です。'
    )

    # Vigils
    assert translator.format_feast_full_name('Vigil of Pentecost', 1) == (
        '聖霊降臨の大祝日の前日（徹夜）'
    )

    # Sundays
    assert translator.format_feast_full_name('Trinity Sunday', 1) == '三位一体の主日'

    # Devotional / folk observances (rank=None)
    assert translator.format_feast_full_name('Chair of Unity Octave', None) == (
        'キリスト教一致祈祷週間の記念日'
    )

    # Seasons
    assert translator.format_season_name('Christmastide') == '御降誕の祝日の期間'
    assert translator.format_season_name('Paschal Triduum') == '聖なる過越の三日間'
    assert translator.format_season_name('Shrovetide') == '謝肉祭の期間'


def test_ja_wikipedia_url_localization():
    """Japanese strategy maps English Wikipedia URLs and drops English-only links."""
    from tridentine_calendar.tridentine_calendar import LiturgicalCalendarEventUrl

    trans = Translator('ja')
    raw_urls = [
        'https://www.fisheaters.com/customs1.html',
        {'url': 'https://www.newadvent.org/cathen/11063b.htm', 'description': 'x'},
        'https://en.wikipedia.org/wiki/Advent',
        'https://en.wikipedia.org/wiki/Nonexistent_Unmapped_Page',
        'https://ja.wikipedia.org/wiki/%E3%82%A2%E3%83%89%E3%83%99%E3%83%B3%E3%83%88',
    ]
    localized = trans.localize_urls(raw_urls)
    assert len(localized) == 2
    assert all(
        url.startswith('https://ja.wikipedia.org/wiki/')
        for url in localized
    )

    url_obj = LiturgicalCalendarEventUrl.from_json(localized[0])
    assert url_obj.description == 'アドベント (Wikipedia)'

    # End-to-end calendar event description uses ja.wikipedia.org and drops English
    # links.
    cal = LiturgicalCalendar(2026, lang='ja')
    st_nicholas = next(
        e for e in cal[dt.date(2025, 12, 6)] if e.name == 'St. Nicholas'
    )
    desc = st_nicholas.generate_description()
    assert 'https://ja.wikipedia.org/wiki/' in desc
    assert 'https://en.wikipedia.org/' not in desc
    assert 'fisheaters.com' not in desc
    assert 'newadvent.org' not in desc
