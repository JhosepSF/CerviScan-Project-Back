"""
Django Admin para Jobs app
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import InferenceJob


@admin.register(InferenceJob)
class InferenceJobAdmin(admin.ModelAdmin):
    list_display = ['job_id_short', 'case_link', 'status_badge', 'progress_bar', 
                   'duration_display', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['job_id', 'case__case_id']
    readonly_fields = ['job_id', 'created_at', 'updated_at', 'started_at', 
                      'completed_at', 'duration_display', 'config_snapshot_display']
    
    fieldsets = (
        ('Identificación', {
            'fields': ('job_id', 'case')
        }),
        ('Estado', {
            'fields': ('status', 'progress')
        }),
        ('Tiempos', {
            'fields': ('created_at', 'started_at', 'completed_at', 'duration_display')
        }),
        ('Logs y Errores', {
            'fields': ('logs', 'error_message', 'error_traceback'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('processing_metadata', 'config_snapshot_display'),
            'classes': ('collapse',)
        }),
    )
    
    def job_id_short(self, obj):
        return f"{obj.job_id[:8]}..."
    job_id_short.short_description = 'Job ID'
    
    def case_link(self, obj):
        url = reverse('admin:cases_case_change', args=[obj.case.id])
        return format_html('<a href="{}">{}</a>', url, obj.case.case_id)
    case_link.short_description = 'Caso'
    
    def status_badge(self, obj):
        colors = {
            'PENDING': 'gray',
            'RUNNING': 'orange',
            'COMPLETED': 'green',
            'FAILED': 'red',
            'CANCELLED': 'darkgray',
        }
        icons = {
            'PENDING': '⏳',
            'RUNNING': '⚙️',
            'COMPLETED': '✅',
            'FAILED': '❌',
            'CANCELLED': '🚫',
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px;">{} {}</span>',
            colors.get(obj.status, 'gray'),
            icons.get(obj.status, ''),
            obj.get_status_display()
        )
    status_badge.short_description = 'Estado'
    
    def progress_bar(self, obj):
        try:
            percentage = float(obj.progress or 0)
        except Exception:
            percentage = 0.0
        color = '#5cb85c' if percentage == 100 else '#5bc0de' if obj.status == 'RUNNING' else '#f0f0f0'
        percent_str = '{:.1f}%'.format(percentage)
        return format_html(
            '<div style="width: 150px; background-color: #f0f0f0; border-radius: 3px;">'
            '<div style="width: {}%; background-color: {}; padding: 2px 5px; '
            'border-radius: 3px; color: white; text-align: center; font-size: 11px;">{}</div>'
            '</div>',
            percentage, color, percent_str
        )
    progress_bar.short_description = 'Progreso'
    
    def duration_display(self, obj):
        duration = obj.duration
        if duration:
            minutes = int(duration // 60)
            seconds = int(duration % 60)
            return f"{minutes}m {seconds}s"
        return "-"
    duration_display.short_description = 'Duración'
    
    def config_snapshot_display(self, obj):
        if obj.config_snapshot:
            html = '<table style="border-collapse: collapse; width: 100%;">'
            for key, value in obj.config_snapshot.items():
                html += f'<tr><td style="padding: 5px; font-weight: bold; border-bottom: 1px solid #ddd;">{key}</td>'
                html += f'<td style="padding: 5px; border-bottom: 1px solid #ddd;">{value}</td></tr>'
            html += '</table>'
            return format_html(html)
        return "-"
    config_snapshot_display.short_description = 'Configuración Usada'
