"""
Views para Cases API
"""
from pathlib import Path
import os

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from .models import Case, CaseResult, CaseReview
from .serializers import (
    CaseSerializer, CaseDetailSerializer,
    CaseResultSerializer, CaseReviewSerializer
)
from apps.jobs.models import InferenceJob
from apps.jobs.tasks import run_inference_pipeline


class CaseViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        user = self.request.user
        # Si es técnico, solo ve sus casos
        if user.groups.filter(name__iexact='tecnicos').exists() and not (user.is_superuser or user.groups.filter(name='director_medico').exists()):
            return Case.objects.filter(assigned_to=user).select_related('created_by', 'assigned_to')
        # Si es admin/director, ve todos
        return Case.objects.all().select_related('created_by', 'assigned_to')
    
    """
    ViewSet para gestión de casos

    list: Listar todos los casos
    create: Crear nuevo caso
    retrieve: Obtener detalle de un caso
    update: Actualizar caso
    partial_update: Actualización parcial
    destroy: Eliminar caso

    Acciones adicionales:
    - assign: Asignar técnico
    - register_wsi: Registrar ruta WSI
    - start_inference: Iniciar análisis
    - results: Obtener resultados
    - review: Validar/corregir resultado
    """
    queryset = Case.objects.all().select_related('created_by', 'assigned_to')
    serializer_class = CaseSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'priority', 'assigned_to', 'created_by']
    search_fields = ['case_id', 'patient_code']
    ordering_fields = ['created_at', 'sample_date', 'updated_at']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CaseDetailSerializer
        return CaseSerializer

    def perform_create(self, serializer):
        # Generar case_id automáticamente si no viene
        if not serializer.validated_data.get('case_id'):
            from django.utils import timezone
            now = timezone.now()
            # Formato: LAB-YYYY-NNN (NNN = contador del año)
            year = now.year
            count = Case.objects.filter(created_at__year=year).count() + 1
            case_id = f"LAB-{year}-{count:03d}"
            serializer.validated_data['case_id'] = case_id

        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        """
        Asignar un técnico a un caso (solo director médico o admin)
        Body: { "assigned_to": <user_id> }
        """
        case = self.get_object()
        user_id = request.data.get('assigned_to')

        if not user_id:
            return Response(
                {'error': 'Falta el campo assigned_to'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Mejor práctica: soporta custom user model
        from django.contrib.auth import get_user_model
        User = get_user_model()

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {'error': 'Usuario no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Permitir solo si el usuario actual es superuser o pertenece al grupo "director_medico"
        current = request.user
        if not (current.is_superuser or current.groups.filter(name='director_medico').exists()):
            return Response(
                {'error': 'No tienes permisos para asignar muestras'},
                status=status.HTTP_403_FORBIDDEN
            )

        case.assigned_to = user
        case.save()
        serializer = self.get_serializer(case)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def register_wsi(self, request, pk=None):
        """
        Registrar archivo WSI o imagen estándar para un caso y generar thumbnail PNG
        """
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        from django.conf import settings

        case = self.get_object()
        wsi_filename = request.data.get('wsi_filename')
        wsi_path = request.data.get('wsi_path')

        if not wsi_filename or not wsi_path:
            return Response(
                {'error': 'Se requiere wsi_filename y wsi_path'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not Path(wsi_path).exists():
            return Response(
                {'error': f'El archivo no existe: {wsi_path}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        case.wsi_filename = wsi_filename
        case.wsi_path = wsi_path
        case.status = 'WSI_REGISTERED'

        # Generar thumbnail
        thumbnails_dir = os.path.join(settings.MEDIA_ROOT, "thumbnails")
        os.makedirs(thumbnails_dir, exist_ok=True)

        thumbnail_filename = os.path.splitext(wsi_filename)[0] + ".png"
        thumbnail_path = os.path.join(thumbnails_dir, thumbnail_filename)
        thumbnail_url = None

        # Intentar con OpenSlide primero
        try:
            import openslide
            try:
                slide = openslide.OpenSlide(wsi_path)
                w, h = slide.dimensions
                max_width = 800
                factor = w / max_width if w > max_width else 1
                new_size = (int(w / factor), int(h / factor))
                thumbnail = slide.get_thumbnail(new_size)

                # Rotar 90° sentido horario
                thumbnail = thumbnail.rotate(-90, expand=True)
                thumbnail.save(thumbnail_path, "PNG")
                slide.close()

                thumbnail_url = settings.MEDIA_URL + "thumbnails/" + thumbnail_filename
            except Exception as e:
                print("OpenSlide no soporta este archivo, intentando con PIL...", e)

                # Si OpenSlide falla, intentar con PIL
                img = Image.open(wsi_path)
                img.thumbnail((800, 600))
                img = img.rotate(-90, expand=True)
                img.save(thumbnail_path, "PNG")
                thumbnail_url = settings.MEDIA_URL + "thumbnails/" + thumbnail_filename

        except ImportError:
            # Si no hay openslide, usar solo PIL
            img = Image.open(wsi_path)
            img.thumbnail((800, 600))
            img = img.rotate(-90, expand=True)
            img.save(thumbnail_path, "PNG")
            thumbnail_url = settings.MEDIA_URL + "thumbnails/" + thumbnail_filename

        except Exception as e:
            print("Error generando thumbnail con PIL:", e)
            thumbnail_url = None

        case.thumbnail_url = thumbnail_url
        case.save()

        serializer = self.get_serializer(case)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def start_inference(self, request, pk=None):
        """
        Iniciar análisis de inferencia

        Crea un job de Celery y devuelve el job_id
        """
        case = self.get_object()

        if case.status not in ['WSI_REGISTERED', 'FAILED']:
            return Response(
                {'error': f'Caso en estado inválido: {case.status}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not case.wsi_path:
            return Response(
                {'error': 'No hay WSI registrado para este caso'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Lanzar tarea de Celery
        task = run_inference_pipeline.delay(case.case_id)

        # Crear registro de Job
        from django.conf import settings
        job = InferenceJob.objects.create(
            case=case,
            job_id=task.id,
            status='PENDING',
            config_snapshot={
                'model_version': settings.MODEL_VERSION,
                'device': settings.DEVICE,
                'tile_size': settings.TILE_SIZE,
                'batch_size': settings.BATCH_SIZE,
            }
        )

        # Actualizar estado del caso
        case.status = 'PROCESSING'
        case.save()

        return Response({
            'job_id': job.job_id,
            'message': 'Análisis iniciado',
            'case_id': case.case_id
        }, status=status.HTTP_202_ACCEPTED)

    @action(detail=True, methods=['get'])
    def results(self, request, pk=None):
        """
        Obtener resultados del análisis
        """
        case = self.get_object()

        try:
            result = case.result
            serializer = CaseResultSerializer(result)
            return Response(serializer.data)
        except CaseResult.DoesNotExist:
            return Response(
                {'error': 'No hay resultados disponibles para este caso'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def review(self, request, pk=None):
        """
        Validar/corregir resultado

        Body: {
            "action": "ACCEPT|CORRECT|REJECT",
            "corrected_class": "HSIL",  # solo si action=CORRECT
            "comments": "..."
        }
        """
        case = self.get_object()

        try:
            result = case.result
        except CaseResult.DoesNotExist:
            return Response(
                {'error': 'No hay resultados para revisar'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = CaseReviewSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(
                case=case,
                result=result,
                reviewed_by=request.user
            )

            # Actualizar estado del caso
            case.status = 'REVIEWED'
            case.save()

            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CaseResultViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet de solo lectura para resultados
    """
    queryset = CaseResult.objects.all().select_related('case')
    serializer_class = CaseResultSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['predicted_class', 'model_version']


class CaseReviewViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet de solo lectura para revisiones
    """
    queryset = CaseReview.objects.all().select_related('case', 'result', 'reviewed_by')
    serializer_class = CaseReviewSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['action', 'reviewed_by']
