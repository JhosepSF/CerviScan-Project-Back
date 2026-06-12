"""
Serializers para Cases API
"""
from rest_framework import serializers
from .models import Case, CaseResult, CaseReview


class CaseSerializer(serializers.ModelSerializer):
    created_by_username = serializers.SerializerMethodField()
    assigned_to_username = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    def get_created_by_username(self, obj):
        return obj.created_by.username if obj.created_by else None
    
    def get_assigned_to_username(self, obj):
        return obj.assigned_to.username if obj.assigned_to else None
    
    class Meta:
        model = Case
        fields = [
            'id', 'case_id', 'patient_code', 'patient_age',
            'sample_date', 'sample_type', 'clinical_notes',
            'wsi_filename', 'wsi_path', 'wsi_registered_at', 'thumbnail_url',
            'status', 'status_display', 'priority', 'priority_display',
            'created_by', 'created_by_username',
            'assigned_to', 'assigned_to_username',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'wsi_registered_at', 
                           'created_by', 'status_display', 'priority_display', 'thumbnail_url']
        extra_kwargs = {
            'case_id': {'required': False, 'allow_blank': True},  # Opcional, se genera automáticamente
        }


class CaseResultSerializer(serializers.ModelSerializer):
    case_id = serializers.CharField(source='case.case_id', read_only=True)
    predicted_class_display = serializers.CharField(source='get_predicted_class_display', 
                                                    read_only=True)
    
    class Meta:
        model = CaseResult
        fields = [
            'id', 'case', 'case_id',
            'predicted_class', 'predicted_class_display',
            'confidence_score', 'class_probabilities',
            'top_tiles_metadata', 'heatmap_path',
            'model_version', 'processing_time_seconds',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class CaseReviewSerializer(serializers.ModelSerializer):
    case_id = serializers.CharField(source='case.case_id', read_only=True)
    reviewed_by_username = serializers.CharField(source='reviewed_by.username', read_only=True)
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    
    class Meta:
        model = CaseReview
        fields = [
            'id', 'case', 'case_id', 'result',
            'action', 'action_display',
            'corrected_class', 'comments',
            'reviewed_by', 'reviewed_by_username',
            'reviewed_at'
        ]
        read_only_fields = ['id', 'reviewed_at']


class CaseDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado que incluye result y review"""
    result = CaseResultSerializer(read_only=True)
    review = CaseReviewSerializer(read_only=True)
    created_by_username = serializers.SerializerMethodField()
    assigned_to_username = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    def get_created_by_username(self, obj):
        return obj.created_by.username if obj.created_by else None
    
    def get_assigned_to_username(self, obj):
        return obj.assigned_to.username if obj.assigned_to else None
    
    class Meta:
        model = Case
        fields = [
            'id', 'case_id', 'patient_code', 'patient_age',
            'sample_date', 'sample_type', 'clinical_notes',
            'wsi_filename', 'wsi_path', 'wsi_registered_at', 'thumbnail_url',
            'status', 'status_display', 'priority', 'priority_display',
            'created_by', 'created_by_username',
            'assigned_to', 'assigned_to_username',
            'created_at', 'updated_at',
            'result', 'review'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'thumbnail_url']
