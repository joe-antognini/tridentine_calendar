import datetime as dt

from tridentine_calendar.i18n.strategies.french import FrenchStrategy
from tridentine_calendar.tridentine_calendar import LiturgicalYear


def test_ordinals_huit_and_onze_do_not_elide():
    """French ordinals 8 and 11 (and 18, 28) must not elide to l'/d'."""
    strategy = FrenchStrategy()

    assert strategy._contract('le huitième dimanche') == 'le huitième dimanche'
    assert strategy._contract('le onzième dimanche') == 'le onzième dimanche'
    assert strategy._contract('de huitième') == 'de huitième'
    assert strategy._contract('de onzième') == 'de onzième'


def test_hungary_and_albert_elision_and_title():
    """Verify 'Hongrie' has no elision and 'Albert le Grand' keeps 'St'."""
    strategy = FrenchStrategy()

    assert strategy._contract('de Hongrie') == 'de Hongrie'
    assert strategy._contract('de l\'Hongrie') == 'de Hongrie'

    full_albert = strategy.format_feast_full_name(
        'St. Albert the Great', rank=2, titles=['Doctor'], is_feast=True
    )
    assert 'St Albert le Grand' in full_albert
    assert 'l\'Albert le Grand' not in full_albert


def test_feast_articles_and_contractions():
    """Verify definite articles and contractions in French feast formatting."""
    strategy = FrenchStrategy()

    assert 'la fête de la Conversion de St Paul' in strategy.format_feast_full_name(
        'Conversion of St. Paul', rank=2, is_feast=True
    )
    assert 'la fête de la Décollation' in strategy.format_feast_full_name(
        'The Beheading of John the Baptist', rank=2, is_feast=True
    )
    assert 'la fête du Christ-Roi' in strategy.format_feast_full_name(
        'Christ the King', rank=1, is_feast=True
    )


def test_feast_starting_with_fete_and_peter_pence():
    """Verify feasts starting with 'Fête' and Peter's Pence formatting."""
    strategy = FrenchStrategy()

    cross_name = strategy.format_feast_full_name(
        'Roodmas', rank=2, is_feast=True
    )
    assert (
        cross_name.startswith('La Fête de la Croix')
        or 'la Fête de la Croix' in cross_name
    )
    assert 'fête de la fête' not in cross_name.lower()

    class_desc = strategy.format_class_feria(
        'La Fête de la Croix', rank=2, is_feast=True
    )
    assert class_desc.startswith('La Fête de la Croix est ')

    outranked_desc = strategy.format_outranking(
        'La Fête de la Croix', 'quinzième dimanche après la Pentecôte', False
    )
    assert outranked_desc == 'Cette année, la Fête de la Croix est omise.'

    peter_pence = strategy.format_ics_summary("Peter's Pence")
    assert (
        peter_pence == 'le Denier de Saint-Pierre'
        or 'Denier de Saint-Pierre' in peter_pence
    )


def test_liturgical_year_2026_fr_spot_checks():
    """End-to-end check on 2026 French calendar entries for elision regressions."""
    cal_2026 = LiturgicalYear(2026, lang='fr')
    ics_text = cal_2026.to_ical().to_ical().decode('utf-8', errors='ignore')

    for bad_snippet in (
        "L'huitième",
        "l'huitième",
        "L'onzième",
        "l'onzième",
        "de l'Hongrie",
        "l'Albert le Grand",
        "de Le Christ-Roi",
        "de Denier de Saint-Pierre",
    ):
        assert (
            bad_snippet not in ics_text
        ), f"Found ungrammatical snippet: {bad_snippet}"


def test_french_saint_pairs_no_apostrophe_before_et():
    """Saint pairs must use ' et ' without an apostrophe attached to 'et'."""
    strategy = FrenchStrategy()

    cyrille_methode = strategy.format_feast_full_name(
        'SS. Cyril and Methodius', rank=3, is_feast=True
    )
    assert 'Cyrille et Méthode' in cyrille_methode
    assert "Cyrill'et" not in cyrille_methode

    corneille_cyprien = strategy.format_feast_full_name(
        'Pope Cornelius & St. Cyprian', rank=3, is_feast=True
    )
    assert 'Corneille et St Cyprien' in corneille_cyprien
    assert "Corneill'et" not in corneille_cyprien


def test_french_calendar_july_7_and_sept_16_no_et_apostrophe():
    """End-to-end check on July 7 and Sept 16 in French for 'et' typos."""
    cal_2026 = LiturgicalYear(2026, lang='fr')

    for target_date in (dt.date(2026, 7, 7), dt.date(2026, 9, 16)):
        day_texts = []
        for idx, event in enumerate(cal_2026[target_date]):
            day_texts.append(event.name)
            day_texts.append(event.full_name(capitalize=True))
            day_texts.append(
                event.generate_description(
                    html_formatting=False, ranking_feast=(idx == 0)
                )
            )
        combined = '\n'.join(day_texts)
        assert (
            "'et " not in combined
        ), f"Found apostrophe before 'et' on {target_date}: {combined}"
        assert (
            "’et " not in combined
        ), f"Found curly apostrophe before 'et' on {target_date}: {combined}"


