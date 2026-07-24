# In-Editor Export & Review Implementation Guide

This document details the technical implementation of the **In-Editor Export and Live Review** feature on branch `mod-1`, explaining changes across both backend and frontend layers.

---

## 1. Feature Overview

The in-editor **Export & Review** feature allows users (Annotators, Approvers, and Admins) to inspect, preview, and download formatted annotation output for their current editing item directly from the annotation toolbar without navigating away or invoking heavy background Celery export tasks.

---

## 2. Celery Architecture & Task Queue Comparison

In doccano, export workflows operate under two distinct architectural models:

| Export Feature | Scope | Processing Engine | Required Services | Output Format |
| :--- | :--- | :--- | :--- | :--- |
| **Full Project Dataset Export** (Project Home) | Entire project dataset (thousands of items) | **Celery Background Worker** (`export_dataset.delay`) | Webserver + Database + RabbitMQ/Redis Broker + Celery Worker | `.zip` archive containing per-user/all format files |
| **In-Editor Export & Review** (Annotation View) | Single current editing item (`example_id`) | **Synchronous In-Memory Engine** (`io.StringIO` + Browser `Blob`) | Webserver + Database (**No Celery required**) | Instant raw formatted text (`JSONL`, `JSON`, `CSV`, `fastText`, `CoNLL`) |

### Why Celery is NOT Required for In-Editor Export & Review:
1. **Zero-Latency In-Memory Execution**: Processing a single example takes $<5\text{ms}$. Executing `ExampleExportPreviewAPI` synchronously in-memory avoids Celery task dispatch overhead and Redis/RabbitMQ queue polling latency.
2. **Client-Side Browser Streaming**: File downloads generate a client-side `Blob` (`URL.createObjectURL(blob)`) directly in the user's web browser without generating temporary zip files on disk.
3. **Lightweight & Portable Setup**: Annotators can review and download their current progress even in minimal server environments where Celery or RabbitMQ containers are stopped.

## 2. Backend Implementation Details

### 2.1 Permission Expansion
* **File**: [`backend/data_export/views.py`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/data_export/views.py)
* **Change**: Changed permission classes on `DatasetCatalog` from `IsProjectAdmin` to `IsProjectMember`. This permits all project contributors to view supported export formats.

### 2.2 Export Preview & Download APIs
* **File**: [`backend/data_export/views.py`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/data_export/views.py)
* **Classes Added**:
  1. `ExampleExportPreviewAPI`:
     - **Method**: `GET`
     - **Path**: `v1/projects/<project_id>/examples/<example_id>/export-preview`
     - **Query Params**: `format` (`JSONL`, `JSON`, `CSV`, `fastText`, `CoNLL`)
     - **Logic**: Filters `ExportedExample` for the specific `example_id`, runs the formatters/writers into an in-memory `io.StringIO` buffer, and returns JSON: `{"content": "<formatted_text>", "format": "JSONL", "extension": "jsonl"}`.
  2. `ExampleExportDownloadAPI`:
     - **Method**: `GET`
     - **Path**: `v1/projects/<project_id>/examples/<example_id>/export-download`
     - **Logic**: Streams a single example formatted file as an attachment with header `Content-Type: text/plain; charset=utf-8`.

### 2.3 URL Routing
* **File**: [`backend/data_export/urls.py`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/data_export/urls.py)
* **Routes Added**:
  ```python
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
  ```

---

## 3. Frontend Implementation Details

### 3.1 Live Sidebar Preview Component
* **File**: [`frontend/components/tasks/sidebar/LiveAnnotationPreview.vue`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/frontend/components/tasks/sidebar/LiveAnnotationPreview.vue)
* **UI**: A card component displayed in the workspace sidebar.
  - **Live Table**: A simple data table rendering all currently highlighted annotations (Start, End, Label, Sub-Text) reactively as spans are added or removed, paginated at 10 items per page with newest-first sorting.
  - **JSONL Code Output**: A collapsible pre-formatted text block showing the real-time serialized JSONL output string with 4-element label tuples: `{"text": "President Obama", "label": [[10, 15, "PERSON", "Obama"]]}`.
  - **Export Settings Button**: A gear icon button (`mdiCog`) in the card header displaying a dropdown menu to dynamically trigger instant client-side file downloads in `JSONL`, `JSON`, or `CSV` format.

### 3.2 Sidebar Workspace Integration
* **File**: [`frontend/pages/projects/_id/sequence-labeling/index.vue`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/frontend/pages/projects/_id/sequence-labeling/index.vue)
* **Integration**: Renders `<live-annotation-preview>` in the `#sidebar` slot directly beneath the "Label Types" card. It binds reactively to the parent state (`doc.text`, `annotations`, `spanTypes`), allowing instantaneous updates without triggering any HTTP network requests.

### 3.3 Old Overlay Modals Cleanup
* **File**: [`frontend/components/tasks/toolbar/ToolbarLaptop.vue`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/frontend/components/tasks/toolbar/ToolbarLaptop.vue)
* **Cleanup**: Removed the obsolete fullscreen overlay modal, quick download popup, and toolbar menu buttons. This completely eliminates 404 network path issues during client-side downloads since all file generation now runs instantly in the user's browser via memory Blobs.

---

## 4. Myanmar (Burmese) Unicode Text Resolution

* **File**: [`docs/local_setup.md`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/docs/local_setup.md)
* **Resolution**: Standardized file imports to explicit **`utf_8`** encoding in the import modal to bypass `chardet` misdetecting Myanmar Unicode ranges.
* **Grapheme Mode**: Configured `grapheme_mode = True` for Sequence Labeling projects to enable `grapheme-splitter` for Myanmar complex script cluster selection.
