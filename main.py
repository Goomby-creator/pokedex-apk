import io
import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image as KivyImage
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

# Proporzioni da telefono (verticale)
Window.size = (400, 740)

ALL_TYPES = [
    "normal", "fire", "water", "electric", "grass", "ice",
    "fighting", "poison", "ground", "flying", "psychic", "bug",
    "rock", "ghost", "dragon", "dark", "steel", "fairy"
]
TYPE_IT = {
    "normal": "Normale",
    "fire": "Fuoco",
    "water": "Acqua",
    "electric": "Elettro",
    "grass": "Erba",
    "ice": "Ghiaccio",
    "fighting": "Lotta",
    "poison": "Veleno",
    "ground": "Terra",
    "flying": "Volante",
    "psychic": "Psico",
    "bug": "Coleottero",
    "rock": "Roccia",
    "ghost": "Spettro",
    "dragon": "Drago",
    "dark": "Buio",
    "steel": "Acciaio",
    "fairy": "Folletto",
}
TYPE_CACHE = {}


def get_pokemon(name_or_id: str) -> dict | None:
    query = name_or_id.strip().lower()
    if not query:
        return None

    url = f"https://pokeapi.co/api/v2/pokemon/{query}"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return None


def fetch_sprite_texture(sprite_url: str | None):
    if not sprite_url:
        return None
    try:
        resp = requests.get(sprite_url, timeout=10)
        resp.raise_for_status()
        img_data = io.BytesIO(resp.content)
        core_img = CoreImage(img_data, ext="png")
        return core_img.texture
    except Exception:
        return None


def get_type_relations(type_name: str) -> dict:
    if type_name in TYPE_CACHE:
        return TYPE_CACHE[type_name]

    resp = requests.get(f"https://pokeapi.co/api/v2/type/{type_name}", timeout=10)
    resp.raise_for_status()
    relations = resp.json()["damage_relations"]

    multipliers = {t: 1.0 for t in ALL_TYPES}
    for item in relations.get("double_damage_from", []):
        multipliers[item["name"]] *= 2.0
    for item in relations.get("half_damage_from", []):
        multipliers[item["name"]] *= 0.5
    for item in relations.get("no_damage_from", []):
        multipliers[item["name"]] = 0.0

    TYPE_CACHE[type_name] = multipliers
    return multipliers


def translate_type(type_name: str) -> str:
    return TYPE_IT.get(type_name, type_name).capitalize()


def format_pokemon_text(data: dict) -> str:
    pokemon_id = data.get("id", "?")
    name = str(data.get("name", "sconosciuto")).capitalize()
    types = [
        item["type"]["name"]
        for item in data.get("types", [])
        if "type" in item and "name" in item["type"]
    ]

    combined = {t: 1.0 for t in ALL_TYPES}
    for p_type in types:
        rel = get_type_relations(p_type)
        for atk_type, mult in rel.items():
            if combined[atk_type] == 0.0 or mult == 0.0:
                combined[atk_type] = 0.0
            else:
                combined[atk_type] *= mult

    types_it = [translate_type(t) for t in types]
    weaknesses = []
    resistances = []
    immunities = []

    for atk_type, mult in combined.items():
        atk_it = translate_type(atk_type)
        if mult == 0.0:
            immunities.append(f"{atk_it} (0x)")
        elif mult > 1.0:
            weaknesses.append(f"{atk_it} ({mult:g}x)")
        elif mult < 1.0:
            resistances.append(f"{atk_it} ({mult:g}x)")

    lines = [
        f"Numero: #{pokemon_id}",
        f"Nome: {name}",
        f"Tipi: {', '.join(types_it) if types_it else 'Nessuno'}",
        f"Debolezze: {', '.join(weaknesses) if weaknesses else 'Nessuna'}",
        f"Resistenze: {', '.join(resistances) if resistances else 'Nessuna'}",
        f"Immunità: {', '.join(immunities) if immunities else 'Nessuna'}",
    ]
    return "\n".join(lines)


