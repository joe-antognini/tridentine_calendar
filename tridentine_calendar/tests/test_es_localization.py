"""Tests for Spanish (es) localization and lexicon completeness."""

import csv
import datetime as dt
import json
from pathlib import Path

from tridentine_calendar.i18n import Translator
from tridentine_calendar.i18n.base import Gender


def test_es_contractions_and_double_articles():
    trans = Translator('es')
    assert trans._contract('la fiesta de el Señor') == 'la fiesta del Señor'
    assert trans._contract('ir a el templo') == 'ir al templo'
    # Preserve capitalized proper noun 'El Salvador'
    assert trans._contract('la fiesta de El Salvador') == 'la fiesta de El Salvador'
    # Deduplicate double articles
    assert trans._contract('el el Adviento') == 'el Adviento'
    assert trans._contract('la la Cuaresma') == 'la Cuaresma'


def test_es_ordinal_apocopation_and_gender():
    trans = Translator('es')
    assert trans.get_ordinal(1) == 'primer'
    assert trans.get_ordinal(3) == 'tercer'
    assert trans.strategy.get_ordinal(1, gender=Gender.FEMININE) == 'primera'
    assert trans.strategy.get_ordinal(3, gender=Gender.FEMININE) == 'tercera'
    assert (
        trans.format_feria_in_lent(1, 'Lunes')
        == 'Lunes de la primera semana de Cuaresma'
    )
    assert (
        trans.format_feria_in_lent(3, 'Miércoles')
        == 'Miércoles de la tercera semana de Cuaresma'
    )


def test_es_title_inflection():
    trans = Translator('es')
    assert trans.format_titles(['Bishop', 'Confessor']) == 'obispo, confesor'
    assert (
        trans.strategy.format_titles(['Virgin and Martyr'], plural=True, feminine=True)
        == 'vírgenes y mártires'
    )
    assert (
        trans.strategy.format_titles(['Bishop', 'Confessor'], plural=True)
        == 'obispos, confesores'
    )
    assert (
        trans.strategy.format_titles(['Doctor of the Church'], plural=True)
        == 'doctores de la Iglesia'
    )
    assert (
        trans.strategy.format_titles(['Abbot'], plural=False, feminine=True)
        == 'abadesa'
    )
    assert (
        trans.strategy.format_titles(['Abbot'], plural=True, feminine=False)
        == 'abades'
    )


def test_es_feast_full_name_and_titles():
    trans = Translator('es')
    assert (
        trans.format_feast_full_name('St. Hilary', 3, titles=['Bishop', 'Confessor'])
        == 'la fiesta de San Hilario (obispo, confesor)'
    )
    assert (
        trans.format_feast_full_name(
            'SS. Perpetua and Felicitas', 3, titles=['Martyr']
        )
        == 'la fiesta de Santas Perpetua y Felicidad (mártires)'
    )
    assert (
        trans.format_feast_full_name('St. Praxedes', 4)
        == 'la conmemoración de Santa Práxedes'
    )


def test_es_agreement_in_sentences():
    trans = Translator('es')
    assert (
        trans.format_class_feria('La fiesta de San José', 1, True)
        == 'La fiesta de San José es una fiesta de I clase.'
    )
    assert (
        trans.format_class_feria('Santos Pedro y Pablo', 1, True)
        == 'Santos Pedro y Pablo son fiestas de I clase.'
    )
    assert (
        trans.format_holy_day('La Navidad')
        == 'La Navidad es día de precepto.'
    )
    assert (
        trans.format_holy_day('Todos los Santos')
        == 'Todos los Santos son días de precepto.'
    )
    assert (
        trans.format_no_special_liturgy('Víspera de Todos los Santos')
        == 'Víspera de Todos los Santos no tiene liturgia especial.'
    )
    assert (
        trans.format_no_special_liturgy('Los Santos Inocentes')
        == 'Los Santos Inocentes no tienen liturgia especial.'
    )
    assert (
        trans.format_outranking(
            'la conmemoración de Santa Práxedes', 'la fiesta de San Lorenzo', True
        )
        == 'La conmemoración de Santa Práxedes es omitida.'
    )
    assert (
        trans.format_outranking(
            'el vigésimo segundo domingo después de Pentecostés',
            'la fiesta de Cristo Rey',
            False,
        )
        == 'Este año, el vigésimo segundo domingo después de Pentecostés es omitido.'
    )
    assert (
        trans.format_outranking(
            'Santos Abdon y Senén', 'la fiesta de San Ignacio', True
        )
        == 'Santos Abdon y Senén son omitidos.'
    )


def test_es_lent_commemoration_and_color():
    trans = Translator('es')
    assert (
        trans.format_color('Violet')
        == 'El color litúrgico es el morado.'
    )
    assert (
        trans.format_lent_commemoration(
            'la fiesta de San Patricio',
            'Miércoles de la segunda semana de Cuaresma',
        )
        == 'Como la fiesta de San Patricio cae durante la Cuaresma, ordinariamente '
           'se celebrará solo como conmemoración durante la misa del miércoles '
           'de la segunda semana de Cuaresma.'
    )


def test_es_wikipedia_url_localization():
    trans = Translator('es')
    raw_urls = [
        'https://www.fisheaters.com/customs1.html',
        {'url': 'https://www.newadvent.org/cathen/11063b.htm', 'description': 'x'},
        'https://en.wikipedia.org/wiki/Advent',
        'https://en.wikipedia.org/wiki/Nonexistent_Unmapped_Page',
    ]
    localized = trans.localize_urls(raw_urls)
    assert len(localized) == 1
    assert localized[0].startswith('https://es.wikipedia.org/wiki/')


def test_es_lexicon_completeness():
    pkg_root = Path(__file__).resolve().parents[1]
    es_dir = pkg_root / 'i18n' / 'es'

    with (pkg_root / 'fixed_feasts_ferias_et_al.json').open(encoding='utf-8') as f:
        fixed = json.load(f)
    with (pkg_root / 'movable_feasts_ferias_et_al.json').open(encoding='utf-8') as f:
        movable = json.load(f)
    with (pkg_root / 'seasons.json').open(encoding='utf-8') as f:
        seasons = json.load(f)

    names = set()
    titles = set()
    colors = set()

    for entries in fixed.values():
        for entry in entries:
            if 'name' in entry:
                names.add(entry['name'])
            titles.update(entry.get('titles', []))
            if 'color' in entry:
                colors.add(entry['color'])

    for name, entry in movable.items():
        names.add(name)
        titles.update(entry.get('titles', []))
        if 'color' in entry:
            colors.add(entry['color'])

    for name, entry in seasons.items():
        names.add(name)
        if 'color' in entry:
            colors.add(entry['color'])

    with (es_dir / 'feasts_seasons.csv').open(encoding='utf-8') as f:
        es_feasts = {r['en']: r['es'] for r in csv.DictReader(f)}
    with (es_dir / 'titles_lexicon.csv').open(encoding='utf-8') as f:
        es_titles = {r['en']: r['es'] for r in csv.DictReader(f)}
    with (es_dir / 'color_lexicon.csv').open(encoding='utf-8') as f:
        es_colors = {r['en']: r['es'] for r in csv.DictReader(f)}

    assert not (names - set(es_feasts.keys()))
    assert not (titles - set(es_titles.keys()))
    assert not (colors - set(es_colors.keys()))
    assert dt.date(2026, 12, 13)  # keep dt import used if needed
