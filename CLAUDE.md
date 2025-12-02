# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Frappe Learning (LMS) is an open-source Learning Management System built on the Frappe Framework. It features a Vue.js frontend and Python backend, designed for creating structured courses, managing batches, conducting assessments, and issuing certificates.

## Development Environment

This is a Frappe app that must run within a Frappe Bench environment at `/frappe-bench/apps/lms`.

### Starting Development Server
```bash
# From frappe-bench directory (parent of parent)
cd ../../
bench start
```

### Frontend Development
```bash
# Start frontend dev server with hot reload
yarn dev

# Build frontend assets
yarn build
```

## Running Tests

### Python Tests
```bash
# From frappe-bench directory
bench --site <site-name> run-tests --app lms

# Run specific test
bench --site <site-name> run-tests --app lms --module lms.lms.doctype.lms_course.test_lms_course
```

### E2E Tests (Cypress)
```bash
# Open Cypress UI
yarn test-local

# Configuration in cypress.config.js
```

## Code Quality & Linting

### Python
```bash
# Ruff is configured in pyproject.toml
# Run via pre-commit hooks or:
ruff check .
ruff format .
```

### JavaScript/Vue
```bash
# ESLint config in .eslintrc
# Prettier config in frontend/.prettierrc.json
# Run via pre-commit hooks
```

### Pre-commit Hooks
```bash
# Install hooks (already configured in .pre-commit-config.yaml)
pre-commit install

# Run manually
pre-commit run --all-files
```

**Important**: All commits must follow semantic commit conventions (enforced by commitlint).

## Architecture

### Backend Structure (Python)

**Location**: `lms/` directory

- **`lms/lms/`**: Core LMS module
  - **`doctype/`**: ~80 Frappe DocTypes (database models) including:
    - `lms_course`: Course definition and management
    - `lms_batch`: Student batch/cohort management
    - `lms_certificate`: Certificate generation
    - `course_lesson`, `course_chapter`: Content hierarchy
    - `lms_quiz`, `lms_assignment`: Assessment types
    - `exercise_submission`, `lms_certificate_request`: Student submissions
  - **`api.py`**: Whitelisted API methods callable from frontend
  - **`utils.py`**: Core utility functions (64KB - extensive)
  - **`user.py`**: User management and authentication hooks
  - **`payments.py`**: Payment integration (Razorpay)

- **`hooks.py`**: Frappe app configuration
  - Scheduled tasks (hourly/daily jobs)
  - Document event hooks
  - Web routing rules
  - Jinja methods for templates

- **`page_renderers.py`**: Custom page rendering (SCORM support)
- **`plugins.py`**: Markdown macro renderers for lesson content
- **`widgets.py`**: Custom UI widgets
- **`patches/`**: Database migration patches

### Frontend Structure (Vue.js)

**Location**: `frontend/` directory

Built with Vite, using:
- Vue 3 with Composition API
- Vue Router for navigation
- Pinia for state management
- Frappe UI component library
- TailwindCSS for styling

**Key directories**:
- **`src/pages/`**: 30+ page components organized by feature
  - Course pages: `Courses.vue`, `CourseDetail.vue`, `Lesson.vue`
  - Batch pages: `Batches.vue`, `Batch.vue`, `BatchForm.vue`
  - Assessment pages: Quiz, Assignment, Programming Exercise pages
  - User pages: `Profile.vue` and related tabs

- **`src/components/`**: Reusable UI components
- **`src/stores/`**: Pinia stores for state management
- **`src/utils/`**: Frontend utilities
- **`src/router.js`**: Route definitions with base path `/lms`

**Build output**: Assets compiled to `lms/public/frontend/`, entry HTML copied to `lms/www/lms.html`

### Data Model Hierarchy

1. **Course** → Has many **Chapters** → Has many **Lessons**
2. **Batch** → Links **Course(s)** + **Students** + **Live Classes**
3. **Quiz/Assignment** → Attached to **Lessons** or standalone
4. **Certificate** → Issued for completed **Courses** or **Batches**
5. **Program** → Collection of related **Courses**

### Web Routing

Frappe handles backend routing via:
- `website_route_rules` in hooks.py maps `/lms/<path>` → Vue SPA
- `website_redirects` handles legacy URL compatibility
- Vue Router manages client-side navigation within `/lms`

### Authentication & Permissions

- Frappe's session management integrated via `sessionStore`
- Guest access configurable (`allow_guest_access` setting)
- Role-based permissions: Student, Instructor, Moderator, Evaluator
- DocType permissions defined in each doctype's JSON

### Key Features Implementation

**Live Classes**: Integration with Zoom API (in `lms_live_class` doctype)

**Assessments**:
- Quizzes support single/multiple choice and open-ended questions
- Assignments accept PDF/document submissions
- Programming exercises with code execution (Exercise/ExerciseSubmission doctypes)

**Certificates**:
- Template-based generation with custom Jinja templates
- Evaluation workflow for batch certificates
- Public verification via certificate ID

**Markdown Macros**: Custom syntax in lessons like `{{ Quiz("quiz-id") }}` rendered via plugins

**Telemetry**: Optional usage tracking in `lms/lms/telemetry.py` and `frontend/src/telemetry.ts`

## Common Development Patterns

### Adding a New DocType
1. Create in Frappe UI: Desk → DocType → New
2. Files auto-generated in `lms/lms/doctype/<doctype_name>/`
3. Add Python controller methods in `<doctype_name>.py`
4. Add server-side API methods in `lms/lms/api.py` with `@frappe.whitelist()`

### Creating a Frontend Page
1. Add Vue component in `frontend/src/pages/`
2. Register route in `frontend/src/router.js`
3. Use Frappe UI components and resource APIs
4. Fetch data via `createResource` from frappe-ui

### Adding Scheduled Tasks
Register in `hooks.py` under `scheduler_events` (hourly, daily, weekly, etc.)

### Database Migrations
Add patch in `lms/patches/` and register in `patches.txt`

## Important Configuration Files

- **`pyproject.toml`**: Python dependencies, Ruff config
- **`package.json`**: Root yarn workspace config
- **`frontend/package.json`**: Frontend dependencies and scripts
- **`frontend/vite.config.js`**: Vite build configuration
- **`lms/hooks.py`**: Frappe app hooks and configuration
- **`.pre-commit-config.yaml`**: Pre-commit hook definitions
- **`cypress.config.js`**: E2E test configuration

## Frappe Framework Integration

This app extends Frappe Framework:
- Uses Frappe's ORM (DocType system)
- Inherits Frappe's web server, auth, and API layer
- Desktop UI available at `/app` (standard Frappe desk)
- Public-facing SPA at `/lms` (custom Vue frontend)

## Git Workflow

- Main branch: `develop` (not `main`)
- Feature branches: Use semantic branch names
- Commits: Must follow conventional commit format
- PRs: Require passing CI (tests, linters, Semgrep)