class SpriteBox(BoxLayout):
    """Riquadro azzurro chiaro che mostra l'immagine vera del Pokémon."""

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=180, padding=8, **kwargs)
        with self.canvas.before:
            Color(0.76, 0.91, 0.99, 1)
            self.bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[18])

        self.bind(pos=self._update_rect, size=self._update_rect)

        self.image_widget = KivyImage(allow_stretch=True, keep_ratio=True)
        self.status_label = Label(
            text="Immagine Pokémon",
            color=(0.10, 0.25, 0.45, 1),
            bold=True,
            size_hint_y=None,
            height=24
        )
        self.add_widget(self.image_widget)
        self.add_widget(self.status_label)

    def _update_rect(self, _instance, _value):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

    def set_status(self, text: str):
        self.image_widget.texture = None
        self.status_label.text = text

    def set_sprite(self, texture, pokemon_name: str):
        if texture is not None:
            self.image_widget.texture = texture
            self.status_label.text = pokemon_name
        else:
            self.image_widget.texture = None
            self.status_label.text = "Immagine non disponibile"


class InfoCard(BoxLayout):
    """Card chiara con bordi arrotondati per i dati del Pokémon."""

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=14, **kwargs)
        with self.canvas.before:
            Color(1.0, 0.98, 0.94, 1)
            self.card_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[18])

        self.bind(pos=self._update_rect, size=self._update_rect)

        self.label = Label(
            text="Scrivi un nome o un numero e premi Cerca!",
            color=(0.16, 0.16, 0.24, 1),
            halign="left",
            valign="top"
        )
        self.label.bind(size=self._update_text_size)
        self.add_widget(self.label)

    def _update_rect(self, _instance, _value):
        self.card_rect.pos = self.pos
        self.card_rect.size = self.size

    def _update_text_size(self, instance, value):
        instance.text_size = (value[0], None)


class PokedexUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=14, spacing=12, **kwargs)

        with self.canvas.before:
            Color(0.90, 0.22, 0.25, 1)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_bg, size=self._update_bg)

        title_label = Label(
            text="POKÉDEX DI GOOMBY",
            color=(1, 1, 1, 1),
            bold=True,
            font_size="20sp",
            size_hint_y=None,
            height=36
        )
        self.add_widget(title_label)

        search_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=46, spacing=8)
        self.search_input = TextInput(
            hint_text="Es. dialga o 483",
            multiline=False,
            background_color=(1, 1, 1, 1),
            foreground_color=(0.12, 0.12, 0.18, 1),
            cursor_color=(0.15, 0.55, 0.95, 1),
            padding=[10, 12]
        )
        self.search_input.bind(on_text_validate=self.on_search)

        self.search_button = Button(
            text="Cerca",
            bold=True,
            background_normal="",
            background_color=(0.14, 0.56, 0.96, 1),
            color=(1, 1, 1, 1),
            size_hint_x=None,
            width=96
        )
        self.search_button.bind(on_press=self.on_search)

        search_bar.add_widget(self.search_input)
        search_bar.add_widget(self.search_button)
        self.add_widget(search_bar)

        self.sprite_box = SpriteBox()
        self.add_widget(self.sprite_box)

        self.info_card = InfoCard()
        self.add_widget(self.info_card)

    def _update_bg(self, _instance, _value):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

    def on_search(self, _instance):
        query = self.search_input.text.strip()
        if not query:
            self.info_card.label.text = "Inserisci un nome o un numero valido."
            return

        self.info_card.label.text = "Caricamento in corso..."
        self.sprite_box.set_status("Caricamento immagine...")
        Clock.schedule_once(lambda _dt: self._load_pokemon(query), 0.05)

    def _load_pokemon(self, query: str):
        data = get_pokemon(query)
        if data is None:
            self.info_card.label.text = "Pokémon non trovato o errore di rete."
            self.sprite_box.set_status("Nessuna immagine")
            return

        try:
            self.info_card.label.text = format_pokemon_text(data)
            sprites = data.get("sprites") or {}
            sprite_url = sprites.get("front_default")
            texture = fetch_sprite_texture(sprite_url)
            self.sprite_box.set_sprite(texture, str(data.get("name", "")).capitalize())
        except requests.RequestException as exc:
            self.info_card.label.text = f"Errore durante il calcolo dei tipi: {exc}"
            self.sprite_box.set_status("Errore immagine")


class PokedexApp(App):
    def build(self):
        self.title = "Pokédex di Goomby"
        return PokedexUI()


if __name__ == "__main__":
    PokedexApp().run()
