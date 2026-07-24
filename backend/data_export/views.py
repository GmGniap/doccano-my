import io
from celery.result import AsyncResult
from django.http import HttpResponse, FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .celery_tasks import export_dataset
from .models import ExportedExample
from .pipeline.catalog import Options
from .pipeline.dataset import Dataset
from .pipeline.factories import (
    create_comment,
    create_formatter,
    create_labels,
    create_writer,
)
from .pipeline.services import ExportApplicationService
from projects.models import Project
from projects.permissions import IsProjectAdmin, IsProjectMember


class DatasetCatalog(APIView):
    permission_classes = [IsAuthenticated & IsProjectMember]

    def get(self, request, *args, **kwargs):
        project_id = kwargs["project_id"]
        project = get_object_or_404(Project, pk=project_id)
        use_relation = getattr(project, "use_relation", False)
        options = Options.filter_by_task(project.project_type, use_relation)
        return Response(data=options, status=status.HTTP_200_OK)


class DatasetExportAPI(APIView):
    permission_classes = [IsAuthenticated & IsProjectAdmin]

    def get(self, request, *args, **kwargs):
        task_id = request.GET["taskId"]
        task = AsyncResult(task_id)
        ready = task.ready()
        if ready:
            filename = task.result
            return FileResponse(open(filename, mode="rb"), as_attachment=True)
        return Response({"status": "Not ready"})

    def post(self, request, *args, **kwargs):
        project_id = self.kwargs["project_id"]
        file_format = request.data.pop("format")
        export_approved = request.data.pop("exportApproved", False)
        task = export_dataset.delay(
            project_id=project_id, file_format=file_format, confirmed_only=export_approved, **request.data
        )
        return Response({"task_id": task.task_id})


class ExampleExportPreviewAPI(APIView):
    permission_classes = [IsAuthenticated & IsProjectMember]

    def get(self, request, *args, **kwargs):
        project_id = kwargs["project_id"]
        example_id = kwargs["example_id"]
        file_format = request.GET.get("format", "JSONL")

        project = get_object_or_404(Project, pk=project_id)
        examples = ExportedExample.objects.filter(project=project, pk=example_id)
        if not examples.exists():
            return Response({"detail": "Example not found."}, status=status.HTTP_404_NOT_FOUND)

        try:
            formatters = create_formatter(project, file_format)
            writer = create_writer(file_format)
        except (KeyError, ValueError):
            return Response(
                {"detail": f"Format '{file_format}' is not supported for this project."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        labels = create_labels(project, examples, user=request.user)
        comments = create_comment(examples, user=request.user)

        dataset = Dataset(examples, labels, comments, is_text_project=project.is_text_project)
        service = ExportApplicationService(dataset, formatters, writer)

        buffer = io.StringIO()
        service.export(buffer)

        return Response(
            {
                "content": buffer.getvalue(),
                "format": file_format,
                "extension": writer.extension,
            },
            status=status.HTTP_200_OK,
        )


class ExampleExportDownloadAPI(APIView):
    permission_classes = [IsAuthenticated & IsProjectMember]

    def get(self, request, *args, **kwargs):
        project_id = kwargs["project_id"]
        example_id = kwargs["example_id"]
        file_format = request.GET.get("format", "JSONL")

        project = get_object_or_404(Project, pk=project_id)
        examples = ExportedExample.objects.filter(project=project, pk=example_id)
        if not examples.exists():
            return Response({"detail": "Example not found."}, status=status.HTTP_404_NOT_FOUND)

        try:
            formatters = create_formatter(project, file_format)
            writer = create_writer(file_format)
        except (KeyError, ValueError):
            return Response(
                {"detail": f"Format '{file_format}' is not supported for this project."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        labels = create_labels(project, examples, user=request.user)
        comments = create_comment(examples, user=request.user)

        dataset = Dataset(examples, labels, comments, is_text_project=project.is_text_project)
        service = ExportApplicationService(dataset, formatters, writer)

        buffer = io.StringIO()
        service.export(buffer)

        response = HttpResponse(buffer.getvalue(), content_type="text/plain; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="example_{example_id}.{writer.extension}"'
        return response


