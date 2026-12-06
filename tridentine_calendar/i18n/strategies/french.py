"""French language strategy."""

import re
from typing import Any, List, Optional
import urllib.parse

from tridentine_calendar.i18n.base import BaseLanguageStrategy
from tridentine_calendar.i18n.base import Gender
from tridentine_calendar.utils import make_initial__the__lowercase


class FrenchStrategy(BaseLanguageStrategy):
    """Localization strategy for French."""

    lang_code = 'fr'

    TEMPLATES = {
        'feast_full_name': 'la fête de {name}',
        'commemoration_full_name': 'la commémoraison de {name}',
        'basilica_full_name': 'la fête de {name}',
        'basilica_commemoration_full_name': (
            'la commémoraison de {name}'),
        'vigil_full_name': 'la vigile de la fête de {name}',
        'vigil_generic_full_name': '{name}',
        'ordinal_sunday_full_name': '{ordinal} dimanche de {season}',
        'ordinal_sunday_after_full_name': '{ordinal} dimanche après {event}',
        'last_sunday_full_name': 'Dernier dimanche après {event}',
        'feria_in_lent': '{weekday} de la {ordinal} semaine de Carême',
        'feria_after_ash_wednesday': '{weekday} après le Mercredi des Cendres',
        'feria_in_passion_week': '{weekday} de la semaine de la Passion',
        'class_feria': '{name} est une {type} de {rank}.',
        'liturgical_color': 'La couleur liturgique est le {color}.',
        'outranking': '{feast} est omise.',
        'outranking_this_year': 'Cette année, {feast} est omise.',
        'holy_day': '{name} est un jour d\'obligation.',
        'no_special_liturgy': '{name} n\'a pas de liturgie spéciale.',
        'today_is_commemoration': 'Aujourd\'hui, c\'est une commémoraison.',
        'lent_commemoration': (
            'Puisque {feast} tombe pendant le Carême, elle sera ordinairement '
            'célébrée seulement comme une commémoraison pendant la messe de '
            '{feria}.'),
        'more_info': 'Plus d\'informations sur {name} :',
        'types': {'feast': 'fête', 'feria': 'férie'},
        'today': 'Aujourd\'hui',
        'this_feast': 'Cette fête',
        'this_feria': 'Cette férie',
        'calendar_name': 'Messe traditionnelle',
        'calendar_desc': (
            'Calendrier liturgique utilisant les rubriques de 1962 de '
            'l\'Église catholique romaine.'),
    }

    ORDINALS = {
        1: 'premier', 2: 'deuxième', 3: 'troisième', 4: 'quatrième',
        5: 'cinquième', 6: 'sixième', 7: 'septième', 8: 'huitième',
        9: 'neuvième', 10: 'dixième', 11: 'onzième', 12: 'douzième',
        13: 'treizième', 14: 'quatorzième', 15: 'quinzième',
        16: 'seizième', 17: 'dix-septième', 18: 'dix-huitième',
        19: 'dix-neuvième', 20: 'vingtième', 21: 'vingt-et-unième',
        22: 'vingt-deuxième', 23: 'vingt-troisième', 24: 'vingt-quatrième',
        25: 'vingt-cinquième', 26: 'vingt-sixième', 27: 'vingt-septième',
    }

    WEEKDAYS = {
        'Monday': 'Lundi', 'Tuesday': 'Mardi', 'Wednesday': 'Mercredi',
        'Thursday': 'Jeudi', 'Friday': 'Vendredi', 'Saturday': 'Samedi',
        'Sunday': 'Dimanche'
    }

    CORE_OVERRIDES = {
        'Epiphany': "l'Épiphanie",
        'Pentecost': 'la Pentecôte',
        'Easter': 'Pâques',
        'Advent': "l'Avent",
        'Lent': 'le Carême',
        'Ascension': "l'Ascension",
    }

    def _load_data(self) -> None:
        self.templates = dict(self.TEMPLATES)
        self.ordinals = dict(self.ORDINALS)
        self.weekdays = dict(self.WEEKDAYS)

        self._load_csv('i18n/fr/feasts_seasons.csv', 'en', 'fr')
        self._load_csv('i18n/fr/titles_lexicon.csv', 'en', 'fr')
        self._load_csv('i18n/fr/color_lexicon.csv', 'en', 'fr')
        self._load_csv('i18n/fr/class_lexicon.csv', 'en', 'fr')
        self._load_wikipedia_urls('i18n/fr/wikipedia_urls.csv')

        for en, fr in self.CORE_OVERRIDES.items():
            self.translations[en] = fr

    def localize_urls(self, raw_urls: List[Any]) -> List[Any]:
        """Return only French Wikipedia URLs mapped from English Wikipedia entries."""
        localized: List[Any] = []
        for elem in raw_urls:
            url = elem['url'] if isinstance(elem, dict) else elem
            if url in self.wikipedia_urls:
                localized.append(self.wikipedia_urls[url])
            elif urllib.parse.urlparse(url).netloc == 'fr.wikipedia.org':
                localized.append(elem)
        return localized

    def _contract(self, text: str) -> str:
        """Apply French contractions and elisions."""
        # This prevents contractions from being applied to 'et'
        text = text.replace(' et ', '__FR_ET__')

        # Clean up any double articles that might have been introduced
        double_articles = (
            (r'(?:^|(?<=\s))le le(?=\s|$)', 'le'),
            (r'(?:^|(?<=\s))la la(?=\s|$)', 'la'),
            (r'(?:^|(?<=\s))le la(?=\s|$)', 'la'),
            (r'(?:^|(?<=\s))la le(?=\s|$)', 'le'),
            (r"(?:^|(?<=\s))l'l'", "l'"),
            (r"(?:^|(?<=\s))le l'", "l'"),
            (r"(?:^|(?<=\s))la l'", "l'"),
        )
        for pattern, replacement in double_articles:
            text = re.sub(pattern, replacement, text)

        # Contractions (handle 'Le' -> 'du' as well as 'le' -> 'du')
        text = re.sub(r'(?:^|(?<=\s))de Le(?=\s|$)', 'du', text)
        text = re.sub(r'(?:^|(?<=\s))de le(?=\s|$)', 'du', text)
        text = re.sub(r'(?:^|(?<=\s))de les(?=\s|$)', 'des', text)
        text = re.sub(r'\bde la Dimanche\b', 'du Dimanche', text)

        # Protect words that should not trigger elision
        protected = {
            'huitième': '__HUITIEME__',
            'Huitième': '__HUITIEME_CAP__',
            'onzième': '__ONZIEME__',
            'Onzième': '__ONZIEME_CAP__',
            'Hongrie': '__HONGRIE__',
            'Halloween': '__HALLOWEEN__',
        }
        for token, placeholder in protected.items():
            text = text.replace(token, placeholder)

        # Elisions
        vowels = 'aeiouyàâéèêëîïôûùh'
        all_vowels = vowels + vowels.upper()
        text = re.sub(
            rf'(?:^|(?<=\s))de ([{all_vowels}])', r"de l'\1", text
        )

        # Special cases for le/la
        text = re.sub(
            rf'(?:^|(?<=\s))(?:le|la) ([{all_vowels}])', r"l'\1", text
        )

        # Restore protected words
        for token, placeholder in protected.items():
            text = text.replace(placeholder, token)

        # Repair any pre-existing bad elisions on protected words
        text = text.replace("de l'Hongrie", 'de Hongrie')
        text = text.replace("l'huitième", 'le huitième')
        text = text.replace("L'huitième", 'Le huitième')
        text = text.replace("l'onzième", 'le onzième')
        text = text.replace("L'onzième", 'Le onzième')
        text = text.replace('de Halloween', "d'Halloween")
        text = text.replace('de halloween', "d'halloween")
        text = text.replace("de l'Halloween", "d'Halloween")
        text = text.replace("de l'halloween", "d'halloween")

        # Final cleanup
        final_cleanups = (
            (r'(?:^|(?<=\s))de du(?=\s|$)', 'du'),
            (r'(?:^|(?<=\s))de des(?=\s|$)', 'des'),
            (r"(?:^|(?<=\s))de l'l'", "de l'"),
            (r'(?:^|(?<=\s))de le(?=\s|$)', 'du'),
            (r'(?:^|(?<=\s))de les(?=\s|$)', 'des'),
        )
        for pattern, replacement in final_cleanups:
            text = re.sub(pattern, replacement, text)

        text = text.replace('__FR_ET__', ' et ')

        return text

    def _is_feminine(self, name: str) -> bool:
        cleaned = name.lstrip('» ').lstrip('› ').lstrip()
        return cleaned.startswith(('Ste ', 'Stes ', 'ste ', 'stes '))

    def _is_plural(self, name: str) -> bool:
        plural_prefixes = ('Les ', 'les ', 'Sts ', 'Stes ', 'sts ', 'stes ')
        return name.lstrip('» ').lstrip('› ').startswith(plural_prefixes)

    def get_ordinal(self, n: int, gender: Optional[Gender] = None) -> str:
        if n == 1 and gender == Gender.FEMININE:
            return 'première'
        return super().get_ordinal(n, gender=gender)

    def format_season_name(self, name: str) -> str:
        return self._contract(self.translate(name))

    def format_feria_in_lent(self, lent_week: int, weekday: str) -> str:
        """Format the name of a feria during Lent with feminine ordinal agreement."""
        ordinal = 'première' if lent_week == 1 else self.get_ordinal(lent_week)
        return self.templates['feria_in_lent'].format(
            ordinal=ordinal, weekday=weekday
        )

    def format_fifth_sunday_of_easter(self, ordinal: str, event_name: str) -> str:
        return self.templates['ordinal_sunday_full_name'].format(
            ordinal=ordinal, season=event_name
        )

    def format_ics_summary(self, name: str) -> str:
        ics_name = self.translate(name)
        if ics_name:
            ics_name = self._contract(ics_name)
            ics_name = ics_name[0].upper() + ics_name[1:]
        return ics_name

    def format_more_info(self, name: str) -> str:
        formatted_name = make_initial__the__lowercase(name)
        return self._contract(
            self.templates['more_info'].format(name=formatted_name)
        )

    def _pluralize_fr_title(self, title: str) -> str:
        """Pluralize a French title."""
        if not title:
            return title

        # Already-feminine 'martyre' -> 'martyres'
        if title == 'martyre':
            return 'martyres'

        parts = title.split(' et ')
        plural_parts = []
        for part in parts:
            subparts = part.split(' de ')
            if len(subparts) > 1:
                plural_parts.append(
                    subparts[0] + 's de ' + ' de '.join(subparts[1:]))
            else:
                plural_parts.append(part + 's')

        return ' et '.join(plural_parts)

    def format_titles(
        self,
        titles: List[str],
        plural: bool = False,
        feminine: bool = False,
    ) -> str:
        if not titles:
            return ''
        translated_titles = []
        for t in titles:
            translated = self.translate(t)
            if t.lower() == 'martyr' and feminine:
                translated = 'martyre'
            translated_titles.append(translated)

        if plural:
            translated_titles = [
                self._pluralize_fr_title(t) for t in translated_titles
            ]
        return ', '.join(translated_titles)

    def format_feast_full_name(
        self,
        name: str,
        rank: int,
        titles: Optional[List[str]] = None,
        is_feast: bool = True
    ) -> str:
        translated_name = self.translate(name)
        is_plural = self._is_plural(translated_name)

        if titles:
            is_feminine = self._is_feminine(translated_name)
            titles_str = self.format_titles(
                titles, plural=is_plural, feminine=is_feminine
            )
            if titles_str:
                titles_str_sing = self.format_titles(titles, plural=False)
                if (translated_name.endswith(f", {titles_str}")
                        or translated_name.endswith(f", {titles_str_sing}")):
                    pass
                else:
                    translated_name = f"{translated_name} ({titles_str})"

        is_generic_sunday = (
            'Sunday' in name or 'dimanche' in translated_name.lower())
        is_already_feast = (name.startswith('Feast')
                            or 'fête' in translated_name.lower()
                            or 'vigile' in translated_name.lower())

        if not is_feast:
            return translated_name

        if is_already_feast:
            if translated_name.startswith('Fête '):
                return self._contract('la ' + translated_name)
            return translated_name

        if is_generic_sunday:
            if translated_name.lower().startswith(('le ', "l'", 'la ', 'les ')):
                return translated_name
            return self._contract("le " + translated_name)

        template_key = (
            'feast_full_name' if rank != 4 else 'commemoration_full_name')
        template = self.templates[template_key]
        formatted_name = make_initial__the__lowercase(translated_name)

        return self._contract(template.format(name=formatted_name))

    def format_class_feria(self, name: str, rank: int, is_feast: bool) -> str:
        type_str = (self.templates['types']['feast'] if is_feast
                    else self.templates['types']['feria'])
        rank_str = self.translate(str(rank))
        template = self.templates['class_feria']
        if self._is_plural(name):
            template = template.replace(' est ', ' sont ')
        return template.format(name=name, rank=rank_str, type=type_str)

    def format_color(self, color: str) -> str:
        translated_color = self.translate(color.capitalize()).lower()
        return self.templates['liturgical_color'].format(color=translated_color)

    def format_outranking(
        self,
        feast: str,
        outranking_feast: str,
        is_fixed_outranked_by_fixed: bool
    ) -> str:
        template_key = (
            'outranking' if is_fixed_outranked_by_fixed
            else 'outranking_this_year')
        template = self.templates[template_key]
        is_plural = self._is_plural(feast)
        is_masculine = (
            'dimanche' in feast.lower() or feast.lower().startswith('le ')
        )
        if is_plural:
            template = template.replace(' est ', ' sont ')
            if is_masculine:
                template = template.replace(' omise.', ' omis.')
            else:
                template = template.replace(' omise.', ' omises.')
        elif is_masculine:
            template = template.replace(' omise.', ' omis.')

        if is_fixed_outranked_by_fixed:
            formatted_feast = feast[0].upper() + feast[1:] if feast else feast
        else:
            formatted_feast = make_initial__the__lowercase(feast)
        return template.format(
            feast=formatted_feast,
            outranking_feast=outranking_feast,
        )

    def format_holy_day(self, name: str) -> str:
        template = self.templates['holy_day']
        if self._is_plural(name):
            template = template.replace(' est ', ' sont ')
        return template.format(name=name)

    def format_no_special_liturgy(self, name: str) -> str:
        template = self.templates['no_special_liturgy']
        if self._is_plural(name):
            template = template.replace(" n'a pas ", " n'ont pas ")
        return template.format(name=name)

    def format_lent_commemoration(self, feast_name: str, feria_name: str) -> str:
        """Format Lent commemoration with lowercase weekday and definite article."""
        if feria_name:
            feria_name = feria_name[0].lower() + feria_name[1:]
            if not feria_name.startswith(('le ', 'la ', "l'", 'les ')):
                feria_name = 'le ' + feria_name
        return self._contract(
            self.templates['lent_commemoration'].format(
                feast=feast_name, feria=feria_name
            )
        )