def test_contract_word_boundaries_start_and_mid_string():
    """Contractions work at start or mid-string without corrupting word endings."""
    strategy = FrenchStrategy()

    # Beginning of string
    assert strategy._contract('le le jour') == 'le jour'
    assert strategy._contract('la la fête') == 'la fête'
    assert strategy._contract('le la fête') == 'la fête'
    assert strategy._contract('la le jour') == 'le jour'
    assert strategy._contract("l'l'Avent") == "l'Avent"
    assert strategy._contract("le l'Avent") == "l'Avent"
    assert strategy._contract("la l'Épiphanie") == "l'Épiphanie"
    assert strategy._contract('de du Christ') == 'du Christ'
    assert strategy._contract('de des Apôtres') == 'des Apôtres'
    assert strategy._contract("de l'l'Avent") == "de l'Avent"

    # Middle of string (must preserve preceding space)
    assert strategy._contract('pour le le jour') == 'pour le jour'
    assert strategy._contract('pour la la fête') == 'pour la fête'
    assert strategy._contract('fête de du Christ') == 'fête du Christ'
    assert strategy._contract('fête de des Apôtres') == 'fête des Apôtres'
    assert strategy._contract("fête de l'l'Avent") == "fête de l'Avent"

    # Words ending in 'le', 'la', 'de' must not be corrupted
    assert strategy._contract('belle leçon') == 'belle leçon'
    assert strategy._contract('villa laïque') == 'villa laïque'
    assert strategy._contract('monde entier') == 'monde entier'
    assert strategy._contract('belle église') == 'belle église'


def test_format_more_info_lowercases_initial_article():
    """Mid-sentence feast names in 'more_info' must not have a capitalized article."""
    strategy = FrenchStrategy()

    michaelmas = strategy.format_feast_full_name(
        'Michaelmas', rank=1, is_feast=True
    )
    assert michaelmas == 'la Fête de la Saint-Michel'
    assert (
        strategy.format_more_info(michaelmas)
        == "Plus d'informations sur la Fête de la Saint-Michel :"
    )
    assert (
        strategy.format_more_info('La Fête de la Saint-Michel')
        == "Plus d'informations sur la Fête de la Saint-Michel :"
    )
    assert (
        strategy.format_more_info('La Fête-Dieu')
        == "Plus d'informations sur la Fête-Dieu :"
    )


def test_feast_template_lowercases_article_in_translated_name():
    """Articles in translated feast names are lowercased inside 'la fête de {name}'."""
    strategy = FrenchStrategy()

    assert (
        strategy.format_feast_full_name("St. Peter's Chair", rank=2, is_feast=True)
        == 'la fête de la Chaire de St Pierre'
    )
    assert (
        strategy.format_feast_full_name('Fourteen Holy Helpers', rank=4, is_feast=True)
        == 'la commémoraison des Quatorze Saints Auxiliaires'
    )


def test_easter_and_pentecost_week_ferias_french():
    """Easter and Pentecost weekdays format as 'le <weekday> ...'."""
    cal_2026 = LiturgicalYear(2026, lang='fr')

    easter_monday = cal_2026[dt.date(2026, 4, 6)][0]
    assert easter_monday.full_name(capitalize=False) == 'le lundi de Pâques'
    assert easter_monday.full_name(capitalize=True) == 'Le lundi de Pâques'
    desc = easter_monday.generate_description()
    assert 'Le lundi de Pâques est une férie de Ire classe.' in desc
    assert 'fête de' not in desc

    pentecost_monday = cal_2026[dt.date(2026, 5, 25)][0]
    assert pentecost_monday.full_name(capitalize=False) == 'le lundi de la Pentecôte'
    assert 'Le lundi de la Pentecôte est une férie de Ire classe.' in (
        pentecost_monday.generate_description()
    )


def test_lent_commemoration_uses_du_and_lowercase_weekday():
    """Lent commemorations use 'pendant la messe du <lowercase weekday> ...'."""
    strategy = FrenchStrategy()
    result = strategy.format_lent_commemoration(
        'la fête de St Casimir',
        'Lundi de la première semaine de Carême',
    )
    assert (
        'pendant la messe du lundi de la première semaine de Carême.' in result
    )

    cal_2026 = LiturgicalYear(2026, lang='fr')
    casimir = cal_2026[dt.date(2026, 3, 4)][0]
    assert (
        'pendant la messe du mercredi de la deuxième semaine de Carême.'
        in casimir.generate_description()
    )


def test_stigmata_of_st_francis_has_no_confessor_title():
    """September 17 (Stigmata of St. Francis) must not have a '(confesseurs)' tag."""
    cal_2026 = LiturgicalYear(2026, lang='fr')
    stigmata = cal_2026[dt.date(2026, 9, 17)][0]
    assert 'confesseur' not in stigmata.full_name().lower()
