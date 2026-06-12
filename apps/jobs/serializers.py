"""
Serializers para Jobs API
"""
from rest_framework import serializers
from .models import InferenceJob


class InferenceJobSerializer(serializers.ModelSerializer):
    case_id = serializers.CharField(source='case.case_id', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    duration = serializers.SerializerMethodField()
    
    class Meta:
        model = InferenceJob
        fields = [
            'id', 'job_id', 'case', 'case_id',
            'status', 'status_display', 'progress',
            'started_at', 'completed_at', 'duration',
            'logs', 'error_message',
            'processing_metadata', 'config_snapshot',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'job_id', 'created_at', 'updated_at']
    
    def get_duration(self, obj):
        return obj.duration
