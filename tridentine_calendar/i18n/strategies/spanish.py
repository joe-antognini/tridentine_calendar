"""Spanish language strategy."""

import re
from typing import Any, List, Optional
import urllib.parse

from tridentine_calendar.i18n.base import BaseLanguageStrategy
from tridentine_calendar.i18n.base import Gender
from tridentine_calendar.utils import make_initial__the__lowercase


class SpanishStrategy(BaseLanguageStrategy):
    """Localization strategy for Spanish."""

    lang_code = 'es'

    TEMPLATES = {
        'feast_full_name': 'la fiesta de {name}',
        'commemoration_full_name': 'la conmemoración de {name}',
        'basilica_full_name': 'la fiesta de {name}',
        'basilica_commemoration_full_name': 'la conmemoración de {name}',
        'vigil_full_name': 'la vigilia de la fiesta de {name}',
        'vigil_generic_full_name': '{name}',
        'ordinal_sunday_full_name': '{ordinal} domingo de {season}',
        'ordinal_sunday_after_full_name': '{ordinal} domingo después de {event}',
        'last_sunday_full_name': 'Último domingo después de {event}',
        'feria_in_lent': '{weekday} de la {ordinal} semana de Cuaresma',
        'feria_after_ash_wednesday': '{weekday} después del Miércoles de Ceniza',
        'feria_in_passion_week': '{weekday} de la semana de Pasión',
        'class_feria': '{name} es una {type} de {rank}.',
        'liturgical_color': 'El color litúrgico es el {color}.',
        'outranking': '{feast} es omitida.',
        'outranking_this_year': 'Este año, {feast} es omitida.',
        'holy_day': '{name} es día de precepto.',
        'no_special_liturgy': '{name} no tiene liturgia especial.',
        'today_is_commemoration': 'Hoy es una conmemoración.',
        'lent_commemoration': (
            'Como {feast} cae durante la Cuaresma, ordinariamente se celebrará '
            'solo como conmemoración durante la misa de {feria}.'
        ),
        'more_info': 'Más información sobre {name}:',
        'types': {'feast': 'fiesta', 'feria': 'feria'},
        'today': 'Hoy',
        'this_feast': 'Esta fiesta',
        'this_feria': 'Esta feria',
        'calendar_name': 'Calendario Tridentino',
        'calendar_desc': (
            'Calendario litúrgico según las rúbricas católicas romanas de 1962.'
        ),
    }

    ORDINALS = {
        1: 'primer', 2: 'segundo', 3: 'tercer', 4: 'cuarto', 5: 'quinto',
        6: 'sexto', 7: 'séptimo', 8: 'octavo', 9: 'noveno', 10: 'décimo',
        11: 'undécimo', 12: 'duodécimo', 13: 'decimotercer',
        14: 'decimocuarto', 15: 'decimoquinto', 16: 'decimosexto',
        17: 'decimoséptimo', 18: 'decimoctavo', 19: 'decimonoveno',
        20: 'vigésimo', 21: 'vigésimo primer', 22: 'vigésimo segundo',
        23: 'vigésimo tercer', 24: 'vigésimo cuarto', 25: 'vigésimo quinto',
        26: 'vigésimo sexto', 27: 'vigésimo séptimo',
    }

    WEEKDAYS = {
        'Monday': 'Lunes', 'Tuesday': 'Martes', 'Wednesday': 'Miércoles',
        'Thursday': 'Jueves', 'Friday': 'Viernes', 'Saturday': 'Sábado',
        'Sunday': 'Domingo',
    }

    CORE_OVERRIDES = {
        'Epiphany': 'la Epifanía',
        'Pentecost': 'Pentecostés',
        'Easter': 'Pascua',
        'Advent': 'el Adviento',
        'Lent': 'la Cuaresma',
        'Ascension': 'la Ascensión',
    }

    def _load_data(self) -> None:
        self.templates = dict(self.TEMPLATES)
        self.ordinals = dict(self.ORDINALS)
        self.weekdays = dict(self.WEEKDAYS)

        self._load_csv('i18n/es/feasts_seasons.csv', 'en', 'es')
        self._load_csv('i18n/es/titles_lexicon.csv', 'en', 'es')
        self._load_csv('i18n/es/color_lexicon.csv', 'en', 'es')
        self._load_csv('i18n/es/class_lexicon.csv', 'en', 'es')
        self._load_wikipedia_urls('i18n/es/wikipedia_urls.csv')

        for en, es in self.CORE_OVERRIDES.items():
            self.translations[en] = es

    def localize_urls(self, raw_urls: List[Any]) -> List[Any]:
        """Return only Spanish Wikipedia URLs mapped from English entries."""
        localized: List[Any] = []
        for elem in raw_urls:
            url = elem['url'] if isinstance(elem, dict) else elem
            if url in self.wikipedia_urls:
                localized.append(self.wikipedia_urls[url])
            elif urllib.parse.urlparse(url).netloc == 'es.wikipedia.org':
                localized.append(elem)
        return localized

    def _contract(self, text: str) -> str:
        """Apply Spanish prepositional contractions and article deduplication."""
        double_articles = (
            (r'(?:^|(?<=\s))el el(?=\s|$)', 'el'),
            (r'(?:^|(?<=\s))la la(?=\s|$)', 'la'),
            (r'(?:^|(?<=\s))el la(?=\s|$)', 'la'),
            (r'(?:^|(?<=\s))la el(?=\s|$)', 'el'),
        )
        for pattern, replacement in double_articles:
            text = re.sub(pattern, replacement, text)

        # Contract lowercase 'de el' -> 'del' and 'a el' -> 'al',
        # preserving capitalized proper nouns such as 'El Salvador'.
        text = re.sub(r'(?:^|(?<=\s))de el(?=\s|$)', 'del', text)
        text = re.sub(r'(?:^|(?<=\s))a el(?=\s|$)', 'al', text)
        text = re.sub(r'\bde la domingo\b', 'del domingo', text, flags=re.IGNORECASE)

        return text

    def _is_feminine(self, name: str) -> bool:
        """Return True if the Spanish feast name is grammatically feminine."""
        cleaned = name.lstrip('» ').lstrip('› ').lstrip()
        lower = cleaned.lower()
        if 'domingo' in lower or lower.startswith(('el ', 'los ', 'san ', 'santo ')):
            return False
        feminine_prefixes = (
            'Santa ', 'Santas ', 'Sta. ', 'Stas. ',
            'Nuestra Señora', 'la ', 'las ',
        )
        return cleaned.startswith(feminine_prefixes)

    def _is_plural(self, name: str) -> bool:
        """Return True if the Spanish feast name is grammatically plural."""
        cleaned = name.lstrip('» ').lstrip('› ').lstrip()
        if cleaned.startswith(('Santos ', 'Santas ', 'Los ', 'los ', 'Las ', 'las ',
                               'SS. ', 'Todos los ')):
            return True
        if ' y ' in cleaned and cleaned.startswith(('San ', 'Santa ')):
            return True
        return False

    def get_ordinal(self, n: int, gender: Optional[Gender] = None) -> str:
        """Return the localized Spanish ordinal with gender agreement."""
        if gender == Gender.FEMININE:
            if n == 1:
                return 'primera'
            if n == 3:
                return 'tercera'
            base = super().get_ordinal(n, gender=gender)
            if base.endswith('o'):
                return base[:-1] + 'a'
            return base
        return super().get_ordinal(n, gender=gender)

    def format_season_name(self, name: str) -> str:
        """Format a liturgical season name with Spanish contractions."""
        return self._contract(self.translate(name))

    def format_feria_in_lent(self, lent_week: int, weekday: str) -> str:
        """Format the name of a feria during Lent with feminine ordinal agreement."""
        ordinal = self.get_ordinal(lent_week, gender=Gender.FEMININE)
        return self.templates['feria_in_lent'].format(
            ordinal=ordinal, weekday=weekday
        )

    def format_fifth_sunday_of_easter(self, ordinal: str, event_name: str) -> str:
        """Format the 5th Sunday after Easter (Rogate Sunday)."""
        return self.templates['ordinal_sunday_after_full_name'].format(
            ordinal=ordinal, event=event_name
        )

    def format_ics_summary(self, name: str) -> str:
        """Format event summary for ICS calendar exports."""
        ics_name = self.translate(name)
        if ics_name:
            ics_name = self._contract(ics_name)
            ics_name = ics_name[0].upper() + ics_name[1:]
        return ics_name

    def format_more_info(self, name: str) -> str:
        """Format the 'More information' header with contractions."""
        formatted_name = make_initial__the__lowercase(name)
        return self._contract(
            self.templates['more_info'].format(name=formatted_name)
        )

    def _feminize_es_title(self, title: str) -> str:
        """Inflect a singular Spanish title to feminine where applicable."""
        irregular = {
            'abad': 'abadesa',
            'emperador': 'emperatriz',
            'rey': 'reina',
        }
        return irregular.get(title, title)

    def _pluralize_es_word(self, word: str) -> str:
        """Pluralize a single Spanish noun."""
        if word == 'virgen':
            return 'vírgenes'
        if word.endswith(('a', 'e', 'i', 'o', 'u', 'á', 'é', 'ó')):
            return word + 's'
        return word + 'es'

    def _pluralize_es_title(self, title: str) -> str:
        """Pluralize a Spanish saintly title, handling compound forms."""
        if not title:
            return title

        parts = title.split(' y ')
        plural_parts = []
        for part in parts:
            subparts = part.split(' de ')
            head = self._pluralize_es_word(subparts[0])
            if len(subparts) > 1:
                plural_parts.append(head + ' de ' + ' de '.join(subparts[1:]))
            else:
                plural_parts.append(head)

        return ' y '.join(plural_parts)

    def format_titles(
        self,
        titles: List[str],
        plural: bool = False,
        feminine: bool = False,
    ) -> str:
        """Format and join saintly titles with Spanish gender and number agreement."""
        if not titles:
            return ''
        translated_titles = []
        for t in titles:
            translated = self.translate(t)
            if feminine:
                translated = self._feminize_es_title(translated)
            translated_titles.append(translated)

        if plural:
            translated_titles = [
                self._pluralize_es_title(t) for t in translated_titles
            ]
        return ', '.join(translated_titles)

    def format_feast_full_name(
        self,
        name: str,
        rank: int,
        titles: Optional[List[str]] = None,
        is_feast: bool = True
    ) -> str:
        """Format the full display name of a feast or liturgical day."""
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
            'Sunday' in name or 'domingo' in translated_name.lower()
        )
        is_already_feast = (
            name.startswith('Feast')
            or 'fiesta' in translated_name.lower()
            or 'vigilia' in translated_name.lower()
        )

        if not is_feast:
            return translated_name

        if is_already_feast:
            if translated_name.startswith('Fiesta '):
                return self._contract('la ' + translated_name)
            return translated_name

        if is_generic_sunday:
            if translated_name.lower().startswith(('el ', 'la ', 'los ', 'las ')):
                return translated_name
            return self._contract('el ' + translated_name)

        template_key = (
            'feast_full_name' if rank != 4 else 'commemoration_full_name'
        )
        template = self.templates[template_key]
        formatted_name = make_initial__the__lowercase(translated_name)

        return self._contract(template.format(name=formatted_name))

    def format_class_feria(self, name: str, rank: int, is_feast: bool) -> str:
        """Format class description with singular/plural verb agreement."""
        type_str = (
            self.templates['types']['feast'] if is_feast
            else self.templates['types']['feria']
        )
        rank_str = self.translate(str(rank))
        template = self.templates['class_feria']
        if self._is_plural(name):
            template = template.replace(' es una ', ' son ')
            type_str = type_str + 's'
        return template.format(name=name, rank=rank_str, type=type_str)

    def format_color(self, color: str) -> str:
        """Format liturgical color announcement."""
        translated_color = self.translate(color.capitalize()).lower()
        return self.templates['liturgical_color'].format(color=translated_color)

    def format_outranking(
        self,
        feast: str,
        outranking_feast: str,
        is_fixed_outranked_by_fixed: bool
    ) -> str:
        """Format outranking announcement with gender and number agreement."""
        template_key = (
            'outranking' if is_fixed_outranked_by_fixed
            else 'outranking_this_year'
        )
        template = self.templates[template_key]
        is_plural = self._is_plural(feast)
        lower_feast = feast.lstrip('» ').lstrip('› ').lstrip().lower()
        is_masculine = (
            'domingo' in lower_feast
            or lower_feast.startswith(('el ', 'los ', 'santos ', 'san ', 'santo '))
        )
        if is_plural:
            template = template.replace(' es ', ' son ')
            if is_masculine:
                template = template.replace(' omitida.', ' omitidos.')
            else:
                template = template.replace(' omitida.', ' omitidas.')
        elif is_masculine:
            template = template.replace(' omitida.', ' omitido.')

        if is_fixed_outranked_by_fixed:
            formatted_feast = feast[0].upper() + feast[1:] if feast else feast
        else:
            formatted_feast = make_initial__the__lowercase(feast)
        return template.format(
            feast=formatted_feast,
            outranking_feast=outranking_feast,
        )

    def format_holy_day(self, name: str) -> str:
        """Format Holy Day of Obligation announcement."""
        template = self.templates['holy_day']
        if self._is_plural(name):
            template = template.replace(' es día ', ' son días ')
        return template.format(name=name)

    def format_no_special_liturgy(self, name: str) -> str:
        """Format no special liturgy announcement."""
        template = self.templates['no_special_liturgy']
        if self._is_plural(name):
            template = template.replace(' no tiene ', ' no tienen ')
        return template.format(name=name)

    def format_lent_commemoration(self, feast_name: str, feria_name: str) -> str:
        """Format Lent commemoration with lowercase weekday and definite article."""
        if feria_name:
            feria_name = feria_name[0].lower() + feria_name[1:]
            if not feria_name.startswith(('el ', 'la ', 'los ', 'las ')):
                feria_name = 'el ' + feria_name
        return self._contract(
            self.templates['lent_commemoration'].format(
                feast=feast_name, feria=feria_name
            )
        )
