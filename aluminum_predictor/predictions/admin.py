from django.contrib import admin
from .models import Prediction

@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = ('raw_material', 'predicted_yield', 'predicted_wastage', 'predicted_recycle', 'created_at')
