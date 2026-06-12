"""
Models for Jobs app - Gestión de trabajos de inferencia
"""
from django.db import models
from apps.cases.models import Case
from auditlog.registry import auditlog


class InferenceJob(models.Model):
    """
    Representa un trabajo de inferencia en el worker
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pendiente'),
        ('RUNNING', 'En ejecución'),
        ('COMPLETED', 'Completado'),
        ('FAILED', 'Fallado'),
        ('CANCELLED', 'Cancelado'),
    ]
    
    # Relación con el caso
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='jobs')
    
    # Identificador del job (Celery task ID)
    job_id = models.CharField(max_length=100, unique=True, db_index=True)
    
    # Estado
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    progress = models.FloatField(default=0.0, help_text="Progreso 0-100%")
    
    # Detalles de ejecución
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Logs y errores
    logs = models.TextField(blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    error_traceback = models.TextField(blank=True, null=True)
    
    # Metadata de procesamiento
    processing_metadata = models.JSONField(default=dict, blank=True,
                                          help_text="Tiles procesados, tiempos, etc.")
    
    # Configuración usada
    config_snapshot = models.JSONField(help_text="Configuración del modelo al momento de ejecución")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Trabajo de Inferencia"
        verbose_name_plural = "Trabajos de Inferencia"
        indexes = [
            models.Index(fields=['job_id']),
            models.Index(fields=['status']),
            models.Index(fields=['-created_at']),
        ]
    
    def __str__(self):
        return f"Job {self.job_id[:8]} - {self.case.case_id} ({self.status})"
    
    @property
    def duration(self):
        """Calcular duración del job"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


# Registrar en auditlog
auditlog.register(InferenceJob)
