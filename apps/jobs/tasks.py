"""
Celery tasks para procesamiento de WSI
"""
import logging
import traceback

# Importar Celery solo si está disponible
try:
    from celery import shared_task
    CELERY_AVAILABLE = True
except ImportError:
    # Mock para desarrollo sin Celery
    CELERY_AVAILABLE = False
    def shared_task(*args, **kwargs):
        def decorator(func):
            return func
        if args and callable(args[0]):
            return args[0]
        return decorator

from django.utils import timezone
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def run_inference_pipeline(self, case_id):
    """
    Tarea principal de inferencia
    
    Pipeline:
    1. Cargar WSI
    2. Detección de foreground/ROI
    3. Tiling
    4. Extracción de features (DenseNet121)
    5. Clasificación (CDF)
    6. Explicabilidad (top tiles + heatmap)
    7. Generación de PDF
    8. Guardar resultados
    """
    from apps.cases.models import Case, CaseResult
    from apps.jobs.models import InferenceJob
    from apps.ml_pipeline.pipeline import WSIPipeline
    
    job_id = self.request.id
    job = None
    case = None
    logger.info(f"[Job {self.request.id}] Tarea recibida para case_id='{case_id}'")
    try:
        # Obtener caso
        case = Case.objects.get(case_id=case_id)

        # Buscar InferenceJob pendiente para este caso y actualizar su job_id
        job = InferenceJob.objects.filter(case=case, status='PENDING').first()
        if job:
            job.job_id = job_id
            job.status = 'RUNNING'
            job.started_at = timezone.now()
            job.save()
        else:
            # Si no existe, crear uno nuevo
            job = InferenceJob.objects.create(
                case=case,
                job_id=job_id,
                status='RUNNING',
                progress=0.0,
                started_at=timezone.now(),
                logs='',
                error_message='',
                error_traceback='',
                processing_metadata={},
                config_snapshot={},
            )

        logger.info(f"[Job {job_id}] Iniciando pipeline para caso {case.case_id}")

        # Crear pipeline
        pipeline = WSIPipeline(
            wsi_path=case.wsi_path,
            output_dir=settings.WSI_OUTPUT_PATH / case.case_id,
            config={
                'tile_size': settings.TILE_SIZE,
                'tile_stride': settings.TILE_STRIDE,
                'foreground_threshold': settings.FOREGROUND_THRESHOLD,
                'top_k_tiles': settings.TOP_K_TILES,
                'batch_size': settings.BATCH_SIZE,
                'device': settings.DEVICE,
            }
        )

        # Ejecutar pipeline con callback de progreso
        def update_progress(progress, message):
            if job is not None:
                job.progress = progress
                job.logs = (job.logs or '') + f"\n[{timezone.now()}] {message}"
                job.save()
            logger.info(f"[Job {job_id}] {progress}% - {message}")

        results = pipeline.run(progress_callback=update_progress)

        # Guardar resultados
        case_result = CaseResult.objects.create(
            case=case,
            predicted_class=results['predicted_class'],
            confidence_score=results['confidence_score'],
            class_probabilities=results['class_probabilities'],
            top_tiles_metadata=results['top_tiles_metadata'],
            heatmap_path=str(results['heatmap_path']),
            model_version=settings.MODEL_VERSION,
            processing_time_seconds=results['processing_time']
        )

        # Actualizar job
        job.status = 'COMPLETED'
        job.progress = 100.0
        job.completed_at = timezone.now()
        job.processing_metadata = results['metadata']
        job.save()

        # Actualizar caso
        case.status = 'COMPLETED'
        case.save()

        logger.info(f"[Job {job_id}] Pipeline completado exitosamente")

        return {
            'job_id': job_id,
            'case_id': case.case_id,
            'result_id': case_result.id,
            'predicted_class': results['predicted_class'],
            'confidence': results['confidence_score']
        }

    except Exception as e:
        logger.error(f"[Job {job_id}] Error: {str(e)}", exc_info=True)

        # Actualizar job con error solo si existe
        if job is not None:
            job.status = 'FAILED'
            job.error_message = str(e)
            job.error_traceback = traceback.format_exc()
            job.completed_at = timezone.now()
            job.save()

        # Actualizar caso solo si existe
        if case is not None:
            case.status = 'FAILED'
            case.save()

        return None
