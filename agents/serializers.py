from rest_framework import serializers
from .models import AgentInstance, AgentTask, AgentLog


class AgentInstanceListSerializer(serializers.ModelSerializer):
    agent_type_name = serializers.CharField(source='agent_type.name', read_only=True)
    success_rate = serializers.FloatField(read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AgentInstance
        fields = [
            'id', 'name', 'agent_type', 'agent_type_name', 'status', 'description',
            'is_active', 'last_run_at', 'total_tasks', 'successful_tasks', 'failed_tasks',
            'avg_response_time', 'success_rate', 'created_by', 'created_by_name',
            'created_at', 'updated_at',
        ]

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else None


class AgentInstanceDetailSerializer(serializers.ModelSerializer):
    agent_type_name = serializers.CharField(source='agent_type.name', read_only=True)
    success_rate = serializers.FloatField(read_only=True)
    created_by_name = serializers.SerializerMethodField()
    recent_tasks = serializers.SerializerMethodField()

    class Meta:
        model = AgentInstance
        fields = [
            'id', 'name', 'agent_type', 'agent_type_name', 'status', 'description',
            'configuration', 'is_active', 'last_run_at', 'total_tasks', 'successful_tasks',
            'failed_tasks', 'avg_response_time', 'success_rate',
            'created_by', 'created_by_name', 'updated_by',
            'created_at', 'updated_at', 'recent_tasks',
        ]

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else None

    def get_recent_tasks(self, obj):
        tasks = obj.tasks.all()[:5]
        return AgentTaskSerializer(tasks, many=True).data


class AgentInstanceCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentInstance
        fields = [
            'agent_type', 'name', 'status', 'description', 'configuration', 'is_active',
        ]


class AgentTaskSerializer(serializers.ModelSerializer):
    agent_name = serializers.CharField(source='agent.name', read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AgentTask
        fields = [
            'id', 'agent', 'agent_name', 'title', 'description', 'task_type',
            'status', 'priority', 'input_data', 'output_data', 'error_message',
            'started_at', 'completed_at', 'duration_seconds',
            'created_by', 'created_by_name', 'created_at', 'updated_at',
        ]

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else None


class AgentTaskCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentTask
        fields = ['agent', 'title', 'description', 'task_type', 'priority', 'input_data']


class AgentLogSerializer(serializers.ModelSerializer):
    agent_name = serializers.CharField(source='agent.name', read_only=True)

    class Meta:
        model = AgentLog
        fields = [
            'id', 'agent', 'agent_name', 'task', 'level', 'message', 'metadata', 'created_at',
        ]
