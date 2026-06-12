"""
Django Admin para Cases app
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from auditlog.admin import LogEntryAdmin
from auditlog.models import LogEntry
from .models import Case, CaseResult, CaseReview


@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = ['case_id', 'patient_code', 'status_badge', 'priority_badge', 
                   'sample_date', 'assigned_to', 'created_at']
    list_filter = ['status', 'priority', 'created_at', 'sample_date']
    search_fields = ['case_id', 'patient_code', 'wsi_filename']
    readonly_fields = ['created_at', 'updated_at', 'wsi_registered_at']
    
    fieldsets = (
        ('Identificación', {
            'fields': ('case_id', 'patient_code', 'patient_age')
        }),
        ('Información Clínica', {
            'fields': ('sample_date', 'sample_type', 'clinical_notes')
        }),
        ('WSI', {
            'fields': ('wsi_filename', 'wsi_path', 'wsi_registered_at')
        }),
        ('Estado y Asignación', {
            'fields': ('status', 'priority', 'created_by', 'assigned_to')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def status_badge(self, obj):
        colors = {
            'CREATED': 'gray',
            'WSI_REGISTERED': 'blue',
            'PROCESSING': 'orange',
            'COMPLETED': 'green',
            'REVIEWED': 'darkgreen',
            'FAILED': 'red',
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px;">{}</span>',
            colors.get(obj.status, 'gray'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Estado'
    
    def priority_badge(self, obj):
        colors = {
            'LOW': '#5bc0de',
            'NORMAL': '#5cb85c',
            'HIGH': '#f0ad4e',
            'URGENT': '#d9534f',
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-size: 11px;">{}</span>',
            colors.get(obj.priority, 'gray'),
            obj.get_priority_display()
        )
    priority_badge.short_description = 'Prioridad'


@admin.register(CaseResult)
class CaseResultAdmin(admin.ModelAdmin):
    list_display = ['case_link', 'predicted_class_badge', 'confidence_bar', 
                   'model_version', 'processing_time', 'created_at']
    list_filter = ['predicted_class', 'model_version', 'created_at']
    search_fields = ['case__case_id', 'case__patient_code']
    readonly_fields = ['created_at', 'class_probabilities_display']
    
    fieldsets = (
        ('Caso', {
            'fields': ('case',)
        }),
        ('Predicción', {
            'fields': ('predicted_class', 'confidence_score', 'class_probabilities_display')
        }),
        ('Explicabilidad', {
            'fields': ('top_tiles_metadata', 'heatmap_path')
        }),
        ('Modelo', {
            'fields': ('model_version', 'processing_time_seconds', 'created_at')
        }),
    )
    
    def case_link(self, obj):
        url = reverse('admin:cases_case_change', args=[obj.case.id])
        return format_html('<a href="{}">{}</a>', url, obj.case.case_id)
    case_link.short_description = 'Caso'
    
    def predicted_class_badge(self, obj):
        colors = {
            'NORMAL': '#5cb85c',
            'ASC-US': '#5bc0de',
            'LSIL': '#f0ad4e',
            'ASC-H': '#f0ad4e',
            'HSIL': '#d9534f',
            'CANCER': '#d9534f',
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 12px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            colors.get(obj.predicted_class, 'gray'),
            obj.predicted_class
        )
    predicted_class_badge.short_description = 'Predicción'
    
    def confidence_bar(self, obj):
        percentage = obj.confidence_score * 100
        color = '#5cb85c' if percentage > 80 else '#f0ad4e' if percentage > 60 else '#d9534f'
        return format_html(
            '<div style="width: 200px; background-color: #f0f0f0; border-radius: 3px;">'
            '<div style="width: {}%; background-color: {}; padding: 2px 5px; '
            'border-radius: 3px; color: white; text-align: center; font-size: 11px;">'
            '{:.1f}%</div></div>',
            percentage, color, percentage
        )
    confidence_bar.short_description = 'Confianza'
    
    def processing_time(self, obj):
        if obj.processing_time_seconds:
            return f"{obj.processing_time_seconds:.1f}s"
        return "-"
    processing_time.short_description = 'Tiempo'
    
    def class_probabilities_display(self, obj):
        if obj.class_probabilities:
            html = '<table style="width: 100%; border-collapse: collapse;">'
            for cls, prob in obj.class_probabilities.items():
                percentage = prob * 100
                html += f'<tr><td style="padding: 5px; font-weight: bold;">{cls}</td>'
                html += f'<td style="padding: 5px;">'
                html += f'<div style="width: 100%; background-color: #f0f0f0; border-radius: 3px;">'
                html += f'<div style="width: {percentage}%; background-color: #5bc0de; '
                html += f'padding: 2px 5px; border-radius: 3px; color: white; font-size: 11px;">'
                html += f'{percentage:.1f}%</div></div></td></tr>'
            html += '</table>'
            return format_html(html)
        return "-"
    class_probabilities_display.short_description = 'Probabilidades por Clase'


@admin.register(CaseReview)
class CaseReviewAdmin(admin.ModelAdmin):
    list_display = ['case_link', 'action_badge', 'corrected_class', 
                   'reviewed_by', 'reviewed_at']
    list_filter = ['action', 'reviewed_at']
    search_fields = ['case__case_id', 'comments']
    readonly_fields = ['reviewed_at']
    
    fieldsets = (
        ('Caso y Resultado', {
            'fields': ('case', 'result')
        }),
        ('Revisión', {
            'fields': ('action', 'corrected_class', 'comments')
        }),
        ('Auditoría', {
            'fields': ('reviewed_by', 'reviewed_at')
        }),
    )
    
    def case_link(self, obj):
        url = reverse('admin:cases_case_change', args=[obj.case.id])
        return format_html('<a href="{}">{}</a>', url, obj.case.case_id)
    case_link.short_description = 'Caso'
    
    def action_badge(self, obj):
        colors = {
            'ACCEPT': '#5cb85c',
            'CORRECT': '#f0ad4e',
            'REJECT': '#d9534f',
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px;">{}</span>',
            colors.get(obj.action, 'gray'),
            obj.get_action_display()
        )
    action_badge.short_description = 'Acción'


# Customizar el admin de auditlog
class CustomLogEntryAdmin(LogEntryAdmin):
    list_display = ['created', 'resource_url', 'action', 'msg_short', 'user_url']
    list_filter = ['action', 'content_type', 'timestamp']

admin.site.unregister(LogEntry)
admin.site.register(LogEntry, CustomLogEntryAdmin)
