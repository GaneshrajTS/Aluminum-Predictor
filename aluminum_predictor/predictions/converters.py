# predictions/converters.py

import re
from django.urls import register_converter

class FloatConverter:
    regex = r'\d+\.\d+'  # Matches floats like 12.34

    def to_python(self, value):
        return float(value)

    def to_url(self, value):
        return str(value)

# Register the converter
register_converter(FloatConverter, 'float')
