"""
Views para Jobs API
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from .models import InferenceJob
from .serializers import InferenceJobSerializer


class InferenceJobViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para consultar estado de jobs
    
    list: Listar todos los jobs
    retrieve: Obtener detalle de un job (por job_id)
    
    Acciones adicionales:
    - cancel: Cancelar un job en ejecución (TODO)
    """
    queryset = InferenceJob.objects.all().select_related('case')
    serializer_class = InferenceJobSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'case']
    lookup_field = 'job_id'
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, job_id=None):
        """
        Cancelar job en ejecución (TODO: implementar con Celery)
        """
        job = self.get_object()
        
        if job.status not in ['PENDING', 'RUNNING']:
            return Response(
                {'error': f'No se puede cancelar job en estado {job.status}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # TODO: Implementar cancelación real con Celery
        # from celery import current_app
        # current_app.control.revoke(job.job_id, terminate=True)
        
        job.status = 'CANCELLED'
        job.save()
        
        serializer = self.get_serializer(job)
        return Response(serializer.data)
