# doccano Current Architecture & Technical Guide

This document provides a comprehensive analysis of the **doccano** codebase architecture, design patterns, database schemas, and user interface decisions. It synthesizes insights from the existing documentation in the [`docs/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/docs) directory and direct codebase inspection.

---

## 1. High-Level System Architecture

doccano is built using a modern **decoupled client-server architecture**:

```
+-------------------------------------------------------------------+
|                        Frontend (Nuxt.js / Vue.js)                 |
|  - Vuetify UI & Components                                        |
|  - DDD / Clean Architecture (Domain -> Repository -> Service)    |
|  - Media Editors (vue-konva, wavesurfer.js, vue-shortkey)         |
+-------------------------------------------------------------------+
                                  |
                                  | REST API (HTTP / JSON)
                                  v
+-------------------------------------------------------------------+
|                        Backend (Django 4.0+ / DRF)                |
|  - Django REST Framework API Endpoints                            |
|  - Polymorphic Models (Projects, Labels, Examples)                |
|  - Auto-labeling Pipeline (Jinja2 Templates + External Services)  |
+-------------------------------------------------------------------+
                                  |
               +------------------+------------------+
               |                                     |
               v                                     v
+------------------------------+     +------------------------------+
|     Database (PostgreSQL)    |     |      Async Workers (Celery) |
|  - Relational Schema         |     |  - Dataset Import ETL        |
|  - Polymorphic Tables        |     |  - Dataset Export ETL        |
+------------------------------+     |  - Redis / RabbitMQ Broker   |
                                     +------------------------------+
```

As outlined in [`docs/developer_guide.md`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/docs/developer_guide.md), production deployments adopt a containerized three-tier architecture orchestrated via Docker Compose (`nginx` proxy, Django application server `gunicorn`, Celery worker, and database).

---

## 2. Feature & Module Architecture

### 2.1 Project Management
* **Location**: [`backend/projects/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/projects)
* **Functionality**: Manages project lifecycles, configuration settings, and member access.
* **Supported Project Types**:
  1. Text Classification
  2. Sequence Labeling (Named Entity Recognition)
  3. Sequence-to-Sequence (Translation / Summarization)
  4. Intent Detection and Slot Filling
  5. Speech-to-Text
  6. Image Classification
  7. Bounding Box (Object Detection)
  8. Segmentation (Polygons)
  9. Image Captioning
