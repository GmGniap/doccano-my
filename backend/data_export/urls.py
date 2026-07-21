from django.urls import path

from .views import (
    DatasetCatalog,
    DatasetExportAPI,
    ExampleExportDownloadAPI,
    ExampleExportPreviewAPI,
)

urlpatterns = [
    path(route="projects/<int:project_id>/download-format", view=DatasetCatalog.as_view(), name="download-format"),
    path(route="projects/<int:project_id>/download", view=DatasetExportAPI.as_view(), name="download-dataset"),
    path(
        route="projects/<int:project_id>/examples/<int:example_id>/export-preview",
        view=ExampleExportPreviewAPI.as_view(),
        name="example-export-preview",
    ),
    path(
        route="projects/<int:project_id>/examples/<int:example_id>/export-download",
        view=ExampleExportDownloadAPI.as_view(),
        name="example-export-download",
    ),
]

