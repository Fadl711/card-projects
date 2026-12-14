"""
Centralized Card Layout Configuration.
All visual element coordinates and physical print dimensions live here so any
future card-template adjustment requires editing only this file.

Standard CR80 Card Dimensions:
- Width:  85.6 mm
- Height: 53.98 mm
- Target DPI: 300
- Raster Canvas: 1011 x 638 pixels
"""

CARD_WIDTH_MM = 85.6
CARD_HEIGHT_MM = 53.98
PRINT_DPI = 300
RASTER_WIDTH = 1011
RASTER_HEIGHT = 638

DEFAULT_TEXT_COLOR = '#0F2440'
ACCENT_GOLD_COLOR = '#B8964C'

# Coordinates calibrated on 1011 x 638 canvas
FRONT_LAYOUT = {
    'photo_box': (71, 246, 278, 501),          # (left, top, right, bottom)
    'photo_corner_radius': 14,
    'signature_box': (74, 514, 274, 566),
    # Optional custom organization logo slot in top-left emblem area (disabled unless uploaded)
    'logo_box': (52, 34, 212, 194),
    'fields': {
        'name_en': {
            'x': 468,
            'y': 266,
            'max_width': 474,
            'font_size': 21,
            'bold': True,
            'align': 'left',
        },
        'name_ar': {
            'x': 940,
            'y': 305,
            'max_width': 472,
            'font_size': 22,
            'bold': True,
            'align': 'right',
        },
        'classes': {
            'x': 468,
            'y': 344,
            'max_width': 194,
            'font_size': 19,
            'bold': True,
            'align': 'left',
        },
        'blood_group': {
            'x': 852,
            'y': 344,
            'max_width': 90,
            'font_size': 20,
            'bold': True,
            'align': 'left',
        },
        'gender': {
            'x': 468,
            'y': 384,
            'max_width': 194,
            'font_size': 19,
            'bold': False,
            'align': 'left',
        },
        'dob': {
            'x': 756,
            'y': 384,
            'max_width': 186,
            'font_size': 19,
            'bold': False,
            'align': 'left',
        },
        'address': {
            'x': 468,
            'y': 423,
            'right_x': 940,
            'max_width': 472,
            'font_size': 18,
            'bold': False,
            'align': 'auto',
        },
        'issue_date': {
            'x': 468,
            'y': 462,
            'max_width': 194,
            'font_size': 18,
            'bold': False,
            'align': 'left',
        },
        'expiry_date': {
            'x': 834,
            'y': 462,
            'max_width': 110,
            'font_size': 18,
            'bold': True,
            'align': 'left',
        },
        'serial_number': {
            'x': 468,
            'y': 501,
            'max_width': 400,
            'font_size': 20,
            'bold': True,
            'align': 'left',
        },
    },
}

BACK_LAYOUT = {
    'barcode_box': (112, 38, 898, 120),
    'serial_number': {
        'x': 184,
        'y': 176,
        'max_width': 280,
        'font_size': 20,
        'bold': True,
    },
    'qr_box': (782, 337, 952, 507),
    # Coordinates for small gold/navy accredited-class markers on the back table
    'class_markers': {
        'A': (42, 267),
        'A1': (42, 307),
        'B': (42, 349),
        'B1': (42, 391),
        'C': (42, 433),
        'C1': (42, 474),
        'D': (42, 516),
        'D1': (383, 267),
        'BE': (383, 307),
        'C1E': (383, 349),
        'CE': (383, 391),
        'D1E': (383, 433),
        'DE': (383, 474),
    },
}

