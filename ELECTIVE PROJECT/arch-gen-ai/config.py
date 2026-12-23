from typing import Final

OLLAMA_URL: Final = "http://localhost:11434/api/generate"
MODEL_NAME: Final = "gemma:2b"
REQUEST_TIMEOUT: Final = 10
EXPORT_DIR: Final = "exports"

COMPATIBLE_DESIGNS: Final = {
    "Geodesic Dome Truss": [
        "Botanical conservatory glass dome",
        "Planetarium & science center exhibition dome",
        "Eco-resort geodesic glamping skylight",
        "Radar & weather station protective radome"
    ],
    "Diagrid Structural Facade": [
        "High-rise office tower exterior exoskeleton",
        "Seismic-resistant skyscraper curtain wall",
        "Tapered luxury hotel structural tower",
        "Modern museum twisting atrium facade"
    ],
    "Space-Frame Roof Truss": [
        "International airport terminal long-span roof",
        "Olympic stadium clear-span roof canopy",
        "Convention center column-free exhibition hall",
        "Industrial logistics hub roof grid"
    ],
    "Islamic Mashrabiya Screen": [
        "Middle Eastern museum sun-shading facade",
        "Thermal-buffer perforated balcony screen",
        "Cultural center geometric courtyard partition",
        "Passive-cooling office solar louver wall"
    ],
    "Modular Coffered Ceiling": [
        "Concrete waffle-slab auditorium ceiling",
        "Acoustic concert hall sound-diffusing ceiling",
        "Grand library reading room coffered soffit",
        "Government hall monumental grid ceiling"
    ],
    "Arched Barrel Vault Truss": [
        "Public railway station arched steel vault",
        "Historic market hall glass-and-iron roof",
        "Indoor botanical walkway barrel canopy",
        "Aircraft hangar long-span steel arch"
    ],
    "Hyperbolic Paraboloid Shell": [
        "Thin-shell concrete outdoor amphitheater roof",
        "Open-air beach pavilion saddle canopy",
        "Modern chapel timber-grid hyperbolic roof",
        "Botanical garden tensioned saddle shelter"
    ],
    "Cantilevered Pergola Canopy": [
        "Cantilevered steel transit hub entrance canopy",
        "Modern museum drop-off overhang shelter",
        "Stadium spectator grandstand cantilevered roof",
        "Rooftop terrace architectural shade pergola"
    ]
}

PATTERN_TYPES: Final = list(COMPATIBLE_DESIGNS.keys())

LOAD_SCENARIOS: Final = {
    "Light Canopy / Facade (150 kN)": 150,
    "Standard Roof & Wind Load (450 kN)": 450,
    "Heavy Snow / Rooftop Garden (900 kN)": 900,
    "Extreme Public Stadium Crowd (1500 kN)": 1500
}

PARAM_BOUNDS: Final = {
    "iterations": (8, 56),
    "angle": (20, 150),
    "size": (50, 150),
    "step": (2, 12),
    "layers": (1, 4),
    "sides": (3, 10)
}

THEME: Final = {
    "bg_dark": "#11111b",
    "bg_panel": "#1e1e2e",
    "bg_card": "#28283d",
    "accent_blue": "#89b4fa",
    "accent_green": "#a6e3a1",
    "accent_red": "#f38ba8",
    "accent_yellow": "#f9e2af",
    "text_main": "#cdd6f4",
    "text_muted": "#a6adc8"
}