* **Key Features**: Project cloning ([`Project.clone()`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/projects/models.py#L57)), single-class vs multi-class classification, collaborative annotation modes, and member label creation permissions.

### 2.2 Dataset ETL (Data Import & Data Export)
* **Locations**: [`backend/data_import/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/data_import), [`backend/data_export/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/data_export)
* **Functionality**: Handles ingestion and export of diverse dataset formats (JSON, JSONL, CSV, CoNLL, FastText, Speech/Audio, Images).
* **Architecture**:
  * **Asynchronous Processing**: Imports and exports run in Celery background tasks (`data_import/celery_tasks.py`, `data_export/celery_tasks.py`) to keep API response times minimal.
  * **Configurable Batching**: Controlled via `IMPORT_BATCH_SIZE` environment variable (default: `1000`).
  * **Pipeline Design**: Structured into distinct steps:
    - `Readers`: Read byte streams from disk or cloud storage ([`setup_cloud_storage.md`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/docs/setup_cloud_storage.md)).
    - `Parsers`: Parse text/JSON into raw dictionaries.
    - `Makers` / `Factories`: Map raw dictionaries into Django ORM model instances.
    - `Formatters` & `Writers`: Convert internal model annotations back into export file formats.

### 2.3 Annotation & Examples Engine
* **Locations**: [`backend/examples/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/examples), [`backend/labels/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/labels), [`backend/label_types/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/label_types)
* **Functionality**: Serves dataset samples (`Example`) and tracks annotation states (`ExampleState` - confirmed/unconfirmed).
* **Validation Engine**:
  * Enforces overlap rules on text spans (`Span.validate_unique()`) based on project settings (`allow_overlapping`).
  * Supports collaborative annotations (multiple users labeling the same example) vs isolated user annotations.

### 2.4 Auto-Labeling Pipeline
* **Location**: [`backend/auto_labeling/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/auto_labeling)
* **Documentation Reference**: [`docs/advanced/auto_labelling_config.md`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/docs/advanced/auto_labelling_config.md)
* **Functionality**: Integrates external machine learning models (e.g., AWS Comprehend, custom REST APIs) to automatically annotate data upon loading.
* **Pipeline Execution**:
  1. Send request payload with Jinja2-templated parameters.
  2. Parse JSON response using Jinja2 mapping templates.
  3. Map external response labels to internal project label definitions via `label_mapping`.

### 2.5 Role-Based Access Control (RBAC)
* **Locations**: [`backend/roles/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/roles), [`backend/projects/permissions.py`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/projects/permissions.py)
* **Roles**:
  * `ProjectAdmin`: Full management access (members, settings, guidelines, import/export).
  * `Approver`: Review and approve user annotations.
  * `Annotator`: Create and edit annotations assigned to them.
* **Implementation**: DRF permission classes (`IsProjectAdmin`, `IsProjectStaff`, `IsAnnotationApprover`) check [`Member`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/projects/models.py#L199) table records before executing view logic.

---

## 3. Code Design Patterns & Extensibility

### 3.1 Backend Design Patterns

1. **Polymorphic Model Inheritance Pattern**
   - [`Project`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/projects/models.py#L27) inherits from `django_polymorphic.models.PolymorphicModel`.
   - Concrete subclasses (`TextClassificationProject`, `SequenceLabelingProject`, `BoundingBoxProject`, etc.) extend base attributes while overriding behavior like `is_text_project`.
   - **How to extend**: To add a new project type (e.g., Video Annotation), create a subclass of `Project` in `projects/models.py` and implement relevant property overrides.

2. **Abstract Base Class Pattern for Labels & Label Types**
   - [`LabelType`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/label_types/models.py#L14) defines keyboard shortcuts (`prefix_key`, `suffix_key`) and hex colors. `CategoryType`, `SpanType`, and `RelationType` inherit from it.
   - [`Label`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/labels/models.py#L20) is an abstract model storing metadata (`uuid`, `prob`, `manual`, `user`, `timestamps`). Subclasses (`Category`, `Span`, `Relation`, `BoundingBox`, `Segmentation`, `TextLabel`) encapsulate geometry/offset logic.
   - **How to extend**: To create a new annotation type (e.g., 3D Point Cloud Bounding Box), derive a new class from `Label`.

3. **Catalog & Builder / Strategy Pattern in Dataset Pipelines**
   - Dataset import/export catalog ([`data_import/pipeline/catalog.py`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/backend/data_import/pipeline/catalog.py)) maps file extensions and project types to specific `Parser`, `Reader`, and `Maker` implementations.
   - **How to extend**: To add support for a custom data format (e.g., CoNLL-U or XML), register a new `Parser` class in `catalog.py` without modifying core ingestion views.

4. **Factory Pattern in Auto-Labeling**
   - Uses `RequestModelFactory` to dynamically instantiate API request handlers based on model configuration strings.

---

### 3.2 Frontend Architecture (Domain-Driven Design / Clean Architecture)

The frontend structure ([`frontend/`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/frontend)) follows **Domain-Driven Design (DDD)** principles:

```
frontend/
├── domain/             # Layer 1: Domain Entities & Core Value Objects
│   └── models/         # TypeScript classes (Project, Example, Label, Member)
├── repositories/       # Layer 2: Data Access Layer (API repositories via Axios)
├── services/           # Layer 3: Application Use Cases & Services
│   └── application/    # Business logic separating UI components from APIs
├── presenter/          # Layer 4: View Models & UI Data Adapters
├── components/         # Layer 5: Visual Vue Components & Media Editors
└── pages/              # Layer 6: Nuxt.js Routing Pages
```

* **TypeScript Decorators**: Uses `class-transformer` and `reflect-metadata` for strong typing when mapping raw API JSON to domain model instances.
* **Extensibility**: Adding new frontend views requires defining the entity in `domain/models`, creating a repository in `repositories/`, adding service orchestration in `services/application/`, and creating Vue components in `components/`.

---

## 4. Database Schema Design

The relational schema relies on PostgreSQL (or SQLite/MySQL depending on `DATABASE_URL` settings).

```
                      +-------------------+
                      |   auth_user       |
                      +-------------------+
                               |
            +------------------+------------------+
            | 1                                   | 1
            v N                                   v N
     +--------------+                      +--------------+
     |    Member    |                      |   Example    |
     +--------------+                      +--------------+
     | id           |                      | id           |
     | user_id (FK) |                      | uuid         |
     | project (FK) |                      | text         |
     | role_id (FK) |                      | filename     |
     +--------------+                      | project (FK) |
            |                              +--------------+
            | N                                   | 1
            v 1                                   v N
     +--------------+                      +--------------+
     |   Project    |                      |  Label Models|
     | (Polymorphic)|                      +--------------+
     +--------------+                      | Category     |
     | id           |                      | Span         |
     | name         |                      | Relation     |
     | project_type |                      | BoundingBox  |
     | created_by   |                      | Segmentation |
     +--------------+                      | TextLabel    |
                                           +--------------+
```

### Key Tables & Model Relationships

1. **`projects_project` (Polymorphic Table)**
   - Base table for all projects. Concrete project types share the primary key with polymorphic child tables (`projects_sequencelabelingproject`, etc.).
   - Attributes: `name`, `description`, `guideline`, `project_type`, `collaborative_annotation`, `random_order`, `single_class_classification`.

2. **`projects_member` & `roles_role`**
   - Junction table assigning users to projects with designated roles (`ProjectAdmin`, `Annotator`, `Approver`).
   - `unique_together = ("user", "project")`.

3. **`examples_example` & `examples_examplestate`**
   - Represents data samples to be labeled.
   - Links to file storage via `django_drf_filepond`.
   - `ExampleState` tracks per-user completion status (`confirmed_by`, `confirmed_at`).

4. **Label Types (`label_types_*`)**
   - Subtypes: `CategoryType`, `SpanType`, `RelationType`.
   - Attributes: `text`, `prefix_key`, `suffix_key`, `background_color`, `text_color`, `project_id`.

5. **Annotations (`labels_*`)**
   - `Category`: Single/Multi-class text/image labels (`example_id`, `label_id`, `user_id`).
   - `Span`: NER text spans with character offsets (`start_offset`, `end_offset`, `label_id`).
   - `Relation`: Links two text spans together (`from_id`, `to_id`, `type_id`).
   - `BoundingBox`: Image object detection (`x`, `y`, `width`, `height`, `label_id`).
   - `Segmentation`: Polygon coordinates (`points` JSON array, `label_id`).
   - `TextLabel`: Free-text sequence-to-sequence translations (`text`).

6. **`auto_labeling_autolabelingconfig`**
   - Stores auto-labeling pipeline configurations: `model_name`, `model_attrs` (JSON), `template` (Jinja2), `label_mapping` (JSON), `task_type`.

---

## 5. UI Decisions & User Interaction Patterns

### 5.1 Technology Stack
- **Framework**: Nuxt.js (Vue 2 SPA) configured in [`frontend/nuxt.config.js`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/frontend/nuxt.config.js).
- **UI Component Library**: **Vuetify** (Material Design framework).
- **Internationalization**: `nuxt-i18n` with multi-language support ([`docs/advanced/internationalization.md`](file:///Users/thetpaing/Documents/Coding/nlp_repos/doccano-my/docs/advanced/internationalization.md)).

### 5.2 Interactive Media Editors
- **Text Annotation**: Custom text span selector rendering color-coded spans with keyboard shortcut overlays.
- **Image Annotation**: Uses **`konva` / `vue-konva`** HTML5 2D canvas engine for drawing and editing bounding boxes and polygon segmentations.
- **Audio Annotation**: Uses **`wavesurfer.js`** to render interactive audio waveforms, allowing audio playback and segment transcription.

### 5.3 UX & Productivity Optimizations
1. **Keyboard-First Workflows**:
   - Integrated with `vue-shortkey`.
   - Annotators can select labels using configured hotkeys (e.g., `Shift + 1` or `Ctrl + a`) without leaving the keyboard.
2. **Auto-Labeling Interactive Test Workbench**:
   - Users can test external API requests and preview Jinja2 transformations in real time within modal dialogs before enabling auto-labeling.
3. **High-Performance Dataset Scrolling**:
   - Uses `vue-virtual-scroller` to maintain smooth 60fps rendering even when navigating large dataset lists.
4. **Drag-and-Drop Batch File Upload**:
   - Integrated with `FilePond` (`vue-filepond`) for reliable file uploads with automatic backend validation (`ENABLE_FILE_TYPE_CHECK` and `MAX_UPLOAD_SIZE`).

---

## 6. Summary of Architectural Strengths & Extension Guidelines

| Area | Architecture Choice | Benefit | How to Extend |
| :--- | :--- | :--- | :--- |
| **Backend Models** | Django Polymorphic Models | Clean object-oriented interface for diverse task types | Inherit from `Project` or `Label` in backend apps |
| **Data Ingestion** | Catalog Strategy & Celery ETL | Non-blocking streaming import/export for large datasets | Register new parsers in `data_import/pipeline/catalog.py` |
| **Auto-Labeling** | Jinja2 Template + Model Factory | Agnostic to external ML provider format | Add model templates in `auto_labeling` pipeline |
| **Frontend** | DDD Architecture (Domain -> Service -> UI) | High testability & maintainable separation of concerns | Add domain models and repositories in `frontend/` |
| **User Interface** | Vuetify + Canvas / WaveSurfer + Shortkeys | Fast, ergonomic annotation UI for text, image, & audio | Create components in `frontend/components/` |
