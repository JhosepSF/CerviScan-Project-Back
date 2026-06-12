"""
Models for Cases app - Gestión de casos clínicos
"""
from django.db import models
from django.contrib.auth.models import User
from auditlog.registry import auditlog


class Case(models.Model):
    """
    Representa un caso clínico para análisis de WSI
    """
    STATUS_CHOICES = [
        ('CREATED', 'Creado'),
        ('WSI_REGISTERED', 'WSI Registrado'),
        ('PROCESSING', 'En Procesamiento'),
        ('COMPLETED', 'Completado'),
        ('REVIEWED', 'Revisado'),
        ('FAILED', 'Fallado'),
    ]
    
    PRIORITY_CHOICES = [
        ('LOW', 'Baja'),
        ('NORMAL', 'Normal'),
        ('HIGH', 'Alta'),
        ('URGENT', 'Urgente'),
    ]
    
    # Identificación del caso
    case_id = models.CharField(max_length=50, unique=True, db_index=True,
                               help_text="ID único del caso (ej: LAB-2026-001)")
    
    # Información del paciente (anónima según ley)
    patient_code = models.CharField(max_length=100, db_index=True,
                                   help_text="Código anónimo del paciente")
    patient_age = models.PositiveIntegerField(null=True, blank=True)
    
    # Información clínica
    sample_date = models.DateField(help_text="Fecha de toma de muestra")
    sample_type = models.CharField(max_length=100, default="Citología cervical")
    clinical_notes = models.TextField(blank=True, null=True)
    
    # WSI Information
    wsi_filename = models.CharField(max_length=500, blank=True, null=True,
                                   help_text="Nombre del archivo WSI")
    wsi_path = models.CharField(max_length=1000, blank=True, null=True,
                               help_text="Ruta completa del archivo WSI")
    wsi_registered_at = models.DateTimeField(null=True, blank=True)
    thumbnail_url = models.CharField(max_length=500, blank=True, null=True,
                                    help_text="URL del thumbnail generado para la WSI")
    
    # Estado y tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='CREATED')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='NORMAL')
    
    # Usuarios
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                                  related_name='cases_created')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                                   blank=True, related_name='cases_assigned',
                                   help_text="Citólogo asignado")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Caso"
        verbose_name_plural = "Casos"
        indexes = [
            models.Index(fields=['case_id']),
            models.Index(fields=['patient_code']),
            models.Index(fields=['status']),
            models.Index(fields=['-created_at']),
        ]
    
    def __str__(self):
        return f"{self.case_id} - {self.patient_code}"


class CaseResult(models.Model):
    """
    Resultados del análisis automatizado
    """
    PREDICTION_CLASSES = [
        ('NORMAL', 'Normal'),
        ('ASC-US', 'ASC-US'),
        ('LSIL', 'LSIL'),
        ('ASC-H', 'ASC-H'),
        ('HSIL', 'HSIL'),
        ('CANCER', 'Cáncer'),
    ]
    
    case = models.OneToOneField(Case, on_delete=models.CASCADE, related_name='result')
    
    # Predicción del modelo
    predicted_class = models.CharField(max_length=20, choices=PREDICTION_CLASSES)
    confidence_score = models.FloatField(help_text="Score de confianza [0-1]")
    
    # Scores por clase (JSON)
    class_probabilities = models.JSONField(help_text="Probabilidades por clase")
    
    # Explicabilidad
    top_tiles_metadata = models.JSONField(help_text="Metadata de tiles más relevantes")
    heatmap_path = models.CharField(max_length=500, blank=True, null=True)
    
    # Información del modelo
    model_version = models.CharField(max_length=50)
    processing_time_seconds = models.FloatField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Resultado"
        verbose_name_plural = "Resultados"
    
    def __str__(self):
        return f"{self.case.case_id} - {self.predicted_class} ({self.confidence_score:.2%})"


class CaseReview(models.Model):
    """
    Revisión/validación del citólogo
    """
    REVIEW_ACTIONS = [
        ('ACCEPT', 'Aceptar predicción'),
        ('CORRECT', 'Corregir predicción'),
        ('REJECT', 'Rechazar - requiere revisión manual'),
    ]
    
    case = models.OneToOneField(Case, on_delete=models.CASCADE, related_name='review')
    result = models.ForeignKey(CaseResult, on_delete=models.CASCADE, related_name='reviews')
    
    # Acción del citólogo
    action = models.CharField(max_length=20, choices=REVIEW_ACTIONS)
    
    # Si corrige, la clase correcta
    corrected_class = models.CharField(max_length=20, 
                                      choices=CaseResult.PREDICTION_CLASSES,
                                      blank=True, null=True)
    
    # Comentarios del citólogo
    comments = models.TextField(blank=True, null=True)
    
    # Revisor
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    reviewed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Revisión"
        verbose_name_plural = "Revisiones"
    
    def __str__(self):
        return f"{self.case.case_id} - {self.action} por {self.reviewed_by}"


# Registrar modelos en auditlog para trazabilidad
auditlog.register(Case)
auditlog.register(CaseResult)
auditlog.register(CaseReview)
